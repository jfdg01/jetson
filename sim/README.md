# sim/ — carla_debug_ui rewrite

Restructuring of `runners/carla_debug_ui.py`. The problem is `main()`: 2481 lines, 68 closures sharing state by capture. Hard to make pure tests on it.

## Strategy: frozen reference, build beside it

`runners/carla_debug_ui.py` is frozen. It keeps running, keeps its CLI, and stays importable by the seven test loaders and the three experiment scripts that use it (`runners/carla_probe_gt.py:26`, `experiments/2026-07-26-crop-mode/probe_s0.py:41`, `bank1920.py:37`).

`sim/` is built beside it with its own entry point. One deletion commit at the end, if needed.

## Shape

Functional core, imperative shell — with the boundary drawn where it actually falls.

```
adapter threads --> events --> step(state, events, dt) -> (state', commands) --> shell
```

`step` owns **gating, coast, identity, mode transitions and the PID call** — not the whole demo. Carry is a long-lived thread with its own loop, its own framed ssh pipe held for the follow's lifetime, and per-follow local state (`orin_carry`, `:1936-2168`); grounding blocks ~4.85 s. Answers land 200 ms-5 s later on another thread. Those stay actors behind a port and publish events (`FrameArrived`, `CarryAnswer`, `GroundDone`, `BridgeDied`, `Telemetry`).

**Two structs, not one.** `AppState` is plain data (modes, counters, boxes, timings, latches). `Rig` is an opaque handle bag the shell owns and `step` never sees: CARLA actors, the in-place-mutated `carla.Transform`, mavlink conn, `CascadePID`, `Event` / `Thread`, `Popen` + log, `JetsonBackend`, three locks, the 120-frame ~340 MB backlog, and the `PhotoImage` that renders blank if dereferenced (`:2693`).

An in-flight request is an explicit `AppState` field with its issue stamp. The catch-up gate exists because answers arrive after the operator re-armed.

## Modules

| module | holds |
| --- | --- |
| `constants.py` | the 32 module constants, each moved as one hunk with its comment |
| `geometry.py` | `project`, `boresight`, `actor_box`, `center_delta`, match/IoU |
| `carry.py` | coasting, answer gap, staleness, identity lock, drift |
| `control.py` | the follow movements — `manual_velocity`, `auto_velocity`, `chase_speed`, `ease`, `floor_climb`. Pilot-agnostic, one home for every movement |
| `state.py` | `AppState`, `step()`, event and command types |
| `remote.py` | one `Bridge` class replacing `get_backend`/`unload_backend`/`get_bridge`/`prewarm_bridge`/`_kill_bridge` (`:1736-1908`), plus `FakeBridge` |
| `feed.py` | camera callback, `FEED_EVERY`, the backlog ring, catch-up |
| `world.py` | map swap, spawn (seeded, sorted by camera distance), traffic manager, pause — including the destroy ordering that avoids the libcarla segfault |
| `lifecycle.py` | `ensure_carla`/`ensure_sitl`/`stop_carla`, port ownership, orphan sweep, the ordered shutdown, and `execv` hot reload (`reload_argv`, `--adopt-pgid`) |
| `trace.py` | `trace.jsonl` + seed/drift/switch PNGs — thesis deliverables, format consumed by `runners/carla_trace.py` |
| `telemetry.py` | Orin power dashboard (per-mille GPU, `tj>=85` / <1 GB warn) |
| `health.py` | `assert_live_frame` — <99% one colour, not byte-identical, non-zero variance. Called by the adapter on every run, not only in tests |
| `view.py` | pure `view_model(state)` — the lamp verdicts, NEXT hint, fps EMA, telemetry strings that `show_preview` computes today (`:2772-2920`) |
| `ui.py` | tkinter blits the view model. Keeps `setw`'s skip-if-unchanged (`:830`) — a full re-render per tick blows the 1/60 budget |
| `prefs.py` | done. The old `:1063-1100` and `tests/test_user_prefs.py` stay put until the deletion commit — two live copies, but the old one is the reference |
| `smoke.py`, `selftest.py` | `--smoke` and `--selftest` — 370 lines, and the only automated pixel check |

## Decisions

NO DECISIONS WRITTEN BY THE USER AS OF YET.

If any pop up ask for exact confimation, never write a decisions in any language or wording different from the user, if their answer is too ambiguous, ask again.

## Order

One unit per commit.

1. `constants.py` — mechanical move, checker green.
2. `geometry`, `carry`, `control` — copy the already-pure lines, detach the CARLA types. The existing `tests/` keep pointing at the old module; the new modules get the same tests plus the equivalence bank.
3. `lifecycle.py` pure parts (argv rebuild, port->pid, pgid policy); port the existing env-gated double-boot test.
4. Interface document — events, commands, `AppState` fields, port signatures. Reviewed once, whole, before any of unit 5-7 is written. This is the only thing that can be _wrong_ rather than merely incomplete.
5. `remote.py` + `FakeBridge` — the one port that pays for itself.
6. `state.step` against fakes. First test is the late-answer case: issue at t0, re-arm at t1, answer for the old designation arrives at t2, must be discarded. Then the eight scenarios `_check_modes` (`:3631`) already specifies — it is the existing spec for `step`.
7. `feed`, `world`, `trace`, `telemetry`, and the movements the drone did not have (CHASE, FLOOR) — the one new behaviour, so no equivalence entry exists for it; it needs its own tests and a flight check.
8. `view.py`, then `ui.py`. Last, behind the pixel gate.
9. Deletion commit, if wanted: `sim/` becomes the entry point, `runners/carla_debug_ui.py` goes, the seven test loaders and three experiment scripts repoint, the line-number citations in the docs are already swept (below). Gated on `--smoke` green through `sim/` and the frames Read.

**Stop rule:** a test that cannot be written without changing an already-green module's signature halts the run and reopens the interface document. It does not get weakened to fit. Write the test suite one at a time with author confirmation.

## Scope

Nothing is dropped, one thing added: the movements the drone lacked, CHASE and FLOOR. No line-count target — the file is 25% comment and those comments and might be stale, ask for explicit confimation of each.

## Status

`prefs.py` written. Next: `constants.py`.
