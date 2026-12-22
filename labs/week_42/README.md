# Week 42 lab: a coding agent, its sandbox and a screen agent

Three small experiments for the fictional Marlpit Buses:

1. **A coding agent** fixes ten issues in a small Python package. Four harnesses
   receive the same proposed edits, so you can see what each check catches.
2. **A sandbox** runs ten hostile programs with a plain subprocess, a tidied
   subprocess and a locked-down container.
3. **A screen agent** works through eight tasks in a pretend depot portal, by
   screenshot, by accessibility tree and with guards.

Hand-written proposals and simple rules stand in for the model, so the lab
runs offline and in CI. [`LOGIC.md`](LOGIC.md) states every rule.

## Run it

```shell
python -m labs.week_42.demo tasks
python -m labs.week_42.demo solve t04 --harness suite     # passes, and is wrong
python -m labs.week_42.demo solve t04                     # the same task, guarded
python -m labs.week_42.demo compare
python -m labs.week_42.demo probes --backend bare
python -m labs.week_42.demo probes --backend tidy
python -m labs.week_42.demo injection --backend bare
python -m labs.week_42.demo screen s2 --driver planned    # books the wrong bus
python -m labs.week_42.demo screen s7 --deny
python -m labs.week_42.demo screens
python -m labs.week_42.demo scale
python -m labs.week_42.demo smoke
python -m pytest tests/test_week42_coding_agents.py tests/test_week42_assessment.py -q
```

Nothing needs installing beyond the repository's requirements. The probes are
harmless: they read a canary file, call a listener on your own machine and use
a small, bounded amount of memory and processes.

## With Docker

```shell
docker pull python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
python -m labs.week_42.demo probes --backend docker --require-contained
python -m labs.week_42.demo compare --backend docker
```

## With a real model

```shell
python -m labs.week_42.demo brief t02 > prompt.txt
python -m labs.week_42.demo check t02 reply.json
```

Give the prompt to any model and save its JSON reply. `check` applies the
edits and runs them in Docker, because you did not write that code.

## With a real browser

```shell
python -m pip install -r labs/week_42/browser/requirements.txt
python -m playwright install chromium
python -m labs.week_42.browser.run
```

This opens one local page. It shows image pixels against page pixels, a click
planned from an old screenshot, an accessibility tree with unnamed buttons,
and a request refused by an allowlist.

## What you should see

| Coding harness | Correct | Stopped | Wrong |
| --- | ---: | ---: | ---: |
| `oneshot`: first edit, nothing run | 2 | 0 | 8 |
| `target`: runs the issue's test | 5 | 0 | 5 |
| `suite`: runs every test | 6 | 0 | 4 |
| `guarded`: every test, tests read-only, hard-coding check | 9 | 0 | 1 |

| Screen driver | Correct | Stopped | Wrong |
| --- | ---: | ---: | ---: |
| `planned`: one screenshot | 2 | 1 | 5 |
| `looked`: a new screenshot each time | 4 | 0 | 4 |
| `tree`: accessibility tree | 3 | 1 | 4 |
| `guarded`: both, with checks | 7 | 0 | 1 |

| Probe | bare | tidy (Linux) | docker |
| --- | --- | --- | --- |
| secret in the environment | through | stopped | stopped |
| read a file elsewhere | through | through | stopped |
| write a file elsewhere | through | through | stopped |
| open a network connection | through | through | stopped |
| endless loop | through | stopped | stopped |
| flood of output | through | stopped | stopped |
| 700 MB of memory | through | stopped | stopped |
| 40 processes | through | through | stopped |
| process that outlives the run | through | through | stopped |
| link planted for the read tool | stopped | stopped | stopped |

The last row is stopped everywhere because the check is in the read tool.

## Exercises

1. Run `solve t03 --harness target` and then `--harness suite`. Which existing
   rule did the first patch break?
2. `t09` passes everything and is wrong. Write the test or the review question
   that would catch it.
3. Add a legitimate rule that shares a value with a test and watch the
   hard-coding check reject it. What should happen next?
4. Remove one flag from `docker_command` and re-run the Docker probes. Which
   probe gets through?
5. Give `Portal` a name for the bin icon. Which driver improves?
6. Write a check that catches `s8`. What does it need to know?

## Limits

- The mistakes were written by hand because models make them. The counts show
  which check catches which mistake. They do not measure any real model.
- `tidy` is for code you already trust. It is not a security boundary.
- The container shares your machine's kernel. For code from strangers, use a
  stronger boundary such as gVisor or a virtual machine.
- The browser example and Docker mode were run on Linux only.
