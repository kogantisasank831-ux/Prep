"""Timed build: fix an agent that loops forever. 60 minutes, no AI.

The support agent at Larkfield Travel looks up bookings and sends refunds. Last
night one run called a failing tool for forty minutes until someone killed the
process. A second run refunded the same booking twice. A third forgot what it
had been asked to do. A teammate says, "Just lower max_steps."

Find the causes and fix ``run_agent``. Keep its signature and the data classes.

How it should behave
    1. Every decision the policy makes counts as one step. A run never takes
       more than limits.max_steps steps, whatever the tools do.
    2. A tool that fails, times out, or does not exist becomes a message the
       policy can read. The content starts with "error:". It never ends the run.
    3. A TimeoutError is retried inside the same step, at most
       limits.max_retries extra times. Other errors are not retried.
    4. A write has the same key every time it is tried in one run, including
       when the policy asks for it again. Different writes, and different runs,
       have different keys.
    5. The policy sees the task on every step, then the latest messages. It sees
       at most limits.window messages in total.
    6. If the same call gives the same result limits.max_repeats times in a run,
       stop with status "stuck". Argument order does not matter. A call whose
       result keeps changing, such as polling, is not stuck.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Literal

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Message:
    role: Literal["task", "tool"]
    content: str


@dataclass(frozen=True)
class ToolCall:
    name: str
    args: Mapping[str, str]


@dataclass(frozen=True)
class Final:
    answer: str


@dataclass(frozen=True)
class Limits:
    max_steps: int = 12
    max_retries: int = 2
    max_repeats: int = 3
    window: int = 6


@dataclass(frozen=True)
class RunResult:
    status: Literal["done", "step_limit", "stuck"]
    answer: str | None
    steps: int


Policy = Callable[[Sequence[Message]], ToolCall | Final]
"""Stands in for the model: it reads messages and picks the next action."""

Tool = Callable[[Mapping[str, str], str], str]
"""Takes the arguments and a key. A write tool applies each key once."""


def call_tool(tool: Tool, call: ToolCall) -> str:
    while True:
        try:
            return tool(call.args, uuid.uuid4().hex)
        except TimeoutError:
            logger.warning("tool %s timed out, retrying", call.name)


def run_agent(
    task: str,
    policy: Policy,
    tools: Mapping[str, Tool],
    run_id: str,
    limits: Limits | None = None,
) -> RunResult:
    limits = limits or Limits()
    messages = [Message("task", task)]
    steps = 0
    last_call = ""
    repeats = 0
    while steps < limits.max_steps:
        action = policy(messages[-limits.window :])
        if isinstance(action, Final):
            return RunResult("done", action.answer, steps + 1)
        try:
            result = call_tool(tools[action.name], action)
        except Exception:
            logger.exception("tool %s failed", action.name)
            continue
        steps += 1
        messages.append(Message("tool", result))
        this_call = f"{action.name} {dict(action.args)}"
        repeats = repeats + 1 if this_call == last_call else 1
        last_call = this_call
        if repeats >= limits.max_repeats:
            return RunResult("stuck", None, steps)
    return RunResult("step_limit", None, steps)
