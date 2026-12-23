"""Find the same command in three tools."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import tomllib
from pydantic import BaseModel, ConfigDict

HERE = Path(__file__).resolve().parent
TOOLS = ("claude_code", "codex", "antigravity")


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    group: str
    want: str
    claude_code: str
    codex: str
    antigravity: str
    note: str


class Commands(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    checked: date
    sources: dict[str, str]
    command: list[Command]


def load_commands() -> Commands:
    text = (HERE / "data/commands.toml").read_text(encoding="utf-8")
    return Commands.model_validate(tomllib.loads(text))


def find(words: str) -> list[Command]:
    """Return commands whose purpose, note or name has every word."""
    wanted = words.lower().split()
    return [
        item
        for item in load_commands().command
        if all(word in " ".join(item.model_dump().values()).lower() for word in wanted)
    ]
