# Week 40 logic

Everything is offline and deterministic. No model is called.

- **Data.** `schema.sql` defines nine tables. `database.build` fills them from
  a fixed seed: 6 stores, 18 staff, 120 customers, 60 bikes, 600 rentals
  (Jan to Jun 2026), 1,084 rental lines, 918 payments and 140 service jobs.
  Deliberate traps: `rentals` points at `stores` twice; about one booking in
  six is served by someone from another store; `svc_log.asset_tag` holds
  `bikes.frame_no` with no foreign key; status codes are single letters;
  refunds are positive amounts; a payment covers a whole booking.
- **ERD.** `read_declared` uses `PRAGMA table_info` and `foreign_key_list`.
  `infer_relationships` tests every undeclared non-key column against every
  unique column in another table. A candidate needs at least 95% of values
  found. It is kept only if the column names match or share a word listed
  in `IDENTIFIER_WORDS`. `read_reviewed` adds the kept links.
  `guess_by_name` ignores keys and links any column that has the same name as
  another table's primary key.
- **Paths.** `Erd.paths` returns every shortest path by breadth-first search,
  in schema order, up to five hops. A step from the many side to the one side
  is safe. Any other step can repeat rows, and `fans_out` reports it.
  Self-references are kept in the ERD and skipped in paths.
- **Reader.** Regular expressions pick out metrics, dimensions, filter values,
  a month and a top-N. Each matched phrase is consumed once. Words that are
  neither matched nor in `FILLER` are returned as `unread`.
- **Writer.** Writes one flat SELECT from the first measure's table with LEFT
  JOINs. `names` uses the name-guess graph; `erd` and `notes` use the
  reviewed ERD. `names` and `erd` use the guessed expressions; `notes`
  corrects refunds, cancelled bookings and stored values. The return store
  is chosen when the question says so, otherwise the first path is taken.
  The first draft groups months with `DATE_TRUNC`, which SQLite lacks.
- **Fan-out rule.** A measure is at risk when a table is reached by a
  one-to-many step, or when a second measure lives in another table. With
  `split=True`, each measure gets its own CTE and the totals are combined
  with a FULL JOIN on the dimensions. If a single measure is still at risk,
  the breakdown is refused.
- **Semantic layer.** `semantic.toml` holds nine metrics and seven dimensions,
  validated with Pydantic. `via` lists which relationship to follow. The
  layer raises `NotCovered` for unknown metrics, unread words and raw
  columns, and `UnsafeGrain` for a breakdown that would double count. It
  always compiles with `split=True`.
- **Agent.** Semantic layer first. On `UnsafeGrain`, refuse. On `NotCovered`,
  refuse if words are unread or nothing can be measured; otherwise write SQL
  from the ERD and notes with the grain check. One repair is allowed, and
  only for the `DATE_TRUNC` error. A refusal by the guard is never repaired.
- **Guard.** Copies permitted rows and columns into an in-memory database, then
  connects the agent only to that copy. Customer names, customer emails and
  staff names are left out. Rows are limited to the principal's stores. An
  authorizer allows SELECT, reads, recursion and a short function list; the
  catalogue is denied. Limits: 4,000 characters, 200 rows, and 400 ticks of
  10,000 SQLite instructions. The principal comes from the caller, never from
  the question.
- **Scoring.** Results match when the rows are equal as multisets after
  rounding to 2 decimals, for some ordering of the columns; rankings also
  compare row order. A question with no gold query is correct only if the
  pipeline declines. Outcomes are correct, abstained and wrong.
- **Prompts.** `prompts.py` prints what a model would see at each level.
  `link_tables` keeps the tables on the join paths. Hidden columns never
  appear in a prompt.
