# Week 42 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 42 — Coding agents and computer use:
edits, sandboxes and screens. It was item 3 on the list of course gaps from
2026-12-22, and the owner asked that day for all the listed weeks to be built
and merged. It is appended after Week 41 so earlier URLs are unchanged.

Week 42 links to, rather than repeats, agent loops (Week 14), the approval
gateway (Week 19), prompt injection (Week 31) and consistency over repeated runs
(Week 34). Marlpit Buses, its code, issues and depot portal are original and
fictional. No course or tutorial text was copied.

Both lessons use the Week 14 lesson style: objectives, seven original SVG
diagrams in `_includes/figures/week-42/`, quick checks (nine in the production
page, four in the beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Agent loop and edits | tools, exact unique edits, short results | ambiguous, missing, outside and linked path tests |
| Wrong patches | special cases, edited tests, regressions, incomplete fixes | ten issues, four harnesses, headline and per-task tests |
| Stopping | a request that conflicts with a rule | the conflicting issue ends without a patch |
| Sandboxes | subprocess, container, gVisor, virtual machine | ten probes observed from outside, in three backends |
| Files and network | both walls, proxies, credentials, installs | planted note followed in each backend |
| Screens | scaling, stale views, page structure, fallback | eight tasks, four drivers; optional real browser run |
| Safety on screens | allowlist, approval, final state | blocked host, denied approval and failed-save tests |
| Evaluation | clean scoring, benchmark problems | hidden tests in a clean copy |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week42_coding_agents.py` and `tests/test_week42_assessment.py`
  pass, as does `python -m labs.week_42.demo smoke`.
- All ten probes are contained by the Docker backend. As a control, removing
  `--network none`, `--pids-limit` or the memory limit let the matching probe
  through. Removing `--read-only` or `--cap-drop ALL` did not change any
  result, so the lab does not prove those two flags, and the lesson says so.
- `labs/week_42/browser/run.py` was run once against Chromium with Playwright
  1.63.0 on Linux and showed all four effects.
- `scripts/verify_assessment.mjs` passes for `assessments/week-42.json`. Every
  code reference passes 5/5 checks, every starter scores 0 and every plausible
  wrong solution loses marks.
- Benchmark audits, ImpossibleBench figures, approval figures, provider
  computer-use rules and sandbox descriptions were checked against their
  sources on 2026-12-22, some from stored copies.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- Proposals and screen rules are hand-written stand-ins. The counts show which
  check catches which mistake; they do not measure a real model. No real model
  was run.
- The memory limit in the `tidy` backend works on Linux only. Windows and macOS
  were not tested.
- gVisor and virtual machines are described and not run.
- Provider tool names, versions and image limits change often and need a check
  at each review.
