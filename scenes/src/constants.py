"""Every knob in one place, so a number is changed once and never hunted for.

Nothing here imports anything from the scenes -- it is the bottom of the stack,
and it stays that way. What belongs here is a value someone might reasonably
want to change: a rate, a size, a distance, a key. What does not belong here is
a value the code would break on if it changed, which is not a knob, it is a fact
of the implementation and belongs next to the code that depends on it.
"""
import logging
import pathlib
from typing import Final

# --- server ---------------------------------------------------------------
# The RPC port CarlaUE4.sh was launched with. Always -RenderOffScreen: windowed
# on this box dies in the driver with VK_ERROR_DEVICE_LOST before the port opens.
HOST: Final[str] = "127.0.0.1"
PORT: Final[int] = 2000
MAP_TIMEOUT: Final[float] = 30.0      # seconds to wait for the server to admit which map it loaded
MAP_POLL: Final[float] = 0.2          # how often to ask it, while waiting
TIMEOUT: Final[float] = 60.0          # seconds; loading a map is slow and the default is not enough

# --- world ----------------------------------------------------------------
TOWN: Final[str] = "Town10"
HZ: Final[int] = 30                 # fixed simulation step, and the camera rate: one image per tick
SPAWN_INDEX: Final[int] = 0         # fixed index means the same spot every run
VEHICLE: Final[str] = "vehicle.tesla.model3"
SETTLE: Final[float] = 5.0            # seconds of world time to run before trusting the scene
DRIFT_TOL: Final[float] = 0.01        # metres a parked car may move before we call physics a bug

# --- cameras --------------------------------------------------------------
W: Final[int] = 1280
H: Final[int] = 720
FOV: Final[int] = 90
FRAME_TIMEOUT: Final[float] = 10.0         # seconds to wait for a frame; longer than that is a dead sensor
CHASE: Final[tuple[float, float, float]] = (-6.0, 3.0, -15.0)   # metres behind the car, metres up, degrees of pitch
HOOD: Final[tuple[float, float]] = (1.6, 1.4)            # metres forward of the car's centre, metres up -- driver's eyeline
ORBIT: Final[tuple[float, float]] = (10.0, 6.0)          # world-fixed camera: metres back along each axis, metres up
ORBIT_AIM: Final[float] = 1.0              # aim this far above the spawn point -- roof height, not tarmac
TOP_ALT: Final[float] = 30.0               # world-fixed top-down camera, metres above the spawn point
SPECTATOR_ALT: Final[float] = 25.0         # server-side spectator height above the car, metres

# --- motion ---------------------------------------------------------------
CRUISE: Final[tuple[float, float]] = (0.4, 0.0)   # open-loop throttle, steer: enough to move, slow enough to watch

# --- window ---------------------------------------------------------------
RATE_WINDOW: Final[int] = 30       # frames the wall-clock rate in the title is averaged over
QUIT_KEYS: Final[tuple[int, int]] = (ord("q"), 27)   # q, esc
SWAP_KEY: Final[int] = ord(" ")          # space bar

# --- logging --------------------------------------------------------------
# The console says what someone watching wants; the file also takes the
# per-tick detail, which is noise live and the whole point afterwards.
LOG_FILE_LEVEL: Final[int] = logging.DEBUG
LOG_STAMP: Final[str] = "%Y-%m-%dT%H%M%S"   # one log file per run, named for when it started

# --- paths ----------------------------------------------------------------
# One level up from this file -- the code is in src/, the output is not -- and
# resolved from the file, not the working directory. Everything scenes/ writes
# stays under scenes/ -- see CLAUDE.md.
RUNS: Final[pathlib.Path] = pathlib.Path(__file__).parent.parent / "runs"
