# Timed builds: accepted behaviour

- A build is a package with `starter/build.py`, `solution/build.py` and `grading.py`,
  listed in `catalog.py`. It is a practice set, not a numbered week, so it has no
  assessment bank and no entry in `Path.md`.
- `grading.py` lists `Check`s worth 70 points in total. Visible checks run with
  `check`; hidden ones only with `grade`. The other 30 points are self-scored on the site.
- Each check runs in its own process with a timeout, so a loop or an early exit in a
  practice file fails that check and nothing else. This is not a security sandbox. It
  runs the learner's own code.
- The model solution passes every check. The untouched starter scores at most 10.
- The faults in `looping_agent/starter` and `review_ai_change/starter` are deliberate.
  Do not repair them.
- In `qa_with_evals`, the held-out questions in `grading.py` were written before the
  solution was tuned. Do not tune the solution on them.
- `tests/test_timed_builds.py` edits each solution into plausible shortcuts and requires
  the right checks to fail. It also keeps the pages in step: titles, minutes, check
  descriptions, and every Python excerpt, which must be real solution code.
