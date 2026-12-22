"""Batch arithmetic: which lane, which cache lifetime, and what a deadline costs."""

from __future__ import annotations

from dataclasses import dataclass

from labs.week_41.config import Deadline, Job, Provider, Throughput
from labs.week_41.usage import Usage, cost


def job_usage(job: Job, hit_rate: float | None, ttl: str) -> Usage:
    """Whole-job usage. ``None`` means the requests carry no breakpoint."""
    fresh, output = job.reports * job.report, job.reports * job.output
    if hit_rate is None:
        return Usage(fresh + job.reports * job.rubric, 0, {}, output)
    if not 0 <= hit_rate <= 1:
        raise ValueError("hit_rate must be between 0 and 1")
    hits = round(job.reports * hit_rate)
    written = {ttl: (job.reports - hits) * job.rubric}
    return Usage(fresh, hits * job.rubric, written, output)


def lane_table(provider: Provider, job: Job) -> dict[str, float]:
    one_miss = 1 - 1 / job.reports
    short, long = provider.short_ttl, provider.long_ttl
    plain = job_usage(job, None, short)
    lanes = {
        "sync, no cache": cost(plain, provider),
        "sync, cached": cost(job_usage(job, one_miss, short), provider),
        "batch, no cache": cost(plain, provider, batch=True),
    }
    for ttl in (short, long):
        for rate in job.hit_rates:
            usage = job_usage(job, rate, ttl)
            lanes[f"batch, {ttl} cache, {rate:.0%} hits"] = cost(
                usage, provider, batch=True
            )
    return {name: round(value, 2) for name, value in lanes.items()}


def break_even_hit_rate(provider: Provider, ttl: str) -> float:
    """Below this hit rate, breakpoints make a job dearer than none at all.

    The batch discount scales both sides, so it cancels out.
    """
    write = provider.write[ttl]
    return (write - provider.input) / (write - provider.cache_read)


def requests_per_minute(provider: Provider, shape: Throughput, *, cached: bool) -> int:
    """Requests that fit an input-token limit, given what the limit counts."""
    counted = shape.cached + shape.fresh
    if cached and not provider.reads_count_toward_tpm:
        counted = shape.fresh
    return shape.tokens_per_minute // counted


@dataclass(frozen=True)
class Hedge:
    cut_over_hour: float | None  # None: the batch finished in time by itself
    from_batch: int
    from_sync: int
    usd: float


def hedge(
    provider: Provider, job: Job, deadline: Deadline, night: str, *, step: float = 0.05
) -> Hedge:
    """Wait for the batch as long as the synchronous lane could still finish
    what is left, then cancel and send the rest synchronously."""
    curve = deadline.progress[night]
    per_hour = deadline.sync_requests_per_minute * 60

    def finished(hour: float) -> int:
        points = (0.0, *curve)
        whole = min(int(hour), len(points) - 1)
        nxt = min(whole + 1, len(points) - 1)
        share = points[whole] + (points[nxt] - points[whole]) * (hour - int(hour))
        return int(job.reports * share)

    def bill(batch: int, sync: int) -> float:
        plain = job_usage(job, None, provider.short_ttl)
        each = cost(plain, provider) / job.reports
        return round(each * (batch * provider.batch_multiplier + sync), 2)

    ticks = int(deadline.hours / step)
    for tick in range(ticks + 1):
        hour = tick * step
        done = finished(hour)
        if done == job.reports:
            return Hedge(None, done, 0, bill(done, 0))
        later = hour + step
        catch_up = (job.reports - finished(later)) / per_hour
        if later + deadline.cancel_minutes / 60 + catch_up > deadline.hours:
            left = job.reports - done
            return Hedge(round(hour, 2), done, left, bill(done, left))
    raise AssertionError("unreachable: the last tick is past the deadline")
