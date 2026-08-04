"""Run a scene by name. The one entry point; the scenes themselves never run.

    (cd ~/carla/CARLA_0.9.16 && ./CarlaUE4.sh -RenderOffScreen -quality-level=Epic -carla-rpc-port=2000)
    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/run.py basic

The venv is `.venv-ft`, not `.venv`, so `uv run` has to be told which
interpreter or it picks up whatever python is on the path and fails on `import
carla`. `-RenderOffScreen` is not optional either: windowed on this box dies in
the driver with `VkResult=-4  VK_ERROR_DEVICE_LOST` before the RPC port opens.

Being the only script means a scene file is a declaration and nothing else --
no `if __name__ == "__main__"`, no import of the runner, nothing to keep in
sync across a growing library. It also means the path works: python puts this
file's directory first on `sys.path`, so `src` and `library` both import from
wherever this is invoked.

    scenes/run.py                 # no name: lists what there is
    scenes/run.py patrol
    scenes/run.py patrol --frame  # save one frame and exit, no window
    scenes/run.py patrol --verbose

Every run writes a log beside its frames, under `runs/<scene>/`, whether or not
anything is watching the console.
"""
import argparse
import importlib
import logging
import pkgutil
from typing import cast

import library
from src.scene import Scene, run


def available() -> list[str]:
    """Every module in `library`. Saving a file is all it takes to register one."""
    return sorted(m.name for m in pkgutil.iter_modules(library.__path__))


def load(name: str) -> Scene:
    """Import a scene module and hand back its SCENE.

    A module-level constant found by name, so it is only a Scene by convention
    -- checked here rather than left to fail somewhere inside `run`.
    """
    scene = getattr(importlib.import_module(f"library.{name}"), "SCENE", None)
    if not isinstance(scene, Scene):
        raise SystemExit(f"{name}.py defines no SCENE (found {type(scene).__name__})")
    return scene       # isinstance already narrowed it; a cast here would be a lie about doing work


def main() -> None:
    names = available()
    parser = argparse.ArgumentParser(description=f"scenes: {', '.join(names)}")
    parser.add_argument("scene", nargs="?", choices=names, help="which scene to run")
    parser.add_argument("--frame", action="store_true",
                        help="save one frame and exit -- no window, no display needed")
    parser.add_argument("--verbose", action="store_true",
                        help="put the per-tick detail on the console too; the log file always has it")
    args = parser.parse_args()
    if args.scene is None:
        parser.error(f"pick one of: {', '.join(names)}")
    run(load(cast(str, args.scene)), show=not args.frame,
        console=logging.DEBUG if args.verbose else logging.INFO)


if __name__ == "__main__":
    main()
