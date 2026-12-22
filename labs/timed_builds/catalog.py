"""The list of builds. Each package holds starter/, solution/ and tests."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path

from labs.timed_builds.checks import Check

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Build:
    slug: str
    title: str
    minutes: int
    ai_allowed: bool

    @property
    def package(self) -> str:
        return self.slug.replace("-", "_")

    @property
    def starter(self) -> Path:
        return ROOT / self.package / "starter"

    @property
    def solution(self) -> Path:
        return ROOT / self.package / "solution" / "build.py"

    def checks(self) -> tuple[Check, ...]:
        module = importlib.import_module(f"labs.timed_builds.{self.package}.grading")
        checks: tuple[Check, ...] = module.CHECKS
        return checks


BUILDS = (
    Build("noisy-extraction", "Extract fields from a noisy model", 45, False),
    Build("looping-agent", "Fix an agent that loops forever", 60, False),
    Build("model-gateway", "Build a model gateway", 60, False),
    Build("qa-with-evals", "Build a Q&A system and its eval set", 90, False),
    Build("review-ai-change", "Review and repair an AI-written change", 45, True),
    Build(
        "answer-cache", "Add an answer cache to a service you did not write", 60, True
    ),
)


def find(slug: str) -> Build:
    for build in BUILDS:
        if build.slug == slug:
            return build
    raise KeyError(slug)
