"""A different map, a heavier vehicle, and no driver at all.

Town04 has a ring highway, so open-loop throttle stays on tarmac for a good
while instead of meeting a kerb in ten metres. Nothing is steering: the car
holds one control forever and eventually leaves the road. That is the point --
the motion here is the crudest one available, so what the chase camera shows is
motion and not the traffic manager being clever.

The lorry is not decoration either. Mass and ride height change what the chase
camera frames, which is worth seeing before a scene assumes a saloon.

    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/run.py highway
"""
from src.cameras import chase, orbit
from src.motion import cruise
from src.scene import Scene

SCENE = Scene(
    name="highway",
    town="Town04",
    vehicle="vehicle.carlamotors.firetruck",
    spawn_index=20,             # a fixed index, so the same stretch of road every run
    cameras=(chase(back=-10.0, up=4.5), orbit()),
    motion=cruise(),
)
