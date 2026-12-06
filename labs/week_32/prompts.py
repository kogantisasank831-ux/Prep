"""Versioned prompts with movable labels, plus an optional Langfuse source.

The local registry mirrors the model most prompt-management tools use: every
save creates a new immutable version, and labels such as ``production`` or
``staging`` are pointers that can move between versions without a code deploy.
"""

from __future__ import annotations

from importlib import import_module
import json
import logging
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Protocol

from labs.week_32.corpus import fingerprint
from labs.week_32.models import PromptVersion

logger = logging.getLogger(__name__)

_VARIABLE = re.compile(r"\{\{\s*([a-z_][a-z0-9_]*)\s*\}\}")
_LABEL = re.compile(r"^[a-z][a-z0-9-]{0,31}$")


def template_variables(template: str) -> tuple[str, ...]:
    """Variables in first-appearance order, each listed once."""
    return tuple(dict.fromkeys(_VARIABLE.findall(template)))


def compile_prompt(version: PromptVersion, values: Mapping[str, str]) -> str:
    """Fill every ``{{variable}}``; missing or unexpected values are errors."""
    expected = set(version.variables)
    supplied = set(values)
    if missing := sorted(expected - supplied):
        raise KeyError(f"missing_prompt_variables:{','.join(missing)}")
    if extra := sorted(supplied - expected):
        raise KeyError(f"unexpected_prompt_variables:{','.join(extra)}")
    return _VARIABLE.sub(lambda match: values[match.group(1)], version.template)


class PromptSource(Protocol):
    """Anything that can resolve a prompt name and label to a version."""

    def get(self, name: str, *, label: str = "production") -> PromptVersion: ...


class PromptRegistry:
    """A file-backed registry: immutable versions and movable labels."""

    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._versions: dict[str, list[PromptVersion]] = {}
        self._labels: dict[str, dict[str, int]] = {}
        if path is not None and path.exists():
            self._load(path)

    def create(
        self,
        name: str,
        template: str,
        *,
        labels: tuple[str, ...] = (),
        commit_message: str = "",
    ) -> PromptVersion:
        history = self._versions.setdefault(name, [])
        version = PromptVersion(
            name=name,
            version=len(history) + 1,
            template=template,
            variables=template_variables(template),
            fingerprint=fingerprint(name, template),
            commit_message=commit_message,
        )
        history.append(version)
        for label in labels:
            self.set_label(name, label, version.version)
        self._save()
        logger.info("prompt_created name=%s version=%s", name, version.version)
        return version

    def set_label(self, name: str, label: str, version: int) -> None:
        if not _LABEL.fullmatch(label) or label == "latest":
            raise ValueError("label_invalid")
        if not 1 <= version <= len(self._versions.get(name, [])):
            raise LookupError("prompt_version_missing")
        self._labels.setdefault(name, {})[label] = version
        self._save()

    def get(self, name: str, *, label: str = "production") -> PromptVersion:
        history = self._versions.get(name)
        if not history:
            raise LookupError("prompt_missing")
        if label == "latest":
            return history[-1]
        number = self._labels.get(name, {}).get(label)
        if number is None:
            raise LookupError("prompt_label_missing")
        return history[number - 1]

    def get_version(self, name: str, version: int) -> PromptVersion:
        history = self._versions.get(name, [])
        if not 1 <= version <= len(history):
            raise LookupError("prompt_version_missing")
        return history[version - 1]

    def labels(self, name: str) -> dict[str, int]:
        return dict(self._labels.get(name, {}))

    def _save(self) -> None:
        if self._path is None:
            return
        payload = {
            "versions": {
                name: [version.model_dump(mode="json") for version in history]
                for name, history in self._versions.items()
            },
            "labels": self._labels,
        }
        self._path.write_text(json.dumps(payload, indent=2, sort_keys=True))

    def _load(self, path: Path) -> None:
        payload = json.loads(path.read_text())
        for name, history in payload["versions"].items():
            self._versions[name] = [
                PromptVersion.model_validate(
                    {**item, "variables": tuple(item["variables"])}
                )
                for item in history
            ]
        self._labels = {
            name: {label: int(number) for label, number in labels.items()}
            for name, labels in payload["labels"].items()
        }


class LangfusePromptSource:
    """Resolve prompts from Langfuse, falling back to a local registry.

    Requires ``pip install langfuse`` and ``LANGFUSE_PUBLIC_KEY``,
    ``LANGFUSE_SECRET_KEY`` and ``LANGFUSE_BASE_URL`` (or ``LANGFUSE_HOST``).
    The fallback keeps the application answering when the prompt service is
    unreachable; the returned fingerprint shows which copy was used.
    """

    def __init__(self, fallback: PromptRegistry, client: Any | None = None) -> None:
        self._fallback = fallback
        self._client = client

    def _langfuse(self) -> Any:
        if self._client is None:
            self._client = import_module("langfuse").get_client()  # optional
        return self._client

    def get(self, name: str, *, label: str = "production") -> PromptVersion:
        try:
            remote = self._langfuse().get_prompt(name, label=label)
            template = str(remote.prompt)
            return PromptVersion(
                name=name,
                version=int(remote.version),
                template=template,
                variables=template_variables(template),
                fingerprint=fingerprint(name, template),
                commit_message=f"langfuse:{label}",
            )
        except Exception:  # network, auth, import or missing prompt
            logger.warning("langfuse_prompt_fallback name=%s label=%s", name, label)
            return self._fallback.get(name, label=label)


RAG_PROMPT_V1 = (
    "Answer the question using only the context.\n"
    "Context:\n{{context}}\n\nQuestion: {{question}}\nAnswer:"
)
RAG_PROMPT_V2 = (
    "You answer supplier-policy questions for employees.\n"
    "Use only the numbered context. Cite the source id in square brackets.\n"
    "If the context does not contain the answer, say you do not know.\n"
    "Context:\n{{context}}\n\nQuestion: {{question}}\nAnswer:"
)


def seeded_registry(path: Path | None = None) -> PromptRegistry:
    """Version 1 is production; version 2 is the staging challenger."""
    registry = PromptRegistry(path)
    if not registry.labels("rag-answer"):
        registry.create(
            "rag-answer",
            RAG_PROMPT_V1,
            labels=("production",),
            commit_message="baseline",
        )
        registry.create(
            "rag-answer",
            RAG_PROMPT_V2,
            labels=("staging",),
            commit_message="add citation and abstain rules",
        )
    return registry
