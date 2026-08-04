"""What the car does once the world starts ticking.

A motion is called with the car and the tick number, every tick, forever. The
tick number is what makes one-shot setup possible without a second hook: act on
tick 0 and the rest of the run is the consequence. Anything needing per-tick
work does it every call, which is the normal case, not the special one.

A motion that never touches the car is a parked car, so `parked` is the whole
implementation of standing still. Physics is a separate switch on the scene:
this decides what the car is asked to do, not whether the world may push it.
"""
from collections.abc import Callable

import carla

from src.constants import CRUISE

# Every tick, given the car and how many ticks have passed since the scene began.
Motion = Callable[[carla.Vehicle, int], None]


def parked(car: carla.Vehicle, tick: int) -> None:
    """Nothing. A car nobody drives is a parked car."""


def autopilot() -> Motion:
    """Hand the car to CARLA's traffic manager and let it drive the town.

    The manager is already in synchronous mode -- `sync_world` puts it there,
    because in sync mode an unsynced manager plans against ticks that have not
    happened and the car stutters or stops dead.
    """
    def drive(car: carla.Vehicle, tick: int) -> None:
        if tick == 0:
            car.set_autopilot(True)     # pyright: ignore[reportUnknownMemberType]  # stub has no return type
    return drive


def cruise(throttle: float = CRUISE[0], steer: float = CRUISE[1]) -> Motion:
    """Hold one control, tick after tick: open loop, no route, no brakes.

    Control has to be reapplied rather than set once -- CARLA holds the last
    control it was given, so this is the same command repeated, not a ramp.
    Useful precisely because it ignores the road: it will happily drive into a
    wall, which makes it the honest test of whether the view shows motion.
    """
    control = carla.VehicleControl(throttle=throttle, steer=steer)

    def hold(car: carla.Vehicle, tick: int) -> None:
        car.apply_control(control)      # pyright: ignore[reportUnknownMemberType]  # stub has no return type
    return hold
