# Week 45 content, assessment and lab review

## Scope and disposition

Roadmap source: `Path.md`, Phase 8, Week 45, AI coding tools. On 2026-12-23 the
owner asked for something on code graphs and similar tools that reduce token use
and improve coding, with a section on using Claude Code, Codex and Antigravity
and their commands, such as `@` and `/usage`. It is appended after Week 44, so
earlier URLs are unchanged.

It links to, rather than repeats, prompt caching (Week 41), coding agents and
sandboxes (Week 42), MCP (Week 22) and document graphs (Week 44). Quillhaven
Libraries, its code and its jobs are original and fictional. No vendor text was
copied.

Both lessons use the Week 14 lesson style: objectives, five original SVG
diagrams in `_includes/figures/week-45/`, quick checks (six in the production
page, three in the beginner page) and a recap.

## Coverage

| Topic | Treatment | Executable evidence |
| --- | --- | --- |
| Token use | resending, clearing, logs, narrow reads | `session`, locked table |
| Code graph | symbols, aliases, types, unsure links | resolution and walk tests |
| Ways to look | search, language server, graph, map, embeddings | `compare`, locked table |
| Blind spots | names in strings, settings, SQL, prose | jobs t03, t04, t05, t10, t11 |
| Freshness | hashes and rebuilds | job t09 |
| Real tools | CodeGraph and SpannerCG run on the example and compared, others described | commands in the lab README |
| Savings claims | vendor, competitor and research figures | none, cited |
| Commands | five tables for three tools | `how`, test that tables match the data |

## Verification

- Ruff, formatting and strict mypy pass over the workflow's file list.
- `tests/test_week45_code_graph.py` and `tests/test_week45_assessment.py` pass,
  as does `python -m labs.week_45.demo smoke`.
- Every code reference passes 5/5 checks, every starter scores 0 and every
  plausible wrong solution loses marks.
- CodeGraph 1.6.7 was installed from npm and run from its command line on a copy
  of the example, with telemetry and its file watcher off.
- SpannerCG 0.1.19 was installed from npm and run from its command line on a copy
  of the example, with its local working files only. It was added on 2026-12-23,
  when the owner asked about SpannerCG and CodeGraph.
- Commands were checked against each vendor's documentation on 2026-12-23. The
  Claude Code pages were read in full text. The Codex and Antigravity pages were
  read through summaries of stored copies up to three weeks old.

## Independent review

Not yet run for this week. One can be run on request.

## Known limits

- No command was tried inside a live Claude Code, Codex or Antigravity session.
- CodeGraph was not tested with a model, so no token saving is claimed for it
  beyond the cited figures. Serena, Graphify, RTK and the others were not run.
- SpannerCG was not run with Spanner, SCIP files, CI or a model. Its setup and
  plugin commands come from its README. The Spanner price comes from a copy of
  Google's page saved in October 2026.
- The jobs were written to show each failure, by the author of the strategies.
- Commands change often. Recheck `labs/week_45/data/commands.toml`, and change its
  `checked` date and the lesson's review date together.
