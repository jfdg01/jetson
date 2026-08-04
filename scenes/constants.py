"""Every knob in one place, so a number is changed once and never hunted for.

Nothing here imports anything from the scenes -- it is the bottom of the stack,
and it stays that way. What belongs here is a value someone might reasonably
want to change: a rate, a size, a distance, a key. What does not belong here is
a value the code would break on if it changed, which is not a knob, it is a fact
of the implementation and belongs next to the code that depends on it.
"""
import pathlib

# --- server ---------------------------------------------------------------
# The RPC port CarlaUE4.sh was launched with. Always -RenderOffScreen: windowed
# on this box dies in the driver with VK_ERROR_DEVICE_LOST before the port opens.
HOST = "127.0.0.1"
PORT = 2000
TIMEOUT = 60.0          # seconds; loading a map is slow and the default is not enough

# --- world ----------------------------------------------------------------
TOWN = "Town10"
HZ = 30                 # fixed simulation step, and the camera rate: one image per tick
SPAWN_INDEX = 0         # fixed index means the same spot every run
VEHICLE = "vehicle.tesla.model3"
SETTLE = 5.0            # seconds of world time to run before trusting the scene
DRIFT_TOL = 0.01        # metres a parked car may move before we call physics a bug

# --- cameras --------------------------------------------------------------
W, H, FOV = 1280, 720, 90
FRAME_TIMEOUT = 10.0         # seconds to wait for a frame; longer than that is a dead sensor
CHASE = (-6.0, 3.0, -15.0)   # metres behind the car, metres up, degrees of pitch
ORBIT = (10.0, 6.0)          # world-fixed camera: metres back along each axis, metres up
ORBIT_AIM = 1.0              # aim this far above the spawn point -- roof height, not tarmac
SPECTATOR_ALT = 25.0         # server-side spectator height above the car, metres

# --- window ---------------------------------------------------------------
QUIT_KEYS = (ord("q"), 27)   # q, esc
SWAP_KEY = ord(" ")          # space bar

# --- paths ----------------------------------------------------------------
# Beside this file, whatever the working directory. Everything scenes/ writes
# stays under scenes/ -- see CLAUDE.md.
RUNS = pathlib.Path(__file__).parent / "runs"
