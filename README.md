# tiny-checkers entry (MIT, see LICENSE)

Single-file Python checkers engine (main.py, packed) for the
tiny-checkers-01-run-20261201 gauntlet: alpha-beta with iterative
deepening under a fixed node budget, transposition table, killer and
history move ordering, capture extensions, and a material + piece-square
evaluation. Search tuned: king material weight raised 260 -> 265 in the
evaluate function; both sides symmetric. Deterministic; no clock reads; Python 3.13 standard library
only. main.py is regenerated via `makefun compress src.py --out main.py`
after each source change (packed self-extracting entrypoint).
