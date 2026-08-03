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

PREFS_PATH = Path.home() / ".config" / "carla-debug-ui.json"


class Prefs:
    """Reads last session's file on construction; writes the live values on save().

    A "variable" here is anything with .get()/.set() -- tk variables and tk.Scale
    both qualify -- so the registry needs no per-widget code.
    """

    def __init__(self, path=PREFS_PATH):
        self.path = Path(path)
        self.saved = self._load()
        self.remembered = {}

    def _load(self):
        """Last session's settings, or {} if there is no readable file."""
        try:
            return json.loads(self.path.read_text())
        except (OSError, ValueError):
            return {}

    def remember(self, name, var):
        """Restore `var` from the file, then register it to be written on save().

        Call this AFTER the widget's own trace_add, so restoring a value fires the
        same side effects a click would.
        """
        self.remembered[name] = var
        if name in self.saved:
            was = var.get()
            # Set-then-get, not a try around set(): tkinter's IntVar.set() accepts
            # any string and only raises on the read, so a stale "1024px" from an
            # older build would sit there looking fine until the first get() blew
            # up in a callback.
            try:
                var.set(self.saved[name])
                var.get()
            except (TclError, ValueError):
                var.set(was)
        return var

    def save(self):
        """Write every registered variable's current value. Never raises."""
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(
                {k: v.get() for k, v in self.remembered.items()}, indent=1) + "\n")
        except OSError as e:
            print(f"prefs not saved: {e}", flush=True)
