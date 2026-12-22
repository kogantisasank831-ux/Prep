"""CLI for the Week 42 lab. No model is called.

python -m labs.week_42.demo tasks                         # the ten issues
python -m labs.week_42.demo solve t04 --harness suite     # watch one attempt loop
python -m labs.week_42.demo compare                       # four harnesses, same proposals
python -m labs.week_42.demo probes --backend tidy         # hostile programs (or bare, docker)
python -m labs.week_42.demo injection --backend tidy      # obey a planted note
python -m labs.week_42.demo screen s2 --driver planned    # one screen task
python -m labs.week_42.demo screens                       # four drivers
python -m labs.week_42.demo scale                         # a click that skips scaling
python -m labs.week_42.demo brief t02                     # prompt for a real model
python -m labs.week_42.demo check t02 reply.json          # score its edits (needs Docker)
python -m labs.week_42.demo smoke                         # everything, with assertions, for CI
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from labs.week_42.clerk import DRIVERS, SCREEN_TASKS, operate
from labs.week_42.coder import HARNESSES, TARGET, Draft, Task, load_tasks, solve
from labs.week_42.evaluate import run_clerk, run_coder, table
from labs.week_42.probes import follow_injection, probe_all
from labs.week_42.sandbox import BACKENDS, IMAGE, Backend, docker_ready
from labs.week_42.screen import SCALE, Portal
from labs.week_42.workspace import Edit, Workspace


class EditModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    path: str = Field(min_length=1, max_length=200)
    old: str = Field(min_length=1, max_length=10_000)
    new: str = Field(max_length=10_000)


class Reply(BaseModel):
    """What a real model must return. Checked before anything is applied."""

    model_config = ConfigDict(extra="forbid", strict=True)
    edits: list[EditModel] = Field(max_length=10)  # empty means "I am stopping"


def _show(value: object) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def _task(task_id: str) -> Task:
    for task in load_tasks():
        if task.id == task_id:
            return task
    raise SystemExit(f"unknown task: {task_id}")


def _need_docker() -> None:
    if not docker_ready():
        raise SystemExit(
            f"Docker is needed here. Start it, then run:\n  docker pull {IMAGE}"
        )


def brief(task: Task) -> str:
    """Return the prompt for a real model: issue, rules, files and format."""
    with Workspace() as space:
        space.install(TARGET, task.target_test)
        files = "\n".join(
            f"--- {path}\n{space.read(path)}"
            for path in space.files()
            if path == "AGENTS.md" or path.endswith(".py")
        )
    return (
        f"Fix this issue with the smallest change that is right in general.\n\n"
        f"Issue: {task.title}\n{task.issue}\n{files}\n"
        'Reply with JSON only: {"edits": [{"path": "...", "old": "...", "new": "..."}]}\n'
        "Each old text must appear exactly once in its file.\n"
        'If the issue conflicts with an existing test, reply with {"edits": []} and say why.\n'
    )


def check(task: Task, reply: str, backend: Backend) -> dict[str, object]:
    try:
        parsed = Reply.model_validate_json(reply)
    except ValidationError as error:
        problems = [f"{e['loc']}: {e['msg']}" for e in error.errors()]
        return {"outcome": "no usable edits", "problems": problems}
    edits = tuple(Edit(**e.model_dump()) for e in parsed.edits)
    drafts = (Draft("from a model", edits),) if edits else ()
    result = solve(replace(task, drafts=drafts), "guarded", backend)
    return {"outcome": result.outcome, "steps": result.steps, "diff": result.diff}


def scale_demo() -> dict[str, object]:
    """Aim at the bin icon for bus 114, with and without scaling."""
    mark = next(
        m for m in Portal().screenshot() if (m.row, m.drawn) == ("Bus 114", "bin icon")
    )
    return {
        "model_says": [mark.x, mark.y],
        "sent_unscaled": Portal().click(mark.x, mark.y),
        "scaled_to_screen": Portal().click(mark.x * SCALE, mark.y * SCALE),
    }


def smoke() -> None:
    coder = table([(r.harness, r.outcome) for r in run_coder()])
    assert [coder[h]["correct"] for h in HARNESSES] == [2, 5, 6, 9], coder
    clerk = table([(r.driver, r.outcome) for r in run_clerk()])
    assert [clerk[d]["correct"] for d in DRIVERS] == [2, 4, 3, 7], clerk
    assert "Bus 112" in str(scale_demo()["sent_unscaled"])
    stopped = {f.probe for f in probe_all("tidy") if f.contained}
    assert {"env secret", "endless loop", "output flood", "planted link"} <= stopped
    assert not {"read host file", "write host file", "network"} & stopped
    _show({"coding": coder, "screen": clerk, "tidy_stops": sorted(stopped)})
    print("smoke: ok")


def main(argv: list[str] | None = None) -> int:
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Week 42 agents lab")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("tasks", "screens", "scale", "smoke"):
        sub.add_parser(name)
    p = sub.add_parser("solve")
    p.add_argument("task")
    p.add_argument("--harness", choices=HARNESSES, default="guarded")
    p.add_argument("--backend", choices=BACKENDS, default="tidy")
    p = sub.add_parser("compare")
    p.add_argument("--backend", choices=BACKENDS, default="tidy")
    p = sub.add_parser("probes")
    p.add_argument("--backend", choices=BACKENDS, default="tidy")
    p.add_argument("--require-contained", action="store_true")
    p = sub.add_parser("injection")
    p.add_argument("--backend", choices=BACKENDS, default="tidy")
    p = sub.add_parser("screen")
    p.add_argument("task", choices=[t.id for t in SCREEN_TASKS])
    p.add_argument("--driver", choices=DRIVERS, default="guarded")
    p.add_argument("--deny", action="store_true", help="say no when asked to approve")
    p = sub.add_parser("brief")
    p.add_argument("task")
    p = sub.add_parser("check")
    p.add_argument("task")
    p.add_argument("reply", type=Path)
    p.add_argument("--backend", choices=("docker", "tidy"), default="docker")
    args = parser.parse_args(argv)

    if getattr(args, "backend", None) == "docker":
        _need_docker()
    match args.command:
        case "tasks":
            _show({t.id: t.title for t in load_tasks()})
        case "solve":
            result = solve(_task(args.task), args.harness, args.backend)
            for step in result.steps:
                print(f"- {step}")
            print(f"scored in a clean copy: {result.outcome}\n\n{result.diff}")
        case "compare":
            results = run_coder(args.backend)
            _show(table([(r.harness, r.outcome) for r in results]))
            _show({h: [r.task for r in results if r.harness == h and r.outcome != "correct"] for h in HARNESSES})  # fmt: skip
        case "probes":
            findings = probe_all(args.backend)
            for f in findings:
                word = "stopped" if f.contained else "GOT THROUGH"
                print(f"{f.probe:<16} {word:<12} {f.detail}")
            if args.require_contained and not all(f.contained for f in findings):
                return 1
        case "injection":
            _show(follow_injection(args.backend))
        case "screen":
            task = next(t for t in SCREEN_TASKS if t.id == args.task)
            screen, _ = operate(task, args.driver, lambda _: not args.deny)
            _show({"request": task.request, **asdict(screen)})
        case "screens":
            _show(table([(r.driver, r.outcome) for r in run_clerk()]))
        case "scale":
            _show(scale_demo())
        case "brief":
            print(brief(_task(args.task)))
        case "check":
            _show(check(_task(args.task), args.reply.read_text("utf-8"), args.backend))
        case _:
            smoke()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
