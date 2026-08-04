"""Talking to the CARLA server: connect, put the world in lockstep, put it back.

Nothing scene-specific lives here -- no cars, no cameras, no windows. What it is
for is the one thing every scene has to get right and nobody wants to retype: a
world left in synchronous mode outlives the script that set it, and the next
client to connect hangs waiting for ticks that will never come. The context
manager is how that stops being a thing you remember to do.
"""
import contextlib

import carla

from constants import HOST, HZ, PORT, SPAWN_INDEX, SPECTATOR_ALT, TIMEOUT, TOWN, VEHICLE


def pick_map(client, want=TOWN):
    """Available maps come back as full paths; match on the town name."""
    names = client.get_available_maps()
    hit = [n for n in names if want in n]
    if not hit:
        raise SystemExit(f"no map matching {want!r} in {names}")
    return sorted(hit)[0]


@contextlib.contextmanager
def sync_world(town=TOWN, hz=HZ, host=HOST, port=PORT):
    """Load `town` in synchronous mode and hand back the world.

    Synchronous with a fixed step means the world only advances when we call
    `world.tick()`, so two runs see the same world at the same tick numbers. On
    the way out the original settings go back, whatever happened in between.
    """
    client = carla.Client(host, port)
    client.set_timeout(TIMEOUT)
    world = client.load_world(pick_map(client, town))

    original = world.get_settings()
    settings = world.get_settings()
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = 1.0 / hz
    world.apply_settings(settings)
    try:
        yield world
    finally:
        world.apply_settings(original)      # never leave the world in sync mode


def spawn_vehicle(world, model=VEHICLE, spawn_index=SPAWN_INDEX, physics=True):
    """Spawn a vehicle at a fixed spawn point -- fixed index means same spot every run.

    Returns the actor *and* the transform it was spawned at, because until the
    next tick the actor does not know where it is: `car.get_transform()` still
    reads (0, 0, 0), and anything placed relative to it lands at the world origin.
    """
    spawn = world.get_map().get_spawn_points()[spawn_index]
    bp = world.get_blueprint_library().find(model)
    car = world.spawn_actor(bp, spawn)
    car.set_simulate_physics(physics)
    return car, spawn


def overhead(world, location, alt=SPECTATOR_ALT):
    """Park the server-side spectator above `location`, looking straight down.

    Only visible if the server runs windowed, which it cannot on this box -- kept
    because it costs one call and makes a windowed server useful the day it works.
    """
    world.get_spectator().set_transform(carla.Transform(
        carla.Location(location.x, location.y, location.z + alt),
        carla.Rotation(pitch=-90.0)))
