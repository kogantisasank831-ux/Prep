"""Render AskTutor's Kubernetes manifests from ``cluster.toml``.

The same settings drive the simulator and these manifests, so what you
practise offline is what you would apply to a real cluster. The rendered
file is committed as ``k8s/asktutor.yaml``; a test fails if it is stale.
Run ``python -m labs.week_38.demo render`` after changing the settings.

The YAML writer below handles only what these manifests use (mappings,
lists, strings, numbers, booleans), so the lab needs no YAML library.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from labs.week_38.config import AppSpec, LabConfig

Manifest = dict[str, Any]
NAMESPACE = "asktutor"
RENDERED = Path(__file__).with_name("k8s") / "asktutor.yaml"
HOST = "asktutor.harbourlight.example"
GPU = "nvidia.com/gpu"


def labels(app: str) -> dict[str, str]:
    return {"app.kubernetes.io/name": app, "app.kubernetes.io/part-of": "asktutor"}


def _resources(app: AppSpec) -> dict[str, Any]:
    requests: dict[str, Any] = {"cpu": f"{app.cpu_m}m", "memory": f"{app.memory_mi}Mi"}
    # Memory limit = request: a pod is never killed for using what it asked for.
    # No CPU limit: CPU is compressible and limits cause throttling.
    limits: dict[str, Any] = {"memory": f"{app.memory_mi}Mi"}
    if app.gpu:
        # Extended resources such as GPUs must set limits equal to requests.
        requests[GPU] = app.gpu
        limits[GPU] = app.gpu
    return {"requests": requests, "limits": limits}


def _probes(app: AppSpec) -> dict[str, Any]:
    probes: dict[str, Any] = {
        "readinessProbe": {
            "httpGet": {"path": "/ready", "port": "http"},
            "periodSeconds": 5,
            "failureThreshold": 2,
        },
        "livenessProbe": {
            "httpGet": {"path": "/healthz", "port": "http"},
            "periodSeconds": 10,
            "failureThreshold": 3,
        },
    }
    if app.startup_s > 30:
        # Loading weights is slow: hold liveness off until the server is up.
        probes["startupProbe"] = {
            "httpGet": {"path": "/healthz", "port": "http"},
            "periodSeconds": 10,
            "failureThreshold": app.startup_s // 10 * 2,
        }
    return probes


def deployment(app: AppSpec) -> Manifest:
    pod_spec: dict[str, Any] = {
        "containers": [
            {
                "name": app.name,
                "image": app.image,
                "ports": [{"name": "http", "containerPort": app.port}],
                "resources": _resources(app),
                **_probes(app),
            }
        ],
        "terminationGracePeriodSeconds": 60 if app.gpu else 30,
    }
    if app.node_selector:
        pod_spec["nodeSelector"] = dict(app.node_selector)
    if app.tolerations:
        pod_spec["tolerations"] = [
            {"key": key, "operator": "Exists", "effect": "NoSchedule"}
            for key in app.tolerations
        ]
    if app.spread == "zone":
        pod_spec["topologySpreadConstraints"] = [
            {
                "maxSkew": 1,
                "topologyKey": "topology.kubernetes.io/zone",
                "whenUnsatisfiable": "ScheduleAnyway",
                "labelSelector": {"matchLabels": labels(app.name)},
            }
        ]
    if app.one_per_node:
        pod_spec["affinity"] = {
            "podAntiAffinity": {
                "requiredDuringSchedulingIgnoredDuringExecution": [
                    {
                        "labelSelector": {"matchLabels": labels(app.name)},
                        "topologyKey": "kubernetes.io/hostname",
                    }
                ]
            }
        }
    # A GPU pod cannot surge without a spare GPU: replace one at a time instead.
    rolling = (
        {"maxSurge": 0, "maxUnavailable": 1}
        if app.gpu
        else {"maxSurge": "25%", "maxUnavailable": 0}
    )
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": app.name,
            "namespace": NAMESPACE,
            "labels": labels(app.name),
        },
        # No spec.replicas: the HPA owns the count, and re-applying this file
        # must not reset it. The HPA's minReplicas sets the floor.
        "spec": {
            "selector": {"matchLabels": labels(app.name)},
            "strategy": {"type": "RollingUpdate", "rollingUpdate": rolling},
            "template": {"metadata": {"labels": labels(app.name)}, "spec": pod_spec},
        },
    }


def service(app: AppSpec) -> Manifest:
    spec: dict[str, Any] = {
        "type": "ClusterIP",
        "selector": labels(app.name),
        "ports": [{"name": "http", "port": 80, "targetPort": "http"}],
    }
    if app.spread == "zone":
        spec["trafficDistribution"] = "PreferSameZone"
    return {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {
            "name": app.name,
            "namespace": NAMESPACE,
            "labels": labels(app.name),
        },
        "spec": spec,
    }


def pdb(app: AppSpec) -> Manifest:
    budget: dict[str, Any] = (
        {"maxUnavailable": 1} if app.gpu else {"minAvailable": max(1, app.replicas - 1)}
    )
    return {
        "apiVersion": "policy/v1",
        "kind": "PodDisruptionBudget",
        "metadata": {"name": app.name, "namespace": NAMESPACE},
        "spec": {"selector": {"matchLabels": labels(app.name)}, **budget},
    }


def hpa(config: LabConfig, app: AppSpec) -> Manifest:
    scaling = config.autoscale
    if app.gpu:
        # Needs a custom-metrics adapter (for example Prometheus Adapter or
        # KEDA) that publishes the model server's in-flight request gauge.
        metric: dict[str, Any] = {
            "type": "Pods",
            "pods": {
                "metric": {"name": "inflight_requests"},
                "target": {
                    "type": "AverageValue",
                    "averageValue": str(int(scaling.llm_target_inflight)),
                },
            },
        }
        bounds = (app.replicas, scaling.llm_max_replicas)
    else:
        metric = {
            "type": "Resource",
            "resource": {
                "name": "cpu",
                "target": {"type": "Utilization", "averageUtilization": 70},
            },
        }
        bounds = (app.replicas, app.replicas * 4)
    return {
        "apiVersion": "autoscaling/v2",
        "kind": "HorizontalPodAutoscaler",
        "metadata": {"name": app.name, "namespace": NAMESPACE},
        "spec": {
            "scaleTargetRef": {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "name": app.name,
            },
            "minReplicas": bounds[0],
            "maxReplicas": bounds[1],
            "metrics": [metric],
            "behavior": {
                "scaleDown": {
                    "stabilizationWindowSeconds": scaling.scale_down_stabilisation_s
                },
            },
        },
    }


def gateway_and_route() -> list[Manifest]:
    gateway: Manifest = {
        "apiVersion": "gateway.networking.k8s.io/v1",
        "kind": "Gateway",
        "metadata": {"name": "public", "namespace": NAMESPACE},
        "spec": {
            "gatewayClassName": "cloud-l7",
            "listeners": [
                {
                    "name": "https",
                    "protocol": "HTTPS",
                    "port": 443,
                    "hostname": HOST,
                    "tls": {"certificateRefs": [{"name": "asktutor-tls"}]},
                }
            ],
        },
    }
    route: Manifest = {
        "apiVersion": "gateway.networking.k8s.io/v1",
        "kind": "HTTPRoute",
        "metadata": {"name": "asktutor", "namespace": NAMESPACE},
        "spec": {
            "parentRefs": [{"name": "public"}],
            "hostnames": [HOST],
            "rules": [
                {
                    "matches": [{"path": {"type": "PathPrefix", "value": "/"}}],
                    "backendRefs": [{"name": "gateway", "port": 80}],
                }
            ],
        },
    }
    return [gateway, route]


def render_all(config: LabConfig) -> list[Manifest]:
    docs: list[Manifest] = [
        {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": NAMESPACE}}
    ]
    for app in config.apps:
        docs += [deployment(app), service(app), pdb(app), hpa(config, app)]
    return docs + gateway_and_route()


# ----- a tiny YAML writer ---------------------------------------------------
PLAIN = re.compile(r"[A-Za-z][A-Za-z0-9_./-]*(:[A-Za-z0-9_.-]+)?")
RESERVED = {"true", "false", "yes", "no", "on", "off", "null", "y", "n", "~"}


def scalar(value: object) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return json.dumps(value)
    text = str(value)
    if PLAIN.fullmatch(text) and text.lower() not in RESERVED:
        return text
    return json.dumps(text)


def to_yaml(value: object, indent: int = 0) -> str:
    pad = " " * indent
    if isinstance(value, dict):
        if not value:
            return pad + "{}\n"
        out = []
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                out.append(f"{pad}{scalar(key)}:\n{to_yaml(item, indent + 2)}")
            else:
                inline = "{}" if item == {} else "[]" if item == [] else scalar(item)
                out.append(f"{pad}{scalar(key)}: {inline}\n")
        return "".join(out)
    if isinstance(value, list):
        if not value:
            return pad + "[]\n"
        out = []
        for item in value:
            if isinstance(item, (dict, list)) and item:
                body = to_yaml(item, indent + 2)
                out.append(f"{pad}- {body[indent + 2 :]}")
            else:
                out.append(f"{pad}- {scalar(item)}\n")
        return "".join(out)
    return pad + scalar(value) + "\n"


def render_text(config: LabConfig) -> str:
    header = (
        "# Rendered by `python -m labs.week_38.demo render` from cluster.toml.\n"
        "# Do not edit by hand. Harbourlight Tutors and AskTutor are fictional.\n"
    )
    return header + "".join("---\n" + to_yaml(doc) for doc in render_all(config))
