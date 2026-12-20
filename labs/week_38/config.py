"""Validated cluster, workload and autoscaling settings for the Week 38 lab.

``cluster.toml`` is the single source of truth: the scheduler, the
controllers, the autoscaler and the rendered Kubernetes manifests all read
it, so a change in one place shows up everywhere.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DEFAULT_PATH = Path(__file__).with_name("cluster.toml")
Scoring = Literal["LeastAllocated", "MostAllocated"]
TAINT = re.compile(r"^([a-z0-9./-]+)=([a-z0-9.-]*):(NoSchedule|NoExecute)$")
NAME = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")


class ClusterSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    scoring: Scoring = "LeastAllocated"
    zone_spread_weight: int = Field(default=40, ge=0, le=100)


class NodeSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    zone: str
    cpu_m: int = Field(gt=0)
    memory_mi: int = Field(gt=0)
    gpu: int = Field(default=0, ge=0)
    labels: dict[str, str] = Field(default_factory=dict)
    taints: tuple[str, ...] = ()

    @field_validator("name")
    @classmethod
    def dns_name(cls, value: str) -> str:
        if not NAME.match(value):
            raise ValueError(f"not a DNS-1123 label: {value!r}")
        return value

    @field_validator("taints")
    @classmethod
    def taint_format(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        for taint in value:
            if not TAINT.match(taint):
                raise ValueError(
                    f"taint must look like key=value:NoSchedule: {taint!r}"
                )
        return value

    def taint_keys(self) -> tuple[str, ...]:
        keys = []
        for taint in self.taints:
            match = TAINT.match(taint)
            assert match is not None
            keys.append(match.group(1))
        return tuple(keys)


class AppSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    image: str
    replicas: int = Field(ge=0, le=50)
    cpu_m: int = Field(gt=0)
    memory_mi: int = Field(gt=0)
    gpu: int = Field(default=0, ge=0)
    port: int = Field(gt=0, lt=65536)
    node_selector: dict[str, str] = Field(default_factory=dict)
    tolerations: tuple[str, ...] = ()
    spread: Literal["zone", "none"] = "none"
    one_per_node: bool = False
    startup_s: int = Field(default=10, ge=0, le=3600)

    @field_validator("name")
    @classmethod
    def dns_name(cls, value: str) -> str:
        if not NAME.match(value):
            raise ValueError(f"not a DNS-1123 label: {value!r}")
        return value

    @field_validator("image")
    @classmethod
    def pinned_image(cls, value: str) -> str:
        tag = value.rsplit("/", 1)[-1]
        if ":" not in tag and "@" not in tag:
            raise ValueError("pin the image to a tag or digest")
        if tag.endswith(":latest"):
            raise ValueError("':latest' is not a version")
        return value


class AutoscaleSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tick_s: int = Field(gt=0, le=300)
    gpu_node_boot_s: int = Field(ge=0, le=3600)
    gpu_node_max: int = Field(gt=0, le=100)
    llm_max_replicas: int = Field(gt=0, le=100)
    llm_target_inflight: float = Field(gt=0)
    llm_capacity_inflight: float = Field(gt=0)
    llm_cpu_target_percent: int = Field(gt=0, le=100)
    scale_down_stabilisation_s: int = Field(ge=0, le=3600)

    @model_validator(mode="after")
    def target_below_capacity(self) -> AutoscaleSettings:
        if self.llm_target_inflight > self.llm_capacity_inflight:
            raise ValueError("the HPA target must sit below the pod's capacity")
        if self.llm_max_replicas > self.gpu_node_max:
            raise ValueError("each llm pod needs its own GPU node")
        return self


class LabConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    cluster: ClusterSettings
    nodes: tuple[NodeSpec, ...]
    apps: tuple[AppSpec, ...]
    autoscale: AutoscaleSettings

    @model_validator(mode="after")
    def unique_names(self) -> LabConfig:
        for kind, names in (
            ("node", [n.name for n in self.nodes]),
            ("app", [a.name for a in self.apps]),
        ):
            if len(set(names)) != len(names):
                raise ValueError(f"duplicate {kind} names")
        return self

    def app(self, name: str) -> AppSpec:
        for app in self.apps:
            if app.name == name:
                return app
        raise KeyError(name)


def load_config(path: Path = DEFAULT_PATH) -> LabConfig:
    with path.open("rb") as handle:
        return LabConfig.model_validate(tomllib.load(handle))
