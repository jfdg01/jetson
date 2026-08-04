"""Everything a scene is built from; no scene lives in here.

The split is by lifetime, not by size: a scene is written, run, looked at and
often thrown away, while this is what the next scene starts from. So a file
belongs here once a second scene would want it, and not before -- one scene
needing something is not yet evidence of anything.

A real package rather than a directory of loose modules, so a scene imports
`src.view` explicitly and both checkers resolve it the same way the interpreter
does, with no sys.path handling in any scene.
"""
