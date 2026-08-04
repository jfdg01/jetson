"""The same town, driven. Autopilot from the driver's seat and from above.

What `basic` cannot show: whether the world reacts. The traffic manager keeps
the car on the road and stopped at lights, so this is the scene to look at when
the question is about the town rather than about the car.

The top-down camera is world-fixed on purpose. It does not follow, so the car
drives out of frame within a minute -- which is the cheapest possible proof that
it actually went somewhere instead of idling in place.

    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/run.py patrol
"""
from src.cameras import hood, top_down
from src.motion import autopilot
from src.scene import Scene

SCENE = Scene(
    name="patrol",
    town="Town10",
    vehicle="vehicle.audi.tt",
    cameras=(hood(), top_down()),
    motion=autopilot(),
    settle=2.0,     # a driving car outruns a 30 m frame; keep it in the saved one
)
