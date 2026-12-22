"""Checks for the looping agent build."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from types import ModuleType
from typing import Any

from labs.timed_builds.checks import Check, expect

TASK = "Refund booking B-17 if it was cancelled"


class CountedPolicy:
    """Wraps a policy, counts its decisions and stops a run that ignores its limit."""

    def __init__(self, decide: Any, most: int = 60) -> None:
        self.decide = decide
        self.most = most
        self.calls = 0

    def __call__(self, messages: Sequence[Any]) -> Any:
        self.calls += 1
        expect(
            self.calls <= self.most,
            f"the policy was called more than {self.most} times",
        )
        return self.decide(messages)


class Refunds:
    """A write tool that pays, then times out for the first ``timeouts`` calls."""

    def __init__(self, timeouts: int) -> None:
        self.timeouts = timeouts
        self.calls = 0
        self.keys: set[str] = set()

    def __call__(self, args: Mapping[str, str], key: str) -> str:
        self.calls += 1
        self.keys.add(key)
        if self.calls <= self.timeouts:
            raise TimeoutError("payment service timed out")
        return f"refunded {args['booking']}"


def broken(args: Mapping[str, str], key: str) -> str:
    raise RuntimeError("booking service returned 500")


def lookup(args: Mapping[str, str], key: str) -> str:
    return f"booking {args['booking']} cancelled"


def healthy_run(build: ModuleType) -> None:
    def decide(messages: Sequence[Any]) -> Any:
        last = messages[-1].content
        if last.startswith("refunded"):
            return build.Final("Refund sent")
        if last.endswith("cancelled") and messages[-1].role == "tool":
            return build.ToolCall("refund", {"booking": "B-17"})
        return build.ToolCall("lookup", {"booking": "B-17"})

    tools = {"lookup": lookup, "refund": Refunds(0)}
    result = build.run_agent(TASK, CountedPolicy(decide), tools, "run-1")
    expect(result.status == "done", f"expected done, got {result.status}")
    expect(result.answer == "Refund sent", "the final answer was lost")
    expect(result.steps == 3, f"three decisions are three steps, got {result.steps}")


def failing_tool_ends(build: ModuleType) -> None:
    def varied(messages: Sequence[Any]) -> Any:
        return build.ToolCall("lookup", {"booking": f"B-{policy.calls}"})

    policy = CountedPolicy(varied)
    result = build.run_agent(
        TASK, policy, {"lookup": broken}, "run-1", build.Limits(max_steps=8)
    )
    expect(result.status == "step_limit", f"expected step_limit, got {result.status}")
    expect(
        policy.calls == 8 and result.steps == 8, "a failed call must count as a step"
    )


def failure_is_readable(build: ModuleType) -> None:
    def decide(messages: Sequence[Any]) -> Any:
        last = messages[-1]
        if last.role == "task":
            return build.ToolCall("lookup", {"booking": "B-17"})
        if last.content.startswith("error:"):
            return build.ToolCall("backup", {"booking": "B-17"})
        return build.Final(last.content)

    tools = {"lookup": broken, "backup": lookup}
    result = build.run_agent(TASK, CountedPolicy(decide), tools, "run-1")
    expect(result.status == "done", "the policy could not see that the tool failed")


def unknown_tool_is_readable(build: ModuleType) -> None:
    def decide(messages: Sequence[Any]) -> Any:
        if messages[-1].role == "task":
            return build.ToolCall("cancel_everything", {})
        expect(
            messages[-1].content.startswith("error:"),
            "say that the tool does not exist",
        )
        return build.Final("used another way")

    result = build.run_agent(TASK, CountedPolicy(decide), {"lookup": lookup}, "run-1")
    expect(result.status == "done", "an unknown tool ended the run")


def timeouts_are_bounded(build: ModuleType) -> None:
    refund = Refunds(timeouts=40)

    def decide(messages: Sequence[Any]) -> Any:
        if messages[-1].role == "task":
            return build.ToolCall("refund", {"booking": "B-17"})
        return build.Final(messages[-1].content)

    result = build.run_agent(TASK, CountedPolicy(decide), {"refund": refund}, "run-1")
    expect(refund.calls == 3, f"max_retries=2 means three attempts, got {refund.calls}")
    expect(
        str(result.answer).startswith("error:"), "a final timeout must reach the policy"
    )


def one_key_per_write(build: ModuleType) -> None:
    def keys(run_id: str) -> set[str]:
        refund = Refunds(timeouts=4)

        def decide(messages: Sequence[Any]) -> Any:
            if messages[-1].content.startswith("refunded"):
                return build.Final("done")
            # The second request lists its arguments in another order.
            args = {"booking": "B-17", "amount": "80"}
            if messages[-1].role == "tool":
                args = dict(reversed(args.items()))
            return build.ToolCall("refund", args)

        build.run_agent(TASK, CountedPolicy(decide), {"refund": refund}, run_id)
        return refund.keys

    first = keys("run-1")
    expect(
        len(first) == 1,
        f"one refund reached the payment service under {len(first)} keys",
    )
    expect(first.isdisjoint(keys("run-2")), "two runs must not share a key")

    two = Refunds(timeouts=0)
    bookings = iter(("B-17", "B-18"))

    def both(messages: Sequence[Any]) -> Any:
        booking = next(bookings, None)
        return (
            build.ToolCall("refund", {"booking": booking})
            if booking
            else build.Final("done")
        )

    build.run_agent(TASK, CountedPolicy(both), {"refund": two}, "run-1")
    expect(len(two.keys) == 2, "two different refunds need two keys")


def task_stays_visible(build: ModuleType) -> None:
    def decide(messages: Sequence[Any]) -> Any:
        expect(
            messages[0].role == "task" and messages[0].content == TASK,
            "the task was dropped",
        )
        expect(
            len(messages) <= 6,
            f"the policy saw {len(messages)} messages, the window is 6",
        )
        if policy.calls > 1:
            expect(
                messages[-1].content.endswith(f"P-{policy.calls - 1}"),
                "the latest was lost",
            )
        if policy.calls == 10:
            expect(len(messages) == 6, "use the whole window")
            return build.Final("checked nine bookings")
        return build.ToolCall("page", {"id": f"P-{policy.calls}"})

    policy = CountedPolicy(decide)
    tools = {"page": lambda args, key: f"page {args['id']}"}
    result = build.run_agent(TASK, policy, tools, "run-1")
    expect(result.status == "done", "a task that needs ten steps must still finish")


def alternating_calls_are_stuck(build: ModuleType) -> None:
    def decide(messages: Sequence[Any]) -> Any:
        if policy.calls % 2 == 0:
            return build.ToolCall("lookup", {"booking": "B-18"})
        args = {"booking": "B-17", "detail": "full"}
        if policy.calls % 4 == 3:
            args = dict(reversed(args.items()))
        return build.ToolCall("lookup", args)

    policy = CountedPolicy(decide)
    result = build.run_agent(TASK, policy, {"lookup": lookup}, "run-1")
    expect(result.status == "stuck", f"two calls taking turns: got {result.status}")
    expect(result.steps == 5, f"the third repeat comes at step 5, got {result.steps}")


def polling_is_not_stuck(build: ModuleType) -> None:
    progress = iter(range(20, 101, 20))

    def decide(messages: Sequence[Any]) -> Any:
        if messages[-1].content == "100%":
            return build.Final("export ready")
        return build.ToolCall("status", {"job": "7"})

    tools = {"status": lambda args, key: f"{next(progress)}%"}
    result = build.run_agent(TASK, CountedPolicy(decide), tools, "run-1")
    expect(result.status == "done", f"polling with new results: got {result.status}")


CHECKS = (
    Check("healthy_run", 5, True, healthy_run, "a normal refund still works"),
    Check(
        "failing_tool_ends",
        10,
        True,
        failing_tool_ends,
        "a failing tool cannot loop forever",
    ),
    Check(
        "failure_is_readable",
        9,
        True,
        failure_is_readable,
        "the policy can read a failure",
    ),
    Check(
        "unknown_tool",
        5,
        False,
        unknown_tool_is_readable,
        "an unknown tool is not a crash",
    ),
    Check(
        "timeouts_bounded",
        9,
        False,
        timeouts_are_bounded,
        "timeouts are retried, then reported",
    ),
    Check(
        "one_key_per_write",
        12,
        False,
        one_key_per_write,
        "one refund has one key in a run",
    ),
    Check(
        "task_visible",
        8,
        False,
        task_stays_visible,
        "the task stays in a long run's window",
    ),
    Check(
        "alternating_stuck",
        7,
        False,
        alternating_calls_are_stuck,
        "taking turns is still stuck",
    ),
    Check(
        "polling_allowed",
        5,
        False,
        polling_is_not_stuck,
        "polling with new results may go on",
    ),
)
