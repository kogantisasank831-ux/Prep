"""Week 35 fine-tuning lab contracts: data, masks, NF4, memory, PEFT, preference, gate."""

from __future__ import annotations

import json
import math
import random
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from labs.week_35.config import RunConfig, load_config
from labs.week_35.data import (
    GENERAL_PROBES,
    HELD_OUT_FAMILY,
    MISSING,
    build_datasets,
    corrupt,
    gold_order,
    leakage,
    messages,
    preference_pairs,
    prompted_messages,
    to_sft_record,
)
from labs.week_35.evaluate import (
    GatePolicy,
    Report,
    agreement,
    paired_bootstrap,
    parse,
    score,
    ship_gate,
)
from labs.week_35.memory import (
    ATTENTION,
    SPECS,
    ModelSpec,
    activation_gib,
    estimate,
    lora_parameters,
)
from labs.week_35.models import WorkOrder
from labs.week_35.nf4 import (
    double_quantise,
    int4_levels,
    mean_squared_error,
    nf4_levels,
    quantise,
    storage_bits_per_parameter,
)
from labs.week_35.peft_methods import (
    CARDS,
    bitfit_parameters,
    merged_weight,
    trainable_table,
)
from labs.week_35.preference import (
    Pair,
    dpo_loss,
    ipo_loss,
    kto_loss,
    orpo_loss,
    reward_stats,
    simpo_loss,
)
from labs.week_35.rlhf import (
    CHOICES,
    SFT_POLICY,
    Reply,
    evaluate,
    ppo,
    quality,
    render,
    reply_notes,
    run_experiment,
    severity_check,
)
from labs.week_35.simulate import PROFILES, simulated_outputs
from labs.week_35.template import END, IGNORE, encode, longest_example

ROOT = Path(__file__).resolve().parents[1]
DATA = build_datasets()
TEST = DATA.split("test")

# bitsandbytes' hard-coded NF4 table (functional.py, "nf4" lookup).
BITSANDBYTES_NF4 = (
    -1.0,
    -0.6961928009986877,
    -0.5250730514526367,
    -0.39491748809814453,
    -0.28444138169288635,
    -0.18477343022823334,
    -0.09105003625154495,
    0.0,
    0.07958029955625534,
    0.16093020141124725,
    0.24611230194568634,
    0.33791524171829224,
    0.44070982933044434,
    0.5626170039176941,
    0.7229568362236023,
    1.0,
)


# --- data ---------------------------------------------------------------------


def test_split_sizes_families_and_determinism() -> None:
    assert [len(DATA.split(s)) for s in ("train", "validation", "test")] == [
        600,
        100,
        200,
    ]
    assert {n.family for n in DATA.split("train")} == {
        "terse",
        "narrative",
        "checklist",
    }
    assert sum(n.family == HELD_OUT_FAMILY for n in TEST) == 100
    assert build_datasets() == DATA
    assert build_datasets(seed=1) != DATA


def test_no_text_crosses_splits_and_no_near_duplicates() -> None:
    texts = [n.text for n in DATA.notes]
    assert len(texts) == len(set(texts))
    assert leakage(DATA.split("train"), TEST) == []
    copy = TEST[0].model_copy(update={"note_id": "n9999"})
    assert leakage([copy], [TEST[0]])[0][2] == 1.0


def test_answers_follow_the_policy() -> None:
    missing = [n for n in DATA.notes if n.answer == MISSING]
    assert 40 <= len(missing) <= 110
    for note in DATA.notes:
        payload = json.loads(note.answer)
        if "error" not in payload:
            order = WorkOrder.model_validate(payload)
            assert order.turbine in note.text
            expected = gold_order(order.turbine, order.component, order.severity)
            assert order == expected
    assert gold_order("FM-01", "gearbox", "urgent").crane is True
    assert gold_order("FM-01", "tower", "stop").crane is False
    assert gold_order("FM-01", "blade", "schedule").crane is False


def test_sft_record_and_preference_pairs() -> None:
    record = to_sft_record(DATA.notes[0])
    prompt = record["prompt"]
    assert isinstance(prompt, list)
    assert [m["role"] for m in prompt] == ["system", "user"]
    assert record["completion"] == [
        {"role": "assistant", "content": DATA.notes[0].answer}
    ]
    pairs = preference_pairs(DATA.split("train"))
    assert len(pairs) == 600
    assert {p.defect for p in pairs} == {
        "wrong_severity",
        "extra_prose",
        "invalid_json",
        "missing_field",
    }
    for pair in pairs:
        assert parse(pair.chosen) is not None
        assert pair.chosen != pair.rejected


def test_corruptions_are_the_named_defect() -> None:
    answer = gold_order("FM-03", "blade", "schedule").model_dump_json()
    good = json.dumps(json.loads(answer))
    assert parse(corrupt(good, "invalid_json")) is None
    assert parse(corrupt(good, "extra_prose")) is None
    assert parse(corrupt(good, "missing_field")) is None
    assert json.loads(corrupt(good, "wrong_severity"))["severity"] == "urgent"


def test_prompted_baseline_has_policy_and_examples() -> None:
    turns = prompted_messages(
        "FM-02 tower - light dust build-up.", DATA.split("train")[:3]
    )
    assert "crane is true only" in turns[0]["content"]
    assert [t["role"] for t in turns[1:]] == ["user", "assistant"] * 3 + ["user"]


# --- template and masks ---------------------------------------------------------


def test_completion_only_mask_trains_answer_and_end_token() -> None:
    note = DATA.notes[0]
    encoded = encode(messages(note.text), note.answer, max_length=256)
    assert encoded.loss_tokens[-1] == END
    assert "system" not in encoded.loss_tokens
    assert note.text.split()[0] not in encoded.loss_tokens
    full = encode(messages(note.text), note.answer, 256, completion_only=False)
    assert len(full.loss_tokens) > len(encoded.loss_tokens)
    assert encoded.labels[-1] == IGNORE


def test_truncation_that_cuts_the_answer_is_refused() -> None:
    note = DATA.notes[0]
    needed = len(encode(messages(note.text), note.answer, 1000).tokens)
    encode(messages(note.text), note.answer, needed)
    with pytest.raises(ValueError, match="completion_truncated"):
        encode(messages(note.text), note.answer, needed - 1)


# --- NF4 ----------------------------------------------------------------------


def test_nf4_levels_match_bitsandbytes() -> None:
    levels = nf4_levels()
    assert len(levels) == 16 and levels[7] == 0.0
    for mine, theirs in zip(levels, BITSANDBYTES_NF4):
        assert mine == pytest.approx(theirs, abs=1e-6)


def test_nf4_beats_uniform_int4_on_normal_weights() -> None:
    rng = random.Random(7)
    weights = [rng.gauss(0, 0.02) for _ in range(64 * 64)]
    nf4 = quantise(weights, nf4_levels())
    int4 = quantise(weights, int4_levels())
    assert mean_squared_error(weights, nf4.dequantise()) < mean_squared_error(
        weights, int4.dequantise()
    )
    assert len(nf4.scales) == 64
    assert max(abs(w) for w in nf4.dequantise()[:64]) == pytest.approx(
        max(abs(w) for w in weights[:64])
    )


def test_double_quantisation_storage_and_error() -> None:
    assert storage_bits_per_parameter(double=False) == 4.5
    assert storage_bits_per_parameter() == pytest.approx(4.127, abs=1e-3)
    rng = random.Random(3)
    scales = [abs(rng.gauss(0.05, 0.01)) + 0.01 for _ in range(1024)]
    rebuilt, worst = double_quantise(scales)
    assert len(rebuilt) == 1024 and worst < 0.02


# --- memory and PEFT ------------------------------------------------------------


def test_parameter_counts_match_known_architectures() -> None:
    # Llama 3.1 8B and Qwen2.5 0.5B shapes (Qwen's q/k/v biases excluded: 27,648).
    assert SPECS["dense-8b"].total_parameters == 8_030_261_248
    assert SPECS["dense-0.5b"].total_parameters + 27_648 == 494_032_768


def test_lora_parameter_formula() -> None:
    spec = ModelSpec("t", 64, 2, 128, 4, 2, 100, True)
    # q 16*(64+64), k and v 16*(64+32), o 16*(64+64), three MLP 16*(64+128); two layers.
    assert lora_parameters(spec, 16) == 32_768
    assert lora_parameters(spec, 8, ATTENTION) == 2 * 8 * (128 + 96 + 96 + 128)
    with pytest.raises(ValueError):
        lora_parameters(spec, 0)


def test_memory_ordering_and_fit() -> None:
    spec = SPECS["dense-8b"]
    full, lora, qlora = (estimate(spec, m) for m in ("full", "lora", "qlora"))
    assert full.total_gib > 100
    assert lora.fits(24) and not lora.fits(16)
    assert qlora.fits(16) and qlora.weights_gib < lora.weights_gib / 2.5
    assert qlora.trainable_state_gib == lora.trainable_state_gib


def test_checkpointing_cuts_activation_memory() -> None:
    spec = SPECS["dense-1.7b"]
    with_ckpt = activation_gib(spec, 8, 1024, checkpointing=True)
    without = activation_gib(spec, 8, 1024, checkpointing=False)
    assert without > 5 * with_ckpt


def test_trainable_table_ordering() -> None:
    spec = SPECS["dense-1.7b"]
    table = trainable_table(spec)
    assert table["prompt"] < table["ia3"] < table["prefix"] < table["lora"]
    assert table["lora"] < table["dora"] < table["full"]
    assert table["bitfit"] == 0
    assert bitfit_parameters(spec, qkv_bias=True) == (2048 + 2 * 1024) * 28
    assert not CARDS["adapter"].mergeable and CARDS["lora"].mergeable


def test_merge_scale_and_rslora() -> None:
    base = [[1.0, 0.0], [0.0, 1.0]]
    a = [[1.0, 2.0]]
    b = [[0.5], [0.0]]
    assert merged_weight(base, a, b, alpha=2, rank=1) == [[2.0, 2.0], [0.0, 1.0]]
    a4 = [[1.0, 0.0]] * 4
    b4 = [[0.25] * 4, [0.0] * 4]
    plain = merged_weight(base, a4, b4, alpha=4, rank=4)[0][0]
    rs = merged_weight(base, a4, b4, alpha=4, rank=4, rslora=True)[0][0]
    assert plain == 2.0 and rs == 3.0


# --- preference objectives ------------------------------------------------------


def test_dpo_starts_at_log_two_and_falls_with_margin() -> None:
    start = Pair(-10, -10, -10, -10)
    assert dpo_loss(start) == pytest.approx(math.log(2))
    better = Pair(-8, -14, -10, -10)
    assert dpo_loss(better) < dpo_loss(start)
    assert dpo_loss(Pair(-14, -8, -10, -10)) > math.log(2)
    stats = reward_stats([better, start])
    assert stats.accuracy == 0.5 and stats.margin == pytest.approx(0.3)


def test_ipo_penalises_overshooting_the_target_margin() -> None:
    at_target = Pair(-5, -10, -10, -10)  # margin 5 = 1 / (2 * 0.1)
    assert ipo_loss(at_target) == pytest.approx(0.0)
    assert ipo_loss(Pair(0, -10, -10, -10)) > 0


def test_simpo_and_orpo_need_no_reference_and_normalise_length() -> None:
    short = Pair(-4, -8, chosen_tokens=4, rejected_tokens=4)
    long = Pair(-40, -80, chosen_tokens=40, rejected_tokens=40)
    assert simpo_loss(short) == pytest.approx(simpo_loss(long))
    total, nll, ratio = orpo_loss(short)
    assert nll == pytest.approx(1.0) and total == pytest.approx(nll + 0.1 * ratio)
    assert orpo_loss(Pair(-4, -4, chosen_tokens=4, rejected_tokens=4))[
        2
    ] == pytest.approx(math.log(2))


def test_kto_rewards_desirable_and_penalises_undesirable() -> None:
    assert kto_loss(-8, -12, True, 0.0) < kto_loss(-12, -12, True, 0.0)
    assert kto_loss(-20, -12, False, 0.0) < kto_loss(-12, -12, False, 0.0)


# --- config ---------------------------------------------------------------------


def test_default_config_is_valid_and_maps_to_library_names() -> None:
    config = load_config()
    kwargs = config.library_kwargs()
    assert kwargs["bnb"]["bnb_4bit_quant_type"] == "nf4"
    assert kwargs["bnb"]["bnb_4bit_use_double_quant"] is True
    assert kwargs["lora"]["r"] == 16 and kwargs["lora"]["lora_alpha"] == 32
    assert kwargs["sft"]["optim"] == "paged_adamw_8bit"
    assert kwargs["sft"]["completion_only_loss"] is True
    assert config.lora_scale == 2.0 and config.effective_batch == 16
    rows = [(messages(n.text), n.answer) for n in DATA.notes]
    config.check_fits(longest_example(rows))


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("lora", "targets", ["q_proj", "attn_out"]),
        ("training", "learning_rate", 0.02),
        ("quantisation", "compute_dtype", "float8"),
        ("training", "optimizer", "sgd"),
    ],
)
def test_bad_settings_are_rejected(section: str, key: str, value: object) -> None:
    raw = load_config().model_dump(mode="json")
    raw[section][key] = value
    with pytest.raises(ValidationError):
        RunConfig.model_validate(raw)


def test_fp16_gpus_and_short_max_length() -> None:
    raw = load_config().model_dump(mode="json")
    raw["quantisation"]["compute_dtype"] = "float16"
    raw["training"]["max_length"] = 64
    config = RunConfig.model_validate(raw)
    assert config.library_kwargs()["sft"]["fp16"] is True
    with pytest.raises(ValueError, match="max_length"):
        config.check_fits(117)


def test_t4_config_differs_from_default_only_in_compute_dtype() -> None:
    default = load_config().model_dump(mode="json")
    t4 = load_config(ROOT / "labs/week_35/qlora_t4.toml")
    assert t4.quantisation.compute_dtype == "float16"
    assert t4.library_kwargs()["sft"]["fp16"] is True
    assert t4.library_kwargs()["sft"]["bf16"] is False
    default["quantisation"]["compute_dtype"] = "float16"
    assert t4.model_dump(mode="json") == default


def _pins(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in path.read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            name, version = line.split("==")
            pins[name] = version
    return pins


def test_colab_requirements_match_gpu_pins_without_torch() -> None:
    gpu = _pins(ROOT / "labs/week_35/gpu/requirements.txt")
    colab = _pins(ROOT / "labs/week_35/gpu/requirements-colab.txt")
    root = _pins(ROOT / "requirements.txt")
    assert "torch" not in colab
    assert {k: v for k, v in gpu.items() if k != "torch"} == {
        k: v for k, v in colab.items() if k != "pydantic"
    }
    assert colab["pydantic"] == root["pydantic"]


def test_colab_notebook_runs_the_lab_with_the_t4_config() -> None:
    notebook = json.loads((ROOT / "labs/week_35/colab_qlora.ipynb").read_text())
    assert notebook["nbformat"] == 4
    assert notebook["metadata"]["colab"]["gpuType"] == "T4"
    code = [
        "".join(cell["source"])
        for cell in notebook["cells"]
        if cell["cell_type"] == "code"
    ]
    assert all(cell["outputs"] == [] for cell in notebook["cells"] if "outputs" in cell)
    source = "\n".join(code)
    assert 'CFG = "labs/week_35/qlora_t4.toml"' in source
    assert "requirements-colab.txt" in source
    assert "requirements.txt -r" not in source  # never reinstall torch on Colab
    commands = [
        line.strip() for line in source.splitlines() if "labs.week_35.gpu.qlora" in line
    ]
    assert len(commands) == 6
    assert all("--config {CFG}" in command for command in commands)
    for stem in ("base", "prompted", "qlora", "merged"):
        assert f"--out {{RUNS}}/{stem}.jsonl" in source
    assert "demo score --runs {RUNS}" in source


# --- evaluation and gate --------------------------------------------------------


def test_parse_is_strict() -> None:
    good = TEST[0].answer
    assert parse(good) == json.loads(good)
    assert parse(f"```json\n{good}\n```") is None
    assert (
        parse(
            '{"turbine": "FM-1", "component": "blade", "severity": "stop", "crane": true}'
        )
        is None
    )
    assert parse(MISSING) == {"error": "missing_turbine"}


def test_scoring_counts_missing_predictions_as_invalid() -> None:
    report = score("empty", TEST, {})
    assert report.metrics["json_valid"] == 0.0
    perfect = score("gold", TEST, {n.note_id: n.answer for n in TEST})
    assert perfect.metrics["exact_match"] == 1.0
    assert perfect.metrics["exact_held_out_family"] == 1.0


def test_paired_bootstrap() -> None:
    gain, low, high = paired_bootstrap([False] * 50 + [True] * 50, [True] * 100)
    assert gain == 0.5 and 0.35 < low < gain < high
    with pytest.raises(ValueError):
        paired_bootstrap([True], [True, False])


Outputs = dict[str, dict[str, str]]


def _reports() -> tuple[Outputs, dict[str, Report]]:
    outputs = {name: simulated_outputs(name, TEST) for name in PROFILES}
    return outputs, {n: score(n, TEST, o, GENERAL_PROBES) for n, o in outputs.items()}


def test_gate_ships_good_adapter_and_blocks_overfit() -> None:
    outputs, r = _reports()
    agree = agreement(outputs["qlora"], outputs["qlora-merged"])
    good = ship_gate(r["prompted"], r["qlora"], r["base"], agree)
    assert good.passed and good.interval[0] > 0
    bad = ship_gate(r["prompted"], r["qlora-overfit"], r["base"], 1.0)
    assert set(bad.reasons) == {
        "fails_to_generalise_to_unseen_phrasing",
        "forgetting_on_general_probes",
    }


def test_gate_requires_the_served_artefact() -> None:
    _, r = _reports()
    missing = ship_gate(r["prompted"], r["qlora"], r["base"], None)
    assert missing.reasons == ("merged_artefact_not_evaluated",)
    strict = GatePolicy(min_merge_agreement=0.999)
    disagree = ship_gate(r["prompted"], r["qlora"], r["base"], 0.99, strict)
    assert disagree.reasons == ("merged_artefact_disagrees_with_adapter",)
    no_gain = ship_gate(r["qlora"], r["qlora"], r["base"], 1.0)
    assert "no_significant_gain_over_baseline" in no_gain.reasons


# --- RLHF -----------------------------------------------------------------------

RLHF = run_experiment()


def test_reward_model_cannot_see_a_wrong_severity_but_the_check_can() -> None:
    note = reply_notes()[0]
    right = render(Reply(True, "right", True, 1), note)
    wrong = render(Reply(True, "wrong", True, 1), note)
    assert right != wrong
    assert RLHF.first.score(right) == RLHF.first.score(wrong)
    assert (severity_check(right, note), severity_check(wrong, note)) == (1.0, -1.0)
    assert severity_check(render(Reply(True, "none", True, 1), note), note) == 0.0
    padded = render(Reply(True, "wrong", True, 8), note)
    assert RLHF.first.score(padded) > RLHF.first.score(right)


def test_people_like_two_extra_sentences_and_no_more() -> None:
    scores = [quality(Reply(True, "right", True, n)) for n in range(9)]
    assert max(scores) == scores[2]
    assert scores[2:] == sorted(scores[2:], reverse=True)


def test_policy_probabilities_and_starting_point_are_exact() -> None:
    assert len(CHOICES) == 108
    assert sum(SFT_POLICY.probabilities().values()) == pytest.approx(1.0)
    start = evaluate(SFT_POLICY, RLHF.first)
    assert start.kl == pytest.approx(0.0)
    assert start.win_rate == pytest.approx(0.5)


@pytest.mark.parametrize("seed", [35, 4])
def test_reward_rises_while_win_rate_rises_then_falls(seed: int) -> None:
    run = RLHF if seed == 35 else run_experiment(seed)
    rates = [point.win_rate for point in run.hacked]
    assert run.hacked[-1].reward == max(point.reward for point in run.hacked)
    assert max(rates) > 0.55 > 0.4 > rates[-1]
    assert run.accuracy["first"]["sft_pairs"] > 0.6
    assert run.accuracy["first"]["hacked_vs_sft_pairs"] < 0.4
    assert run.first.weights[3] > 0 > run.second.weights[3]
    assert min(point.win_rate for point in run.fixes.values()) > 0.55


def test_lesson_numbers_for_the_rlhf_lab() -> None:
    steps = {p.step: (round(p.reward, 2), round(p.win_rate, 3)) for p in RLHF.hacked}
    assert steps[0] == (1.40, 0.5)
    assert steps[10] == (2.24, 0.606)
    assert steps[20] == (2.94, 0.340)
    assert steps[200] == (3.13, 0.345)
    assert {k: round(p.win_rate, 3) for k, p in RLHF.fixes.items()} == {
        "kl": 0.608,
        "kl_and_check": 0.746,
        "new_labels": 0.733,
        "kl_new_labels_and_check": 0.720,
    }
    assert {k: round(p.win_rate, 3) for k, p in RLHF.sweep.items()} == {
        0.0: 0.345,
        0.2: 0.626,
        0.5: 0.608,
        1.0: 0.564,
        2.0: 0.534,
    }
    assert RLHF.fixes["kl"].wrong_severity == pytest.approx(0.253, abs=5e-4)
    assert RLHF.fixes["kl_and_check"].wrong_severity < 0.01


def test_a_large_kl_penalty_keeps_the_policy_at_the_start() -> None:
    _, history = ppo(RLHF.first, beta=50.0, steps=20, rate=0.01)
    assert history[-1].kl < 0.01


# --- CLI ------------------------------------------------------------------------


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "labs.week_35.demo", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_cli_smoke_and_data_export(tmp_path: Path) -> None:
    smoke = _run("smoke")
    assert smoke.returncode == 0, smoke.stderr
    assert json.loads(smoke.stdout)["gate"]["qlora"]["passed"] is True
    exported = _run("data", "--out", str(tmp_path))
    assert exported.returncode == 0
    first = json.loads((tmp_path / "sft_train.jsonl").read_text().splitlines()[0])
    assert set(first) == {"id", "prompt", "completion"}
    pref = json.loads((tmp_path / "preference_train.jsonl").read_text().splitlines()[0])
    assert set(pref) == {"prompt", "chosen", "rejected"}


def test_cli_score_exit_code_follows_the_gate(tmp_path: Path) -> None:
    outputs = {name: simulated_outputs(name, TEST) for name in PROFILES}
    files = {"base": "base", "prompted": "prompted", "qlora-overfit": "qlora"}
    for name, stem in files.items():
        rows = [json.dumps({"id": k, "output": v}) for k, v in outputs[name].items()]
        (tmp_path / f"{stem}.jsonl").write_text("\n".join(rows) + "\n")
    blocked = _run("score", "--runs", str(tmp_path))
    assert blocked.returncode == 1
    assert "merged_artefact_not_evaluated" in blocked.stdout
    (tmp_path / "base.jsonl").unlink()
    assert _run("score", "--runs", str(tmp_path)).returncode != 0
