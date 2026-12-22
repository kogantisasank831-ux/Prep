# Week 41 logic

Two workloads of the fictional Coppergate Appliances: BenchMate, a
tool-using repair assistant, and a nightly job that labels service reports.
The lab is offline and deterministic. `lab.toml` holds the prices, limits
and scenario sizes. Prices and rules were read from the providers' public
documentation on 2026-12-22; recheck them before quoting them.

- **Prompt.** A request is an ordered tuple of blocks (`tools`, then
  `system`, then messages). Token counts are stated, not counted. The key of
  a prefix is a hash of scope, model and every block's kind and text up to
  that point. Breakpoint markers are not part of the key.
- **Lookup.** From the last breakpoint to the first, walk back through the
  blocks and stop at the first live entry. Claude looks back 20 positions,
  counting the breakpoint itself, and a run of `tool_use` or `tool_result`
  blocks is one position. OpenAI compares earlier breakpoints and message
  endings instead of counting blocks, and its guide and SDK reference state
  different maximums, so the lab gives it a window that is never reached.
- **Write.** Entries are written only at breakpoints whose prefix reaches the
  minimum (512 tokens on Claude Sonnet 5.6, 1,024 on GPT-6.2 Sol). A shorter
  prefix is not an error; nothing is cached. Tokens between the hit and each
  breakpoint are billed at that breakpoint's lifetime price. Longer lifetimes
  must come first, and at most four breakpoints are accepted.
- **Lifetime.** Measured from the start of the request. A read restarts
  Claude's 5m and 1h entries and OpenAI's 30m entries. A read of an OpenAI
  12h entry keeps the later of its expiry and 30 minutes from the read; the
  guide does not say that a read restarts the 12 hours, so the lab assumes
  that it does not.
- **Visibility.** An entry can be read once the writer's first token has
  arrived (1.5 seconds here). Claude documents this. The lab applies the same
  rule to OpenAI, whose guide does not state the moment.
- **Usage.** `fresh`, `read`, `written` by lifetime, and `output`. Claude's
  `input_tokens` is `fresh` only; OpenAI's is the whole prompt. A payload
  whose parts exceed its total is rejected.
- **Agent layouts.** Twelve model calls, 20 seconds apart, each adding one
  tool call (140 tokens) and one result (900). `no-cache`; `clock-first` (a
  changing 20-token block after the tools); `static-only` (a breakpoint after
  the manual); `static-and-tail` (that one plus the newest block); `trimmed`
  (the same two, keeping only the last four results); `tail-past-lookback`
  (the same tokens split into 40 text blocks per turn).
- **Miss finder.** Compares two consecutive requests: scope, model, then the
  first block that differs (edited in place, inserted or reordered, removed),
  then a missing breakpoint, a prefix below the minimum, or a new breakpoint
  too far from the last entry. "none" means that the prompt is fine and the
  cause is timing.
- **Lanes.** The job costs `fresh + read + written + output` at list price,
  halved for a batch. "sync, cached" assumes one miss. A batch hit rate is an
  input, not a prediction: Claude documents 30% to 98% as typical, and
  OpenAI's batch guide does not state one. Break-even hit rate is
  `(write - input) / (write - read)`; the batch discount cancels out.
- **Batch pipeline.** `custom_id` is report id, prompt version and a hash of
  the text. The ledger (SQLite) moves items `pending`, `submitting`,
  `submitted`, then `done` or `review`. `submitting` is stored before the
  network call. `recover` adopts an unknown batch whose items are all in
  `submitting`, and otherwise returns them to `pending`. Expired items and
  server errors are resent, three attempts at most. Invalid requests, output
  that stopped early and output that fails validation go to `review`. A result
  is applied only while its item is `submitted` in that same batch.
- **Deadline.** Progress curves say how much of a batch is finished after
  each hour. The job waits until the synchronous lane could only just finish
  the rest, allowing ten minutes for cancelled results to appear, then cancels
  and sends the rest. The lab ignores requests that are in flight at the
  moment of cancellation; both providers bill completed work.

`live/` holds two opt-in scripts that call the real APIs. They need a key and
`--yes`, are excluded from tests, mypy and CI, and were checked only against a
local stand-in server with the real SDKs.
