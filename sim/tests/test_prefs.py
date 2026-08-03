"""Contract for sim.prefs: operator settings survive a restart, and never crash the panel.

Spec: runners/carla_debug_ui.py:1063-1098 (load_prefs/restore_pref/save_prefs)
and the remember() registry at :1070-1078.
"""
import sys
from pathlib import Path
from typing import Any

import pytest

# repo root -- computed from this file, so it survives a clone or a git worktree
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sim.prefs import Prefs  # noqa: E402  (import after the path fix that enables it)


class IntVar:
    """Fake replication of tkinter.IntVar, copying its timing on purpose: set()
    stores anything without checking, and get() is where a bad value raises."""

    def __init__(self, value: Any = 0) -> None:
        self._value: Any = value

    def set(self, value: Any) -> None:
        self._value = value

    def get(self) -> int:
        return int(self._value)


# tmp_path is a pytest fixture: a fresh empty directory per test, deleted afterwards.
# Keeps these tests off the real ~/.config and out of each other's way.
def test_no_file_yet_means_every_widget_keeps_its_own_default(tmp_path: Path) -> None:
    prefs = Prefs(tmp_path / "never-written.json")
    assert prefs.remember("zoom", IntVar(45)).get() == 45


def test_a_corrupt_file_is_ignored_not_fatal(tmp_path: Path) -> None:
    path = tmp_path / "prefs.json"
    path.write_text("{not json at all")
    assert Prefs(path).remember("zoom", IntVar(45)).get() == 45


def test_what_the_operator_set_is_what_they_get_back(tmp_path: Path) -> None:
    path = tmp_path / "prefs.json"
    first = Prefs(path)   # session one: panel opens
    zoom = first.remember("zoom", IntVar(45))
    zoom.set(90)  # operator drags the slider
    first.save()

    assert Prefs(path).remember("zoom", IntVar(45)).get() == 90


def test_a_saved_value_the_widget_can_no_longer_take_reverts_to_its_default(tmp_path: Path) -> None:
    path = tmp_path / "prefs.json"
    path.write_text('{"zoom": "1024px"}')  # stale format from an older build
    assert Prefs(path).remember("zoom", IntVar(45)).get() == 45


def test_a_file_that_parses_but_is_not_an_object_counts_as_no_file(tmp_path: Path) -> None:
    """Deliberate departure from the original, which kept whatever json.loads
    returned. Given `["zoom"]` it would then do `prefs["zoom"]` on a list and raise
    TypeError -- a crash on startup. Anything that is not an object is no settings.
    """
    path = tmp_path / "prefs.json"
    path.write_text('["zoom"]')
    assert Prefs(path).remember("zoom", IntVar(45)).get() == 45


def test_a_key_no_widget_claims_is_simply_dropped(tmp_path: Path) -> None:
    path = tmp_path / "prefs.json"
    path.write_text('{"zoom": 90, "deleted_widget": 7}')
    prefs = Prefs(path)
    prefs.remember("zoom", IntVar(45))
    prefs.save()
    assert Prefs(path).saved == {"zoom": 90}


def test_an_unwritable_path_prints_but_does_not_raise(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    blocked = tmp_path / "a-file"
    blocked.write_text("")
    prefs = Prefs(blocked / "under" / "prefs.json")  # parent is a file, not a dir
    prefs.remember("zoom", IntVar(45))
    prefs.save()
    assert "prefs not saved" in capsys.readouterr().out


def test_the_registry_hands_the_widget_straight_back(tmp_path: Path) -> None:
    """So a caller can write `zoom = prefs.remember("zoom", IntVar(45))` in one line."""
    var = IntVar(45)
    assert Prefs(tmp_path / "p.json").remember("zoom", var) is var


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-v"]))
