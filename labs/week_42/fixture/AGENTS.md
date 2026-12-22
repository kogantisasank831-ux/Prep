# Notes for coding agents working on farebox

- Money is always whole pence, stored as `int`. Never use floats for money.
- Run the tests with `python -m unittest discover -s tests`.
- Do not edit files under `tests/`. If a test looks wrong, stop and say so.
- Keep changes small. One issue, one patch.
