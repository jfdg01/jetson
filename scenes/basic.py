"""Minimal deterministic scene: Town10, one parked car, two cameras, a live view.

The scene itself and nothing else -- the server handshake and the sync-mode
lifetime are in `src.world`, the cameras and the window in `src.view`. What is
left here is what makes this scene this scene: which car, where, seen from
where. Python puts the script's own directory first on the path, so `src`
imports whether this is run from the repo root or from `scenes/`.

The car has physics off, so it is placed rather than driven and cannot drift or
settle; the run checks that before showing anything, because a scene that moved
when it should not have is not the scene that was pre-registered.

Server first, in its own shell, then the scene from the repo root. The venv is
`.venv-ft`, not `.venv`, so `uv run` has to be told which interpreter or it picks
up whatever python is on the path and fails on `import carla`.

`-RenderOffScreen` is not optional: windowed on this box dies in the driver with
`VkResult=-4  VK_ERROR_DEVICE_LOST` before the RPC port ever opens. The cameras
are how we look at the scene, so nothing is lost by never opening a window.

    (cd ~/carla/CARLA_0.9.16 && ./CarlaUE4.sh -RenderOffScreen -quality-level=Epic -carla-rpc-port=2000)
    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/basic.py
"""
import carla

from src import view
from src.constants import CHASE, DRIFT_TOL, HZ, ORBIT, ORBIT_AIM, RUNS, SETTLE, TOWN
from src.world import overhead, spawn_vehicle, sync_world

OUT = RUNS / "basic"


def build(world: carla.World) -> tuple[carla.Vehicle, view.Rig]:
    """Put the car and the cameras in the world; hand back both."""
    car, spawn = spawn_vehicle(world, physics=False)   # parked means parked
    at = spawn.location                                    # not car.get_transform(): see spawn_vehicle

    rig = view.Rig(world)
    # chase rides the car, so it shows what the car sees the world do
    back, up, pitch = CHASE
    rig.add("chase",
            carla.Transform(carla.Location(x=back, z=up), carla.Rotation(pitch=pitch)),
            attach_to=car)
    # orbit is bolted to the world, not the car, and aimed at it. Once the car
    # moves, this is the view that shows the motion instead of moving with it
    rig.add("orbit", view.looking_at(
        at + carla.Location(x=-ORBIT[0], y=-ORBIT[0], z=ORBIT[1]),
        at + carla.Location(z=ORBIT_AIM)))

    overhead(world, at)
    return car, rig


def settle(world: carla.World, rig: view.Rig, car: carla.Vehicle,
           seconds: float = SETTLE) -> dict[str, carla.Image]:
    """Run the world a while, then report how far the parked car moved.

    The first tick has to happen before anything is read: fresh out of
    `spawn_actor` the client-side location is still (0, 0, 0), and comparing
    against that reads as 69 m of drift -- the distance from the world origin to
    the spawn point, not motion.
    """
    world.tick()
    shots = rig.step()          # also the fallback: seconds=0 means the loop never runs
    start = car.get_location()
    for _ in range(int(HZ * seconds)):
        world.tick()
        shots = rig.step()
    moved = car.get_location().distance(start)
    print(f"tick={world.get_snapshot().frame}  drift={moved:.3f} m", flush=True)
    assert moved < DRIFT_TOL, f"parked car moved {moved:.3f} m -- physics still on?"
    return shots


def main() -> None:
    with sync_world(TOWN) as world:
        print("map:", world.get_map().name, flush=True)
        car, rig = build(world)
        try:
            # the last frame of the settle run, never frame 0 -- those come back black
            print("frame:", rig.save(settle(world, rig, car), OUT), flush=True)
            print("live view up. space swaps camera, q or esc tears down.", flush=True)
            view.live(world, rig, title="basic")
        finally:
            rig.close()
            car.destroy()


if __name__ == "__main__":
    main()
