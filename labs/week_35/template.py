"""Chat-template rendering and completion-only loss masks.

A real run uses the model tokenizer's own template (``apply_chat_template``).
This module mirrors the ChatML layout with a transparent stand-in tokenizer so
the masking and truncation rules can be checked without downloading a model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

START, END = "<|im_start|>", "<|im_end|>"
IGNORE = -100
_TOKEN = re.compile(r"<\|im_(?:start|end)\|>|\w+|[^\w\s]|\n")


def tokenize(text: str) -> list[str]:
    """Stand-in tokenizer: special markers, words, punctuation and newlines."""
    return _TOKEN.findall(text)


def render(messages: list[dict[str, str]], add_generation_prompt: bool) -> str:
    parts = [f"{START}{m['role']}\n{m['content']}{END}\n" for m in messages]
    if add_generation_prompt:
        parts.append(f"{START}assistant\n")
    return "".join(parts)


@dataclass(frozen=True)
class Encoded:
    tokens: tuple[str, ...]
    labels: tuple[int, ...]  # 1 = carries loss, IGNORE = masked

    @property
    def loss_tokens(self) -> tuple[str, ...]:
        return tuple(t for t, lab in zip(self.tokens, self.labels) if lab != IGNORE)


def encode(
    prompt: list[dict[str, str]],
    completion: str,
    max_length: int,
    completion_only: bool = True,
) -> Encoded:
    """Tokenise prompt + completion and mark which tokens train the model.

    With ``completion_only`` the system and user turns are masked; the answer and
    its closing ``<|im_end|>`` carry loss, so the model learns to stop. Raises
    ``ValueError('completion_truncated')`` if ``max_length`` would cut the
    answer: silently training on half an answer teaches the model to stop early.
    """
    head = tokenize(render(prompt, add_generation_prompt=True))
    tail = tokenize(completion + END) + ["\n"]
    if len(head) + len(tail) > max_length:
        raise ValueError("completion_truncated")
    labels = [IGNORE if completion_only else 1] * len(head) + [1] * (len(tail) - 1)
    labels.append(IGNORE)  # the newline after <|im_end|> is formatting only
    return Encoded(tuple(head + tail), tuple(labels))


def longest_example(rows: list[tuple[list[dict[str, str]], str]]) -> int:
    """Length of the longest prompt + completion, for choosing ``max_length``."""
    return max(
        len(tokenize(render(prompt, True))) + len(tokenize(answer + END)) + 1
        for prompt, answer in rows
    )
