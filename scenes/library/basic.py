"""A parked car at an intersection, watched from behind and from the corner.

The simplest thing that is still a scene, and the one to check first when
something looks wrong elsewhere: nothing moves, so anything that differs
between two runs of this is the rig, not the scene.

Physics is off, so the car is placed rather than dropped -- it cannot settle,
roll or sink -- and `run` checks that it really did not move before showing
anything.

The scene is the declaration below and nothing else. Connecting, spawning,
ticking and windowing are in `src.scene`; where a camera goes is in
`src.cameras`; what the car does is in `src.motion`; `run.py` is what starts
any of it. Server first, in its own shell -- see `run.py` for both commands.

    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/run.py basic
"""
from src.cameras import chase, orbit
from src.motion import parked
from src.scene import Scene

SCENE = Scene(
    name="basic",
    town="Town10",
    vehicle="vehicle.tesla.model3",
    cameras=(chase(), orbit()),
    motion=parked,
    physics=False,      # parked means parked
)
