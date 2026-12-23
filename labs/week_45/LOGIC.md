# Week 45 logic

The lab is offline and deterministic. No model is called.

- **Example.** `fixture/` is the fictional Quillhaven Libraries' package, with
  settings, SQL, a template, docs and its own passing tests. It was written to
  contain each trap: an import alias, one method name in four classes, a call by
  name, a setting used in four kinds of file, and a rule stated only in prose.
- **Graph.** `graph.build` parses Python with `ast`. It indexes functions,
  classes and methods in `.py` files only. Calls are resolved from imports,
  aliases, argument annotations, constructors, `self` and loops over an argument
  annotated `list[T]`. A method call that can't be resolved is stored with
  `sure=False` if its name exists somewhere. `callers`, `callees` and `walk`
  never return unsure calls. `guesses` does.
- **Walk.** Breadth-first, each symbol expanded once, up to `HOPS` (5) levels.
- **Freshness.** `stale` compares file hashes. `prepare` builds the graph first
  and then applies a job's `edit`, so the index is old for t09.
- **Jobs.** `data/tasks.toml` holds twelve. `need` lists lines that must be in
  the context. Each snippet must match exactly one line of its file.
- **Strategies.** All get the same symbol and search word.
  - `files` and `windows` search, read, and for impact and flow jobs search
    again for the names that turned up. They take those names from a fresh
    graph, which stands in for a model that reads without mistakes.
  - `lines` sends only matching lines from one search.
  - `map` sends every signature and the named symbol's body.
  - `graph` answers only from the index, even if it is old.
  - `routed` rebuilds an old index, asks it, and adds the matching lines from a
    search. It skips the search for jobs of kind `define`.
- **Tokens.** Characters divided by four, rounded up, over the text as it
  would be sent, with line numbers. Tool descriptions are not counted.
- **Session.** `session.py` adds up the input of every request in `session.toml`.
  Sizes are illustrative. The weighted cost uses the two cache prices and
  ignores output and expired caches.
- **Commands.** `data/commands.toml` is the source of the lesson's tables. A test
  checks that each row appears there and that the review date matches.

Headline numbers are locked in `tests/test_week45_code_graph.py`.
