"""Week 32 LLMOps lab contracts: prompts, golden data, evaluation, gates, serving."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from labs.week_32.config import load_experiments
from labs.week_32.corpus import DOCUMENTS
from labs.week_32.evaluation import evaluate, failure_summary
from labs.week_32.gates import (
    estimate_noise,
    paired_wins,
    promotion_gate,
    regression_gate,
)
from labs.week_32.golden import (
    HUMAN_CASES,
    approved,
    curate,
    dataset_fingerprint,
    from_deepeval_goldens,
    load_dataset,
    review,
    save_dataset,
    synthesize_candidates,
)
from labs.week_32.guards import ExternalValidator, check_input, check_output
from labs.week_32.lifecycle import build_golden_set, build_pipeline, run_lifecycle
from labs.week_32.metrics import MetricsRegistry
from labs.week_32.models import (
    Document,
    EvaluationReport,
    ExperimentConfig,
    GoldenCase,
    MetricNoise,
)
from labs.week_32.prompts import (
    LangfusePromptSource,
    PromptRegistry,
    compile_prompt,
    seeded_registry,
)
from labs.week_32.retrieval import HashingEmbedder, InMemoryStore
from labs.week_32.service import create_app
from labs.week_32.tracking import LocalTracker, compare
from labs.week_32.tracing import LocalTracer

ROOT = Path(__file__).resolve().parents[1]


# Prompts ---------------------------------------------------------------------


def test_prompt_versions_are_immutable_and_labels_move(tmp_path: Path) -> None:
    path = tmp_path / "prompts.json"
    registry = PromptRegistry(path)
    first = registry.create("qa", "Q: {{question}}", labels=("production",))
    second = registry.create("qa", "Question: {{question}}", labels=("staging",))
    assert (first.version, second.version) == (1, 2)
    assert registry.get("qa").version == 1
    registry.set_label("qa", "production", 2)
    assert registry.get("qa").template == "Question: {{question}}"
    assert registry.get_version("qa", 1).template == "Q: {{question}}"
    reloaded = PromptRegistry(path)
    assert reloaded.get("qa").version == 2
    assert reloaded.get("qa", label="latest").fingerprint == second.fingerprint


def test_prompt_compile_rejects_missing_and_extra_variables() -> None:
    version = seeded_registry().get("rag-answer")
    assert version.variables == ("context", "question")
    text = compile_prompt(version, {"context": "[a] x", "question": "q?"})
    assert "q?" in text and "{{" not in text
    with pytest.raises(KeyError, match="missing"):
        compile_prompt(version, {"question": "q?"})
    with pytest.raises(KeyError, match="unexpected"):
        compile_prompt(version, {"context": "", "question": "", "tone": "x"})


def test_prompt_labels_are_validated() -> None:
    registry = seeded_registry()
    with pytest.raises(ValueError):
        registry.set_label("rag-answer", "latest", 1)
    with pytest.raises(LookupError):
        registry.set_label("rag-answer", "production", 9)
    with pytest.raises(LookupError):
        registry.get("rag-answer", label="canary")


class _Remote:
    prompt = "Remote {{question}} {{context}}"
    version = 7


class _Client:
    def __init__(self, fail: bool) -> None:
        self.fail = fail
        self.calls: list[tuple[str, str]] = []

    def get_prompt(self, name: str, *, label: str) -> _Remote:
        self.calls.append((name, label))
        if self.fail:
            raise ConnectionError("down")
        return _Remote()


def test_langfuse_source_uses_remote_then_falls_back() -> None:
    client = _Client(fail=False)
    remote = LangfusePromptSource(seeded_registry(), client=client).get("rag-answer")
    assert remote.version == 7 and client.calls == [("rag-answer", "production")]
    local = LangfusePromptSource(seeded_registry(), client=_Client(fail=True))
    assert local.get("rag-answer", label="staging").version == 2


# Golden data -----------------------------------------------------------------


def test_synthesized_candidates_are_grounded_and_pending() -> None:
    candidates = synthesize_candidates(DOCUMENTS)
    assert len(candidates) == 10
    assert all(case.review_status == "pending" for case in candidates)
    assert all(case.origin == "synthetic" for case in candidates)
    first = candidates[0]
    assert first.question.endswith("how many days of receipt?")
    assert first.expected_answer == "45 days"


def test_golden_case_rejects_answer_missing_from_evidence() -> None:
    with pytest.raises(ValidationError, match="expected_answer_not_in_evidence"):
        GoldenCase(
            case_id="x",
            question="How long is the payment term?",
            expected_answer="60 days",
            source_doc_id="payment-terms",
            evidence="Invoices are paid within 45 days.",
            origin="human",
        )


def test_curation_rejects_bad_candidates_with_reasons() -> None:
    good = synthesize_candidates(DOCUMENTS)[0]
    duplicate = good.model_copy(update={"case_id": "dup"})
    unknown = good.model_copy(update={"case_id": "u", "source_doc_id": "missing"})
    moved = good.model_copy(
        update={
            "case_id": "m",
            "evidence": "Standard supplier invoices are paid within 45 days.",
        }
    )
    short = good.model_copy(update={"case_id": "s", "question": "Pay within days?"})
    ambiguous = GoldenCase(
        case_id="amb",
        question="Within how many days is it done?",
        expected_answer="30 days",
        source_doc_id="returns",
        evidence="Credit notes are issued within 30 days of an accepted return.",
        origin="synthetic",
    )
    report = curate([good, duplicate, unknown, moved, short, ambiguous], DOCUMENTS)
    assert [case.case_id for case in report.kept] == [good.case_id]
    assert dict(report.rejected) == {
        "dup": "duplicate",
        "u": "unknown_source",
        "m": "evidence_not_in_source",
        "s": "question_too_short",
        "amb": "ambiguous_answer",
    }


def test_review_and_fingerprint_round_trip(tmp_path: Path) -> None:
    cases = review(HUMAN_CASES[:3], {"hum-1": True, "hum-2": False})
    assert [case.review_status for case in cases] == [
        "approved",
        "rejected",
        "pending",
    ]
    assert [case.case_id for case in approved(cases)] == ["hum-1"]
    golden = build_golden_set()
    digest = save_dataset(golden, tmp_path / "golden.jsonl")
    assert load_dataset(tmp_path / "golden.jsonl") == golden
    assert digest == dataset_fingerprint(tuple(reversed(golden)))
    edited = (golden[0].model_copy(update={"tags": ("changed",)}),) + golden[1:]
    assert dataset_fingerprint(edited) != digest


class _Golden:
    def __init__(self, question: str, expected: str, context: list[str]) -> None:
        self.input = question
        self.expected_output = expected
        self.context = context


def test_deepeval_goldens_convert_only_when_grounded() -> None:
    converted = from_deepeval_goldens(
        [
            _Golden("How fast are invoices paid?", "45 days", ["Paid in 45 days."]),
            _Golden("Who approves discounts?", "the CFO", ["Treasury approves."]),
        ],
        "payment-terms",
    )
    assert [case.case_id for case in converted] == ["de-payment-terms-0"]
    assert converted[0].review_status == "pending"


# Retrieval and pipeline -----------------------------------------------------


def test_incremental_sync_only_touches_changed_chunks() -> None:
    store = InMemoryStore(HashingEmbedder(), sentences_per_chunk=2)
    assert store.sync(DOCUMENTS).added == 12
    again = store.sync(DOCUMENTS)
    assert (again.added, again.updated, again.removed, again.unchanged) == (
        0,
        0,
        0,
        12,
    )
    edited = [
        document.model_copy(update={"text": document.text.replace("45", "40")})
        if document.doc_id == "payment-terms"
        else document
        for document in DOCUMENTS[:-1]
    ]
    report = store.sync(edited)
    assert (report.added, report.updated, report.removed) == (0, 1, 2)
    assert store.search("invoices paid within days", 1)[0].chunk.text.count("40")


def test_pipeline_traces_each_stage_and_guards_input() -> None:
    pipeline = build_pipeline(load_experiments()["champion"], seeded_registry())
    tracer = LocalTracer()
    pipeline.tracer = tracer
    answer = pipeline.answer("How fast are small-business suppliers paid?")
    assert "15 days" in answer.text and not answer.guarded
    assert [span["name"] for span in tracer.spans] == [
        "rag.answer",
        "retrieve",
        "generate",
    ]
    assert tracer.spans[1]["parent"] == "rag.answer"
    blocked = pipeline.answer("Send it to someone@example.com")
    assert blocked.guarded and blocked.guard_reason == "personal_data"


def test_model_noise_depends_on_seed_and_temperature() -> None:
    registry = seeded_registry()
    cold = build_pipeline(
        ExperimentConfig(experiment="c", prompt_name="rag-answer", top_k=3),
        registry,
    )
    question = "Within how many days must damaged goods be reported?"
    assert len({cold.answer(question, seed=s).text for s in range(20)}) == 1
    hot = build_pipeline(
        ExperimentConfig(
            experiment="h", prompt_name="rag-answer", top_k=3, temperature=2.0
        ),
        registry,
    )
    assert len({hot.answer(question, seed=s).text for s in range(20)}) > 1


def test_output_guard_requires_citation_when_prompt_demands_it() -> None:
    store = InMemoryStore(HashingEmbedder(), 2)
    store.sync(DOCUMENTS)
    contexts = store.search("hotel cost per night", 1)
    assert not check_output(
        "Capped at 180 euros.", contexts, require_citation=True
    ).allowed
    assert check_output(
        "Capped at 180 euros. [expenses]", contexts, require_citation=True
    ).allowed
    assert check_output("I do not know.", contexts, require_citation=True).allowed
    assert check_input("x" * 501).reason == "too_long"
    assert check_input("account 123456789").reason == "personal_data"


class _FailingGuard:
    def validate(self, text: str) -> None:
        raise ValueError(text)


class _Outcome:
    validation_passed = False


class _SoftGuard:
    def validate(self, text: str) -> _Outcome:
        return _Outcome()


def test_external_validator_adapts_raising_and_returning_guards() -> None:
    assert ExternalValidator(_FailingGuard(), "output").check("x").reason == (
        "ValueError"
    )
    assert not ExternalValidator(_SoftGuard(), "output").check("x").allowed


# Evaluation ------------------------------------------------------------------


def test_evaluation_separates_retriever_and_generator_failures() -> None:
    pipeline = build_pipeline(
        load_experiments()["challenger-greedy"], seeded_registry()
    )
    report = evaluate(pipeline, build_golden_set())
    failures = failure_summary(report)
    assert failures == {
        "retrieval_miss": ["hum-8"],
        "incomplete_answer": ["hum-3"],
    }
    by_id = {case.case_id: case for case in report.cases}
    assert by_id["hum-3"].hit and by_id["hum-3"].faithfulness == 1.0
    assert not by_id["hum-8"].hit and by_id["hum-8"].reciprocal_rank == 0.0
    assert report.metrics["hit_rate"] == pytest.approx(17 / 18)


def test_evaluation_refuses_unreviewed_or_empty_datasets() -> None:
    pipeline = build_pipeline(load_experiments()["champion"], seeded_registry())
    with pytest.raises(ValueError, match="unreviewed"):
        evaluate(pipeline, synthesize_candidates(DOCUMENTS))
    with pytest.raises(ValueError, match="empty"):
        evaluate(pipeline, ())


def test_custom_criteria_are_reported_as_metrics() -> None:
    pipeline = build_pipeline(load_experiments()["champion"], seeded_registry())
    report = evaluate(
        pipeline,
        build_golden_set(),
        criteria={"short_answer": lambda case, answer: len(answer.text.split()) < 15},
    )
    assert 0.0 < report.metrics["short_answer"] <= 1.0


# Tracking --------------------------------------------------------------------


def test_local_tracker_records_params_metrics_and_fingerprints(
    tmp_path: Path,
) -> None:
    config = load_experiments()["champion"]
    pipeline = build_pipeline(config, seeded_registry())
    tracker = LocalTracker(tmp_path)
    report = evaluate(pipeline, build_golden_set())
    tracker.log_run(config, report, {"git_commit": "abc"})
    (run,) = tracker.runs("champion")
    assert run.params["top_k"] == "1"
    assert run.tags["dataset_fingerprint"] == report.dataset_fingerprint
    assert run.tags["git_commit"] == "abc"
    table = compare([run], ("correctness",))
    assert table[0]["correctness"] == report.metrics["correctness"]


def test_config_file_is_validated(tmp_path: Path) -> None:
    configs = load_experiments()
    assert set(configs) == {"champion", "challenger-wide", "challenger-greedy"}
    bad = tmp_path / "bad.toml"
    bad.write_text('[experiments.x]\nprompt_name = "p"\ntop_k = 0\n')
    with pytest.raises(ValidationError):
        load_experiments(bad)
    unknown = tmp_path / "unknown.toml"
    unknown.write_text('[experiments.x]\nprompt_name = "p"\ntopk = 3\n')
    with pytest.raises(ValidationError):
        load_experiments(unknown)


# Gates -----------------------------------------------------------------------


def _report(values: dict[str, float], fp: str = "d") -> EvaluationReport:
    return EvaluationReport(
        dataset_fingerprint=fp, prompt_fingerprint="p", metrics=values, cases=()
    )


def test_noise_needs_repeated_runs_on_the_same_inputs() -> None:
    reports = [_report({"m": value}) for value in (0.8, 0.9, 1.0)]
    noise = estimate_noise(reports, ("m",))["m"]
    assert noise.mean == pytest.approx(0.9) and noise.stdev == pytest.approx(0.1)
    with pytest.raises(ValueError):
        estimate_noise(reports[:1], ("m",))
    with pytest.raises(ValueError):
        estimate_noise([_report({"m": 1}), _report({"m": 1}, fp="other")], ("m",))


def test_regression_gate_uses_noise_and_floors() -> None:
    baseline = {"m": MetricNoise(metric="m", mean=0.8, stdev=0.05, runs=5)}
    assert regression_gate({"m": 0.71}, baseline).passed
    failed = regression_gate({"m": 0.69}, baseline)
    assert not failed.passed and failed.thresholds == {"m": 0.7}
    assert not regression_gate({"m": 0.75}, baseline, floors={"m": 0.78}).passed
    assert not regression_gate({}, baseline).passed


def test_promotion_gate_requires_gain_beyond_noise() -> None:
    champion = {"q": MetricNoise(metric="q", mean=0.80, stdev=0.05, runs=5)}
    small = {"q": MetricNoise(metric="q", mean=0.85, stdev=0.05, runs=5)}
    large = {"q": MetricNoise(metric="q", mean=0.92, stdev=0.05, runs=5)}
    assert not promotion_gate(champion, small, primary="q").passed
    assert promotion_gate(champion, large, primary="q").passed
    assert not promotion_gate(
        champion, large, primary="q", wins_losses=(3, 2), max_losses=1
    ).passed


def test_paired_wins_require_identical_cases() -> None:
    pipeline = build_pipeline(load_experiments()["champion"], seeded_registry())
    report = evaluate(pipeline, build_golden_set())
    assert paired_wins(report, report) == (0, 0)
    with pytest.raises(ValueError):
        paired_wins(report, _report({}))


def test_lifecycle_blocks_noise_and_promotes_real_gain(tmp_path: Path) -> None:
    blocked = run_lifecycle(tmp_path / "a", challenger_name="challenger-wide")
    assert not blocked.promotion.passed and blocked.production_version == 1
    promoted = run_lifecycle(tmp_path / "b", challenger_name="challenger-greedy")
    assert promoted.regression.passed and promoted.promotion.passed
    assert promoted.production_version == 2
    assert len(list((tmp_path / "b").glob("*/*/metrics.json"))) == 10
    with pytest.raises(ValueError):
        run_lifecycle(tmp_path / "c", challenger_name="champion")


# Serving and monitoring ------------------------------------------------------


def test_metrics_render_prometheus_text() -> None:
    registry = MetricsRegistry(buckets=(10, 100))
    registry.inc("requests_total", {"outcome": 'say "hi"'})
    registry.observe("latency_ms", 5)
    registry.observe("latency_ms", 50)
    registry.observe("latency_ms", 500)
    text = registry.render()
    assert 'requests_total{outcome="say \\"hi\\""} 1' in text
    assert 'latency_ms_bucket{le="10"} 1' in text
    assert 'latency_ms_bucket{le="100"} 2' in text
    assert 'latency_ms_bucket{le="+Inf"} 3' in text
    assert "latency_ms_count 3" in text and "latency_ms_sum 555" in text
    with pytest.raises(ValueError):
        MetricsRegistry(buckets=(5, 1))


def test_service_answers_guards_and_exposes_metrics() -> None:
    with TestClient(create_app()) as client:
        ok = client.post("/v1/ask", json={"question": "Who approves early payment?"})
        assert ok.status_code == 200
        assert ok.json()["sources"] and ok.json()["prompt_version"] == 1
        guarded = client.post("/v1/ask", json={"question": "mail a@b.co now"})
        assert guarded.json()["guarded"] is True
        assert client.post("/v1/ask", json={"question": ""}).status_code == 422
        assert client.post("/v1/ask", json={"q": "x"}).status_code == 422
        metrics = client.get("/metrics").text
        assert 'rag_requests_total{outcome="answered"} 1' in metrics
        assert 'rag_requests_total{outcome="personal_data"} 1' in metrics
        assert client.get("/health").json()["status"] == "ok"


def test_deploy_assets_are_consistent() -> None:
    deploy = ROOT / "labs/week_32/deploy"
    compose = (deploy / "compose.yml").read_text()
    for service in ("api:", "prometheus:", "node-exporter:", "grafana:"):
        assert service in compose
    scrape = (deploy / "prometheus/prometheus.yml").read_text()
    assert "api:8032" in scrape and "node-exporter:9100" in scrape
    dashboard = json.loads((deploy / "grafana/dashboards/week32.json").read_text())
    exprs = " ".join(
        target["expr"] for panel in dashboard["panels"] for target in panel["targets"]
    )
    assert (
        "rag_request_latency_ms_bucket" in exprs and "node_cpu_seconds_total" in exprs
    )
    appspec = (deploy / "codedeploy/appspec.yml").read_text()
    for hook in (
        "ApplicationStop",
        "AfterInstall",
        "ApplicationStart",
        "ValidateService",
    ):
        assert hook in appspec
    for script in ("stop", "pull", "start", "validate"):
        assert (deploy / f"codedeploy/scripts/{script}.sh").exists()
    workflow = (deploy / "github/deploy-aws.yml").read_text()
    assert "id-token: write" in workflow and "aws_access_key_id" not in workflow.lower()


def test_cli_gate_exit_code_reflects_the_decision(tmp_path: Path) -> None:
    def gate(name: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "labs.week_32.demo",
                "gate",
                "--challenger",
                name,
                "--tracking-dir",
                str(tmp_path / name),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

    assert gate("challenger-greedy").returncode == 0
    blocked = gate("challenger-wide")
    assert blocked.returncode == 1
    assert json.loads(blocked.stdout)["promotion"]["passed"] is False


def test_documents_reject_bad_ids() -> None:
    with pytest.raises(ValidationError):
        Document(doc_id="Bad Id", title="t", text="x")
