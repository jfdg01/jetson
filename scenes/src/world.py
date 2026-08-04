"""Talking to the CARLA server: connect, put the world in lockstep, put it back.

Nothing scene-specific lives here -- no cars, no cameras, no windows. What it is
for is the one thing every scene has to get right and nobody wants to retype: a
world left in synchronous mode outlives the script that set it, and the next
client to connect hangs waiting for ticks that will never come. The context
manager is how that stops being a thing you remember to do.
"""
import contextlib
import time
from collections.abc import Generator
from typing import cast

import carla

from src.constants import (HOST, HZ, MAP_POLL, MAP_TIMEOUT, PORT, SPAWN_INDEX,
                           SPECTATOR_ALT, TIMEOUT, TOWN, VEHICLE)
from src.log import log


def pick_map(client: carla.Client, want: str = TOWN) -> str:
    """Available maps come back as full paths; match on the town name."""
    names = client.get_available_maps()
    hit = [n for n in names if want in n]
    if not hit:
        raise SystemExit(f"no map matching {want!r} in {names}")
    return sorted(hit)[0]


def load_map(client: carla.Client, path: str, timeout: float = MAP_TIMEOUT) -> carla.World:
    """Load a map and hand back a world that is actually running that map.

    `load_world` returns before the server has finished swapping episodes, and
    the handle it returns can still be the old one -- so a scene asking for
    Town10 right after a Town04 run spawns its car in Town04, on Town04's spawn
    points, and looks merely odd rather than broken. Nothing raises. Seen here,
    which is why this waits for the server to agree instead of trusting it.

    Re-asking the client rather than re-reading the same handle is the point:
    the stale handle keeps reporting the old map indefinitely.
    """
    client.load_world(path)
    # the two sides name maps differently -- get_available_maps says "Town04",
    # get_map().name says "Carla/Maps/Town04" -- so compare the last segment
    want = path.rsplit("/", 1)[-1]
    deadline = time.monotonic() + timeout
    while True:
        world = client.get_world()
        loaded = world.get_map().name
        if loaded.rsplit("/", 1)[-1] == want:
            log.debug("server on %s", loaded)
            return world
        log.debug("server still on %s, waiting for %s", loaded, want)
        if time.monotonic() > deadline:
            raise SystemExit(f"server still on {loaded!r} {timeout:.0f}s after loading {path!r}")
        time.sleep(MAP_POLL)


@contextlib.contextmanager
def sync_world(town: str = TOWN, hz: int = HZ, host: str = HOST,
               port: int = PORT) -> Generator[carla.World, None, None]:
    """Load `town` in synchronous mode and hand back the world.

    Synchronous with a fixed step means the world only advances when we call
    `world.tick()`, so two runs see the same world at the same tick numbers. On
    the way out the original settings go back, whatever happened in between.
    """
    client = carla.Client(host, port)
    # These three setters return None at runtime but the shipped stubs annotate no
    # return type at all, so pyright cannot call them fully known. A stub gap, not
    # ours: suppressed one line at a time, never module-wide.
    client.set_timeout(TIMEOUT)  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
    world = load_map(client, pick_map(client, town))

    original = world.get_settings()
    settings = world.get_settings()
    settings.synchronous_mode = True
    settings.fixed_delta_seconds = 1.0 / hz
    world.apply_settings(settings)

    # The traffic manager plans on its own clock unless told otherwise, so in
    # sync mode it plans against ticks that have not happened and autopilot
    # cars stutter or stop dead. Costs one call whether or not a scene drives.
    #
    # Its RPC port is held by whoever created it, so a second client -- another
    # scene, or a script measuring one that is already running -- fails to bind.
    # That is only fatal for a scene that actually drives, and one that does
    # will fail loudly at set_autopilot, so it is not worth refusing to connect.
    traffic: carla.TrafficManager | None = None
    try:
        traffic = client.get_trafficmanager()
        traffic.set_synchronous_mode(True)  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
    except RuntimeError as exc:
        log.warning("no traffic manager (%s); autopilot will not work in this process", exc)

    try:
        yield world
    finally:
        if traffic is not None:
            traffic.set_synchronous_mode(False)  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
        world.apply_settings(original)      # never leave the world in sync mode


def spawn_vehicle(world: carla.World, model: str = VEHICLE, spawn_index: int = SPAWN_INDEX,
                  physics: bool = True) -> tuple[carla.Vehicle, carla.Transform]:
    """Spawn a vehicle at a fixed spawn point -- fixed index means same spot every run.

    Returns the actor *and* the transform it was spawned at, because until the
    next tick the actor does not know where it is: `car.get_transform()` still
    reads (0, 0, 0), and anything placed relative to it lands at the world origin.
    """
    spawn = world.get_map().get_spawn_points()[spawn_index]
    bp = world.get_blueprint_library().find(model)
    # spawn_actor is typed as returning a bare Actor; the blueprint decides what it
    # really is, and only the caller knows that, so the narrowing happens here
    car = cast(carla.Vehicle, world.spawn_actor(bp, spawn))
    car.set_simulate_physics(physics)  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
    return car, spawn


def overhead(world: carla.World, location: carla.Location,
             alt: float = SPECTATOR_ALT) -> None:
    """Park the server-side spectator above `location`, looking straight down.

    Only visible if the server runs windowed, which it cannot on this box -- kept
    because it costs one call and makes a windowed server useful the day it works.
    """
    world.get_spectator().set_transform(carla.Transform(  # pyright: ignore[reportUnknownMemberType]  # stub has no return type
        carla.Location(location.x, location.y, location.z + alt),
        carla.Rotation(pitch=-90.0)))
