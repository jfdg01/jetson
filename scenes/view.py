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
import queue

import carla
import cv2
import numpy as np

from constants import FOV, FRAME_TIMEOUT, H, QUIT_KEYS, SWAP_KEY, W

FLAT = 0.99         # a frame this much one colour is a dead render, not a scene
STRIDE = 97         # sample every Nth pixel for that check -- prime, so no row alignment


def bgra(image):
    """CARLA hands back a flat BGRA buffer; cv2 wants it shaped, and already in BGR."""
    return np.frombuffer(image.raw_data, np.uint8).reshape(image.height, image.width, 4)


def bgr(image):
    """Drop the alpha channel -- cv2 writes and shows three channels."""
    return bgra(image)[:, :, :3]


def looking_at(eye, target):
    """Transform for a camera standing at `eye` and pointed at `target`.

    CARLA takes a rotation, not a look-at, so do the trigonometry here. Pitch is
    negative looking down -- the same sign convention as the straight-down
    spectator -- so the arctan of the height difference goes in unnegated.
    """
    d = target - eye
    return carla.Transform(eye, carla.Rotation(
        pitch=np.degrees(np.arctan2(d.z, np.hypot(d.x, d.y))),
        yaw=np.degrees(np.arctan2(d.y, d.x))))


class Rig:
    """Named RGB cameras stepped together, one frame each per world tick."""

    def __init__(self, world):
        self.world = world
        self.cameras = {}           # name -> actor, insertion order is the swap order
        self.queues = {}            # name -> queue the sensor's frames land in

    def add(self, name, transform, attach_to=None):
        bp = self.world.get_blueprint_library().find("sensor.camera.rgb")
        bp.set_attribute("image_size_x", str(W))
        bp.set_attribute("image_size_y", str(H))
        bp.set_attribute("fov", str(FOV))
        bp.set_attribute("sensor_tick", "0.0")      # every tick, no extra rate limit
        cam = self.world.spawn_actor(bp, transform, attach_to=attach_to) if attach_to \
            else self.world.spawn_actor(bp, transform)
        frames = queue.Queue()
        cam.listen(frames.put)
        self.cameras[name] = cam
        self.queues[name] = frames
        return cam

    def step(self, timeout=FRAME_TIMEOUT):
        """One frame from every camera. Blocking: no image means a dead sensor.

        Every queue gets drained every tick even when only one camera is on
        screen -- skip one and it grows without bound while its frames go stale.
        """
        return {name: q.get(timeout=timeout) for name, q in self.queues.items()}

    def save(self, shots, out_dir):
        """Write every view into one PNG and assert none of them is a flat colour.

        A render that exits 0 proves nothing: black frames, unlit meshes and dead
        feeds all log like success. This is the check that fails instead -- but it
        is a floor, not a substitute for opening the file and looking at it.
        """
        out_dir.mkdir(parents=True, exist_ok=True)
        png = out_dir / f"{next(iter(shots.values())).frame:06d}.png"
        cv2.imwrite(str(png), np.hstack([bgr(i) for i in shots.values()]))
        for name, image in shots.items():
            px = collections.Counter(memoryview(image.raw_data).cast("I")[::STRIDE])  # BGRA words
            assert px.most_common(1)[0][1] < FLAT * sum(px.values()), \
                f"camera {name!r} is one flat colour -- dead render, not a scene"
        return png

    def close(self):
        for cam in self.cameras.values():
            cam.destroy()


def live(world, rig, title="scene", on_key=None):
    """Tick the world and show one camera at a time until q or esc.

    In synchronous mode the picture only moves while we tick, so the window loop
    *is* the simulation loop. Space cycles cameras; anything else goes to
    `on_key` if a scene wants keys of its own.
    """
    # GUI_NORMAL drops the opencv toolbar -- its buttons carry no readable labels
    # on this GTK build anyway, and none of them do anything we want here
    cv2.namedWindow(title, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)
    names = list(rig.cameras)
    shown = 0
    try:
        while True:
            key = cv2.waitKey(1)
            if key in QUIT_KEYS:
                break
            if key == SWAP_KEY:
                shown = (shown + 1) % len(names)
            elif key != -1 and on_key:
                on_key(key)
            world.tick()
            shots = rig.step()
            cv2.setWindowTitle(title, f"{title} -- {names[shown]}")
            cv2.imshow(title, bgr(shots[names[shown]]))
    finally:
        cv2.destroyAllWindows()
