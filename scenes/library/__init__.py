"""The scenes themselves: one file, one `SCENE`, no code that runs.

A file in here declares what to look at -- which map, which car, from where,
doing what -- and `run.py` is what turns any of them into a running simulation.
That is the whole convention: a module with a module-level `SCENE`. `run.py`
lists this package to find them, so a new file is available the moment it is
saved, with nothing to register.

Machinery does not belong here. If two scenes want the same thing, the thing
moves to `src/` -- a camera placement to `src.cameras`, a behaviour to
`src.motion` -- and both scenes name it instead of spelling it out.
"""
