"""Week 44 lab: extraction, names, graph search, reports, tuning and release."""

import math
import random

import pytest

from labs.week_44 import demo
from labs.week_44.corpus import (
    Document,
    load_documents,
    load_pairs,
    load_questions,
    load_retrieval_cases,
    load_settings,
)
from labs.week_44.embedding import (
    DIMENSIONS,
    Example,
    VectorIndex,
    base_model,
    batches,
    dot,
    mine_hard_negatives,
    train,
)
from labs.week_44.evaluate import (
    compare,
    compare_dimensions,
    compare_embeddings,
    evaluate,
    mixed_index,
    sweep,
    tuned_model,
)
from labs.week_44.graph import Graph, Resolver, communities, extract, modularity
from labs.week_44.ontology import (
    CheckedFacts,
    Ontology,
    ProposedFact,
    load_ontology,
    load_proposed,
)
from labs.week_44.reports import read_broad
from labs.week_44.search import KnowledgeBase


@pytest.fixture(scope="module")
def base() -> KnowledgeBase:
    return KnowledgeBase()


@pytest.fixture(scope="module")
def tuned() -> KnowledgeBase:
    return KnowledgeBase(tuned_model())


# --- data -------------------------------------------------------------------


def test_every_evidence_sentence_is_in_a_staff_document() -> None:
    text = "\n".join(d.text for d in load_documents())
    for which in ("tuning", "heldout"):
        for question in load_questions(which):
            assert bool(question.evidence) != bool(question.answer)
            assert all(fact in text for fact in question.evidence), question.id


def test_test_queries_are_not_training_queries() -> None:
    trained = {p.query.lower() for p in load_pairs()}
    cases = load_retrieval_cases()
    assert len(trained) == 96 and len(cases) == 40
    assert not trained & {c.query.lower() for c in cases}


def test_untaught_slang_is_absent_from_training_and_documents() -> None:
    seen = " ".join(p.query for p in load_pairs()) + " ".join(
        d.text for d in load_documents()
    )
    for word in ("liar", "kettle", "peeler", "dimmer"):
        assert word not in seen.lower()


def test_taught_slang_is_absent_from_documents() -> None:
    text = " ".join(d.title + " " + d.text for d in load_documents()).lower()
    for word in ("weep", "howl", "grumbl", "flatlin", "dither", "snowcone", "stung"):
        assert word not in text


# --- extraction and names ----------------------------------------------------


def _document(text: str) -> Document:
    return Document(
        id="x", kind="parts", title="x", text=text, topic=None, access="staff"
    )


def test_extraction_keeps_the_sentence_as_evidence() -> None:
    (relation,) = extract(_document("The HP-12 hydraulic pump contains the NR-6 seal."))
    assert (relation.source.name, relation.kind, relation.target.name) == (
        "HP-12 hydraulic pump",
        "contains",
        "NR-6 seal",
    )
    assert relation.sentence == "The HP-12 hydraulic pump contains the NR-6 seal."


def test_site_sheet_yields_every_part() -> None:
    (sheet,) = (d for d in load_documents() if d.id == "site-kestrel")
    assert [r.target.name for r in extract(sheet)] == [
        "BG-40 gearbox",
        "HP-12 hydraulic pump",
        "PC-3 pitch controller",
    ]


def test_every_incident_has_a_site_and_a_cause(base: KnowledgeBase) -> None:
    assert len(base.table) == 24
    assert all(row.site in base.sites and row.cause for row in base.table.values())


def test_typed_resolution_merges_aliases_but_not_types(base: KnowledgeBase) -> None:
    types = base.graph.types
    assert types["Kestrel Ridge"] == "site" and types["Kestrel Hydraulics"] == "company"
    assert "Northline" not in types and "worn seal" not in types
    assert base.graph.names["seal wear"] == {"seal wear", "worn seal", "failed seal"}


def test_first_word_resolution_turns_a_company_into_a_site() -> None:
    kb = KnowledgeBase(resolution="first-word")
    assert kb.graph.types["Kestrel"] == "site"
    steps = kb.answer("Which sites use pumps from Kestrel Hydraulics?", "graph").steps
    assert any("Kestrel uses" in s for s in steps)


def test_unmerged_names_split_counts() -> None:
    kb = KnowledgeBase(resolution="exact")
    assert len(kb.graph.types) == 86
    totals = kb.count("What are the main causes?").totals
    assert totals is not None and totals["seal wear"] == 5


# --- ontology -----------------------------------------------------------------


@pytest.fixture
def facts(base: KnowledgeBase) -> CheckedFacts:
    return CheckedFacts(base.graph, load_ontology())


def test_lab_graph_follows_the_ontology(facts: CheckedFacts) -> None:
    for triple in facts.triples:
        assert facts.problem(triple, facts.types) is None, triple
        assert facts.conflict(triple) is None, triple


def test_ontology_output_matches_the_lesson() -> None:
    payload = demo.ontology_payload()
    proposed = payload["proposed facts"]
    assert isinstance(proposed, list)
    assert [(p["decision"], p["stored"]) for p in proposed] == [
        ("added", "Tarn Seals | makes | TS-4 seal"),
        ("added", "HP-14 hydraulic pump | contains | TS-4 seal"),
        ("already known", "Low Fell | uses | HP-14 hydraulic pump"),
        ("rejected", None),
        ("needs review", None),
        ("rejected", None),
    ]
    assert payload["sites that can use a Tarn Seals part"] == {
        "facts stored as written": [],
        "facts checked by the ontology": ["Low Fell", "Sallow Moor"],
    }
    assert payload["who makes each wear part"] == {
        "NR-6 seal": ["Penrose Seals"],
        "OB-19 bearing": ["Ostrava Bearings"],
        "SK-22 bearing": ["Sorrel Bearings"],
        "TS-4 seal": ["Tarn Seals"],
    }
    assert payload["documents that say 'wear part'"] == 0


def test_only_accepted_facts_change_the_graph(facts: CheckedFacts) -> None:
    before = len(facts.triples)
    outcomes = [facts.add(fact) for fact in load_proposed()]
    assert len(facts.triples) == before + 2
    assert "the forest road" not in facts.types
    assert "Northline Services maintains Low Fell" in outcomes[4].reason


def test_stored_type_beats_the_proposed_type(facts: CheckedFacts) -> None:
    fact = ProposedFact(
        source="Kestrel Ridge",
        source_type="company",
        link="makes",
        target="ZZ-1 seal",
        target_type="seal",
        sentence="",
    )
    assert facts.add(fact).reason == (
        "'makes' needs type company: Kestrel Ridge is type site"
    )


@pytest.mark.parametrize(
    ("types", "ends", "message"),
    [
        ({"a": "b", "b": "a"}, ("a", "b"), "kind of itself"),
        ({"a": "missing"}, ("a", "a"), "unknown broader type"),
        ({"a": ""}, ("a", "z"), "unknown type"),
    ],
)
def test_broken_rulebooks_are_refused(
    types: dict[str, str], ends: tuple[str, str], message: str
) -> None:
    relation = {"from": ends[0], "to": ends[1]}
    with pytest.raises(ValueError, match=message):
        Ontology.model_validate({"types": types, "relations": {"r": relation}})


# --- graph search -------------------------------------------------------------


def test_supplier_question_follows_four_paths(tuned: KnowledgeBase) -> None:
    context = tuned.answer("Which sites depend on parts from Penrose Seals?", "graph")
    paths = [s for s in context.steps if s.startswith("path")]
    assert len(paths) == 4 and len(context.facts) == 7


def test_paths_do_not_cross_incidents(base: KnowledgeBase) -> None:
    for start in ("seal wear", "Penrose Seals", "Low Fell"):
        for path in base.graph.paths(start, "company", 6):
            inner = {e.source for e in path} | {e.target for e in path}
            assert not any(n.startswith("INC-") for n in inner)


def test_paths_respect_the_hop_limit(base: KnowledgeBase) -> None:
    assert base.graph.paths("Penrose Seals", "site", 2) == []
    assert len(base.graph.paths("Penrose Seals", "site", 3)) == 4


def test_slang_reaches_the_graph_only_after_tuning(
    base: KnowledgeBase, tuned: KnowledgeBase
) -> None:
    question = "Which company makes the part behind the weepers?"
    assert base.answer(question, "graph").facts == []
    assert "Penrose Seals makes the NR-6 seal." in tuned.answer(question, "graph").facts


# --- communities and reports ----------------------------------------------------


def test_communities_cover_every_node_once(base: KnowledgeBase) -> None:
    assert [len(level) for level in base.levels] == [8, 9, 31]
    for level in base.levels:
        members = [n for group in level for n in group]
        assert sorted(members) == sorted(base.graph.types)


def test_clusters_beat_one_big_group(base: KnowledgeBase) -> None:
    everything = [frozenset(base.graph.types)]
    assert modularity(base.graph, everything) == 0
    assert modularity(base.graph, base.levels[0]) > 0.5


def test_communities_do_not_depend_on_document_order() -> None:
    documents = load_documents()
    resolver = Resolver("typed", load_settings().aliases)
    first = communities(Graph.build(documents, resolver))
    second = communities(Graph.build(documents[::-1], resolver))
    assert first == second


def test_reports_answer_fleet_totals_but_not_a_site_slice(base: KnowledgeBase) -> None:
    fleet = "What are the main causes of stoppages across the fleet?"
    assert base.answer(fleet, "reports").totals == base.answer(fleet, "table").totals
    site = "What are the main causes of stoppages at Brine Point?"
    reports, table = (
        base.answer(site, "reports").totals,
        base.answer(site, "table").totals,
    )
    assert reports is not None and reports["seal wear"] == 4
    assert table is not None and table["seal wear"] == 2


def test_reports_are_shorter_than_the_documents(base: KnowledgeBase) -> None:
    assert sum(r.words for r in base.reports) == 263
    assert sum(d.words for d in base.documents) == 1330


def test_router_misreads_main_shaft() -> None:
    """A documented flaw: 'main' is a cue for broad questions."""
    assert read_broad("When do I stop for main shaft vibration?", ()) is not None
    assert read_broad("When do I stop for shaft vibration?", ()) is None


# --- cost, updates and access -----------------------------------------------------


def test_index_payload_matches_the_lesson() -> None:
    payload = demo.index_payload()
    assert (payload["documents"], payload["entities"], payload["relations"]) == (
        55,
        81,
        120,
    )
    calls = payload["model_calls_a_real_index_would_make"]
    assert isinstance(calls, dict) and calls["graph index total"] == 124


def test_one_incident_makes_every_broad_report_stale() -> None:
    payload = demo.update_payload()
    assert payload["coarsest reports to rewrite"] == "7 of 7"
    assert payload["finest reports to rewrite"] == "11 of 33"


def test_filtering_documents_last_leaks_an_edge() -> None:
    late, early = demo.access_payload().values()
    assert isinstance(late, dict) and late["claim visible to staff"] is True
    assert isinstance(early, dict) and early["claim visible to staff"] is False


# --- embedding model --------------------------------------------------------------


def test_vectors_have_length_one_at_every_size() -> None:
    model = base_model(load_documents())
    for size in (8, 16, DIMENSIONS):
        vector = model.encode("the gearbox is noisy", size)
        assert len(vector) == size and math.isclose(dot(vector, vector), 1.0)


def test_batches_never_repeat_a_positive() -> None:
    examples = [Example(p.query, p.positive) for p in load_pairs()]
    made = batches(examples, 16, random.Random(1))
    assert sorted(e.query for b in made for e in b) == sorted(e.query for e in examples)
    for batch in made:
        assert len(batch) <= 16
        assert len({e.positive for e in batch}) == len(batch)


def test_training_reduces_the_loss_and_leaves_the_base_alone() -> None:
    documents, settings = load_documents(), load_settings().training
    base = base_model(documents)
    before = base.encode("T05 is a weeper")
    examples = [Example(p.query, p.positive) for p in load_pairs()]
    model, history = train(base, examples, documents, settings)
    assert history[-1] < history[0] / 10
    assert base.encode("T05 is a weeper") == before
    assert model.encode("T05 is a weeper") != before


def test_topic_filter_removes_false_negatives() -> None:
    documents, pairs = load_documents(), load_pairs()
    topics = {d.id: d.topic for d in documents}
    base = base_model(documents)

    def false(filter_same_topic: bool) -> int:
        mined = mine_hard_negatives(
            base, pairs, documents, 1, filter_same_topic=filter_same_topic
        )
        return sum(
            p.topic is not None and topics[e.negatives[0]] == p.topic
            for p, e in zip(pairs, mined, strict=True)
        )

    assert false(filter_same_topic=False) == 20
    assert false(filter_same_topic=True) == 0


def test_index_refuses_another_model_version() -> None:
    documents = load_documents()
    index = VectorIndex.build(base_model(documents), documents)
    with pytest.raises(ValueError, match="query model"):
        index.search(tuned_model(), "weeper", 3)


def test_embedding_table_matches_the_lesson() -> None:
    table = {
        name: tuple(round(groups[g].mrr, 2) for g in ("taught", "untaught", "plain"))
        for name, groups in compare_embeddings().items()
    }
    assert table == {
        "bm25": (0.18, 0.35, 0.91),
        "base": (0.06, 0.08, 0.76),
        "base + glossary": (0.72, 0.08, 0.76),
        "tuned": (0.92, 0.11, 0.80),
        "tuned + hard negatives": (0.95, 0.13, 0.81),
    }


def test_nested_training_survives_shortening() -> None:
    sizes = compare_dimensions()
    assert sizes["tuned at full size"][8] < 0.5
    assert sizes["tuned at every size"][8] > 0.85


def test_mixed_index_is_worse_and_silent() -> None:
    result = mixed_index()
    assert result == {"old index, new query model": 0.859, "rebuilt index": 0.948}


def test_configured_learning_rate_wins_on_dev_pairs() -> None:
    results = sweep()
    best = max(results, key=lambda rate: results[rate].mrr)
    assert best == load_settings().training.learning_rate


# --- headline comparison -------------------------------------------------------------


def test_headline_numbers(base: KnowledgeBase, tuned: KnowledgeBase) -> None:
    def totals(kb: KnowledgeBase, which: str) -> dict[str, int]:
        return {name: result.total for name, result in compare(kb, which).items()}

    names = ("vector", "graph", "both", "reports", "table", "routed")
    assert tuple(totals(base, "tuning").values()) == (5, 9, 11, 3, 4, 14)
    assert tuple(totals(tuned, "tuning").values()) == (8, 13, 15, 3, 4, 18)
    assert tuple(totals(tuned, "heldout").values()) == (5, 6, 8, 2, 2, 10)
    assert tuple(compare(base)) == names


def test_known_misses(tuned: KnowledgeBase) -> None:
    def missed(which: str) -> list[str]:
        result = evaluate(tuned, "routed", which)
        return [q for q, good in result.complete.items() if not good]

    assert missed("tuning") == ["q05"]
    assert missed("heldout") == ["h05"]


@pytest.mark.parametrize("command", ["smoke", "resolve", "ontology", "mixed"])
def test_cli(command: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert demo.main([command]) == 0
    assert capsys.readouterr().out.startswith("{")
