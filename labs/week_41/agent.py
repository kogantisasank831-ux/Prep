"""BenchMate's tool loop under six prompt layouts, on the same conversation."""

from __future__ import annotations

from labs.week_41.cache import PromptCache
from labs.week_41.config import Agent, Provider
from labs.week_41.prompt import Block, Request, mark
from labs.week_41.usage import Usage, add, cost, input_cost

LAYOUTS = (
    "no-cache",
    "clock-first",
    "static-only",
    "static-and-tail",
    "trimmed",
    "tail-past-lookback",
)


def _static(agent: Agent) -> list[Block]:
    return [
        Block(
            "tools", "tool definitions", "lookup_part, read_error_log, …", agent.tools
        ),
        Block("system", "repair policy", "You are BenchMate. …", agent.policy),
        Block("system", "service manual", "Model CG-400 dishwasher. …", agent.manual),
    ]


def conversation(agent: Agent, call: int) -> list[Block]:
    """Messages at model call ``call`` (0-based): the question plus each
    earlier tool call and its result."""
    blocks = [Block("user", "question", "E24 on a CG-400, pump runs.", agent.question)]
    for step in range(call):
        blocks.append(
            Block("tool_use", f"call {step}", f"check step {step}", agent.tool_use)
        )
        blocks.append(
            Block("tool_result", f"result {step}", f"reading {step}", agent.tool_result)
        )
    return blocks


def build(provider: Provider, agent: Agent, layout: str, call: int) -> Request:
    if layout not in LAYOUTS:
        raise ValueError(f"unknown layout {layout!r}")
    static, messages, ttl = (
        _static(agent),
        conversation(agent, call),
        provider.short_ttl,
    )
    if layout == "clock-first":
        static.insert(1, Block("system", "clock", f"Now: call {call}", 20))
    if layout == "trimmed":
        messages = messages[:1] + messages[1:][-2 * agent.keep_last_results :]
    if layout == "tail-past-lookback":
        # The same tool output, arriving as many small text blocks per turn.
        messages = messages[:1] + [
            Block("user", f"{m.label}.{part}", f"{m.text}.{part}", m.tokens // 20)
            for m in messages[1:]
            for part in range(20)
        ]
    if layout != "no-cache":
        static[-1] = mark(static[-1], ttl)
    if layout in ("clock-first", "static-and-tail", "trimmed", "tail-past-lookback"):
        messages[-1] = mark(messages[-1], ttl)
    return Request(provider.model, (*static, *messages))


def run(provider: Provider, agent: Agent, layout: str) -> list[Usage]:
    cache = PromptCache(provider)
    usages = []
    for call in range(agent.model_calls):
        last = call == agent.model_calls - 1
        request = build(provider, agent, layout, call)
        output = agent.final_answer if last else agent.tool_use
        usages.append(cache.send(request, call * agent.seconds_between_calls, output))
    return usages


def summary(provider: Provider, agent: Agent, layout: str) -> dict[str, object]:
    total = add(run(provider, agent, layout))
    return {
        "input_tokens": total.total_input,
        "read_share": round(total.read_share, 3),
        "written": sum(total.written.values()),
        "input_usd": round(input_cost(total, provider), 4),
        "total_usd": round(cost(total, provider), 4),
    }
