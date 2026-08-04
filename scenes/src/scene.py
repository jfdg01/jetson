"""A scene is a description; this is the one thing that runs it.

Every scene answers the same four questions -- which map, which car, seen from
where, doing what -- so a scene file is those four answers and nothing else.
The connecting, spawning, ticking, saving and windowing is identical across all
of them, which is why it is here and not copied into each.

Adding a scene is writing a `Scene` and calling `run`. Adding a *kind* of scene
-- a new camera placement, a new behaviour -- is a preset in `cameras` or
`motion`, which every later scene then gets for free.
"""
import itertools
import logging
from collections.abc import Callable
from dataclasses import dataclass, field

import carla

from src import view
from src.cameras import Cam, chase, orbit
from src.log import log, setup
from src.constants import DRIFT_TOL, HZ, RUNS, SETTLE, SPAWN_INDEX, TOWN, VEHICLE
from src.motion import Motion, parked
from src.world import overhead, spawn_vehicle, sync_world


@dataclass(frozen=True)
class Scene:
    """One scene: what to load, what to drive, what to watch it with.

    `physics` off pins the car exactly where it was placed -- nothing settles,
    nothing rolls -- and the run then checks that it really did not move. With
    physics on the car is subject to the world, so that check is meaningless and
    is skipped; a motion that expects to drive needs physics on.
    """

    name: str
    town: str = TOWN
    vehicle: str = VEHICLE
    spawn_index: int = SPAWN_INDEX
    cameras: tuple[Cam, ...] = field(default_factory=lambda: (chase(), orbit()))
    motion: Motion = parked
    physics: bool = True
    settle: float = SETTLE


def run(scene: Scene, show: bool = True, console: int = logging.INFO) -> None:
    """Build the scene, run it forward, save a frame, then show it live.

    The frame is saved from the end of the settle run rather than the start:
    frame 0 comes back black often enough that saving it would make a broken
    render and a working one look the same on disk.

    `show=False` stops after that frame. The window needs a display and blocks
    until a key; a check that only wants to know what the cameras saw does not.

    The log file lands beside the frames under `runs/<scene>/` at full detail
    regardless of `console`, which only decides how much of it you have to read
    while it happens.
    """
    out = RUNS / scene.name
    setup(out, console)
    log.info("scene %s: %s in %s", scene.name, scene.vehicle, scene.town)
    log.debug("%s", scene)

    with sync_world(scene.town) as world:
        log.info("map %s", world.get_map().name)
        car, spawn = spawn_vehicle(world, scene.vehicle, scene.spawn_index,
                                   physics=scene.physics)
        log.info("spawned %s at index %d: %.1f %.1f %.1f, physics %s", scene.vehicle,
                 scene.spawn_index, spawn.location.x, spawn.location.y, spawn.location.z,
                 "on" if scene.physics else "off")
        rig = view.Rig(world)
        for cam in scene.cameras:
            # the spawn transform, not car.get_transform(): see spawn_vehicle
            rig.add(cam.name, cam.place(spawn), attach_to=car if cam.attach else None)
        log.info("cameras: %s", ", ".join(
            f"{cam.name} ({'on the car' if cam.attach else 'world-fixed'})" for cam in scene.cameras))
        overhead(world, spawn.location)

        # one counter for the whole run, so motion does not restart at the
        # handover from the settle loop to the window
        ticks = itertools.count()

        def step() -> dict[str, carla.Image]:
            scene.motion(car, next(ticks))
            world.tick()
            return rig.step()

        try:
            shots = settle(world, car, step, scene)
            log.info("frame %s", rig.save(shots, out))
            if show:
                log.info("live view up. space swaps camera, q or esc tears down.")
                view.live(world, rig, title=scene.name, step=step)
        finally:
            log.info("tearing down at tick %d", world.get_snapshot().frame)
            rig.close()
            # hand the car back before destroying it: the traffic manager keeps
            # its own reference, and pulling the actor out from under it aborts
            # the process with "trying to operate on a destroyed actor". Free
            # when nothing was driving, so it is unconditional
            car.set_autopilot(False)  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
            car.destroy()


def settle(world: carla.World, car: carla.Vehicle,
           step: Callable[[], dict[str, carla.Image]], scene: Scene) -> dict[str, carla.Image]:
    """Run the scene forward a moment and hand back the last frames.

    The first step has to happen before anything is read: fresh out of
    `spawn_actor` the client-side location is still (0, 0, 0), and measuring
    from there reads as 69 m of drift -- the distance from the world origin to
    the spawn point, not motion.

    Its return value is also the fallback for `settle=0`, where the loop below
    never runs at all.
    """
    shots = step()
    start = car.get_location()
    for _ in range(int(HZ * scene.settle)):
        shots = step()
    moved = car.get_location().distance(start)
    log.info("settled %.1f s: tick %d, moved %.3f m", scene.settle,
             world.get_snapshot().frame, moved)
    if not scene.physics:
        assert moved < DRIFT_TOL, f"parked car moved {moved:.3f} m -- physics still on?"
    return shots
