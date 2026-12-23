---
layout: week
week: 44
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-23
estimated_hours: 11
permalink: /weeks/week-44/
title: "GraphRAG and fine-tuning embedding models"
description: Learn when a knowledge graph finds answers that vector search cannot, how GraphRAG builds and searches one, and when a table is the better tool. Then fine-tune an embedding model on your users' own words, check that nothing else broke, and use it to improve both kinds of search.
summary: Vector search fails in two ways that no prompt can fix. The answer may be spread over several documents, or the user's words may not match the documents' words. A knowledge graph helps with the first and a tuned embedding model with the second. Both cost work before the first question, so find out which failure you have, try the cheaper fix, and measure on questions you did not tune on.
kicker_primary: GraphRAG and embedding tuning
kicker_secondary: Follow relationships, and learn your users' words
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-44/beginner/
---

## Two failures that look the same

Marram Wind, a fictional company, runs 22 wind turbines on four sites. Its
engineers ask questions of 55 short documents: site sheets, supplier sheets,
parts lists, repair procedures and incident reports. A vector search returns
the four closest documents and a model answers from them.

Two questions fail, and from the outside they look alike:

- **"Which sites depend on parts from Penrose Seals?"** Every fact is in the
  documents, but no document has the answer. One says Penrose makes the NR-6
  seal. Two parts lists say which pumps contain that seal. Four site sheets
  say which site uses which pump. You need all seven.
- **"T05 is a weeper, what do I do first?"** One document has the full answer:
  the procedure for hydraulic oil leaks. It never uses the word *weeper*,
  which is what the technicians call a leaking turbine.

<figure class="lesson-figure">
{% include figures/week-44/chain.svg %}
<figcaption><strong>Figure 1.</strong> The first question needs seven documents joined by the things they mention. The four closest to the question cannot cover the chain.</figcaption>
</figure>

The first is a **relationship gap**: the evidence is spread out and
similarity to the question does not find it. The second is a **vocabulary
gap**: the evidence is in one place and the search does not recognise it.
They need different fixes. A knowledge graph follows relationships. A tuned
embedding model learns vocabulary. Neither does the other's job, and this
week shows a question that needs both.

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>tell a relationship gap from a vocabulary gap, and pick the matching fix;</li>
<li>explain how GraphRAG extracts a graph, merges names, finds communities and writes reports;</li>
<li>explain what an ontology is, and use one to check the facts in a graph;</li>
<li>choose between local search, global search, plain vector search and a table;</li>
<li>explain what a graph index costs to build, to update and to secure;</li>
<li>build training pairs, choose hard negatives and explain the ranking loss;</li>
<li>evaluate a tuned model on taught words, untaught words and plain questions; and</li>
<li>release a new embedding model without mixing it with old vectors.</li>
</ul>
</div>

## Before you start

You should know embeddings and Recall@k ([Week 5]({{ '/weeks/week-05/' | relative_url }})), hybrid search and
reranking ([Week 7]({{ '/weeks/week-07/' | relative_url }}) and [Week 8]({{ '/weeks/week-08/' | relative_url }})), retrieval evaluation ([Week 9]({{ '/weeks/week-09/' | relative_url }})) and the
correction loops of [Week 39]({{ '/weeks/week-39/' | relative_url }}). [Week 35]({{ '/weeks/week-35/' | relative_url }}) covers fine-tuning a language model;
this week tunes the much smaller model that does the searching. [Week 40]({{ '/weeks/week-40/' | relative_url }}) is
useful for the parts about counting.

If *node*, *edge* or *embedding* are new words, read the
[beginner version]({{ '/weeks/week-44/beginner/' | relative_url }}) first.

The [Week 44 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_44)
runs offline with no API key. Sentence patterns stand in for the model that
extracts the graph, and a small word-vector model stands in for the
embedding model. An optional script tunes a real embedding model on a CPU.
The [Week 44 assessment]({{ '/assessments/week-44/' | relative_url }})
draws ten balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | Two kinds of gap | five failed questions of your own, sorted by gap |
| Hour 2 | Extraction and names | the `resolve` output and your merging rule |
| Hour 3 | Local search | the path printed for q08 |
| Hour 4 | Communities and global search | one report, and a question it cannot answer |
| Hour 5 | Cost, updates and access | the number of reports one new document changes |
| Hour 6 | Training pairs and the loss | ten pairs for your own domain |
| Hour 7 | Hard negatives and evaluation | the three-group results table |
| Hour 8 | A real model | your before and after results |
| Hour 9 | Shorter vectors and release | a release checklist |
| Hour 10 | Putting it together | the held-out table and a written decision |
| Hour 11 | Ontologies | the `ontology` output and a rulebook for your own domain |

## Part 1: GraphRAG

A **knowledge graph** stores things as nodes and the relationships between
them as edges. *GraphRAG* is the general name for retrieval that uses such a
graph. It is also the name of Microsoft's system, described by Edge and
others in 2024, whose design most people mean in interviews. This part
follows that design.

<figure class="lesson-figure">
{% include figures/week-44/index.svg %}
<figcaption><strong>Figure 2.</strong> A vector index embeds each document. A graph index adds extraction, name merging, clustering and report writing. For the 55 lab documents a real graph index would make 124 language-model calls before the first question.</figcaption>
</figure>

### Step 1: extract entities and relationships

A language model reads each chunk and lists the entities (sites, parts,
companies), their types, and the relationships the text states. Keep three
things with every relationship: the two entities, the kind of link, and the
**sentence it came from**. The sentence is what lets you show a source,
check the extraction and delete the fact when the document is withdrawn.

```python
@dataclass(frozen=True)
class Relation:
    source: Mention      # name and type, e.g. "Penrose Seals", company
    kind: str            # "makes"
    target: Mention      # "NR-6 seal", part
    document: str        # "sup-penrose"
    sentence: str        # "Penrose Seals makes the NR-6 seal."
```

Two choices matter more than the prompt wording:

- **Decide the types first.** A short list of entity and relationship types
  that matches the questions people ask gives a cleaner graph than "extract
  everything".
- **Measure extraction.** Label the relationships in about 50 chunks by hand
  and compute precision and recall. A missed relationship is a path that will
  never be found. One evaluation (Han and others, 2025) found that only about
  66% of the answer entities for a multi-hop benchmark were in the graph
  built by its triplet-extraction method.

Chunk size matters too. In the 2024 paper, 600-token chunks gave almost twice
as many entity references as 2,400-token chunks, at the price of more calls.

### Step 2: decide which names are the same thing

Documents call one company *Northline Services* and *Northline*, and one
cause *seal wear*, *worn seal* and *failed seal*. **Entity resolution**
decides which names become one node. It fails in two directions.

<figure class="lesson-figure">
{% include figures/week-44/resolve.svg %}
<figcaption><strong>Figure 3.</strong> Merging too little splits the evidence. Merging too much joins things that are unrelated, and every path through that node is then wrong.</figcaption>
</figure>

Run `python -m labs.week_44.demo resolve` to see both:

| Rule | Entities | "Seal wear" stoppages | Sites using Kestrel Hydraulics pumps |
| --- | ---: | ---: | --- |
| Never merge | 86 | 5 (should be 7) | 2 of 4 found |
| Merge names with the same first word | 83 | 5 | wrong: the company became the Kestrel Ridge site |
| Drop legal suffixes, use a reviewed alias list, merge only within a type | 81 | 7 | all 4 found |

The type check is what stops *Kestrel Ridge* (a site) merging with *Kestrel
Hydraulics* (a company). In a real system, use string similarity and
embeddings to **suggest** merges, accept the obvious ones by rule, and send
the rest to a person or a model with both contexts in view. Keep the original
name on every edge so that a bad merge can be undone.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your graph says a contractor supplies pumps, which is false. Two different firms with similar names share one node. Which change fixes the cause?</legend>
<label class="lesson-check-option"><input type="radio" name="w44-q1" value="0"><span>Raise the number of hops the search may walk.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q1" value="1"><span>Fine-tune the embedding model on contractor names.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q1" value="2"><span>Tighten the merging rule, and split the node using the original names kept on its edges.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q1" value="3"><span>Write the community reports again.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> The false link was created when two firms were merged. A longer walk spreads it further, and new reports would repeat it. Because each edge kept its original name and sentence, the node can be split again.</p>
</details>
</div>

### Write the rules down: an ontology

Steps 1 and 2 both relied on rules: which types exist, which links may join
them, which names mean the same thing. An **ontology** is where the rules
about types and links are written down. The knowledge graph holds the facts,
and the ontology says what a valid fact looks like.

<figure class="lesson-figure">
{% include figures/week-44/ontology.svg %}
<figcaption><strong>Figure 4.</strong> The ontology is about kinds of thing: a company makes a part. The graph is about particular things: Penrose Seals makes the NR-6 seal.</figcaption>
</figure>

If you have read [Week 40]({{ '/weeks/week-40/' | relative_url }}), an ontology will remind you of an
entity-relationship diagram. That diagram describes how one database stores its
rows. An ontology describes what things mean, whichever system stores them,
and it can say that one kind of thing is a narrower case of another.

The lab's ontology is a short file, `ontology.toml`. This is part of it:

```toml
[types]                 # type = the broader type it is a kind of
company = ""
site = ""
part = ""
"wear part" = "part"
seal = "wear part"

[relations.makes]
from = "company"
to = "part"
also = ["manufactures", "produces"]
reverse = ["made by"]

[relations.maintains]
from = "company"
to = "site"
also = ["services"]
reverse = ["maintained by"]
only_one = "from"       # a site has at most one maintainer
```

It does three jobs. Run `python -m labs.week_44.demo ontology` to see them.

**1. One name for each link.** Models word the same link in many ways. The lab
takes six proposed facts, written by hand to look like a model's output, and
checks each one:

| Proposed fact | Decision | Why |
| --- | --- | --- |
| Tarn Seals *manufactures* TS-4 seal | added | stored as *makes* |
| TS-4 seal *fitted in* HP-14 pump | added | turned round: HP-14 pump *contains* TS-4 seal |
| Low Fell *runs* HP-14 pump | already known | the graph has it as *uses* |
| Kestrel Ridge *makes* HP-14 pump | rejected | only a company makes things, and this is a site |
| Cairn Access *services* Low Fell | needs review | Northline Services already maintains it |
| Low Fell *is beside* the forest road | rejected | no such link in the ontology |

Now ask which sites can use a Tarn Seals part, by following *makes*,
*contains* and *uses*. With the facts stored as written, the answer is no
sites. After the check, it is Low Fell and Sallow Moor. Graph databases match
link names exactly in the same way, so three wordings for one link hide
facts from every query. The lab's own `Graph.paths` ignores link names, so it
would have found a path either way.

**2. Refuse facts that cannot be right.** The fourth fact is the Kestrel
mistake again: a model read *Kestrel* and picked the site. The type rule
catches it before any path runs through it. The fifth is different. Both facts
may be true at different times, so it goes to a person instead of being
dropped.

**3. Answer with broader words.** No document says "wear part". The ontology
says seals and bearings are both wear parts, so "who makes our wear parts?"
finds Penrose Seals, Ostrava Bearings, Sorrel Bearings and the new Tarn
Seals. Working out a fact from the rules, instead of reading it, is called
**inference** or **reasoning**.

#### Words you will hear

| Term | Meaning |
| --- | --- |
| Triple | one fact in three pieces: *Penrose Seals, makes, NR-6 seal* |
| Taxonomy | only the "is a kind of" tree, so one piece of an ontology |
| Class and instance | a type (*site*), and one thing of that type (*Low Fell*) |
| Domain and range | the types at the start and the end of a link |
| RDF | the W3C standard for writing facts as triples |
| RDFS and OWL | W3C languages for writing ontologies; OWL can say more |
| SHACL | the W3C language for checking a graph against conditions |
| SPARQL and Cypher | query languages: SPARQL for RDF, Cypher for Neo4j and similar databases |

#### The trap: OWL does not reject bad facts

Many people expect an ontology written in OWL to work like database
constraints. It does not. The OWL primer says a domain or range statement "is
not a constraint on the knowledge, but allows a reasoner to infer further
knowledge". Tell OWL that only companies make things, then add *Kestrel Ridge
makes the HP-14*. It concludes that Kestrel Ridge is a company **as well as**
a site. It reports a contradiction only if you also state that nothing can be
both.

OWL also assumes that a missing fact may simply be unknown. This is the
**open-world assumption**. A site with no maintainer on record is not an
error. To check data, use SHACL, your graph database's constraints, or plain
code such as `ontology.py`, which treats the rules as checks.

#### How much ontology to write

Start with the questions people ask, and add only the types and links needed
to answer them. The lab gets by with 13 types and 9 links. Give the list to
the extraction model, then check its output anyway, because a prompt guides a
model and does not bind it. Tools have settings for this: in Neo4j's GraphRAG
package you supply node types, relationship types and allowed patterns, and a
pruning step removes what does not fit when you turn off the options that
allow extra types. Before inventing your own, look for a published ontology in
your field.

Keep a log of what was rejected. If *is beside* turns up a hundred times and
people ask about access roads, the ontology is missing a link.

An ontology is not a promise of better answers. One small comparison (da Cruz
and others, 2025: one document, 20 questions) scored graphs built with an
ontology at 18 of 20 when they kept the source text, the same as GraphRAG
without one. Without the source text they fell to 3 or 4. Expect cleaner,
checkable facts, and measure whether answers improve.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Your OWL ontology says the domain of <em>maintains</em> is company. A model adds "Low Fell maintains T19", where Low Fell is a site. What does an OWL reasoner do with only this rule?</legend>
<label class="lesson-check-option"><input type="radio" name="w44-q-ontology" value="0"><span>It rejects the fact.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q-ontology" value="1"><span>It infers that Low Fell is also a company.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q-ontology" value="2"><span>It changes the link to <em>uses</em>.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q-ontology" value="3"><span>It deletes the site type from Low Fell.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A domain is used to infer a type, not to block a fact. To reject it, check the data with SHACL or code, or state that no site is a company so that the reasoner reports a contradiction.</p>
</details>
</div>

### Step 3: local search follows the links

**Local search** answers questions about particular things. It links the
question to entities, gathers their neighbourhood and hands the generator the
facts with their sources. Microsoft's version finds the starting entities by
comparing the question with entity descriptions by embedding, then ranks
nearby relationships, source text and reports to fit the context window.

<figure class="lesson-figure">
{% include figures/week-44/local-global.svg %}
<figcaption><strong>Figure 5.</strong> Local search starts from an entity and gathers what surrounds it. Global search starts from no entity: it reads a report for every community and combines the partial answers.</figcaption>
</figure>

The lab's version is small enough to read in one sitting:

1. **Link.** Find entity names in the question. If no symptom is named,
   compare the question with the procedures by embedding, and accept the best
   match only above a threshold.
2. **Walk.** The question wants a *site*, so take the shortest path from each
   starting entity to each site, up to four links away. Keep the nearest ones
   and those one link further.
3. **Collect.** Give the generator the source sentence of each link, plus the
   two closest source documents.

```text
$ python -m labs.week_44.demo ask q08 --pipeline graph
named: Penrose Seals
path: Penrose Seals makes NR-6 seal; HP-12 hydraulic pump contains NR-6 seal; Kestrel Ridge uses HP-12 hydraulic pump
path: Penrose Seals makes NR-6 seal; HP-12 hydraulic pump contains NR-6 seal; Brine Point uses HP-12 hydraulic pump
path: Penrose Seals makes NR-6 seal; HP-14 hydraulic pump contains NR-6 seal; Sallow Moor uses HP-14 hydraulic pump
path: Penrose Seals makes NR-6 seal; HP-14 hydraulic pump contains NR-6 seal; Low Fell uses HP-14 hydraulic pump
```

All seven facts arrive in 98 words. Vector search with four documents
collects the full evidence for none of the six multi-hop questions. Raising
it to 16 documents gets two of the six, with about four times the text.

Two rules keep the walk honest:

- **Limit hops and avoid hubs.** Everything is connected within a few steps.
  The lab never walks *through* an incident, because two parts that both
  broke at some site are not otherwise related.
- **Return paths, not only nodes.** "Low Fell" alone cannot be checked. The
  path with its sentences can.

You do not need a graph database to begin. The lab's graph is a list of edges
in memory. A relational table of edges with a recursive query goes a long way
before a graph database earns its place.

### Step 4: communities and reports for broad questions

"What keeps going wrong across the fleet?" names no entity, so local search
has nowhere to start, and the four closest documents are only four out of
many. The GraphRAG paper calls this *query-focused summarisation* and prepares
for it at indexing time:

1. **Cluster** the graph into *communities*, groups of nodes with more links
   inside than outside. GraphRAG uses the Leiden algorithm and keeps several
   levels, from a few broad groups to many narrow ones. The lab uses the
   simpler Louvain method.
2. **Write a report** for each community, once, before any question arrives.
3. **Map and reduce.** For a broad question, each batch of reports gives a
   partial answer with a helpfulness score. The best parts are combined into
   one answer.

The saving is in what you read. In the paper, answering from the broadest
level used over 97% fewer tokens than summarising all the source text. In the
lab, the eight broadest reports have 263 words against 1,330 in the documents.

A report is a summary, so it answers only what it kept. The lab's reports get
three of four broad questions right and fail this one:

> *What are the main causes of stoppages at Brine Point?*

The communities formed around parts, not sites. One report says "seal wear 4"
for a group covering Brine Point **and** Kestrel Ridge, and nothing in it says
how many belong to each. The pipeline answers 4. The truth is 2.

### When the question is really a count

Every incident report in the lab states a site, a cause and the hours lost.
The same extraction that fills a graph can fill a **table**, and a query over
that table gets all four broad questions exactly right, Brine Point included.

So before building communities, sort your broad questions:

| Question | Better tool | Why |
| --- | --- | --- |
| How many, how often, how long, by site | a table and a query ([Week 40]({{ '/weeks/week-40/' | relative_url }})) | every row counts, and filters are exact |
| What themes, tensions or lessons run through these documents | community reports, or a map-reduce over the text | no column holds the answer |
| Which things are connected to this one | local graph search | relationships cross documents |
| What does the procedure say | vector or hybrid search | one passage has it |

Do not read the lab as proof that reports are useless. Its broad questions are
all counts, because counts can be scored without a model. Open-ended themes
are where the paper reports its gains, and scoring those needs people or a
carefully checked model judge.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>"Which contractors had the most repeat visits last quarter?" Visit logs name the contractor, the date and the turbine. What do you build first?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q2" value="0"><span>Extract the logs into a table and answer with a query.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q2" value="1"><span>Community reports at the broadest level.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q2" value="2"><span>A local graph search starting from each contractor.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q2" value="3"><span>A tuned embedding model, so that all visit logs rank higher.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> It is a count with a date filter over fields that every log has. Reports would drop the detail, and similarity search returns only a sample of the logs.</p>
</details>
</div>

### Variants worth knowing

| Method | What it changes | Trade-off |
| --- | --- | --- |
| GraphRAG, standard | a model extracts entities and descriptions | richest graph, highest indexing cost |
| FastGraphRAG | noun phrases from language tools, linked when they occur together | much cheaper, noisier graph; Microsoft suggests it when global search is the main use |
| DRIFT search | starts from community reports, then asks follow-up questions with local search | broader answers for more query-time calls |
| LazyGraphRAG | no summaries at indexing; the model works only when a question arrives | Microsoft reports indexing at 0.1% of full GraphRAG's cost, on one news dataset with a model as judge |
| HippoRAG 2 | links passages into a graph and spreads relevance from the matched nodes | aimed at multi-hop questions with modest prompts |

Check how a tool is maintained before you depend on it. On 22 December 2026
the README of Microsoft's `graphrag` project (version 3.3.0) says it is
largely in maintenance mode: bug and security fixes, but no new features. The
ideas last longer than any one package.

### What the evidence says

Two independent evaluations are worth quoting, because they split results by
question type:

- Han and others (2025) found plain RAG better on single-fact and
  detail questions, and community-based local search better on multi-hop
  questions. Global search often did worse than plain RAG on question
  answering. Combining graph and text retrieval helped most.
- Xiang and others (2025) found that plain RAG matches or beats graph methods
  on simple fact retrieval, while graph methods generally lead on complex
  reasoning and summarising. Prompt size varied enormously between methods.

Both match the lab's pattern: a graph is an addition for certain questions,
not a replacement for text search. The first paper also found that a
model judge could change its verdict when the order of two answers was
swapped. If you compare systems with a judge, test both orders ([Week 9]({{ '/weeks/week-09/' | relative_url }})).

## Part 2: the bill after launch

### Indexing and updates

A vector index of the lab's documents needs no language-model calls. A graph
index needs 55 for extraction, 21 to merge the descriptions of entities seen
more than once, and 48 for reports: 124 in total. Microsoft estimates that
extraction is about 75% of the cost of a standard index.

Updates are less obvious. Add one incident report to the lab:

| Work | Amount |
| --- | ---: |
| Vectors to add | 1 |
| Documents to extract | 1 |
| Broadest reports to rewrite | 7 of 7 |
| Narrowest reports to rewrite | 11 of 33 |

One new link moved nodes between groups, and eight broad communities became
seven. The totals in the others changed. In practice, attach new documents to
existing communities, rewrite only the reports whose facts changed, and
recluster on a schedule. Show the report's date with the answer.

### Access control

The lab has one restricted document: a claim for compensation against Penrose
Seals. Suppose you index everything, and remove restricted documents from the
results just before the generator. Run `demo access`:

```text
"one graph, documents filtered at the end"
  Penrose Seals makes the NR-6 seal.
  Marram Wind is claiming 240,000 pounds from Penrose Seals for failures of the NR-6 seal.
```

The document was filtered, but its sentence had already become an edge. The
same happens with merged descriptions and community reports, where it is
harder to see, because the secret is paraphrased. There are two safe designs:

- build a separate graph and set of reports for each access group; or
- tag every edge with the access of its sources, filter while walking, and
  write reports only from documents that all of their readers may see.

Deletion works the same way: removing a document means removing its edges
and rewriting every description and report that used it. Extracted text is
also untrusted input. A document can plant a false relationship as easily as
it can plant an instruction ([Week 11]({{ '/weeks/week-11/' | relative_url }})).

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A person asks you to delete their complaint letter. You delete the file and its vector. What else may still hold its content?</legend>
<label class="lesson-check-option"><input type="radio" name="w44-q3" value="0"><span>Nothing: retrieval can no longer find the letter.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q3" value="1"><span>Only the search logs.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q3" value="2"><span>The embedding model, which must be trained again.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q3" value="3"><span>Edges, merged entity descriptions and community reports built from it.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> Everything derived from the letter must be found and rebuilt, which is only possible if each edge and report records its sources. The embedding model holds it only if the letter was in its training data.</p>
</details>
</div>

## Part 3: fine-tune the embedding model

### First, prove you have a vocabulary gap

Collect real questions that failed and look up the right document by hand. If
it exists and ranks low because the words differ, you have a vocabulary gap.
Then try what is cheaper:

- **Hybrid search** ([Week 7]({{ '/weeks/week-07/' | relative_url }})) fixes exact codes and rare names. It cannot fix
  slang, since the word is not in the document at all.
- **A glossary** adds plain words to the query: *weeper* becomes "weeper
  hydraulic oil leak". It is quick, readable and easy to correct.
- **Better document text**: add the slang to the procedure as metadata.
- **A stronger or domain-specific embedding model** may already know your terms.

In the lab a glossary lifts MRR on slang from 0.06 to 0.72. Tuning reaches
0.95. If a glossary of 50 terms is enough for you, stop there. Tune when the
vocabulary is large, keeps changing, or shows up as whole phrasings rather
than single words.

### Training data is pairs

You need queries, each with a passage that answers it. Good sources, best
first:

1. search logs joined to the document that solved the case;
2. support tickets linked to an article; and
3. questions a model writes from each passage, reviewed by someone who knows
   how users talk. Ask for user phrasing, or the model will reuse the
   passage's own words and teach nothing.

The lab has 96 pairs: nine queries for each of eight slang topics, three
plain queries for each of four other topics, and 12 general questions. Set
aside test questions **before** training, and split by topic or time if near
copies could fall on both sides.

### The loss: a multiple-choice question

<figure class="lesson-figure">
{% include figures/week-44/batch.svg %}
<figcaption><strong>Figure 6.</strong> Four training pairs in one batch. Each query should score highest with its own passage. The other passages, plus any mined hard negatives, are the wrong options.</figcaption>
</figure>

The usual loss for pairs is the **multiple-negatives ranking loss**, a form of
contrastive loss (InfoNCE). For query *i* with its own passage *i*:

```python
scores = [scale * cosine(query[i], passage) for passage in batch_passages]
loss_i = -log(softmax(scores)[i])      # scale is usually 20
```

Each query becomes a multiple-choice question whose options are all the
passages in the batch. That has three practical consequences:

- **Bigger batches are harder questions.** With 16 pairs, each query sees 15
  wrong options. If memory limits the batch, use a cached version of the loss.
- **No repeated positives in a batch.** If two queries share a passage, the
  same passage is marked right for one row and wrong for the same text in the
  next. Use a sampler that avoids duplicates.
- **The scale matters.** Cosine similarity runs from -1 to 1, which is too
  flat for a softmax. Multiplying by 20 (a temperature of 0.05) makes small
  differences count.

### Hard negatives, and false ones

Random wrong passages soon become easy. A **hard negative** is a wrong passage
that the current model ranks near the top. You mine them by running the base
model over the training queries and taking the best-ranked wrong documents.

The danger is that some are not wrong. In the lab, 20 of the 96 closest
"negatives" are about the same problem as the query: an incident report on an
oil leak, mined against a question on oil leaks. Training on it pushes a
useful document away. Three filters help:

- skip candidates that share a known topic, ticket or parent document;
- require a gap: Sentence Transformers' `mine_hard_negatives` has a
  `relative_margin`, and its documentation points to NV-Retriever's result
  that a 5% margin worked well; or
- score candidates with a reranker and drop those it likes.

In the lab, hard negatives raise MRR on slang from 0.92 to 0.95 over five
seeds. Leaving the false ones in makes no clear difference at this tiny size.
That is a limit of the lab, not a reason to skip the filter.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You mine the top five results for each query as hard negatives with no filter. After training, recall falls on queries with several good documents. What is the most likely reason?</legend>
<label class="lesson-check-option"><input type="radio" name="w44-q4" value="0"><span>The batch size was too large.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q4" value="1"><span>Some mined negatives were right answers, so training pushed them away.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q4" value="2"><span>The scale of 20 was too low.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q4" value="3"><span>Hard negatives cannot be used with this loss.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Queries with several good documents are exactly where the top results are likely to be right. Filter by a known relation, a score margin or a reranker, then mine again.</p>
</details>
</div>

### Evaluate three groups, not one average

<figure class="lesson-figure">
{% include figures/week-44/space.svg %}
<figcaption><strong>Figure 7.</strong> Training moves the taught word next to the document that answers it. A slang word that was never in the training pairs stays where it was.</figcaption>
</figure>

The lab splits its 40 test questions into three groups. None of them is a
training query. The table shows MRR, with trained rows averaged over five
random seeds:

| Retriever | Taught slang | Untaught slang | Plain questions |
| --- | ---: | ---: | ---: |
| BM25 | 0.18 | 0.35 | 0.91 |
| Base model | 0.06 | 0.08 | 0.76 |
| Base model + glossary | 0.72 | 0.08 | 0.76 |
| Tuned, in-batch negatives | 0.92 | 0.11 | 0.80 |
| Tuned, with hard negatives | 0.95 | 0.13 | 0.81 |

Each column answers a different question:

- **Taught slang**: did it learn what you taught?
- **Untaught slang**: did it learn more than that? No. *Kettle* (a generator
  that overheats) was not in the training pairs, so it stays lost. New terms
  need new pairs or a glossary entry.
- **Plain questions**: did you break anything? Not here. With a tiny dataset
  and a high learning rate you easily can, and the average would hide it.

BM25 is still best on plain questions in this small collection. Keep it in the
mix: a tuned model improves hybrid search and does not replace it.

### The same experiment on a real model

`labs/week_44/real/finetune.py` runs the same pairs and tests on
all-MiniLM-L6-v2, a real 384-dimension model, using Sentence Transformers:

```python
model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
loss = MultipleNegativesRankingLoss(model)
args = SentenceTransformerTrainingArguments(
    output_dir="runs/w44/checkpoints",
    num_train_epochs=8,
    per_device_train_batch_size=16,
    learning_rate=3e-5,
    warmup_steps=0.1,                              # a share of all steps
    batch_sampler=BatchSamplers.NO_DUPLICATES,
)
SentenceTransformerTrainer(
    model=model, args=args, train_dataset=triplets, loss=loss
).train()
```

Measured on 22 December 2026, on a four-core CPU, in about 25 seconds of
training:

| all-MiniLM-L6-v2 | Taught slang | Untaught slang | Plain questions |
| --- | ---: | ---: | ---: |
| As downloaded | 0.19 | 0.12 | 1.00 |
| After tuning | 0.97 | 0.11 | 1.00 |

Two more seeds gave the same 0.97 on taught slang. The pattern matches the
small model: large gains on taught words, nothing on untaught ones. A real
model handles plain English far better, so there was little there to gain. The
test is small and made for teaching, so do not expect these sizes of gain on
your data.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>After tuning, MRR on your overall test set rises from 0.71 to 0.78. What should you check before release?</legend>
<label class="lesson-check-option"><input type="radio" name="w44-q5" value="0"><span>Nothing: the average improved.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q5" value="1"><span>That training loss reached zero.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q5" value="2"><span>That the vectors became longer.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q5" value="3"><span>Results by group, including plain questions that worked before.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>D.</strong> An average can rise while an important group falls. Training loss says little about new questions, and normalised vectors all have length 1.</p>
</details>
</div>

### Shorter vectors

A 384-value vector of 32-bit floats takes 1,536 bytes. Ten million of them
take about 15 GB before any index overhead. **Matryoshka** training applies
the loss to several prefix lengths at once, so the first values carry most of
the meaning and you can cut the vector later. Scale each shortened vector
back to length 1.

MRR on taught slang in the lab, averaged over five seeds:

| Values kept | Tuned at full size | Tuned at every size |
| ---: | ---: | ---: |
| 48 (all) | 0.95 | 0.94 |
| 16 | 0.55 | 0.90 |
| 8 | 0.41 | 0.88 |

The cost shows elsewhere. When the real model was tuned at 384, 128 and 64
values, taught slang stayed at 0.97 even at 64, but plain questions fell from
1.00 to 0.90. Check every group at the size you plan to serve.

### Release a new model safely

The new model gives every text a new position, so **every document must be
embedded again**. If only the query side changes, nothing crashes and results
quietly get worse. In the lab, MRR on taught slang is 0.95 with a rebuilt
index and 0.86 with the old one. With the real model it is 0.97 against 0.88.
That is close enough to normal to go unnoticed.

1. Stamp each index with the model version, and refuse a mismatch. The lab's
   `VectorIndex.search` raises an error.
2. Build a second index with the new model beside the old one.
3. Compare them on your test groups, then on a share of real traffic.
4. Switch queries and index together, and keep the old pair for a quick way back.
5. Recheck every threshold. Similarity scores shift after tuning, so a
   cut-off chosen for the old model is no longer valid.

## Part 4: use them together

"Which company makes the part behind the weepers?" has both gaps. The slang
must be linked to *hydraulic oil leak*, and two links must then be followed:
the leak starts at the NR-6 seal, and Penrose Seals makes it.

With the base model, local search scores its best symptom at 0.29, below the
0.45 threshold, so it has nowhere to start. With the tuned model the score is
0.54 and the walk succeeds. Tuning the embedding model fixed the **way in** to
the graph.

<figure class="lesson-figure">
{% include figures/week-44/router.svg %}
<figcaption><strong>Figure 8.</strong> One tool for each shape of question. The tuned embedding model improves two of the three branches.</figcaption>
</figure>

The full comparison counts how many of 19 questions had **all** the evidence
they needed in the context, or the exact totals for broad questions:

| Pipeline | Lookup (6) | Multi-hop (6) | Slang + hops (3) | Broad (4) | Total | Mean words |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Vector, base model | 5 | 0 | 0 | 0 | 5 | 92 |
| Vector, tuned | 6 | 0 | 2 | 0 | 8 | 92 |
| Graph, base model | 3 | 6 | 0 | 0 | 9 | 38 |
| Graph, tuned | 4 | 6 | 3 | 0 | 13 | 45 |
| Graph + vector, tuned | 6 | 6 | 3 | 0 | 15 | 114 |
| Routed, tuned | 5 | 6 | 3 | 4 | 18 | 87 |

Reports alone get three broad questions and the table gets all four. The graph
is weak on lookups, because a procedure's steps are not relationships. That is
why the router sends relationship questions to graph **and** vector search.

The routed pipeline's one miss is a router error. "When do I need to stop a
turbine for **main** shaft vibration?" contains *main*, one of the words the
router takes as a sign of a broad question, so it goes to the table. This is
the same silent failure as in [Week 39]({{ '/weeks/week-39/' | relative_url }}). It was left in place so that you can
find it with `ask q05`.

### Held-out questions

The 11 held-out questions were written before the pipelines first ran:

| Pipeline, tuned model | Complete | Of |
| --- | ---: | ---: |
| Vector | 5 | 11 |
| Graph | 6 | 11 |
| Graph + vector | 8 | 11 |
| Routed | 10 | 11 |

The miss is a real design flaw. "Which contractors look after sites with a
PC-3 pitch controller?" needs three sites. Northline Services maintains two of
them, but the search keeps one shortest path to each node, so it reports
Northline through Kestrel Ridge and drops Low Fell. The names are right and
the evidence is incomplete. Exercise 3 asks you to fix it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>"Who supplies the part that causes howlers?" returns nothing from graph search. The graph contains the symptom, the part and the supplier. What do you check first?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w44-q6" value="0"><span>Whether the question was linked to the symptom, and at what score.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q6" value="1"><span>Whether the communities are too broad.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q6" value="2"><span>Whether the generator has enough context.</span></label>
<label class="lesson-check-option"><input type="radio" name="w44-q6" value="3"><span>Whether the supplier has too many edges.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> All the links exist, so the walk probably never started. The trace shows the best match and its score. If slang is the reason, tune the embedding model or add the word as an alias.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_44.demo index
python -m labs.week_44.demo resolve
python -m labs.week_44.demo ontology
python -m labs.week_44.demo ask q08 --pipeline graph
python -m labs.week_44.demo ask q13 --pipeline graph --model base
python -m labs.week_44.demo ask q13 --pipeline graph
python -m labs.week_44.demo compare
python -m labs.week_44.demo compare --set heldout
python -m labs.week_44.demo tune
python -m labs.week_44.demo update
python -m labs.week_44.demo access
python -m pytest tests/test_week44_graphrag.py -q
```

To tune the real model, make a separate environment, install
`labs/week_44/real/requirements.txt` and run:

```shell
python -m labs.week_44.real.finetune --out runs/w44
```

The first run downloads a model of about 90 MB. No GPU is needed.

## Know what this lab proves

It proves the mechanics: how names split or invent links, how a walk collects
evidence that similarity misses, what a report can and cannot answer, how
restricted facts leak through edges, how the ranking loss moves words, and how
a mixed index fails quietly. The real-model run shows that the tuning result
is not just a feature of the toy model.

It does not show how well a language model extracts a graph from messy text.
The lab's documents are short and its patterns fit them exactly. "Complete"
means the evidence reached the generator, not that the answer was right. The
question sets are small and written by the author of the system. The call
counts are counts, not prices.

## Common failure modes

- **Building a graph for lookups.** Most questions need one passage. Count how
  many of yours need more.
- **Extracting everything.** A graph with no fixed types fills up with nodes
  such as "the team" and "issue".
- **Expecting OWL to reject bad facts.** It infers from them. Checking needs
  SHACL, database constraints or code.
- **Merging on similar names alone.** One bad merge corrupts every path
  through it.
- **Answering counts from summaries.** The totals look exact and are not.
- **Filtering access at the end.** The facts have already been copied.
- **Tuning on model-written questions that copy the passage.** The model
  learns word overlap, which it already had.
- **Reporting one average.** It hides what broke.
- **Changing the query model alone.** Nothing fails loudly.

## Interview answer

> **"Our RAG system fails on some questions. Would you use GraphRAG or
> fine-tune the embedding model?"**
>
> I'd look at the failures first, because those fix different problems. For
> each failed question I'd find the right documents by hand. If one document
> answers it but ranks low because users say it differently, that's a
> vocabulary gap. I'd try hybrid search and a glossary, then tune the
> embedding model on real query and passage pairs with the multiple-negatives
> ranking loss, filtered hard negatives, and a test set split into taught
> terms, untaught terms and questions that already worked. If the answer is
> spread over several documents linked by names, that's a relationship gap.
> I'd extract a small set of typed relationships, merge names carefully, and
> add graph search beside vector search for those questions only. If people
> want totals, I'd extract a table and query it. I'd build community reports
> only for open-ended questions about the whole collection, because they cost
> model calls up front and go stale. Whatever I add, access rules have to
> cover the edges and summaries, and a new embedding model means a rebuilt
> index.

Follow-ups to prepare: what an ontology is and how it differs from a knowledge
graph; how local and global search differ; how you would
measure extraction quality; what happens to the graph when a document is
deleted; why in-batch negatives need no labels; how you would find false
negatives; and how you would release a new embedding model with no downtime.

## Independent exercises

1. Fix the router's "main shaft" mistake without breaking the broad
   questions. Then write three questions that might break your fix.
2. Add a report field that counts causes by site. Which broad question does
   it repair, and how much longer do the reports become?
3. Change `Graph.paths` to keep every shortest path to a node. The held-out
   question on PC-3 contractors should become complete. What happens to the
   mean number of words? The held-out set is no longer held out after this,
   so write five new questions.
4. Teach the model the four untaught slang words with three queries each.
   Does anything else get worse?
5. Merge entities using embedding similarity alone, with a threshold. Find a
   threshold that merges *Northline* with *Northline Services* and keeps the
   two Kestrels apart, or show that none exists.
6. Add a *located at* link from turbine to site to `ontology.toml`. Should a
   turbine be allowed two sites? Write one proposed fact that is accepted and
   one that is refused.
7. Tune the real model with `--nested 384 128 64` and decide which size you
   would serve.

## Finish with evidence

Keep these in your portfolio:

- five failed questions, each labelled as a relationship gap, a vocabulary
  gap or a count;
- the `resolve` table and your merging rule;
- one full graph path with its source sentences;
- the three-group results before and after tuning, from the real model if you
  ran it;
- the held-out table and an explanation of its miss; and
- a one-page decision: what you would build first for a system you know, and
  what you would leave out.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Sort failures first. Spread-out evidence is a relationship gap, and different words for the same thing is a vocabulary gap.</li>
<li>GraphRAG extracts typed relationships, merges names, clusters the graph and writes reports before any question arrives.</li>
<li>Local search follows links from an entity. Global search combines reports. Counts belong in a table.</li>
<li>Merging too few names splits evidence, and merging too many invents links. Merge within a type and keep the original names.</li>
<li>An ontology holds the rules for types and links, and a knowledge graph holds the facts. Use it to give each link one name and to check what a model extracts.</li>
<li>Edges and reports carry restricted facts, so apply access rules before indexing or on every edge.</li>
<li>The ranking loss needs only pairs. Avoid duplicates in a batch and filter hard negatives that are really right.</li>
<li>Test taught terms, untaught terms and plain questions separately. The model learns the words you teach.</li>
<li>A new embedding model means a rebuilt index, a version check and new thresholds.</li>
</ul>
</div>

## Sources and further reading

Checked on 22 December 2026, and the ontology sources on 23 December 2026.

- Edge and others, [From Local to Global: A Graph RAG Approach to Query-Focused Summarization](https://arxiv.org/abs/2404.16130) (2024, revised 2025). Source for the index design, Leiden communities, map-reduce answers, chunk-size result and token savings.
- Microsoft, [GraphRAG documentation](https://microsoft.github.io/graphrag/) and [repository](https://github.com/microsoft/graphrag). Source for standard and fast indexing, the 75% extraction estimate, local, global and DRIFT search, and the maintenance notice.
- Microsoft Research, [LazyGraphRAG: Setting a new standard for quality and cost](https://www.microsoft.com/en-us/research/?p=1106013). Source for the 0.1% indexing figure and its evaluation setup.
- Han and others, [RAG vs. GraphRAG: A Systematic Evaluation and Key Insights](https://arxiv.org/abs/2502.11371) (2025). Source for results by question type, the 66% entity coverage and judge position bias.
- Xiang and others, [When to use Graphs in RAG](https://arxiv.org/abs/2506.05690) (2025). Source for results by task difficulty.
- Gutiérrez and others, [From RAG to Memory](https://arxiv.org/abs/2502.14802) (2025), the HippoRAG 2 paper.
- W3C, [RDF Schema 1.1](https://www.w3.org/TR/rdf-schema/) and [OWL 2 Primer](https://www.w3.org/2012/pdf/REC-owl2-primer-20121211.pdf) (2012). Source for domain and range as inference and for the open-world assumption.
- W3C, [SHACL 1.2 Core](https://www.w3.org/TR/2026/WD-shacl12-core-20260828/), a working draft.
- Neo4j, [Knowledge Graph Builder guide](https://neo4j.com/docs/neo4j-graphrag-python/current/user_guide_kg_builder.html). Source for schema types, patterns and pruning.
- da Cruz and others, [Ontology Learning and Knowledge Graph Construction](https://arxiv.org/abs/2511.05991) (2025). Source for the comparison of graphs with and without an ontology.
- [Sentence Transformers training overview](https://sbert.net/docs/training/overview.html) and [hard-negative mining](https://sbert.net/docs/package_reference/util/hard_negatives.html), version 6.3.0. Source for the trainer, the no-duplicates sampler and the margin settings.
- Moreira and others, [NV-Retriever: Improving text embedding models with effective hard-negative mining](https://arxiv.org/abs/2407.15831) (2024). Source for margin-based filtering, as cited in the Sentence Transformers documentation.
- Kusupati and others, [Matryoshka Representation Learning](https://arxiv.org/abs/2205.13147) (2022). Source for training vectors that can be shortened.
- Marram Wind, its sites, suppliers, slang and documents are fictional and were written for this course.
