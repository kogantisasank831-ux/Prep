"""Build the Interview Room question deck from Prep's approved role banks.

The Interview Room practice modes (review, mock round, rehearsal, browse) run
in the browser from ``interview-room/questions.json``. This script derives that
file from the three role banks so the deck never drifts from the reviewed
Markdown. Run it after editing a role bank; ``--check`` fails when the
committed deck is stale.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

LOGGER = logging.getLogger("build_interview_room")

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "interview-room/questions.json"
CHEAT_SHEET_HUB = ROOT / "cheat-sheets/index.md"

ROLES: tuple[tuple[str, str, Path], ...] = (
    (
        "AIE",
        "Agentic AI Engineer",
        ROOT / "interview-prep/roles/agentic-ai-engineer.md",
    ),
    (
        "DSTL",
        "Data Science Technical Lead",
        ROOT / "interview-prep/roles/data-science-technical-lead.md",
    ),
    (
        "SDS",
        "Senior Data Scientist",
        ROOT / "interview-prep/roles/senior-data-scientist.md",
    ),
)

QUESTION_HEADING = re.compile(r"^### ([A-Z]+-B\d+-\d{2}) — (.+)$")
META_LINE = re.compile(r"^\*\*Round:\*\* (.+?) · \*\*Depth:\*\* (.+)$")
FOLLOW_LINE = re.compile(r"^\*\*Follow-up probe:\*\* (.+)$")
FOLLOW_ANSWER_LINE = re.compile(r"^\*\*Follow-up answer:\*\* (.+)$")
LINKS_LINE = re.compile(r"^\*\*Revision links:\*\* (.+)$")
LINK = re.compile(r"\[([^\]]+)\]\(\{\{ '([^']+)' \| relative_url \}\}\)")
BATCH_PREFIX = re.compile(r"^Batch \d+ · ")
HUB_ROW = re.compile(
    r"^\| \[\d+ · ([^\]]+)\]\(\{\{ '/interview-prep/cheat-sheets/([a-z0-9-]+)/' \| relative_url \}\}\) \|",
    re.MULTILINE,
)
SHEET_PATH = re.compile(r"^/interview-prep/cheat-sheets/([a-z0-9-]+)/$")


@dataclass(frozen=True)
class RevisionLink:
    label: str
    path: str


@dataclass(frozen=True)
class Question:
    id: str
    role: str
    section: str
    round: str
    depth: str
    topic: str
    question: str
    signals: list[str]
    answer: str
    follow: str
    follow_answer: str
    links: list[RevisionLink]
    source: str


class DeckError(ValueError):
    """Raised when a role bank does not match the expected question layout."""


def parse_bank(prefix: str, source: Path) -> list[Question]:
    """Parse one role bank into questions, failing loudly on layout drift."""
    lines = source.read_text(encoding="utf-8").splitlines()
    relative_source = source.relative_to(ROOT).as_posix()
    questions: list[Question] = []
    section = ""
    index = 0
    while index < len(lines):
        line = lines[index]
        if line.startswith("## "):
            section = BATCH_PREFIX.sub("", line[3:].strip())
            index += 1
            continue
        heading = QUESTION_HEADING.match(line)
        if heading is None:
            index += 1
            continue
        question_id, text = heading.groups()
        if not question_id.startswith(f"{prefix}-"):
            raise DeckError(f"{relative_source}: {question_id} has the wrong prefix")
        block: list[str] = []
        index += 1
        while index < len(lines) and not lines[index].startswith(("### ", "## ")):
            block.append(lines[index])
            index += 1
        questions.append(
            _parse_block(prefix, question_id, text, section, block, relative_source)
        )
    return questions


def _parse_block(
    prefix: str,
    question_id: str,
    text: str,
    section: str,
    block: list[str],
    source: str,
) -> Question:
    round_name = depth = follow = follow_answer = ""
    signals: list[str] = []
    answer_lines: list[str] = []
    links: list[RevisionLink] = []
    in_signals = in_answer = False
    for raw in block:
        line = raw.strip()
        if line == "**Model answer**":
            in_answer, in_signals = True, False
            continue
        if in_answer:
            if FOLLOW_LINE.match(line) is None:
                answer_lines.append(raw.rstrip())
                continue
            in_answer = False
        if line == "**Strong answer signals**":
            in_signals = True
            continue
        if in_signals and line.startswith("- "):
            signals.append(line[2:].strip())
            continue
        if line:
            in_signals = False
        if (meta := META_LINE.match(line)) is not None:
            round_name, depth = meta.group(1).strip(), meta.group(2).strip()
        elif (probe := FOLLOW_LINE.match(line)) is not None:
            follow = probe.group(1).strip()
        elif (reply := FOLLOW_ANSWER_LINE.match(line)) is not None:
            follow_answer = reply.group(1).strip()
        elif (revision := LINKS_LINE.match(line)) is not None:
            links = [
                RevisionLink(label, path)
                for label, path in LINK.findall(revision.group(1))
            ]
    missing = [
        name
        for name, value in (
            ("round", round_name),
            ("depth", depth),
            ("signals", signals),
            ("model answer", "\n".join(answer_lines).strip()),
            ("follow-up probe", follow),
            ("follow-up answer", follow_answer),
            ("revision links", links),
            ("section", section),
        )
        if not value
    ]
    if missing:
        raise DeckError(f"{source}: {question_id} is missing {', '.join(missing)}")
    sheet = SHEET_PATH.match(links[0].path)
    if sheet is None:
        raise DeckError(
            f"{source}: {question_id} first revision link is not a cheat sheet"
        )
    return Question(
        id=question_id,
        role=prefix,
        section=section,
        round=round_name,
        depth=depth,
        topic=sheet.group(1),
        question=text.strip(),
        signals=signals,
        answer="\n".join(answer_lines).strip(),
        follow=follow,
        follow_answer=follow_answer,
        links=links,
        source=source,
    )


def cheat_sheet_titles() -> dict[str, str]:
    """Return cheat-sheet slugs and titles in the hub's published order."""
    hub = CHEAT_SHEET_HUB.read_text(encoding="utf-8")
    return {slug: title.strip() for title, slug in HUB_ROW.findall(hub)}


def build_deck() -> dict[str, object]:
    """Return the full deck for every role bank."""
    questions: list[Question] = []
    for prefix, _label, path in ROLES:
        questions.extend(parse_bank(prefix, path))
    ids = [question.id for question in questions]
    if len(ids) != len(set(ids)):
        raise DeckError("question IDs are not unique across role banks")
    titles = cheat_sheet_titles()
    used = {question.topic for question in questions}
    for question in questions:
        # Sheets kept outside the 40-sheet hub fall back to the bank's own link label.
        titles.setdefault(question.topic, question.links[0].label)
    return {
        "version": 1,
        "roles": [{"id": prefix, "label": label} for prefix, label, _path in ROLES],
        "topics": [
            {"id": slug, "label": title}
            for slug, title in titles.items()
            if slug in used
        ],
        "questions": [asdict(question) for question in questions],
    }


def render(deck: dict[str, object]) -> str:
    """Serialise the deck with one question per line for reviewable diffs."""
    questions = deck["questions"]
    assert isinstance(questions, list)
    head = {key: value for key, value in deck.items() if key != "questions"}
    lines = [json.dumps(question, ensure_ascii=False) for question in questions]
    header = json.dumps(head, ensure_ascii=False)[:-1]
    return header + ',"questions":[\n' + ",\n".join(lines) + "\n]}\n"


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail if the committed deck differs from the role banks",
    )
    args = parser.parse_args(argv)
    content = render(build_deck())
    if args.check:
        current = OUTPUT.read_text(encoding="utf-8") if OUTPUT.exists() else ""
        if current != content:
            LOGGER.error(
                "%s is stale; run scripts/build_interview_room.py",
                OUTPUT.relative_to(ROOT),
            )
            return 1
        LOGGER.info("%s is up to date", OUTPUT.relative_to(ROOT))
        return 0
    OUTPUT.write_text(content, encoding="utf-8")
    LOGGER.info("Wrote %s", OUTPUT.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
