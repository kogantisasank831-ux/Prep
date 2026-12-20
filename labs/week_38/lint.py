"""Pre-apply checks for manifests: the mistakes that page someone later.

Each rule looks at the parsed manifests (dicts) and reports a finding with
a rule id. ``MUTATIONS`` breaks a good manifest set in one way per rule so
the tests and the demo can show every rule firing.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

Manifest = dict[str, Any]
GPU = "nvidia.com/gpu"


@dataclass(frozen=True)
class Finding:
    rule: str
    object: str
    message: str


def _kind(docs: list[Manifest], kind: str) -> list[Manifest]:
    return [d for d in docs if d.get("kind") == kind]


def _name(doc: Manifest) -> str:
    return f"{doc['kind']}/{doc['metadata']['name']}"


def _matches(selector: dict[str, str], pod_labels: dict[str, str]) -> bool:
    return all(pod_labels.get(k) == v for k, v in selector.items())


def _containers(deploy: Manifest) -> list[Manifest]:
    return list(deploy["spec"]["template"]["spec"]["containers"])


def lint(docs: list[Manifest]) -> list[Finding]:
    findings: list[Finding] = []
    deployments = _kind(docs, "Deployment")
    hpas = _kind(docs, "HorizontalPodAutoscaler")
    hpa_targets = {h["spec"]["scaleTargetRef"]["name"]: h for h in hpas}
    for deploy in deployments:
        name = _name(deploy)
        spec = deploy["spec"]
        template_labels = spec["template"]["metadata"].get("labels", {})
        if not _matches(spec["selector"].get("matchLabels", {}), template_labels):
            findings.append(
                Finding(
                    "selector-mismatch",
                    name,
                    "selector does not match the pod template labels",
                )
            )
        if "replicas" in spec and deploy["metadata"]["name"] in hpa_targets:
            findings.append(
                Finding(
                    "replicas-with-hpa",
                    name,
                    "an HPA owns replicas; re-applying resets it",
                )
            )
        pod = spec["template"]["spec"]
        toleration_keys = {t.get("key") for t in pod.get("tolerations", [])}
        for container in _containers(deploy):
            resources = container.get("resources", {})
            requests = resources.get("requests", {})
            limits = resources.get("limits", {})
            image = container.get("image", "")
            tag = image.rsplit("/", 1)[-1]
            if ("cpu" not in requests) or ("memory" not in requests):
                findings.append(
                    Finding(
                        "missing-requests",
                        name,
                        "set CPU and memory requests or the scheduler is blind",
                    )
                )
            if "readinessProbe" not in container:
                findings.append(
                    Finding(
                        "no-readiness-probe",
                        name,
                        "traffic will reach pods before they can serve",
                    )
                )
            if (":" not in tag and "@" not in tag) or tag.endswith(":latest"):
                findings.append(
                    Finding("unpinned-image", name, f"pin {image!r} to a version")
                )
            if GPU in requests and requests.get(GPU) != limits.get(GPU):
                findings.append(
                    Finding("gpu-limit", name, "GPU requests and limits must be equal")
                )
            if GPU in requests and GPU not in toleration_keys:
                findings.append(
                    Finding(
                        "gpu-toleration",
                        name,
                        "GPU nodes are tainted; this pod cannot land on one",
                    )
                )
    for svc in _kind(docs, "Service"):
        selector = svc["spec"].get("selector", {})
        backing = [
            d
            for d in deployments
            if _matches(selector, d["spec"]["template"]["metadata"].get("labels", {}))
        ]
        if not backing:
            findings.append(
                Finding(
                    "service-selects-nothing",
                    _name(svc),
                    "no pod template carries these labels",
                )
            )
            continue
        ports = {
            p.get("name")
            for d in backing
            for c in _containers(d)
            for p in c.get("ports", [])
        } | {
            p.get("containerPort")
            for d in backing
            for c in _containers(d)
            for p in c.get("ports", [])
        }
        for port in svc["spec"].get("ports", []):
            if port.get("targetPort", port.get("port")) not in ports:
                findings.append(
                    Finding(
                        "target-port",
                        _name(svc),
                        f"targetPort {port.get('targetPort')!r} is not a container port",
                    )
                )
    names = {d["metadata"]["name"] for d in deployments}
    for hpa in hpas:
        spec = hpa["spec"]
        if spec["scaleTargetRef"]["name"] not in names:
            findings.append(
                Finding(
                    "hpa-target", _name(hpa), "scales a Deployment that does not exist"
                )
            )
        if spec.get("minReplicas", 1) > spec["maxReplicas"]:
            findings.append(
                Finding("hpa-bounds", _name(hpa), "minReplicas is above maxReplicas")
            )
    for budget in _kind(docs, "PodDisruptionBudget"):
        target = budget["metadata"]["name"]
        floor = (
            hpa_targets[target]["spec"].get("minReplicas", 1)
            if target in hpa_targets
            else None
        )
        minimum = budget["spec"].get("minAvailable")
        if isinstance(minimum, int) and floor is not None and minimum >= floor:
            findings.append(
                Finding(
                    "pdb-blocks-drain",
                    _name(budget),
                    f"minAvailable {minimum} leaves no pod evictable at {floor} replicas",
                )
            )
        if budget["spec"].get("maxUnavailable") == 0:
            findings.append(
                Finding(
                    "pdb-blocks-drain",
                    _name(budget),
                    "maxUnavailable 0 blocks every drain",
                )
            )
    return findings


def _deploy(docs: list[Manifest], name: str) -> Manifest:
    return next(
        d for d in docs if d["kind"] == "Deployment" and d["metadata"]["name"] == name
    )


def _container(docs: list[Manifest], name: str) -> Manifest:
    return _containers(_deploy(docs, name))[0]


def _set(
    path: Callable[[list[Manifest]], Manifest], key: str, value: object
) -> Callable[[list[Manifest]], None]:
    def mutate(docs: list[Manifest]) -> None:
        path(docs)[key] = value

    return mutate


def _drop(
    path: Callable[[list[Manifest]], Manifest], key: str
) -> Callable[[list[Manifest]], None]:
    def mutate(docs: list[Manifest]) -> None:
        del path(docs)[key]

    return mutate


def _service(docs: list[Manifest], name: str) -> Manifest:
    return next(
        d for d in docs if d["kind"] == "Service" and d["metadata"]["name"] == name
    )


def _of(kind: str, name: str) -> Callable[[list[Manifest]], Manifest]:
    return lambda docs: next(
        d for d in docs if d["kind"] == kind and d["metadata"]["name"] == name
    )


MUTATIONS: dict[str, Callable[[list[Manifest]], None]] = {
    "selector-mismatch": _set(
        lambda d: _deploy(d, "gateway")["spec"]["selector"],
        "matchLabels",
        {"app.kubernetes.io/name": "gateway-v2"},
    ),
    "replicas-with-hpa": _set(lambda d: _deploy(d, "gateway")["spec"], "replicas", 3),
    "missing-requests": _set(lambda d: _container(d, "retriever"), "resources", {}),
    "no-readiness-probe": _drop(lambda d: _container(d, "gateway"), "readinessProbe"),
    "unpinned-image": _set(
        lambda d: _container(d, "gateway"),
        "image",
        "ghcr.io/harbourlight/asktutor-gateway:latest",
    ),
    "gpu-limit": _drop(lambda d: _container(d, "llm")["resources"], "limits"),
    "gpu-toleration": _drop(
        lambda d: _deploy(d, "llm")["spec"]["template"]["spec"], "tolerations"
    ),
    "service-selects-nothing": _set(
        lambda d: _service(d, "llm")["spec"], "selector", {"app": "llm"}
    ),
    "target-port": _set(
        lambda d: _service(d, "retriever")["spec"]["ports"][0], "targetPort", 9090
    ),
    "hpa-target": _set(
        lambda d: _of("HorizontalPodAutoscaler", "llm")(d)["spec"]["scaleTargetRef"],
        "name",
        "llm-server",
    ),
    "hpa-bounds": _set(
        lambda d: _of("HorizontalPodAutoscaler", "retriever")(d)["spec"],
        "minReplicas",
        20,
    ),
    "pdb-blocks-drain": _set(
        lambda d: _of("PodDisruptionBudget", "gateway")(d)["spec"], "minAvailable", 3
    ),
}


def broken(docs: list[Manifest], rule: str) -> list[Manifest]:
    copied = copy.deepcopy(docs)
    MUTATIONS[rule](copied)
    return copied
