"""Operator settings that survive a restart.

Only what the operator set -- never anything describing the world (map, spawned
cars). A missing key falls back to the widget's own default, so adding or
deleting a widget needs no migration.

ponytail: whole file rewritten on save, no partial writes; it is ~15 keys.
"""
import json
from pathlib import Path

try:
    from tkinter import TclError
except ImportError:  # a build without tkinter still gets the pure-Python half
    class TclError(Exception):
        pass

# ~/.config/carla-debug-ui.json -- belongs to the operator, not to a checkout, so a
# second clone or a git worktree still opens with the same panel.
PREFS_PATH = Path.home() / ".config" / "carla-debug-ui.json"


class Prefs:
    """Reads last session's file on construction; writes the live values on save().

    A "variable" here is anything with .get()/.set() -- tk variables and tk.Scale
    both qualify -- so the registry needs no per-widget code.
    """

    def __init__(self, json_path=PREFS_PATH):
        self.json_path = Path(json_path)
        self.saved = self._load()   # what the file said at startup; never changes
        self.widgets = {}           # the live widgets, asked again at save time

    def _load(self):
        """Last session's settings, or {} if there is no readable file."""
        try:
            return json.loads(self.json_path.read_text())
        except (OSError, ValueError):
            return {}

    def remember(self, name, widget):
        """Restore `widget` from the file, then register it to be written on save().

        Stores the widget itself, not widget.get(): save() has to read the value the
        operator ended up with, not the default it happened to hold at startup.

        Call this AFTER the widget's own trace_add, so restoring a value fires the
        same side effects a click would.
        """
        self.widgets[name] = widget
        if name in self.saved:
            previous_value = widget.get()
            try:
                widget.set(self.saved[name])
                # read it straight back: set() takes junk quietly, get() is where a
                # stale value from an older build finally raises -- here, where
                # previous_value is still in hand, not in some later callback.
                widget.get()
            except (TclError, ValueError):
                widget.set(previous_value)
        return widget

    def save(self):
        """Write every registered variable's current value. Never raises."""
        try:
            self.json_path.parent.mkdir(parents=True, exist_ok=True)
            self.json_path.write_text(json.dumps(
                {k: w.get() for k, w in self.widgets.items()}, indent=1) + "\n")
        except OSError as e:
            print(f"prefs not saved: {e}", flush=True)
