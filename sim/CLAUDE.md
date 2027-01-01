# CLAUDE.md — sim/

Purpose: restructure `runners/carla_debug_ui.py` (3822 lines, `main()` is 2481 of them).
Plan in `sim/README.md`.

TDD first: test in `sim/tests/` before the code it covers. Red, then green, then next unit.

One test at a time — write it, stop, wait for the author to confirm before the next. Batch only when he explicitly asks for several.

1. Terse. Docs and comments: shortest wording that carries the meaning. Never pad, never restate the code.
2. Never rewrite the author's comments. Wrong or misleading one? Say so in chat, leave the text alone.
