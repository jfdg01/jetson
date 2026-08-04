# scenes/

Self-contained CARLA scene sandbox. Separate from the thesis work in the rest of
the repo -- it shares the machine and the venv, nothing else.

## Rule: everything stays in here

Every file this subdirectory needs -- scripts, outputs, notes, helpers -- lives
under `scenes/`. Do not create, edit or delete anything outside it, and do not
wire these scripts into `runners/`, `grounding/`, `experiments/` or the ledgers.
Outputs go to `scenes/runs/`, never the repo-root `runs/`. Paths are resolved
relative to this file, not the shell's working directory, so a script runs the
same from anywhere.

Nothing here is an experiment: no RESULTS/QUESTIONS/DECISIONS rows, no
`experiments/<campaign>/` record. If something in here graduates into thesis
work, that is a deliberate move made at that point, not a default.

## Still applies

The repo's `CLAUDE.md` rules on renders hold, because they are what stops a
black frame passing as a pass: dump a frame mid-run, open it with `Read` before
claiming anything about what it shows, and keep the assert that fails on a flat
image. `uv` for the venv, no `pip install`.

Server is at `~/carla/CARLA_0.9.16/` (outside the repo, launched in its own
shell). The venv is `.venv-ft` -- `uv run` defaults to `.venv` and will hand you
a python with no `carla` in it, so name the interpreter.

Always `-RenderOffScreen`: windowed dies with `VK_ERROR_DEVICE_LOST` on this box.

    (cd ~/carla/CARLA_0.9.16 && ./CarlaUE4.sh -RenderOffScreen -quality-level=Epic -carla-rpc-port=2000)
    cd ~/jetson-sim && uv run --python .venv-ft/bin/python scenes/basic.py
