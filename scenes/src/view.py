"""Cameras and the window that shows them.

The server renders offscreen -- windowed CARLA dies in the driver on this box --
so every look at the scene comes through a camera sensor and is drawn client
side. That makes the camera rig the only eye we have, and an eye nobody checks
is how a black render passes for a good one, which is why `save` asserts.

A rig pulls exactly one frame per camera per tick. Cameras deliver
asynchronously, so the queue is the join: tick, then take one frame from each,
and image can never slide out of step with world.
"""
import collections
import pathlib
import queue
import time
from collections.abc import Callable
from typing import cast

import carla
import cv2
import numpy as np
import numpy.typing as npt

from src.constants import FOV, FRAME_TIMEOUT, H, HZ, QUIT_KEYS, RATE_WINDOW, SWAP_KEY, W
from src.log import log

FLAT = 0.99         # a frame this much one colour is a dead render, not a scene
STRIDE = 97         # sample every Nth pixel for that check -- prime, so no row alignment


Frame = npt.NDArray[np.uint8]


def bgra(image: carla.Image) -> Frame:
    """CARLA hands back a flat BGRA buffer; cv2 wants it shaped, and already in BGR."""
    return np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)


def bgr(image: carla.Image) -> Frame:
    """Drop the alpha channel -- cv2 writes and shows three channels."""
    return bgra(image)[:, :, :3]


def looking_at(eye: carla.Vector3D, target: carla.Vector3D) -> carla.Transform:
    """Transform for a camera standing at `eye` and pointed at `target`.

    CARLA takes a rotation, not a look-at, so do the trigonometry here. Pitch is
    negative looking down -- the same sign convention as the straight-down
    spectator -- so the arctan of the height difference goes in unnegated.

    Both points come in as the base Vector3D because that is what adding an
    offset to a Location gives back, and the Location is rebuilt from components
    rather than cast: the same three numbers, minus the doubt.
    """
    d = target - eye
    return carla.Transform(carla.Location(eye.x, eye.y, eye.z), carla.Rotation(
        pitch=np.degrees(np.arctan2(d.z, np.hypot(d.x, d.y))),
        yaw=np.degrees(np.arctan2(d.y, d.x))))


class Rig:
    """Named RGB cameras stepped together, one frame each per world tick."""

    def __init__(self, world: carla.World) -> None:
        self.world = world
        # insertion order is the swap order, which is why these stay plain dicts
        self.cameras: dict[str, carla.Sensor] = {}
        self.queues: dict[str, queue.Queue[carla.Image]] = {}

    def add(self, name: str, transform: carla.Transform,
            attach_to: carla.Actor | None = None) -> carla.Sensor:
        bp = self.world.get_blueprint_library().find("sensor.camera.rgb")
        bp.set_attribute("image_size_x", str(W))
        bp.set_attribute("image_size_y", str(H))
        bp.set_attribute("fov", str(FOV))
        bp.set_attribute("sensor_tick", "0.0")      # every tick, no extra rate limit
        # attach_to=None is the unattached case, so no branch is needed here
        cam = cast(carla.Sensor, self.world.spawn_actor(bp, transform, attach_to=attach_to))
        frames: queue.Queue[carla.Image] = queue.Queue()
        # sensor data arrives as the SensorData base; an RGB camera only ever sends Images
        cam.listen(cast(Callable[[carla.SensorData], None], frames.put))
        self.cameras[name] = cam
        self.queues[name] = frames
        log.debug("camera %r at %s, %s", name, transform,
                  f"on actor {attach_to.id}" if attach_to else "world-fixed")
        return cam

    def step(self, timeout: float = FRAME_TIMEOUT) -> dict[str, carla.Image]:
        """One frame from every camera, all from the tick that just happened.

        Blocking, and that is the whole synchronisation: no image means a dead
        sensor, never a skipped frame. Every queue gets drained every tick even
        when only one camera is on screen -- skip one and it grows without
        bound while its frames go stale.

        The assert is what makes "synchronous" checkable rather than assumed.
        Each image carries the frame number it was rendered at, so if a camera
        ever fell a tick behind, the views would be showing different moments
        side by side and nothing else would notice. Compared against the world,
        not just against each other: cameras agreeing on the wrong frame is the
        failure this is for.
        """
        shots = {name: q.get(timeout=timeout) for name, q in self.queues.items()}
        now = self.world.get_snapshot().frame
        stale = {name: now - image.frame for name, image in shots.items() if image.frame != now}
        assert not stale, f"cameras behind the world by {stale} ticks -- not in lockstep"
        return shots

    def save(self, shots: dict[str, carla.Image], out_dir: pathlib.Path) -> pathlib.Path:
        """Write every view into one PNG and assert none of them is a flat colour.

        A render that exits 0 proves nothing: black frames, unlit meshes and dead
        feeds all log like success. This is the check that fails instead -- but it
        is a floor, not a substitute for opening the file and looking at it.
        """
        out_dir.mkdir(parents=True, exist_ok=True)
        png = out_dir / f"{next(iter(shots.values())).frame:06d}.png"
        cv2.imwrite(str(png), np.hstack([bgr(i) for i in shots.values()]))
        log.debug("saved %s: %s", png.name, ", ".join(shots))
        for name, image in shots.items():
            px = collections.Counter(memoryview(image.raw_data).cast("I")[::STRIDE])  # BGRA words
            assert px.most_common(1)[0][1] < FLAT * sum(px.values()), \
                f"camera {name!r} is one flat colour -- dead render, not a scene"
        return png

    def close(self) -> None:
        for cam in self.cameras.values():
            cam.destroy()


def live(world: carla.World, rig: Rig, title: str = "scene",
         step: Callable[[], dict[str, carla.Image]] | None = None,
         on_key: Callable[[int], None] | None = None) -> None:
    """Advance the scene and show one camera at a time until q or esc.

    In synchronous mode the picture only moves while we tick, so the window loop
    *is* the simulation loop -- which means whatever else has to happen per tick
    has to happen in here. `step` is that: one call advances the world by one
    tick and hands back a frame from each camera. Without one this ticks and
    pulls frames directly, which is a scene with nothing driving it.

    Space cycles cameras; anything else goes to `on_key` if a scene wants keys
    of its own.

    Two rates, and confusing them is how a working scene looks broken. Sim rate
    is fixed: one tick per drawn frame, always 1/HZ of world time, whatever the
    machine does. Wall rate is how fast this loop gets round -- and nothing in
    the server sets it, because a synchronous world only moves when we ask it
    to. Left alone the loop runs at whatever the renderer can do, which is not
    30: a cheap map watched at 48 fps is 1.6x fast-forward, in lockstep the
    whole time, which is why it looks fine and reads wrong.

    So the loop waits out the remainder of each tick's worth of world time. That
    makes the two rates comparable: equal is real time, and a wall rate below
    the sim rate is the machine failing to keep up -- the one reading that is
    actually a symptom. Falling behind never banks credit to spend on a later
    frame, or one slow tick would be repaid by sprinting through the next ten.
    """
    period = 1.0 / HZ
    def tick_and_pull() -> dict[str, carla.Image]:
        world.tick()
        return rig.step()

    advance = step or tick_and_pull
    # GUI_NORMAL drops the opencv toolbar -- its buttons carry no readable labels
    # on this GTK build anyway, and none of them do anything we want here
    cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)
    names = list(rig.cameras)
    shown = 0
    # measured over a window rather than per frame: a per-frame number swings
    # too fast to read, and the first frames are slower than the steady state
    clock = collections.deque[float](maxlen=RATE_WINDOW)
    drawn = 0
    due = time.perf_counter()
    try:
        while True:
            key = cv2.waitKey(1)
            if key in QUIT_KEYS:
                log.info("quit key")
                break
            # The window manager's X destroys the window without telling the
            # loop: waitKey keeps returning -1, and the next call against the
            # dead window aborts the run mid-teardown with "NULL guiReceiver".
            # Asking whether it is still there is the only notification there is
            # -- and on this Qt build the asking is what raises, so the answer
            # arrives as the exception rather than as a zero. Both mean gone.
            try:
                closed = cv2.getWindowProperty(title, cv2.WND_PROP_VISIBLE) < 1
            except cv2.error:
                closed = True
            if closed:
                log.info("window closed")
                break
            if key == SWAP_KEY:
                shown = (shown + 1) % len(names)
            elif key != -1 and on_key:
                on_key(key)
            shots = advance()
            clock.append(time.perf_counter())
            elapsed = clock[-1] - clock[0]
            wall = (len(clock) - 1) / elapsed if elapsed > 0 else 0.0
            # once per window, not per frame: the file wants the shape of the
            # run, not one line per tick at thirty a second
            if len(clock) == clock.maxlen and len(clock) > 1 and not drawn % RATE_WINDOW:
                log.debug("tick %d, %.1f fps wall against %d fps sim",
                          world.get_snapshot().frame, wall, HZ)
            drawn += 1
            cv2.setWindowTitle(
                title,
                f"{title} -- {names[shown]}  |  tick {world.get_snapshot().frame}"
                f"  |  sim {HZ} fps, wall {wall:.1f} fps")
            cv2.imshow(title, bgr(shots[names[shown]]))
            # sleep out the rest of this tick's world time, so a frame is shown
            # for as long as it lasts. Behind schedule: give up the debt rather
            # than carry it, or one slow tick pays for a sprint through the next
            due += period
            slack = due - time.perf_counter()
            if slack > 0:
                time.sleep(slack)
            else:
                due = time.perf_counter()
    finally:
        cv2.destroyAllWindows()
