# Timed interview builds

Six longer coding exercises for interviews, with a clock, hidden checks and model
solutions. The briefs, hints and follow-up questions are on the site:
<https://kogantisasank831-ux.github.io/Prep/interview-prep/timed-builds/>.

Python 3.13, standard library only. No model, API key or network.

```shell
python -m labs.timed_builds.demo list
python -m labs.timed_builds.demo start looping-agent   # copies the starter, starts the clock
python -m labs.timed_builds.demo check looping-agent   # visible checks and time left
python -m labs.timed_builds.demo grade looping-agent   # adds the hidden checks, out of 70
```

Work in `my-builds/<build>/build.py`. Git ignores that folder. `start` never
overwrites it, so rename it before you repeat a build.

`solution/` and `grading.py` give the answers away. Open them after the clock stops.
