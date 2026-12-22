"""Week 41 lab: prompt-cache rules, usage accounting, batch pipeline, economics."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest
from pydantic import ValidationError

from labs.week_41 import agent, demo
from labs.week_41.batch import (
    FakeBatches,
    Item,
    Ledger,
    LostReply,
    Result,
    collect,
    custom_id,
    judge,
    pack,
    recover,
    run,
    submit,
)
from labs.week_41.cache import PromptCache
from labs.week_41.config import Provider, load_config
from labs.week_41.doctor import diagnose
from labs.week_41.economics import (
    break_even_hit_rate,
    hedge,
    job_usage,
    lane_table,
    requests_per_minute,
)
from labs.week_41.lifetime import break_even_requests, fan_out, gap_cost, gap_table
from labs.week_41.prompt import Block, Request, mark, positions, prefix_keys
from labs.week_41.usage import Usage, add, cost, from_claude, from_openai, input_cost

CONFIG = load_config()
CLAUDE = CONFIG.providers["claude"]
OPENAI = CONFIG.providers["openai"]
BOTH = pytest.mark.parametrize("provider", [CLAUDE, OPENAI], ids=["claude", "openai"])


def ask(text: str = "q", *, prefix: int = 4_000, ttl: str | None = "5m") -> Request:
    return Request(
        "m",
        (Block("system", "s", "policy", prefix, ttl), Block("user", "u", text, 100)),
    )


# ----- cache rules ------------------------------------------------------------


def test_first_call_writes_and_second_reads() -> None:
    cache = PromptCache(CLAUDE)
    assert cache.send(ask("a"), 0, 10) == Usage(100, 0, {"5m": 4_000}, 10)
    assert cache.send(ask("b"), 60, 10) == Usage(100, 4_000, {}, 10)


def test_without_a_breakpoint_nothing_is_cached() -> None:
    cache = PromptCache(CLAUDE)
    for now in (0, 60):
        assert cache.send(ask(ttl=None), now) == Usage(4_100)


def test_short_prefix_is_silently_not_cached() -> None:
    cache = PromptCache(CLAUDE)
    assert cache.send(ask(prefix=511), 0) == Usage(611)
    assert cache.send(ask(prefix=512), 0).written == {"5m": 512}
    openai = PromptCache(OPENAI)
    assert openai.send(ask(prefix=1_000, ttl="30m"), 0).written == {}


def test_reads_refresh_the_lifetime_measured_from_the_request_start() -> None:
    cache = PromptCache(CLAUDE)
    cache.send(ask(), 0)
    assert cache.send(ask(), 299).read == 4_000
    assert cache.send(ask(), 299 + 299).read == 4_000
    assert cache.send(ask(), 299 + 299 + 300).read == 0


def test_a_twelve_hour_entry_is_not_restarted_by_reads() -> None:
    cache, hour = PromptCache(OPENAI), 3_600
    cache.send(ask(ttl="12h"), 0)
    assert cache.send(ask(ttl="12h"), 11.9 * hour).read == 4_000
    assert cache.send(ask(ttl="12h"), 12.3 * hour).read == 4_000
    assert cache.send(ask(ttl="12h"), 13 * hour).read == 0


def test_entry_is_unreadable_until_the_first_token() -> None:
    cache = PromptCache(CLAUDE, first_token_seconds=2)
    cache.send(ask(), 0)
    assert cache.send(ask(), 1.9).read == 0
    assert cache.send(ask(), 2.0).read == 4_000


def test_scope_and_model_separate_entries() -> None:
    cache = PromptCache(CLAUDE)
    cache.send(ask(), 0)
    assert cache.send(replace(ask(), scope="workspace-b"), 10).read == 0
    assert cache.send(replace(ask(), model="other"), 10).read == 0


def test_moving_a_marker_keeps_the_prefix_key() -> None:
    marked, plain = ask(ttl="5m"), ask(ttl=None)
    assert prefix_keys(marked) == prefix_keys(plain)


def test_parallel_tool_blocks_share_a_position() -> None:
    kinds = ("user", "tool_use", "tool_use", "tool_result", "tool_result", "user")
    blocks = tuple(Block(k, k, str(i), 1) for i, k in enumerate(kinds))  # type: ignore[arg-type]
    assert positions(blocks) == [0, 1, 1, 2, 2, 3]


@pytest.mark.parametrize(("extra", "read"), [(18, 4_000), (19, 4_000), (20, 0)])
def test_lookback_window_counts_the_breakpoint_itself(extra: int, read: int) -> None:
    system = Block("system", "s", "policy", 4_000)
    cache = PromptCache(CLAUDE)
    cache.send(Request("m", (mark(system, "5m"),)), 0)
    turn = [Block("user", str(i), str(i), 10) for i in range(extra)]
    later = Request("m", (system, *turn[:-1], mark(turn[-1], "5m")))
    assert cache.send(later, 10).read == read


def test_breakpoint_rules_are_enforced() -> None:
    cache = PromptCache(CLAUDE)
    five = tuple(Block("system", str(i), str(i), 600, "5m") for i in range(5))
    with pytest.raises(ValueError, match="at most 4"):
        cache.send(Request("m", five), 0)
    with pytest.raises(ValueError, match="longer lifetimes"):
        cache.send(Request("m", (five[0], replace(five[1], ttl="1h"))), 0)
    with pytest.raises(ValueError, match="unknown lifetime"):
        cache.send(ask(ttl="30m"), 0)


def test_mixed_lifetimes_are_billed_separately() -> None:
    long = Block("system", "s", "manual", 3_000, "1h")
    tail = Block("user", "u", "q", 700, "5m")
    usage = PromptCache(CLAUDE).send(Request("m", (long, tail)), 0)
    assert usage.written == {"1h": 3_000, "5m": 700}


# ----- agent layouts ----------------------------------------------------------


@BOTH
def test_static_and_tail_is_cheapest_and_a_clock_costs_extra(
    provider: Provider,
) -> None:
    costs = {
        name: input_cost(add(agent.run(provider, CONFIG.agent, name)), provider)
        for name in agent.LAYOUTS
    }
    assert min(costs, key=costs.__getitem__) == "static-and-tail"
    assert costs["clock-first"] > costs["no-cache"]
    assert costs["trimmed"] > costs["static-and-tail"]


def test_trimming_sends_fewer_tokens_but_costs_more() -> None:
    full = add(agent.run(CLAUDE, CONFIG.agent, "static-and-tail"))
    trimmed = add(agent.run(CLAUDE, CONFIG.agent, "trimmed"))
    assert trimmed.total_input < full.total_input
    assert input_cost(trimmed, CLAUDE) > input_cost(full, CLAUDE)


def test_healthy_loop_writes_only_the_new_turn() -> None:
    usages = agent.run(CLAUDE, CONFIG.agent, "static-and-tail")
    turn = CONFIG.agent.tool_use + CONFIG.agent.tool_result
    assert all(sum(u.written.values()) == turn for u in usages[1:])
    for before, after in zip(usages, usages[1:], strict=False):
        assert after.read == before.total_input


def test_lesson_numbers() -> None:
    table = {n: agent.summary(CLAUDE, CONFIG.agent, n) for n in agent.LAYOUTS}
    assert {n: (r["input_usd"], r["read_share"]) for n, r in table.items()} == {
        "no-cache": (0.4762, 0.0),
        "clock-first": (0.5958, 0.0),
        "static-only": (0.1906, 0.647),
        "static-and-tail": (0.0852, 0.893),
        "trimmed": (0.1347, 0.773),
        "tail-past-lookback": (0.2256, 0.647),
    }


def test_unknown_layout() -> None:
    with pytest.raises(ValueError):
        agent.build(CLAUDE, CONFIG.agent, "magic", 0)


# ----- miss finder ------------------------------------------------------------


def test_doctor_names_each_planted_cause() -> None:
    causes = {
        name: diagnose(a, b, CLAUDE).cause
        for name, (a, b) in demo.broken_pairs(CONFIG, CLAUDE).items()
    }
    assert causes == {
        "healthy": "none",
        "clock in the system prompt": "edited in place",
        "tool list rebuilt": "edited in place",
        "old results dropped": "removed",
        "routed to another model": "model",
        "forty new blocks in one turn": "past the lookback",
    }


def test_doctor_other_causes() -> None:
    a = ask()
    assert diagnose(a, replace(a, scope="b"), CLAUDE).cause == "scope"
    assert diagnose(ask(ttl=None), a, CLAUDE).cause == "no breakpoint"
    assert diagnose(a, ask(ttl=None), CLAUDE).cause == "no breakpoint"
    small = ask(prefix=300)
    assert diagnose(small, small, CLAUDE).cause == "too short"
    extra = Block("system", "x", "new section", 50)
    moved = replace(a, blocks=(extra, *a.blocks))
    assert diagnose(a, moved, CLAUDE).cause == "inserted or reordered"


# ----- usage and cost ---------------------------------------------------------


def test_both_payloads_normalise_to_the_same_usage() -> None:
    claude = from_claude(
        {
            "input_tokens": 200,
            "output_tokens": 50,
            "cache_read_input_tokens": 9_000,
            "cache_creation_input_tokens": 800,
            "cache_creation": {
                "ephemeral_5m_input_tokens": 500,
                "ephemeral_1h_input_tokens": 300,
            },
            "a_new_field": 1,
        }
    )
    openai = from_openai(
        {
            "input_tokens": 10_000,
            "output_tokens": 50,
            "input_tokens_details": {
                "cached_tokens": 9_000,
                "cache_write_tokens": 800,
                "cache_write_tokens_details": {
                    "ttl_30m_tokens": 500,
                    "ttl_12h_tokens": 300,
                },
            },
        }
    )
    assert claude == Usage(200, 9_000, {"5m": 500, "1h": 300}, 50)
    assert openai == Usage(200, 9_000, {"30m": 500, "12h": 300}, 50)
    assert claude.total_input == openai.total_input == 10_000


def test_openai_documented_billing_shape() -> None:
    # 1,000 fresh + 4,000 read + 3,000 short writes + 4,000 long writes.
    usage = from_openai(
        {
            "input_tokens": 12_000,
            "output_tokens": 0,
            "input_tokens_details": {
                "cached_tokens": 4_000,
                "cache_write_tokens": 7_000,
                "cache_write_tokens_details": {"ttl_12h_tokens": 4_000},
            },
        }
    )
    priced = OPENAI.model_copy(
        update={"input": 1.0, "cache_read": 0.1, "write": {"30m": 1.25, "12h": 2.5}}
    )
    assert input_cost(usage, priced) == pytest.approx(0.01515)


def test_impossible_usage_is_rejected() -> None:
    with pytest.raises(ValueError):
        from_openai(
            {
                "input_tokens": 10,
                "output_tokens": 0,
                "input_tokens_details": {"cached_tokens": 11},
            }
        )
    with pytest.raises(ValidationError):
        from_claude({"input_tokens": -1, "output_tokens": 0})


def test_payloads_without_cache_fields() -> None:
    assert from_claude({"input_tokens": 5, "output_tokens": 1}) == Usage(5, 0, {}, 1)
    assert from_openai({"input_tokens": 5, "output_tokens": 1}) == Usage(5, 0, {}, 1)


def test_batch_halves_every_part_of_the_bill() -> None:
    usage = Usage(1_000, 2_000, {"5m": 3_000}, 400)
    assert cost(usage, CLAUDE, batch=True) == pytest.approx(cost(usage, CLAUDE) / 2)


# ----- lifetimes and fan-out --------------------------------------------------


def test_break_even_requests() -> None:
    assert [break_even_requests(CLAUDE, t) for t in ("5m", "1h")] == [2, 3]
    assert [break_even_requests(OPENAI, t) for t in ("30m", "12h")] == [2, 3]
    for ttl, n in (("5m", 2), ("1h", 3)):
        assert gap_cost(CLAUDE, 14_000, n, 1, ttl) < gap_cost(
            CLAUDE, 14_000, n, 1, None
        )
        fewer = n - 1
        assert gap_cost(CLAUDE, 14_000, fewer, 1, ttl) > gap_cost(
            CLAUDE, 14_000, fewer, 1, None
        )


def test_cheapest_lifetime_by_gap() -> None:
    def cheapest(provider: Provider) -> list[object]:
        return [row["cheapest"] for row in gap_table(provider)]

    assert cheapest(CLAUDE) == ["5m", "5m", "1h", "1h", "none"]
    assert cheapest(OPENAI) == ["30m", "30m", "30m", "12h", "12h"]


@BOTH
def test_only_a_warmed_fan_out_reads(provider: Provider) -> None:
    cold = fan_out(provider, CONFIG.fanout, warm_first=False)
    warm = fan_out(provider, CONFIG.fanout, warm_first=True)
    assert cold.read == 0 and sum(cold.written.values()) == 20 * 14_000
    assert warm.read == 19 * 14_000 and sum(warm.written.values()) == 14_000


# ----- batch economics --------------------------------------------------------


def test_lane_costs_in_the_lesson() -> None:
    lanes = lane_table(CLAUDE, CONFIG.job)
    assert lanes["sync, no cache"] == 20.4
    assert lanes["sync, cached"] == 5.82 < lanes["batch, no cache"] == 10.2
    assert lanes["batch, 1h cache, 30% hits"] > lanes["batch, no cache"]
    assert lanes["batch, 5m cache, 98% hits"] == 3.09


@BOTH
def test_break_even_hit_rate_is_where_the_lanes_cross(provider: Provider) -> None:
    for ttl in provider.write:
        rate = break_even_hit_rate(provider, ttl)
        plain = cost(job_usage(CONFIG.job, None, ttl), provider, batch=True)
        above = cost(job_usage(CONFIG.job, rate + 0.01, ttl), provider, batch=True)
        below = cost(job_usage(CONFIG.job, rate - 0.01, ttl), provider, batch=True)
        assert above < plain < below


def test_hit_rate_must_be_a_share() -> None:
    with pytest.raises(ValueError):
        job_usage(CONFIG.job, 1.2, "5m")


def test_throughput_depends_on_what_the_limit_counts() -> None:
    shape = CONFIG.throughput
    assert requests_per_minute(CLAUDE, shape, cached=False) == 133
    assert requests_per_minute(CLAUDE, shape, cached=True) == 2_000
    assert requests_per_minute(OPENAI, shape, cached=True) == 133


def test_hedge_meets_the_deadline() -> None:
    usual = hedge(CLAUDE, CONFIG.job, CONFIG.deadline, "usual")
    assert usual.cut_over_hour is None and usual.from_sync == 0
    busy = hedge(CLAUDE, CONFIG.job, CONFIG.deadline, "busy")
    assert busy.cut_over_hour is not None
    assert busy.from_batch + busy.from_sync == CONFIG.job.reports
    finish = (
        busy.cut_over_hour
        + CONFIG.deadline.cancel_minutes / 60
        + (busy.from_sync / (CONFIG.deadline.sync_requests_per_minute * 60))
    )
    assert finish <= CONFIG.deadline.hours
    assert usual.usd < busy.usd < cost(job_usage(CONFIG.job, None, "5m"), CLAUDE)


# ----- batch pipeline ---------------------------------------------------------


def test_custom_id_changes_with_prompt_and_text() -> None:
    base = custom_id("rep-1", "v3", "text")
    assert base == custom_id("rep-1", "v3", "text")
    assert (
        len({base, custom_id("rep-1", "v4", "text"), custom_id("rep-1", "v3", "t")})
        == 3
    )
    with pytest.raises(ValueError):
        custom_id("rep 1", "v3", "text")
    with pytest.raises(ValueError):
        custom_id("r" * 60, "v3", "text")


def test_pack_respects_both_limits() -> None:
    items = [Item(f"i{n}", "x" * 50) for n in range(10)]
    size = items[0].size()
    assert [len(b) for b in pack(items, 4, 10**6)] == [4, 4, 2]
    assert [len(b) for b in pack(items, 100, size * 3)] == [3, 3, 3, 1]
    assert pack([], 4, 100) == []
    with pytest.raises(ValueError):
        pack(items, 4, size - 1)


def test_results_arrive_out_of_order() -> None:
    items = demo.sample_reports()
    service = FakeBatches()
    returned = [r.custom_id for r in service.results(service.create(items))]
    assert returned != [i.custom_id for i in items]
    assert sorted(returned) == sorted(i.custom_id for i in items)


@pytest.mark.parametrize(
    ("result", "state"),
    [
        (Result("a", "succeeded", '{"fault": "pump", "safety_risk": false}'), "done"),
        (Result("a", "succeeded", '{"fault": "pump"}'), "review"),
        (Result("a", "succeeded", "{", "max_tokens"), "review"),
        (Result("a", "succeeded", "", "refusal"), "review"),
        (Result("a", "errored", error="invalid_request_error"), "review"),
        (Result("a", "errored", error="api_error"), "pending"),
        (Result("a", "expired"), "pending"),
    ],
)
def test_judge(result: Result, state: str) -> None:
    assert judge(result)[0] == state


def test_lost_reply_is_adopted_not_resent() -> None:
    items = demo.sample_reports(5)
    service, ledger = FakeBatches(lose_reply_on=1), Ledger()
    ledger.add(items)
    with pytest.raises(LostReply):
        submit(ledger, service, CLAUDE)
    assert ledger.counts() == {"submitting": 5}
    assert recover(ledger, service) == ["batch_001"]
    assert ledger.counts() == {"submitted": 5}
    assert recover(ledger, service) == []


def test_crash_before_create_goes_back_to_pending() -> None:
    items = demo.sample_reports(5)
    service, ledger = FakeBatches(), Ledger()
    ledger.add(items)
    ledger.begin(items)  # crashed before the network call
    assert recover(ledger, service) == []
    assert ledger.counts() == {"pending": 5}
    assert ledger.attempts(items[0].custom_id) == 0


def test_an_old_batch_is_never_adopted_for_a_retry() -> None:
    items = demo.sample_reports(1)
    service = FakeBatches(faults={items[0].custom_id: ["expired"]})
    ledger = Ledger()
    ledger.add(items)
    submit(ledger, service, CLAUDE)
    collect(ledger, service)
    ledger.begin(ledger.in_state("pending"))  # crash before the second create
    assert recover(ledger, service) == []
    assert ledger.counts() == {"pending": 1}


def test_replayed_results_change_nothing() -> None:
    items = demo.sample_reports(5)
    service, ledger = FakeBatches(), Ledger()
    ledger.add(items)
    submit(ledger, service, CLAUDE)
    assert collect(ledger, service) == {"done": 5}
    outcome = ledger.outcomes("done")
    assert not ledger.settle(items[0].custom_id, "batch_001", "review", "late")
    assert ledger.outcomes("done") == outcome


def test_pipeline_end_to_end() -> None:
    payload = demo.batch_payload(CLAUDE)
    assert payload["states"] == {"done": 46, "review": 4}
    assert payload["batches_created"] == payload["rounds"] == 3
    assert payload["added_on_rerun"] == payload["billed_more_than_once"] == 0


def test_ledger_survives_a_restart(tmp_path: object) -> None:
    path = f"{tmp_path}/ledger.db"
    items = demo.sample_reports(5)
    first = Ledger(path)
    first.add(items)
    service = FakeBatches()
    submit(first, service, CLAUDE)
    second = Ledger(path)
    assert run(second, service, CLAUDE) == 1
    assert second.counts() == {"done": 5}


def test_duplicate_ids_are_rejected() -> None:
    with pytest.raises(ValueError):
        FakeBatches().create([Item("a", "x"), Item("a", "y")])


# ----- configuration and CLI --------------------------------------------------


def test_config_rejects_unpriced_lifetimes() -> None:
    data = CLAUDE.model_dump()
    data["write"] = {"5m": 2.5}
    with pytest.raises(ValidationError):
        Provider.model_validate(data)


@pytest.mark.parametrize(
    "command",
    [
        "agent",
        "calls",
        "doctor",
        "lifetime",
        "fanout",
        "lanes",
        "batch",
        "deadline",
        "smoke",
    ],
)
@pytest.mark.parametrize("provider", ["claude", "openai"])
def test_cli(command: str, provider: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main([command, "--provider", provider]) == 0
    assert json.loads(capsys.readouterr().out)
