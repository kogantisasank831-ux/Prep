# Week 36 logic

The lab builds DocLine, a voice assistant that answers a caller's questions
about documents they uploaded: a tenancy agreement, an energy and water bill
with a meter photo, and a badly scanned boiler quote. Tollgate Housing
Co-operative, Larkspur Energy, Hollin Heating and every name and number are
fictional. Everything in CI is offline and deterministic; `live/` holds
optional real STT and TTS scripts.

- **Documents.** Pages arrive as layout-aware OCR blocks (kind, 0-1000 bbox,
  text, confidence). Naive reading order sorts by (y, x) and interleaves the
  tenancy's two columns; layout order treats blocks wider than 600 as band
  separators and reads each band's left column before its right. Table rows
  become one sentence each that repeats the column names. Paragraphs start at
  heading blocks.
- **VLM routing.** A page goes to the (simulated) VLM if it has a figure or
  its mean OCR confidence is below 0.8. Only those pages are charged image
  tokens: `base + ceil(w/tile) * ceil(h/tile) * tokens_per_tile` after
  downscaling the longest side to 2048 px. Defaults (512 px tiles, 256 tokens
  per tile, 64 base) are illustrative, not a provider's prices.
- **Reconciliation.** On a VLM page, a block whose OCR confidence is at least
  0.9 keeps its OCR text if the two readings disagree on any number; the
  conflict is recorded. The fixture VLM misreads £38.20 as £36.20 to show why.
- **Isolation.** `library(owner)` only ingests that caller's documents. A
  fourth document belongs to another tenant and must never be retrievable.
- **Retrieval and answers.** BM25 (k1 1.2, b 0.75) over chunk text with a
  small stop list, synonym map and plural/-ment stemmer. The answerer is
  extractive: table rows and key-value chunks are returned whole; text chunks
  return their best sentence, preferring money for amount questions. It
  abstains unless BM25 >= 1.5 and at least 60 % of the question's distinct
  terms appear in the chunk. The coverage rule is what turns "when is the gas
  safety check?" into "not found". BM25 floors depend on corpus size: a
  one-document caller gets almost no IDF and abstains more.
- **Speech.** Transcripts are validated with Pydantic (time order, 0-1
  confidences, no extra keys). WER is Levenshtein over normalised words
  (numbers expanded, lower case, punctuation removed); corpus WER is total
  errors over total reference words. The assistant asks the caller to repeat
  when a non-stopword has confidence below 0.6.
- **Spoken output.** Money, percentages, day-month dates and plain numbers
  become words; identifiers after "number", "account", "meter" and similar,
  numbers with a leading zero and numbers above 999,999 are read digit by
  digit; UK-style phone numbers are read in digit groups. Citations become a
  closing sentence. TTS chunks end at sentences; sentences over 12 words are
  split at semicolons and colons; chunks under 20 characters are merged.
- **VAD and endpointing.** 16 kHz mono, 20 ms frames, energy threshold -40
  dBFS, 3-frame onset, 4-frame hangover. Fixed silence timeouts from 200 to
  1200 ms are compared with a smart endpoint that waits 300 ms after a
  complete-sounding partial transcript and 1200 ms after one ending in a
  function word or filler. Smart endpointing still cuts off "I got a bill
  today. ... how much is the water" (a known limit, kept in the test).
- **Latency.** `voice.toml` holds illustrative stage times with +/-25 %
  seeded jitter. Blocking = whole answer generated, then whole answer
  synthesised (real-time factor 0.12). Streaming = first sentence generated,
  then first TTS packet. Tokens are estimated at 1.3 per word. Percentiles
  are nearest-rank. The lab's budget is p95 <= 1500 ms from end of speech to
  first audio; streaming passes and blocking fails.
- **Barge-in.** Sounds under 250 ms and backchannels ("mm-hm", "yeah") never
  stop playback. A real interruption stops TTS 250 ms after it starts, and
  the conversation history keeps only the words already played (165 words a
  minute).
- **Gate.** 26 spoken cases. DocLine ships only with accuracy >= 0.95, zero
  confidently wrong answers, zero missed confirmations and streaming p95
  within budget. Naive OCR, layout OCR and unchecked VLM variants each fail
  for a different reason.
