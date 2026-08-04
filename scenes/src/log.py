"""One logger, two destinations: the terminal you are watching, and a file.

The file is the reason this exists. A scene prints things worth having later --
which map the server actually loaded, where the car went, how fast the loop
ran -- and a terminal keeps them only until the scrollback scrolls. A run that
looked wrong an hour ago is not answerable from memory.

Console and file get different levels on purpose. The console says what a
person watching wants to know; the file also takes the per-tick detail, which
is unreadable live and is exactly what is wanted afterwards.

Log lines are not a substitute for looking at the frame. Nothing here can see
pixels: a black render logs identically to a good one, and only the flat-colour
assert in `view.save` and your own eyes tell them apart.
"""
import logging
import pathlib
import time

from src.constants import LOG_FILE_LEVEL, LOG_STAMP

log = logging.getLogger("scenes")


def setup(out_dir: pathlib.Path, console: int = logging.INFO) -> pathlib.Path:
    """Point the logger at the terminal and at a fresh file under `out_dir`.

    One file per run, named for the time it started, because two runs of the
    same scene are the usual case and the interesting one is rarely the last.

    Handlers are replaced rather than added: called twice in one process --
    which a test or a notebook will do -- appending would duplicate every line.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{time.strftime(LOG_STAMP)}.log"

    log.setLevel(min(console, LOG_FILE_LEVEL))
    log.handlers.clear()

    to_file = logging.FileHandler(path)
    to_file.setLevel(LOG_FILE_LEVEL)
    # the file carries wall-clock time; the console does not, since whoever is
    # reading it live already knows what time it is
    to_file.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s"))

    to_console = logging.StreamHandler()
    to_console.setLevel(console)
    to_console.setFormatter(logging.Formatter("%(message)s"))

    log.addHandler(to_file)
    log.addHandler(to_console)
    log.debug("logging to %s", path)
    return path
