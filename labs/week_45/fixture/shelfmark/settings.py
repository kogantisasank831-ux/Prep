"""Read the lending rules once."""

from functools import lru_cache
from pathlib import Path

import tomllib

PATH = Path(__file__).resolve().parents[1] / "settings.toml"


@lru_cache(maxsize=1)
def load_settings() -> dict[str, object]:
    return tomllib.loads(PATH.read_text(encoding="utf-8"))


def number(key: str) -> int:
    """Return one whole-number setting."""
    value = load_settings()[key]
    if not isinstance(value, int):
        raise TypeError(f"{key} must be a whole number")
    return value
