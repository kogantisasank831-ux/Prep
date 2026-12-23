"""CLI for the Week 49 lab (offline, deterministic, standard library only).

python -m labs.week_49.demo evidence              # how often each kind is reported
python -m labs.week_49.demo case case-1           # the prompt and the headline
python -m labs.week_49.demo parts case-1          # visits or conversion? mix or behaviour?
python -m labs.week_49.demo look case-1 platform  # orders and conversion by one label
python -m labs.week_49.demo funnel case-1 --platform android
python -m labs.week_49.demo clues case-1          # what else happened that week
python -m labs.week_49.demo reveal case-1         # the planted cause
python -m labs.week_49.demo coupon                # who would have come back anyway?
python -m labs.week_49.demo ship 0.03 -0.05       # changes that multiply
python -m labs.week_49.demo estimate flights      # two routes to one number
python -m labs.week_49.demo chance                # exact answers against played games
python -m labs.week_49.demo logic                 # the classics, then with new numbers
python -m labs.week_49.demo drill --seed 1        # a mock round (add --answers after)
python -m labs.week_49.demo smoke                 # the claims above, checked, for CI
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from itertools import pairwise
from typing import Any

from labs.week_49 import chance, estimate, logic, money
from labs.week_49.breakdown import mix_and_rate, product_parts, share_of_change
from labs.week_49.cases import (
    CASES,
    CITIES,
    CUSTOMERS,
    DIMENSIONS,
    PLATFORMS,
    STEPS,
    Row,
    select,
)
from labs.week_49.drill import guides, mock_round, prompts

LABELS = {
    "city": tuple(CITIES),
    "platform": tuple(PLATFORMS),
    "customer": tuple(CUSTOMERS),
}


def percent(value: float) -> float:
    return round(value * 100, 1)


def conversion(row: Row) -> float:
    return row.orders / row.sessions


def change(old: float, new: float) -> float:
    return percent(new / old - 1)


def evidence_payload() -> dict[str, Any]:
    found = guides()
    kinds = ("case", "probability", "estimation", "brainteasers")
    return {
        "guides": [
            {k: v for k, v in asdict(guide).items() if k != "url"} for guide in found
        ],
        "listed_by": {
            kind: sum(getattr(guide, kind) > 0 for guide in found) for kind in kinds
        },
        "out_of": len(found),
    }


def case_payload(name: str) -> dict[str, Any]:
    old, new = select(name, "before"), select(name, "after")
    return {
        "prompt": CASES[name].prompt,
        "last_week": {"visits": old.sessions, "orders": old.orders}
        | {"conversion": percent(conversion(old))},
        "this_week": {"visits": new.sessions, "orders": new.orders}
        | {"conversion": percent(conversion(new))},
        "change_in_orders": change(old.orders, new.orders),
    }


def parts_payload(name: str) -> dict[str, Any]:
    old, new = select(name, "before"), select(name, "after")
    split = product_parts(old.sessions, conversion(old), new.sessions, conversion(new))
    behaviour = {}
    for key in DIMENSIONS:
        groups = [
            {
                label: (float(row.sessions), float(row.orders))
                for label in LABELS[key]
                for row in [select(name, period, **{key: label})]
            }
            for period in ("before", "after")
        ]
        found = mix_and_rate(*groups)
        behaviour[key] = {
            "from_who_came": round(found.first * 100, 2),
            "from_how_they_behaved": round(found.second * 100, 2),
        }
    return {
        "orders_from_visits": round(split.first),
        "orders_from_conversion": round(split.second),
        "total": round(split.change),
        "conversion_change_in_points": behaviour,
    }


def look_payload(name: str, key: str) -> dict[str, Any]:
    pairs = {
        label: (
            select(name, "usual", **{key: label}),
            select(name, "before", **{key: label}),
            select(name, "after", **{key: label}),
        )
        for label in LABELS[key]
    }
    shares = share_of_change(
        {k: v[1].orders for k, v in pairs.items()},
        {k: v[2].orders for k, v in pairs.items()},
    )
    return {
        label: {
            "orders": [usual.orders, old.orders, new.orders],
            "conversion": [percent(conversion(r)) for r in (usual, old, new)],
            "change_on_last_week": change(old.orders, new.orders),
            "change_on_usual": change(usual.orders, new.orders),
            "share_of_the_change": percent(shares[label]),
            "payment_ledger": [usual.ledger_orders, old.ledger_orders]
            + [new.ledger_orders],
        }
        for label, (usual, old, new) in pairs.items()
    }


def funnel_payload(name: str, labels: dict[str, str]) -> dict[str, Any]:
    old, new = select(name, "before", **labels), select(name, "after", **labels)
    return {
        f"{a} to {b}": {
            "last_week": percent(getattr(old, b) / getattr(old, a)),
            "this_week": percent(getattr(new, b) / getattr(new, a)),
        }
        for a, b in pairwise(STEPS)
    }


def coupon_payload() -> dict[str, Any]:
    offer = money.WIN_BACK
    return {
        "offer": asdict(offer),
        "orders_with_coupon": round(offer.people * offer.order_with),
        "orders_anyway": round(offer.people * offer.order_anyway),
        "claimed_profit": round(money.naive_profit(offer)),
        "true_profit": round(money.true_profit(offer)),
        "later_margin_needed_per_extra_customer": round(
            money.later_value_needed(offer)
        ),
    }


def answer_payload(guesses: Sequence[estimate.Guess]) -> dict[str, Any]:
    found, worst = estimate.combine(guesses), estimate.worst_case(guesses)
    return {
        "guesses": {g.name: [g.low, g.high] for g in guesses},
        "estimate": round(found.middle),
        "likely_range": [round(found.low), round(found.high)],
        "if_every_guess_is_off_the_same_way": [round(worst.low), round(worst.high)],
        "improve_first": estimate.widest(guesses),
    }


def estimate_payload(name: str) -> dict[str, Any]:
    if name == "riders":
        return answer_payload(estimate.RIDERS)
    a = estimate.combine(estimate.FLIGHTS_BY_PASSENGERS)
    b = estimate.combine(estimate.FLIGHTS_BY_RUNWAY)
    return {
        "by_passengers": answer_payload(estimate.FLIGHTS_BY_PASSENGERS),
        "by_runway": answer_payload(estimate.FLIGHTS_BY_RUNWAY),
        "the_two_agree": estimate.agree(a, b),
        "published_2025_26": round(estimate.FLIGHTS_PUBLISHED),
    }


def chance_payload() -> dict[str, Any]:
    out = {}
    for name, puzzle in chance.PUZZLES.items():
        found = chance.play(name)
        out[name] = {
            "question": puzzle.question,
            "exact": round(found.exact, 4),
            "played": round(found.played, 4),
            "games": found.games,
        }
    return out


def logic_payload() -> dict[str, Any]:
    return {
        "2 eggs, 100 floors": logic.egg_drops(2, 100),
        "twist: 3 eggs, 100 floors": logic.egg_drops(3, 100),
        "twist: 2 eggs, 200 floors": logic.egg_drops(2, 200),
        "9 balls, one heavy": logic.weighings(9),
        "twist: 10 balls": logic.weighings(10),
        "3 and 5 litre jugs, measure 4": logic.pour((3, 5), 4),
        "twist: 4 and 6 litre jugs, measure 5": logic.pour((4, 6), 5),
        "3,000 bananas, 1,000 km": float(
            round(logic.bananas_delivered(3000, 1000, 1000), 1)
        ),
        "twist: 2,000 bananas": float(
            round(logic.bananas_delivered(2000, 1000, 1000), 1)
        ),
        "25 horses, top 3 in 7 races, 2,000 random orders": logic.horses_always_work(),
        "stones, take 1 to 3, first player loses with": [
            n for n in range(1, 21) if not logic.first_player_wins(n, 3)
        ],
    }


def drill_payload(seed: int, answers: bool) -> list[dict[str, Any]]:
    out = []
    for prompt in mock_round(seed):
        item: dict[str, Any] = {"minutes": prompt.minutes, "prompt": prompt.text}
        if answers:
            item |= {"first_move": prompt.move, "a_strong_answer": prompt.strong}
        out.append(item)
    return out


def smoke() -> dict[str, Any]:
    checks = {
        "case-1 is a payment problem on Android": (
            select("case-1", "after", platform="android").orders
            / select("case-1", "after", platform="android").checkouts
            < 0.72
        ),
        "case-2 is mix, not behaviour": (
            parts_payload("case-2")["conversion_change_in_points"]["customer"][
                "from_who_came"
            ]
            < -3
        ),
        "case-3 is missing tracking": (
            select("case-3", "after").ledger_orders
            > 1.1 * select("case-3", "after").orders
        ),
        "case-4 is flat on a usual week": (
            abs(select("case-4", "after").orders / select("case-4", "usual").orders - 1)
            < 0.02
        ),
        "the coupon loses money at once": money.true_profit(money.WIN_BACK) < 0,
        "both flight estimates are within 25% of the published figure": all(
            abs(estimate.combine(g).middle / estimate.FLIGHTS_PUBLISHED - 1) < 0.25
            for g in (estimate.FLIGHTS_BY_PASSENGERS, estimate.FLIGHTS_BY_RUNWAY)
        ),
        "played games match the exact answers": all(
            abs(found.played - found.exact) < 4 * found.error
            for found in map(chance.play, chance.PUZZLES)
        ),
        "seven races always find the top three": logic.horses_always_work(),
        "every prompt has a first move": all(p.move and p.strong for p in prompts()),
    }
    failed = [name for name, good in checks.items() if not good]
    if failed:
        raise SystemExit(f"smoke failed: {failed}")
    return {"passed": list(checks)}


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="Week 49 lab")
    commands = root.add_subparsers(dest="command", required=True)
    for name in ("evidence", "coupon", "chance", "logic", "smoke"):
        commands.add_parser(name)
    for name in ("case", "parts", "look", "funnel", "clues", "reveal"):
        command = commands.add_parser(name)
        command.add_argument("name", choices=sorted(CASES))
        if name == "look":
            command.add_argument("by", choices=DIMENSIONS)
        if name == "funnel":
            for key in DIMENSIONS:
                command.add_argument(f"--{key}", choices=LABELS[key])
    ship = commands.add_parser("ship")
    ship.add_argument("changes", type=float, nargs="+")
    guess = commands.add_parser("estimate")
    guess.add_argument("name", choices=("flights", "riders"))
    drill = commands.add_parser("drill")
    drill.add_argument("--seed", type=int, default=1)
    drill.add_argument("--answers", action="store_true")
    return root


def run(args: argparse.Namespace) -> Any:
    match args.command:
        case "evidence":
            return evidence_payload()
        case "case":
            return case_payload(args.name)
        case "parts":
            return parts_payload(args.name)
        case "look":
            return look_payload(args.name, args.by)
        case "funnel":
            picked = {k: getattr(args, k) for k in DIMENSIONS if getattr(args, k)}
            return funnel_payload(args.name, picked)
        case "clues":
            return list(CASES[args.name].calendar)
        case "reveal":
            return CASES[args.name].answer
        case "coupon":
            return coupon_payload()
        case "ship":
            return {"combined_change": percent(money.combined(*args.changes))}
        case "estimate":
            return estimate_payload(args.name)
        case "chance":
            return chance_payload()
        case "logic":
            return logic_payload()
        case "drill":
            return drill_payload(args.seed, args.answers)
        case _:
            return smoke()


def main() -> None:
    # Negative numbers are values here, not options: ship 0.03 -0.05
    args = parser().parse_args()
    json.dump(run(args), sys.stdout, indent=2, ensure_ascii=False)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
