"""Generate the synthetic procurement-clause dataset used by Weeks 25-30.

Every supplier, number and clause below is invented. The task is structured
extraction: read one contract clause and return a JSON object with the supplier,
payment term, notice period and auto-renewal flag.

Wording comes from eight template families. Splitting by family (not by row)
means validation and test clauses use phrasings the model never saw in training,
which is the leakage control taught in Weeks 26 and 28.

Run:
    python labs/real_training/make_dataset.py --out data/procurement
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

SUPPLIERS = [
    "Acme Industrial Supplies",
    "Borealis Packaging",
    "Cedar Logistics",
    "Delta Office Systems",
    "Evergreen Facilities",
    "Fjord Components",
    "Granite Data Services",
    "Harbor Chemicals",
    "Indigo Print Works",
    "Juniper Cleaning Co",
    "Kestrel Engineering",
    "Lumen Lighting",
    "Meridian Catering",
    "Northwind Electrical",
    "Orchid Medical Supply",
    "Pioneer Freight",
    "Quartz Software",
    "Riverside Uniforms",
    "Summit Security Services",
    "Tidewater Fuels",
]
PAYMENT_DAYS = [15, 30, 45, 60, 90]
NOTICE_DAYS = [14, 30, 60, 90, 120]

# Each family is a different way of writing the same facts.
FAMILIES: dict[str, str] = {
    "formal": (
        "This Agreement is entered into with {supplier}. Invoices shall be paid "
        "within {pay} days of receipt. Either party may terminate this Agreement "
        "by giving {notice} days' written notice. {renew_formal}"
    ),
    "short": (
        "Supplier: {supplier}. Payment: net {pay}. Termination notice: {notice} "
        "days. {renew_short}"
    ),
    "plain": (
        "We will pay {supplier} {pay} days after we receive each invoice. To end "
        "the contract, either side must tell the other {notice} days in advance. "
        "{renew_plain}"
    ),
    "numbered": (
        "1. Parties: the Buyer and {supplier} (the Supplier). 2. Payment terms: "
        "{pay} calendar days from invoice date. 3. Termination: {notice} days' "
        "notice in writing. 4. {renew_formal}"
    ),
    "email": (
        "Hi team, confirming the deal with {supplier}: they get paid on {pay}-day "
        "terms and we need to give {notice} days' notice if we want out. "
        "{renew_plain}"
    ),
    "legal": (
        "{supplier} (hereinafter the 'Vendor') shall be remunerated no later than "
        "{pay} days following receipt of a valid invoice. Termination for "
        "convenience requires not less than {notice} days' prior written notice. "
        "{renew_formal}"
    ),
    "table": (
        "Vendor | {supplier}\nPayment term | {pay} days\nNotice period | {notice} "
        "days\nRenewal | {renew_table}"
    ),
    "summary": (
        "Summary of the {supplier} contract — payment is due {pay} days after "
        "invoicing, the notice period is {notice} days, and {renew_summary}."
    ),
}
RENEWAL_TEXT = {
    True: {
        "renew_formal": "This Agreement renews automatically for successive one-year terms.",
        "renew_short": "Auto-renews yearly.",
        "renew_plain": "It renews by itself every year unless someone cancels.",
        "renew_table": "automatic, yearly",
        "renew_summary": "it renews automatically each year",
    },
    False: {
        "renew_formal": "This Agreement expires at the end of its term and does not renew automatically.",
        "renew_short": "No auto-renewal.",
        "renew_plain": "It does not renew by itself; we must sign a new one.",
        "renew_table": "none",
        "renew_summary": "it does not renew automatically",
    },
}
SPLIT_FAMILIES = {
    "train": ["formal", "short", "plain", "numbered", "email", "legal"],
    "validation": ["table"],
    "test": ["summary"],
}
SYSTEM = (
    "You extract contract terms. Reply with only a JSON object with keys "
    '"supplier" (string), "payment_days" (integer), "notice_days" (integer) '
    'and "auto_renews" (boolean). Do not add any other text.'
)


def make_record(rng: random.Random, family: str, idx: int) -> dict[str, object]:
    supplier = rng.choice(SUPPLIERS)
    pay = rng.choice(PAYMENT_DAYS)
    notice = rng.choice(NOTICE_DAYS)
    renews = rng.random() < 0.5
    clause = FAMILIES[family].format(
        supplier=supplier, pay=pay, notice=notice, **RENEWAL_TEXT[renews]
    )
    answer = {
        "supplier": supplier,
        "payment_days": pay,
        "notice_days": notice,
        "auto_renews": renews,
    }
    return {
        "id": f"{family}-{idx:04d}",
        "family": family,
        "clause": clause,
        "answer": answer,
    }


def to_sft(record: dict[str, object]) -> dict[str, object]:
    """Conversational prompt-completion format understood by TRL's SFTTrainer."""
    return {
        "id": record["id"],
        "family": record["family"],
        "prompt": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": str(record["clause"])},
        ],
        "completion": [
            {"role": "assistant", "content": json.dumps(record["answer"])},
        ],
    }


def to_preference(rng: random.Random, record: dict[str, object]) -> dict[str, object]:
    """A chosen/rejected pair for DPO: the rejected answer has a realistic flaw."""
    answer = dict(record["answer"])  # type: ignore[arg-type]
    flaw = rng.choice(["prose", "swapped", "wrong_bool", "extra_text"])
    if flaw == "prose":
        rejected = (
            f"The supplier is {answer['supplier']}, payment is due in "
            f"{answer['payment_days']} days and notice is {answer['notice_days']} days."
        )
    elif flaw == "swapped":
        bad = dict(
            answer,
            payment_days=answer["notice_days"],
            notice_days=answer["payment_days"],
        )
        if bad == answer:  # identical values: perturb instead
            bad["notice_days"] = int(answer["notice_days"]) + 30
        rejected = json.dumps(bad)
    elif flaw == "wrong_bool":
        rejected = json.dumps(dict(answer, auto_renews=not answer["auto_renews"]))
    else:
        rejected = "Sure! Here is the extraction:\n" + json.dumps(answer)
    sft = to_sft(record)
    return {
        "id": record["id"],
        "flaw": flaw,
        "prompt": sft["prompt"],
        "chosen": sft["completion"],
        "rejected": [{"role": "assistant", "content": rejected}],
    }


def write_jsonl(path: Path, rows: list[dict[str, object]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("data/procurement"))
    parser.add_argument("--per-family", type=int, default=150)
    parser.add_argument("--seed", type=int, default=2026)
    args = parser.parse_args()

    rng = random.Random(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    splits: dict[str, list[dict[str, object]]] = {}
    for split, families in SPLIT_FAMILIES.items():
        rows = [
            make_record(rng, fam, i) for fam in families for i in range(args.per_family)
        ]
        rng.shuffle(rows)
        splits[split] = rows

    for split, rows in splits.items():
        write_jsonl(args.out / f"sft_{split}.jsonl", [to_sft(r) for r in rows])
        write_jsonl(args.out / f"gold_{split}.jsonl", rows)
    write_jsonl(
        args.out / "prefs_train.jsonl", [to_preference(rng, r) for r in splits["train"]]
    )

    # Plain-text corpus for the Week 25 tiny transformer. Hold out 10% of the
    # training-family clauses as validation (same style, unseen documents) and
    # keep the validation family as an "unseen style" set (new phrasing).
    cut = len(splits["train"]) * 9 // 10
    corpus = {
        "corpus_train.txt": splits["train"][:cut],
        "corpus_validation.txt": splits["train"][cut:],
        "corpus_unseen_style.txt": splits["validation"],
    }
    for name, rows in corpus.items():
        with (args.out / name).open("w", encoding="utf-8") as handle:
            handle.writelines(str(r["clause"]).replace("\n", " ") + "\n" for r in rows)

    manifest = {
        "seed": args.seed,
        "per_family": args.per_family,
        "split_families": SPLIT_FAMILIES,
        "counts": {split: len(rows) for split, rows in splits.items()},
        "note": "Synthetic data. Suppliers and terms are invented.",
    }
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(json.dumps(manifest["counts"]))


if __name__ == "__main__":
    main()
