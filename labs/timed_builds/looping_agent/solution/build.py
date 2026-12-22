"""Model solution: an agent loop that always ends and never pays twice."""

from __future__ import annotations

import hashlib
import json
import logging
from collections import Counter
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


def signature(call: ToolCall) -> str:
    """Name a call by what it asks for, whatever order its arguments came in."""
    return json.dumps([call.name, dict(call.args)], sort_keys=True)


def call_tool(
    tools: Mapping[str, Tool], call: ToolCall, run_id: str, max_retries: int
) -> str:
    """Run one tool call and always return text, including for failures."""
    tool = tools.get(call.name)
    if tool is None:
        return f"error: there is no tool {call.name}. Available: {', '.join(sorted(tools))}"
    # The key comes from the run and the request, so every retry carries the same one.
    key = hashlib.sha256(f"{run_id} {signature(call)}".encode()).hexdigest()
    for attempt in range(max_retries + 1):
        try:
            return tool(call.args, key)
        except TimeoutError:
            logger.warning("tool %s timed out on attempt %d", call.name, attempt + 1)
        except Exception as error:  # the policy decides what a failure means
            logger.warning("tool %s failed: %s", call.name, type(error).__name__)
            return f"error: {call.name} failed: {error}"
    return f"error: {call.name} timed out {max_retries + 1} times. It may still have happened."


def visible_messages(messages: Sequence[Message], window: int) -> list[Message]:
    """The task, then as many of the latest messages as still fit."""
    task, history = messages[0], messages[1:]
    room = max(0, window - 1)
    return [task, *history[max(0, len(history) - room) :]]


def run_agent(
    task: str,
    policy: Policy,
    tools: Mapping[str, Tool],
    run_id: str,
    limits: Limits | None = None,
) -> RunResult:
    limits = limits or Limits()
    messages = [Message("task", task)]
    seen: Counter[tuple[str, str]] = Counter()
    # The step count is the loop itself, so no branch can skip it.
    for step in range(1, limits.max_steps + 1):
        action = policy(visible_messages(messages, limits.window))
        if isinstance(action, Final):
            return RunResult("done", action.answer, step)
        result = call_tool(tools, action, run_id, limits.max_retries)
        messages.append(Message("tool", result))
        outcome = (signature(action), result)
        seen[outcome] += 1
        if seen[outcome] >= limits.max_repeats:
            return RunResult("stuck", None, step)
    return RunResult("step_limit", None, limits.max_steps)
