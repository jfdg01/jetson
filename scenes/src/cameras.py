"""Where a camera goes.

A scene names its views; this is what the names mean. Each preset returns a
`Cam`, which is a placement, not a sensor -- nothing here talks to the server.
The rig builds the actual sensors later, once there is a car to hang them on.

Two kinds, and the difference matters once the car moves. An attached camera
takes a transform relative to the car, so it rides along and the world is what
appears to move. A world-fixed one takes an absolute transform and stays put,
so the car is what moves through the frame. Both get handed the spawn transform
and ignore it or use it accordingly.
"""
from collections.abc import Callable
from dataclasses import dataclass

import carla

from src.constants import CHASE, HOOD, ORBIT, ORBIT_AIM, TOP_ALT
from src.view import looking_at


@dataclass(frozen=True)
class Cam:
    """A camera the rig has not built yet: what to call it and where to put it.

    `place` is given the car's spawn transform. An attached camera ignores it
    -- its transform is relative to the car, and the car is wherever it is.
    """

    name: str
    place: Callable[[carla.Transform], carla.Transform]
    attach: bool


def chase(back: float = CHASE[0], up: float = CHASE[1], pitch: float = CHASE[2],
          name: str = "chase") -> Cam:
    """Behind and above the car, looking down over its roof. Rides along."""
    def place(_: carla.Transform) -> carla.Transform:
        return carla.Transform(carla.Location(x=back, z=up), carla.Rotation(pitch=pitch))
    return Cam(name, place, attach=True)


def hood(forward: float = HOOD[0], up: float = HOOD[1], name: str = "hood") -> Cam:
    """Roughly where a driver looks from. Rides along, sees no car."""
    def place(_: carla.Transform) -> carla.Transform:
        return carla.Transform(carla.Location(x=forward, z=up))
    return Cam(name, place, attach=True)


def orbit(back: float = ORBIT[0], up: float = ORBIT[1], aim: float = ORBIT_AIM,
          name: str = "orbit") -> Cam:
    """World-fixed, off one corner, aimed at the car's roof height.

    The view that shows motion instead of moving with it -- and the one that
    goes wrong quietly, since a camera placed inside a building still renders
    something. Look at the frame.
    """
    def place(spawn: carla.Transform) -> carla.Transform:
        return looking_at(spawn.location + carla.Location(x=-back, y=-back, z=up),
                          spawn.location + carla.Location(z=aim))
    return Cam(name, place, attach=False)


def top_down(alt: float = TOP_ALT, name: str = "top") -> Cam:
    """World-fixed straight above the spawn point. Reads like a map.

    Fixed, not following: a car that drives off leaves the frame, which is the
    cheapest way to see that it went where it was supposed to.
    """
    def place(spawn: carla.Transform) -> carla.Transform:
        return carla.Transform(
            carla.Location(spawn.location.x, spawn.location.y, spawn.location.z + alt),
            carla.Rotation(pitch=-90.0))
    return Cam(name, place, attach=False)
