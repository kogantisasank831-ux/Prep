"""Week 39 advanced RAG lab: graders, CRAG, Self-RAG, adaptive routing, evaluation."""

from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from labs.week_39 import demo
from labs.week_39.config import load_config
from labs.week_39.corpus import handbook, question, questions, web_pages
from labs.week_39.evaluate import (
    crag_sweep,
    evaluate,
    labelled_pairs,
    outcome,
    percentile,
    router_confusion,
    threshold_sweep,
)
from labs.week_39.pipelines import ABSTAIN, PIPELINES, Answer, Claim, RagLab, Trace
from labs.week_39.retriever import BM25
from labs.week_39.text import sentences, stem, terms, tokens


@pytest.fixture(scope="module")
def lab() -> RagLab:
    return RagLab()


# ----- data -----------------------------------------------------------------


def test_question_sets_are_consistent() -> None:
    passages = {p.id: p for p in (*handbook(), *web_pages())}
    tuning, heldout = questions("tuning"), questions("heldout")
    assert len(tuning) == 32 and len(heldout) == 10
    ids = [q.id for q in (*tuning, *heldout)]
    assert len(ids) == len(set(ids))
    assert not {q.question for q in tuning} & {q.question for q in heldout}
    for q in (*tuning, *heldout):
        assert all(g in passages for g in q.gold), q.id
        if q.kind != "none" and q.answer_terms:
            gold_text = " ".join(passages[g].text for g in q.gold).lower()
            assert all(t.lower() in gold_text for t in q.answer_terms), q.id
        if q.category == "unanswerable":
            assert not q.gold
    with pytest.raises(ValueError):
        questions("test")


def test_categories_cover_every_failure_mode() -> None:
    counts: dict[str, int] = {}
    for q in questions():
        counts[q.category] = counts.get(q.category, 0) + 1
    assert counts == {
        "no-retrieval": 4,
        "handbook": 17,
        "multi-hop": 4,
        "web": 4,
        "unanswerable": 3,
    }


def test_config_rejects_bad_bands_and_patterns() -> None:
    config = load_config()
    raw = config.model_dump()
    raw["crag"]["lower"], raw["crag"]["upper"] = 0.7, 0.4
    with pytest.raises(ValidationError):
        type(config).model_validate(raw)
    raw = config.model_dump()
    raw["router"]["multi_hop_pattern"] = r"\bferry to \w+"
    with pytest.raises(ValidationError):
        type(config).model_validate(raw)


# ----- text and retrieval -----------------------------------------------------


def test_stemming_is_consistent_and_keeps_money() -> None:
    assert stem("crossing") == stem("crosses") == stem("cross")
    assert stem("cancelled") == stem("cancel")
    assert "£9.50" in tokens("Adult single fares are £9.50")
    assert "that's" not in terms("that's everything")
    assert terms("my bicycle", {"bicycle": "bike"}) == ["bike"]
    assert sentences("Fares are £9.50 today. Children pay half.") == [
        "Fares are £9.50 today.",
        "Children pay half.",
    ]


def test_bm25_misses_synonyms_that_a_grader_understands(lab: RagLab) -> None:
    question_text = "Can I take my bicycle on the Orla ferry, and what does it cost?"
    plain = [h.passage.id for h in lab.bm25.search(question_text, 4)]
    assert "hb-bikes" not in plain
    expanded = lab.graders.expand(question_text)
    assert "bike" in expanded.split()
    assert lab.bm25.search(expanded, 4)[0].passage.id == "hb-bikes"
    with pytest.raises(ValueError):
        BM25([])


# ----- graders ---------------------------------------------------------------


def test_relevance_halves_passages_that_miss_the_focus(lab: RagLab) -> None:
    g = lab.graders
    q = "Is there Wi-Fi on the Orla ferry?"
    assert g.focus(q) == "wi-fi"
    cafe = next(p for p in handbook() if p.id == "hb-cafe")
    wifi = next(p for p in web_pages() if p.id == "nt-wifi")
    assert g.coverage(q, cafe.full_text) == pytest.approx(
        2 * g.relevance(q, cafe.full_text), abs=0.002
    )
    assert g.relevance(q, wifi.full_text) == 1.0
    assert g.focus("What is the name of the captain on the Orla ferry?") == "captain"


def test_support_needs_every_number(lab: RagLab) -> None:
    g = lab.graders
    evidence = (
        "Adult single fares are £9.50 on the Orla route and £6 on the Cove route."
    )
    assert (
        g.support("Adult single fares are £9.50 on the Orla route.", evidence) == "full"
    )
    assert (
        g.support("Adult single fares are £8.50 on the Orla route.", evidence)
        == "partial"
    )
    assert g.support("Students get 20 percent off.", evidence) == "none"
    assert g.support("anything", "") == "none"


def test_usefulness_and_rewrite(lab: RagLab) -> None:
    g = lab.graders
    q = "How much is parking at Port Ennis per day?"
    assert g.usefulness(q, "The Port Ennis car park costs £7 per day.") == 5
    assert g.usefulness(q, "Dogs must be on a lead.") == 1
    rewritten = g.rewrite(
        "Which pier do Orla sailings use at Skerrin Island during the harbour works?", 3
    )
    assert len(rewritten.split()) == 3
    assert "use" not in rewritten.split() and "pier" in rewritten.split()


# ----- pipelines --------------------------------------------------------------


def test_naive_rag_cites_passages_that_do_not_support_it(lab: RagLab) -> None:
    answer = lab.run("naive", question("q28"))
    assert answer.claims[0].text == "Bus 14 goes to the terminal."
    assert answer.sources == ["hb-routes"]
    assert lab.supported(answer.claims[0]) == "none"
    # and when the quote is real but answers another question, it is still wrong
    student = lab.run("naive", question("q31"))
    assert student.sources == ["hb-groups"] and "15 percent" in student.text


def test_crag_actions(lab: RagLab) -> None:
    assert lab.run("crag", question("q05")).action == "correct"
    pier = lab.run("crag", question("q26"))
    assert pier.action == "incorrect" and pier.sources == ["nt-north-pier"]
    web_step = next(s for s in pier.trace.steps if s.kind == "web")
    assert "nt-forum-pier" in web_step.detail.split("dropped untrusted")[1]
    festival = lab.run("crag", question("q29"))
    assert festival.action == "incorrect" and festival.sources == ["nt-festival"]
    assert lab.run("crag", question("q10")).action == "ambiguous"


def test_crag_alone_still_hallucinates_when_nothing_is_found(lab: RagLab) -> None:
    plain = lab.run("crag", question("q30"))
    assert plain.action == "incorrect" and not plain.abstained
    assert "Morven Hale" in plain.text and plain.sources == []
    checked = lab.run_crag(question("q30").question, final_check=True)
    assert checked.abstained and checked.text == ABSTAIN


def test_refinement_keeps_only_matching_strips(lab: RagLab) -> None:
    trace = Trace()
    passages = [p for p in handbook() if p.id in ("hb-fares", "hb-pets")]
    kept = lab.refine(
        "How much is an adult single fare on the Orla route?", passages, trace
    )
    assert {k.source for k in kept} == {"hb-fares"} and len(kept) == 2
    assert kept[0].text.startswith("Adult single fares")
    assert trace.steps[-1].calls == 6


def test_self_rag_skips_retrieval_for_small_talk(lab: RagLab) -> None:
    answer = lab.run("self-rag", question("q04"))
    assert answer.route == "none"
    assert [s.kind for s in answer.trace.steps] == ["classify", "generate"]
    assert answer.trace.model_calls() == 1


def test_self_rag_retries_with_a_rewrite(lab: RagLab) -> None:
    answer = lab.run("self-rag", question("q08"))
    assert answer.sources == ["hb-bikes"]
    assert [s.kind for s in answer.trace.steps].count("retrieve") == 2


def test_self_rag_abstains_instead_of_guessing(lab: RagLab) -> None:
    for qid in ("q30", "q31", "q32"):
        assert lab.run("self-rag", question(qid)).abstained, qid
    # and it has no web fallback, so fresh facts become abstentions too
    assert lab.run("self-rag", question("q28")).abstained


def test_self_rag_support_constraint_is_configurable() -> None:
    config = load_config()
    loose = config.model_copy(
        update={
            "self_rag": config.self_rag.model_copy(
                update={"min_usefulness": 1, "relevance": 0.0}
            )
        }
    )
    answer = RagLab(loose).run("self-rag", question("q31").question)
    assert not answer.abstained  # with no bars, an on-topic quote gets through


def test_router_matches_labels_in_sample_and_misses_one_held_out(lab: RagLab) -> None:
    tuning = router_confusion(lab, "tuning")
    assert all(tuning[k][k] == sum(tuning[k].values()) for k in tuning)
    heldout = router_confusion(lab, "heldout")
    assert heldout["single"]["none"] == 1  # the surfboard question
    assert lab.classify("How much does it cost to bring a surfboard?") == "none"


def test_multi_hop_resolves_the_bridge_first(lab: RagLab) -> None:
    answer = lab.run("adaptive", question("q22"))
    assert answer.route == "multi"
    assert answer.sources == ["hb-routes", "hb-tidepass"]
    assert "£52" in answer.text and "£64" not in answer.text
    rewrite = next(s for s in answer.trace.steps if s.kind == "rewrite")
    assert "the Cove route" in rewrite.detail
    single = lab.run("crag", question("q22"))
    assert "£52" not in single.text


def test_adaptive_uses_the_cheapest_route_that_works(lab: RagLab) -> None:
    small_talk = lab.run("adaptive", question("q01"))
    assert small_talk.trace.model_calls() == 1
    handbook_q = lab.run("adaptive", question("q05"))
    assert handbook_q.action == "correct"
    assert not any(s.kind == "web" for s in handbook_q.trace.steps)


# ----- evaluation -------------------------------------------------------------


def test_outcome_rules() -> None:
    q = question("q22")
    good = Answer(
        "x", [Claim("A Cove route Tidepass costs £52.", "hb-tidepass")], Trace()
    )
    both = Answer("x", [Claim("Cove £52, Orla £64.", "hb-tidepass")], Trace())
    none = Answer("x", [], Trace(), abstained=True)
    assert outcome(q, good) == "correct"
    assert outcome(q, both) == "wrong"
    assert outcome(q, none) == "abstained"
    assert outcome(question("q31"), none) == "correct"
    assert outcome(question("q31"), good) == "wrong"


def test_percentile_nearest_rank() -> None:
    assert percentile([5, 1, 3, 2, 4], 50) == 3
    assert percentile([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 95) == 10
    with pytest.raises(ValueError):
        percentile([], 50)


def test_headline_numbers(lab: RagLab) -> None:
    tuning = {r.pipeline: r for r in evaluate(lab, PIPELINES, "tuning")}
    counts = {
        name: (r.count("correct"), r.count("abstained"), r.count("wrong"))
        for name, r in tuning.items()
    }
    assert counts == {
        "closed-book": (4, 0, 28),
        "naive": (20, 0, 12),
        "crag": (24, 0, 8),
        "self-rag": (24, 5, 3),
        "adaptive": (32, 0, 0),
    }
    heldout = {r.pipeline: r for r in evaluate(lab, PIPELINES, "heldout")}
    assert (
        heldout["adaptive"].count("correct"),
        heldout["adaptive"].count("wrong"),
    ) == (9, 1)
    assert heldout["adaptive"].outcomes["h03"] == "wrong"
    costs = lab.config.costs
    naive, adaptive = tuning["naive"].summary(costs), tuning["adaptive"].summary(costs)
    assert naive["model_calls_mean"] == 1.0
    assert sum(tuning["adaptive"].latencies) > 2 * sum(tuning["naive"].latencies) - 1
    assert sum(tuning["adaptive"].tokens) > 2 * sum(tuning["naive"].tokens)
    assert adaptive["latency_ms_p95"] == 3595


def test_grader_calibration(lab: RagLab) -> None:
    pairs = labelled_pairs(lab)
    assert len(pairs) == 80 and sum(p.relevant for p in pairs) == 24
    rows = threshold_sweep(pairs, [0.1, 0.3, 0.5, 0.7])
    recalls = [r["recall"] for r in rows]
    precisions = [r["precision"] for r in rows]
    assert recalls == sorted(recalls, reverse=True)
    assert precisions == sorted(precisions)


def test_crag_band_sweep(lab: RagLab) -> None:
    rows = {
        (r["lower"], r["upper"]): r
        for r in crag_sweep(lab.config, [(0.3, 0.6), (0.0, 0.0)])
    }
    assert rows[(0.3, 0.6)]["wrong"] == 0
    assert rows[(0.0, 0.0)]["web_searches"] == 0
    assert rows[(0.0, 0.0)]["wrong"] == 6


def test_cli(capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main(["ask", "Is there Wi-Fi on the Orla ferry?"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert set(payload) == set(PIPELINES)
    assert "Wi-Fi" in str(payload["adaptive"]["answer"])
    assert demo.main(["trace", "q26", "--pipeline", "crag"]) == 0
    assert "North Pier" in capsys.readouterr().out
    assert demo.main(["smoke"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True


def test_support_checks_cannot_catch_a_bad_source() -> None:
    """With the forum allowlisted, the support check passes a false answer:
    the claim *is* supported, by an untrustworthy page."""
    config = load_config()
    sites = (*config.retrieval.allowed_sites, "islandchat.example")
    loose = config.model_copy(
        update={
            "retrieval": config.retrieval.model_copy(update={"allowed_sites": sites})
        }
    )
    lab = RagLab(loose)
    pier = lab.run("adaptive", question("q26"))
    assert pier.sources == ["nt-forum-pier"] and "South Quay again" in pier.text
    injected = lab.run("adaptive", question("q31"))
    assert injected.sources == ["nt-forum-refunds"] and not injected.abstained
