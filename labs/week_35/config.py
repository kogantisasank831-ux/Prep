"""Validated QLoRA run configuration.

A bad setting found after an hour of GPU time is expensive, so every rule that
can be checked on a laptop is checked here: dtype and quantisation choices,
LoRA targets, learning-rate range, and whether ``max_length`` fits the data.
``library_kwargs`` returns plain dictionaries with the exact argument names of
``BitsAndBytesConfig``, ``LoraConfig`` and ``SFTConfig`` so the GPU script and
the tests share one source of truth.
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from labs.week_35.memory import ALL_LINEAR

DEFAULT_PATH = Path(__file__).with_name("qlora.toml")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ModelSection(_Strict):
    name: str = Field(min_length=3)
    revision: str = ""


class QuantSection(_Strict):
    quant_type: Literal["nf4", "fp4"] = "nf4"
    double_quant: bool = True
    compute_dtype: Literal["bfloat16", "float16"] = "bfloat16"


class LoraSection(_Strict):
    rank: int = Field(ge=1, le=256)
    alpha: int = Field(ge=1, le=1024)
    dropout: float = Field(ge=0.0, le=0.5)
    targets: tuple[str, ...]
    use_rslora: bool = False
    use_dora: bool = False

    @field_validator("targets")
    @classmethod
    def known_targets(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        unknown = set(value) - set(ALL_LINEAR)
        if not value or unknown:
            raise ValueError(f"unknown_targets:{sorted(unknown)}")
        return value


class TrainingSection(_Strict):
    learning_rate: float = Field(gt=0)
    epochs: float = Field(gt=0, le=10)
    batch_size: int = Field(ge=1)
    gradient_accumulation: int = Field(ge=1)
    max_length: int = Field(ge=32, le=32_768)
    warmup_steps: float = Field(ge=0.0)
    max_grad_norm: float = Field(gt=0)
    optimizer: Literal["paged_adamw_8bit", "paged_adamw_32bit", "adamw_torch"]
    gradient_checkpointing: bool = True
    completion_only_loss: bool = True
    seed: int = 35

    @field_validator("learning_rate")
    @classmethod
    def adapter_learning_rate(cls, value: float) -> float:
        # Adapters usually train at 1e-4 to 3e-4; outside 1e-5..1e-3 is a typo.
        if not 1e-5 <= value <= 1e-3:
            raise ValueError("learning_rate_outside_adapter_range")
        return value


class RunConfig(_Strict):
    model: ModelSection
    quantisation: QuantSection
    lora: LoraSection
    training: TrainingSection

    @model_validator(mode="after")
    def one_scaling_variant(self) -> RunConfig:
        if self.lora.use_dora and self.lora.use_rslora:
            raise ValueError("choose_dora_or_rslora_for_one_run")
        return self

    @property
    def effective_batch(self) -> int:
        return self.training.batch_size * self.training.gradient_accumulation

    @property
    def lora_scale(self) -> float:
        rank = self.lora.rank
        return self.lora.alpha / (rank**0.5 if self.lora.use_rslora else rank)

    def check_fits(self, longest_example_tokens: int) -> None:
        if longest_example_tokens > self.training.max_length:
            raise ValueError("max_length_shorter_than_longest_example")

    def library_kwargs(self) -> dict[str, dict[str, object]]:
        q, lo, t = self.quantisation, self.lora, self.training
        return {
            "bnb": {
                "load_in_4bit": True,
                "bnb_4bit_quant_type": q.quant_type,
                "bnb_4bit_use_double_quant": q.double_quant,
                "bnb_4bit_compute_dtype": q.compute_dtype,
            },
            "lora": {
                "r": lo.rank,
                "lora_alpha": lo.alpha,
                "lora_dropout": lo.dropout,
                "target_modules": list(lo.targets),
                "use_rslora": lo.use_rslora,
                "use_dora": lo.use_dora,
                "task_type": "CAUSAL_LM",
            },
            "sft": {
                "learning_rate": t.learning_rate,
                "num_train_epochs": t.epochs,
                "per_device_train_batch_size": t.batch_size,
                "gradient_accumulation_steps": t.gradient_accumulation,
                "max_length": t.max_length,
                "warmup_steps": t.warmup_steps,
                "max_grad_norm": t.max_grad_norm,
                "optim": t.optimizer,
                "gradient_checkpointing": t.gradient_checkpointing,
                "completion_only_loss": t.completion_only_loss,
                "seed": t.seed,
                "lr_scheduler_type": "cosine",
                "bf16": q.compute_dtype == "bfloat16",
                "fp16": q.compute_dtype == "float16",
            },
        }


def load_config(path: Path = DEFAULT_PATH) -> RunConfig:
    return RunConfig.model_validate(tomllib.loads(path.read_text()))
