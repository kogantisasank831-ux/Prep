"""Load and validate ``gateway.toml``: one file holds every serving configuration."""

from __future__ import annotations

import tomllib
from pathlib import Path

from labs.week_33.models import GatewayConfig

DEFAULT_CONFIG = Path(__file__).with_name("gateway.toml")


def load_configs(path: Path = DEFAULT_CONFIG) -> dict[str, GatewayConfig]:
    with path.open("rb") as handle:
        payload = tomllib.load(handle)
    tables = payload.get("configs")
    if not isinstance(tables, dict) or not tables:
        raise ValueError("configs_table_missing")
    return {
        name: GatewayConfig.model_validate({"name": name, **table})
        for name, table in tables.items()
    }
