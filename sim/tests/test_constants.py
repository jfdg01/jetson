"""Contract for sim.constants: only the constants that are COMPUTED.

A literal re-typed in a test is the same line twice, so the plain values are not
pinned here. What is pinned: the derivations (feed decimation, catch-up jump),
the paths built from another string, and the one value this module does not own.
"""
import sys
from pathlib import Path

# equivalent to /home/gara/jetson when run here, allows worktrees
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from sim import constants  # noqa: E402 # avoids a linter error
