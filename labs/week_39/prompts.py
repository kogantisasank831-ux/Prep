"""Prompt templates for the model versions of the lab's graders.

The offline lab replaces each prompt with a deterministic rule in
``graders.py`` so it runs in CI. When you swap in a model, keep the output
format this narrow and parse it strictly: a grader that can say anything
cannot be thresholded, logged or evaluated.
"""

RELEVANCE = """You grade whether a retrieved passage helps answer a question.
Question: {question}
Passage: {passage}
Reply with one number from 0.0 to 1.0: 1.0 means the passage contains the
answer, 0.5 means it is on topic but does not answer, 0.0 means unrelated.
Reply with the number only."""

SUPPORT = """You check whether a statement is supported by evidence.
Statement: {claim}
Evidence: {evidence}
Reply with exactly one word: full if every fact in the statement appears in
the evidence, partial if some do, none otherwise."""

USEFULNESS = """Rate how well the answer responds to the question, ignoring
whether it is true.
Question: {question}
Answer: {answer}
Reply with one digit from 1 (does not respond) to 5 (fully responds)."""

REWRITE = """Rewrite the question as at most {keep} search keywords.
Question: {question}
Reply with the keywords only, separated by spaces."""

ROUTE = """Classify how much retrieval this question needs.
Question: {question}
Reply with one letter: A if it needs no documents (small talk, arithmetic,
writing help), B if one lookup in the ferry handbook should answer it, C if
it names something that must be looked up first (for example a destination
instead of a route) before the real lookup."""
