# scenes/

Self-contained CARLA scene sandbox. Separate from the thesis work in the rest of the repo -- it shares the machine and the venv, nothing else.

## Rules:

### 1. Everything stays in here

Every file this subdirectory needs -- scripts, outputs, notes, helpers -- lives under `scenes/`. Do not create, edit or delete anything outside it, and do not wire these scripts into `runners/`, `grounding/`, `experiments/` or the ledgers. Outputs go to `scenes/runs/`, never the repo-root `runs/`. Paths are resolved relative to this file, not the shell's working directory, so a script runs the same from anywhere.

Nothing here is an experiment: no RESULTS/QUESTIONS/DECISIONS rows, no `experiments/<campaign>/` record. If something in here graduates into thesis work, that is a deliberate move made at that point, not a default.

### 2. Layout

Three things, split by what changes: the scenes, the parts they are built from, and the one script that runs them.

    scenes/
      run.py          the only entry point -- `run.py <name>`, `--frame` for no window
      library/        one file per scene, each declaring a module-level SCENE
      src/            the parts: scene.py, cameras.py, motion.py, world.py, view.py, constants.py
      runs/           frame dumps, gitignored
      mypy.ini        the check that gates a commit
      pyrightconfig.json   the one the editor reads, same rules

A scene file is a `Scene(...)` and nothing else: which map, which car, seen from where, doing what. No `__main__`, no imports of the runner -- `run.py` lists `library/` to find scenes, so saving a file registers it.

New scene: a file in `library/`. New *kind* of scene -- a camera placement, a behaviour -- a preset in `src.cameras` or `src.motion`, which every later scene then gets by name. Something moves from a scene into `src/` when a second scene wants it, not in anticipation of one.

Both packages are real packages, imported as such (`from src import view`). Python puts `run.py`'s directory first on the path, so that resolves with no `sys.path` handling anywhere, and both checkers are rooted here to match.

`constants.RUNS` resolves from `__file__`, one level up out of `src/`, so output stays in `scenes/runs/` however the code is rearranged.

### 3. Logging

`from src.log import log`, never `print`. Console gets what a person watching wants (INFO); the file gets everything (DEBUG), lands in `runs/<scene>/<timestamp>.log`, one per run, and is written whether or not anyone is watching. `--verbose` only changes what the console shows -- the file already has it.

A log line is not evidence about pixels. "112 frames written" is compatible with 112 black frames, so the flat-colour assert in `view.save` and opening the PNG both still apply, exactly as in the repo's rule below.

### 4. Static type

Static type everything, unless static typing something would be detrimental, in that case, mention it to the user

Annotations that nothing checks rot, so there is a checker. `mypy --strict`, config in `scenes/mypy.ini`, run from this directory, ephemeral so nothing is added to `.venv-ft`:

    cd ~/jetson-sim/scenes && uv run --with mypy --python ../.venv-ft/bin/python mypy --config-file mypy.ini .

The editor's checker is pyright, and it disagreed with mypy until it was pointed at the same interpreter -- with `carla` unresolved every type decays to `Unknown` and strict mode reports it once per use. `pyrightconfig.json` fixes that; run it the same way to see what Pylance sees:

    cd ~/jetson-sim/scenes && uv run --with pyright pyright

CARLA ships `.pyi` stubs but no `py.typed`, so the config trusts them explicitly (`follow_untyped_imports`); without that every carla call decays to `Any` and `--strict` passes while checking nothing. Where a stub is wrong or too loose, fix it at the call site with a `cast` and a comment -- never by silencing the module.

Module names must not collide with the repo's top-level packages. `scenes/sim.py` did, with `sim/`, and mypy resolved the wrong one; it is `world.py` now.

Where a stub omits a return type entirely, a `cast` has nothing to bite on -- suppress that one line with `# pyright: ignore[...]` and the reason. Three of those exist in `world.py`, all CARLA setters.

## Still applies

The repo's `CLAUDE.md` rules on renders hold, because they are what stops a black frame passing as a pass: dump a frame mid-run, open it with `Read` before claiming anything about what it shows, and keep the assert that fails on a flat image. `uv` for the venv, no `pip install`.

Server is at `~/carla/CARLA_0.9.16/` (outside the repo, launched in its own shell). The venv is `.venv-ft` -- `uv run` defaults to `.venv` and will hand you a python with no `carla` in it, so name the interpreter.

Always `-RenderOffScreen`: windowed dies with `VK_ERROR_DEVICE_LOST` on this box.

    (cd ~/carla/CARLA_0.9.16 && ./CarlaUE4.sh -RenderOffScreen -quality-level=Epic -carla-rpc-port=2000)
    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/run.py basic
