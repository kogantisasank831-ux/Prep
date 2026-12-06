"""Load and validate the single experiment configuration file.

Everything that can change a result lives in one TOML file and is validated
by ``ExperimentConfig`` before any work starts. YAML works the same way with
``yaml.safe_load``; TOML is used here because Python reads it natively.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

from labs.week_32.models import ExperimentConfig

DEFAULT_CONFIG = Path(__file__).with_name("experiments.toml")


def load_experiments(path: Path = DEFAULT_CONFIG) -> dict[str, ExperimentConfig]:
    """Return every ``[experiments.<name>]`` table as a validated config."""
    with path.open("rb") as handle:
        payload = tomllib.load(handle)
    tables = payload.get("experiments")
    if not isinstance(tables, dict) or not tables:
        raise ValueError("experiments_table_missing")
    return {
        name: ExperimentConfig.model_validate({"experiment": name, **table})
        for name, table in tables.items()
    }
