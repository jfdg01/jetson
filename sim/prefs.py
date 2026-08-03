"""Operator settings that survive a restart.

Only what the operator set -- never anything describing the world (map, spawned
cars). A missing key falls back to the widget's own default, so adding or
deleting a widget needs no migration.

ponytail: whole file rewritten on save, no partial writes; it is ~15 keys.
"""
import json
from pathlib import Path
from typing import Any, Protocol

try:
    from tkinter import TclError
except ImportError:  # a build without tkinter still gets the pure-Python half
    class TclError(Exception):  # type: ignore[no-redef]
        pass

# /home/gara/.config/carla-debug-ui.json
# /jetson independent, global for the user
PREFS_PATH = Path.home() / ".config" / "carla-debug-ui.json"


class Widget(Protocol):
    """The only thing this module needs from a widget: read it, write it."""
    def get(self) -> Any: ...
    def set(self, value: Any) -> None: ...


class Prefs:
    """Reads last session's file on construction; writes the live values on save()."""

    def __init__(self, json_path: Path | str = PREFS_PATH) -> None:
        self.json_path: Path = Path(json_path)
        # what the file said at startup; never changes
        self.saved: dict[str, Any] = self._load()
        # the live widgets, asked again at save time
        self.widgets: dict[str, Widget] = {}

    def _load(self) -> dict[str, Any]:
        """Last session's settings, or {} if there is no readable file."""
        try:
            loaded = json.loads(self.json_path.read_text())
        except (OSError, ValueError):
            return {}
        # a valid JSON file that is not an object (a bare list, a number) is as
        # useless as a corrupt one, and pretending otherwise makes the annotation
        # a lie -- see the note in the module tests.
        return loaded if isinstance(loaded, dict) else {}

    def remember(self, name: str, widget: Widget) -> Widget:
        """Restore `widget` from the file, then register it to be written on save().

        Stores the widget itself, not widget.get(): save() has to read the value the
        operator ended up with, not the default it happened to hold at startup.

        Call this AFTER the widget's own trace_add, so restoring a value fires the
        same side effects a click would.
        """
        self.widgets[name] = widget
        if name in self.saved:
            previous_value: Any = widget.get()
            try:
                widget.set(self.saved[name])
                # read it straight back: set() takes junk quietly, get() is where a
                # stale value from an older build finally raises -- here, where
                # previous_value is still in hand, not in some later callback.
                widget.get()
            except (TclError, ValueError):
                widget.set(previous_value)
        return widget

    def save(self) -> None:
        """Write every registered widget's current value. Never raises."""
        try:
            self.json_path.parent.mkdir(parents=True, exist_ok=True)
            self.json_path.write_text(json.dumps(
                {k: w.get() for k, w in self.widgets.items()}, indent=1) + "\n")
        except OSError as e:
            print(f"prefs not saved: {e}", flush=True)
