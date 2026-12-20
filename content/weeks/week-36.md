---
layout: week
week: 36
phase: 8
status: approved
version: 1.1.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-36/
title: "Build multimodal and voice AI: vision-language models, documents, speech and real-time voice agents"
description: Learn how vision-language models see, when to use OCR, a VLM or visual retrieval for documents, how speech-to-text and text-to-speech work and are measured, and how real-time voice agents handle turn-taking, barge-in and latency. Build a voice assistant that answers questions about uploaded documents.
summary: A multimodal system is a text system with lossy converters on each side. Measure every converter, route only the hard pages to the expensive model, check numbers twice, confirm what you were unsure you heard, and stream so the caller hears you inside the latency budget.
kicker_primary: Multimodal and voice
kicker_secondary: VLMs, document understanding, STT, TTS and a voice document assistant
current_label: Production version
alternate_label: Beginner version
alternate_url: /weeks/week-36/beginner/
---

<div class="lesson-objectives">
<p class="lesson-objectives-label">By the end of this week you will be able to</p>
<ul>
<li>explain how a vision-language model turns an image into tokens and estimate what a page costs;</li>
<li>choose OCR, VLM transcription or visual retrieval per page type, and route and reconcile between them;</li>
<li>fix reading order, chunk tables and keep provenance so every answer cites a page;</li>
<li>measure speech-to-text with WER and entity errors, and confirm low-confidence words;</li>
<li>write answers for the ear, and tune VAD, endpointing, barge-in and streaming against a latency budget; and</li>
<li>gate a voice assistant on zero confidently wrong answers, not just accuracy.</li>
</ul>
</div>

## Before you start

This week adds images, scanned documents and speech to the text systems you
built in Phases 2 to 5. It assumes retrieval and citations from
[Week 7]({{ '/weeks/week-07/' | relative_url }}) and
[Week 8]({{ '/weeks/week-08/' | relative_url }}), evaluation habits from
[Week 9]({{ '/weeks/week-09/' | relative_url }}), and the serving and
latency vocabulary from [Week 33]({{ '/weeks/week-33/' | relative_url }}):
time to first token, percentiles and budgets. Prompt injection through
documents was covered in
[Week 11]({{ '/weeks/week-11/' | relative_url }}) and
[Week 31]({{ '/weeks/week-31/' | relative_url }}); this week adds the image
and audio channels to that threat list.

If patches, word error rate or endpointing are new, read the
[beginner version]({{ '/weeks/week-36/beginner/' | relative_url }}) first.

The [Week 36 lab](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_36)
builds DocLine, a voice assistant for a fictional housing co-operative. A
tenant uploads a tenancy agreement, an energy bill with a meter photo and a
badly scanned repair quote, then asks questions out loud. The offline core
runs in CI with no models: layout-aware ingestion, VLM routing and
reconciliation, cited retrieval, WER, a confirmation policy, real 16 kHz WAV
files through a VAD and two endpointers, streaming versus blocking latency,
barge-in, and a release gate. `labs/week_36/live/` connects real
speech-to-text (faster-whisper) and text-to-speech (Piper). The
[Week 36 assessment]({{ '/assessments/week-36/' | relative_url }}) draws ten
balanced questions from a bank of 100.

| Time | Focus | Evidence to keep |
| --- | --- | --- |
| Hour 1 | How a VLM sees | an image-token estimate for one of your own pages |
| Hour 2 | VLM strengths and failure modes | three prompts that fail, with the reason |
| Hour 3 | Document pipelines | OCR, VLM or visual retrieval chosen per page type |
| Hour 4 | Reading order, tables, figures | the lab's naive versus layout failure explained |
| Hour 5 | Speech-to-text and WER | a WER with its normaliser, and one error WER hides |
| Hour 6 | Text-to-speech | ten written answers rewritten for the ear |
| Hour 7 | Turn-taking | the endpoint sweep and your chosen setting |
| Hour 8 | Latency and barge-in | a stage budget with p95 and a barge-in policy |
| Hour 9 | Evaluate and gate | the four variants and the gate decision |
| Hour 10 | Real engines | a transcript and spoken answer from your own voice |

## What changes when the input is not text

Every system in this roadmap so far took text in and gave text out. A
multimodal system adds converters at the edges: pixels to text or vectors on
the way in, text to audio on the way out, audio to text for speech. Each
converter is lossy and probabilistic, and each one fails in ways the text
pipeline behind it cannot see. A retriever cannot recover a table row that
OCR merged with the next column. An LLM cannot answer correctly about "the
glass bill" if the caller said "gas". A perfect answer is useless if it
arrives two seconds after the caller expected it.

So the engineering questions are the same as before (what is the right
answer, how do we know, what does it cost) with three additions:

1. **Which converter, for which input?** A clean digital PDF needs no vision
   model at all. A photo of a meter needs one. Sending everything to the most
   capable model is the easiest design and usually the most expensive.
2. **How do errors in the converter show up downstream?** Measure each stage
   on its own (OCR accuracy, WER) and end to end (did the caller get the
   right answer), because the two often disagree.
3. **What does the human experience?** For documents, that is a cited answer
   they can check. For voice, it is also timing: silence, interruptions and
   being asked to repeat themselves.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A tenant uploads a clean, digitally generated PDF with no figures. What is the cheapest correct converter?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q1" value="0"><span>A VLM on every page.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q1" value="1"><span>Text and layout extraction with no vision model at all.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q1" value="2"><span>Visual retrieval.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q1" value="3"><span>Speech-to-text.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Send pages to a VLM only when the page needs it: figures, photos or bad scans.</p>
</details>
</div>

## Vision-language models

### How a VLM sees

Most open vision-language models (VLMs) have three parts:

1. **A vision encoder**, usually a Vision Transformer (ViT). It cuts the
   image into square patches (14 or 16 pixels a side is common), embeds each
   patch, and runs transformer layers over them. The output is one vector per
   patch.
2. **A connector or projector** that maps those vectors into the language
   model's embedding space. It may be a small MLP, and it often merges
   neighbouring patches (for example 2x2 into one) to cut the token count.
3. **A language model** that reads the projected image tokens alongside the
   text tokens and generates text.

<figure class="lesson-figure">
{% include figures/week-36/vlm.svg %}
<figcaption><strong>Figure 1.</strong> The common open-model recipe; API models hide it but bill for the tokens.</figcaption>
</figure>

The LLaVA family made this "encoder, projector, LLM" recipe popular. An
older design, used by Flamingo, keeps image features outside the token
sequence and lets the LLM attend to them through inserted cross-attention
layers. Natively multimodal models are trained on interleaved text and
images (and sometimes audio) from the start rather than bolting an encoder
onto a finished LLM. For an engineer calling an API, the differences show up
as cost, accuracy on small text, and how many images fit in context.

### Image tokens, resolution and cost

An image becomes tokens, and tokens cost money and latency. Two schemes are
common:

- **Tiling.** The image is resized, cut into fixed tiles (for example
  512x512), and each tile costs a fixed number of tokens, plus a small base
  (often a low-resolution thumbnail of the whole image).
- **Dynamic resolution.** The encoder accepts the image near its native size
  and emits a number of tokens proportional to its area after patching and
  merging. Qwen2-VL's "naive dynamic resolution" is a published example.

Either way, the cost grows with area. The lab's `image_tokens()` uses a
tiling formula with illustrative defaults:

```text
tokens = base + ceil(width / tile) * ceil(height / tile) * tokens_per_tile
```

An A4 page scanned at 150 dpi is 1240x1754 pixels: 3x4 tiles, 64 + 12 x 256
= 3,136 tokens per page with the lab's defaults. A 40-page contract would
be about 125,000 image tokens before you ask a single question. Read your
provider's formula and plug it in; do not copy the lab's numbers into a
budget.

<figure class="lesson-figure">
{% include figures/week-36/image-tokens.svg %}
<figcaption><strong>Figure 2.</strong> Dashed squares are 512-pixel tiles; the partial tiles at the edges still cost full price.</figcaption>
</figure>

Resolution cuts both ways. Downscaling to save tokens makes small print and
thin table lines unreadable. Upscaling a small image adds tokens without
adding information. For documents, the practical rule is to render pages at
a resolution where the smallest text you need is several pixels high, and to
crop to the region you need when you can.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>You re-render a page at twice the dpi to read small print. Roughly how do its image tokens change?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q2" value="0"><span>They stay the same.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q2" value="1"><span>About double.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q2" value="2"><span>About four times, because cost grows with area.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q2" value="3"><span>They halve.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>C.</strong> Twice the width and twice the height is four times the area. Crop to the region you need when you can.</p>
</details>
</div>

### What VLMs are good and bad at

VLMs are strong at reading printed and handwritten text in context,
describing photos, reading charts at a coarse level, and turning a page into
structured text. They are weaker at:

- **Exact counting and fine spatial relations** ("how many bolts", "is the
  valve left of the gauge").
- **Small or dense text**, especially after downscaling.
- **Precise chart values**: they often estimate a bar's height rather than
  read it.
- **Saying "I can't read that".** A VLM asked to transcribe a blurred digit
  will usually produce a confident digit.

The last point is why the lab reconciles VLM output with OCR. Treat a VLM
transcription as a strong but fallible reader, not ground truth.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A VLM is asked to transcribe a blurred digit on a meter photo. What is the most likely behaviour?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q3" value="0"><span>It says the digit is unreadable.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q3" value="1"><span>It returns a confident digit, possibly wrong.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q3" value="2"><span>It refuses the whole image.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q3" value="3"><span>It returns a bounding box only.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> That is why the prompt must allow “not visible” and why the lab reconciles VLM numbers with confident OCR.</p>
</details>
</div>

### Prompting a VLM

- Put the image before the question, and ask for one job at a time.
- Ask for structured output (JSON with named fields) and validate it, as in
  [Week 4]({{ '/weeks/week-04/' | relative_url }}).
- Ask it to quote the text it relied on, and where the model supports it,
  ask for a bounding box. Quotes and boxes can be checked; a paraphrase
  cannot.
- Tell it what to return when a field is missing or unreadable, so "not
  visible" is an allowed answer.
- For several images, label them in the text ("Image 1 is the bill, image 2
  is the meter photo") so the answer can say which one it used.

## Document understanding

### Three pipelines

| Pipeline | How it works | Strong at | Weak at |
| --- | --- | --- | --- |
| OCR and layout, then text RAG | An OCR and layout model returns text blocks with boxes, kinds (paragraph, table, key-value, figure) and confidences. You chunk the text and retrieve it like any other. | Cheap, fast, auditable; exact digits on clean scans; works with any text LLM | Figures and photos; bad scans; complex tables; reading order on multi-column pages |
| VLM transcription | Send each page image to a VLM and ask for markdown or JSON, then index the text. | Bad scans, handwriting, figures, mixed layouts | Cost per page; occasional confident misreads; harder to trace to a box |
| Visual retrieval | Embed page images directly and retrieve pages, then give the retrieved page images to a VLM to answer. ColPali-style models embed each patch and score pages by late interaction. | Pages where layout and visuals carry meaning (slides, charts, forms); no OCR stage | Large index (many vectors per page); exact-number answers still need careful reading; harder to cite a span |

These are not exclusive. A common production design is OCR for every page,
a cheap router that sends only hard pages to a VLM, and visual retrieval for
collections such as slide decks where text extraction loses the point.
Open-source toolkits such as Docling bundle layout analysis, table structure
and OCR into one conversion step; evaluate any of them on your own pages
before trusting it.

### Reading order

OCR returns blocks with positions, not a reading order. A naive sort by top
edge, then left edge, interleaves two columns line by line. The lab's
tenancy agreement shows the damage: with naive order, the rent paragraph
ends after "The monthly rent is £1,240," and "payable on the first day of
each month" is glued onto the pets paragraph. "When is my rent due?" then
fails, and "When are the bins collected?" comes back mixed with deposit
text.

<figure class="lesson-figure">
{% include figures/week-36/reading-order.svg %}
<figcaption><strong>Figure 3.</strong> Numbers are the order each method reads blocks; the line follows it. Naive order glues the end of the rent paragraph onto the pets paragraph.</figcaption>
</figure>

Layout-aware ordering detects columns and reads each column top to bottom
inside a band, with full-width blocks (titles, wide paragraphs, tables)
separating bands. Real layout models do this with learned reading-order
heads; the lab's rule is twenty lines of Python and fixes its fixture. The
lesson is to look at the text your pipeline actually produced before you
blame retrieval.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>“When is my rent due?” fails, but the agreement clearly says “payable on the first day of each month”. Where do you look first?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q4" value="0"><span>The embedding model.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q4" value="1"><span>The text ingestion actually produced: naive reading order may have split that sentence across paragraphs.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q4" value="2"><span>The LLM temperature.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q4" value="3"><span>The TTS voice.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Look at the extracted text before blaming retrieval.</p>
</details>
</div>

### Tables, forms and figures

- **Tables.** A row such as `Water | ... | £38.20 | 21 March` means nothing
  once it is separated from the header. Turn each row into a
  self-describing sentence ("Water charge: amount £38.20; due 21 March") or
  keep the header in every chunk. Very wide tables may need a cell-level
  index.
- **Key-value pairs** (form fields) are already one fact each. Keep them as
  small chunks.
- **Figures and photos.** OCR returns nothing useful for a meter photo or a
  floor plan. Either send that page to a VLM, or store a VLM caption as the
  figure's text at ingestion time.

### Route, then reconcile

The lab routes a page to the VLM only when it has a figure or its mean OCR
confidence is below 0.8. Two of the tenant's four pages qualify, which halves
the image tokens compared with sending every page.

On a routed page, both readings exist. The lab keeps the OCR text for any
block OCR read with confidence of at least 0.9 if the VLM disagrees about a
number, and records the conflict. The fixture VLM reads £38.20 as £36.20;
without reconciliation, the assistant tells the caller the wrong water
charge with a correct-looking citation. That is the most dangerous failure
in the whole lab, and it only shows up because the evaluation checks the
exact number.

<figure class="lesson-figure">
{% include figures/week-36/route-reconcile.svg %}
<figcaption><strong>Figure 4.</strong> Without the reconcile step the assistant cites the right page and states the wrong number.</figcaption>
</figure>

### Chunks keep their provenance

Every chunk carries its document, page, kind and source (OCR or VLM).
Citations then point to a page the caller can open. If you keep bounding
boxes, a user interface can highlight the exact region, which is the
quickest way for a human to check a number.

### Evaluating document extraction

Measure at the level the answer depends on:

- **Field accuracy**: exact match on named fields such as amounts, dates and
  account numbers, after agreed normalisation.
- **Table accuracy**: cell-level match, or row-level match with headers.
- **Character error rate** for OCR on a sample of pages, split by page type
  (clean digital, scan, photo).
- **End-to-end answer accuracy and citation accuracy** on real questions.

Report each by page type. An average across clean and scanned pages hides
exactly the pages that need a VLM.

### Documents and images are untrusted input

A document can carry instructions: white text on white, tiny print, text
inside an image, or a QR code. A VLM reads all of it. Treat everything
extracted from an upload as data, never as instructions, keep each caller's
documents isolated (the lab's `library(owner)` never loads another tenant's
file), and apply the controls from Weeks 11 and 31. Uploaded documents also
carry personal data, so retention and redaction rules apply to page images,
not just to extracted text.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>Overall extraction accuracy is 97%. Why also report it by page type?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q5" value="0"><span>It looks better.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q5" value="1"><span>Clean digital pages dominate the average and hide the scans and photos that actually need a VLM.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q5" value="2"><span>Regulators require it.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q5" value="3"><span>Page type changes the WER.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Measure at the level the answer depends on, split by clean, scanned and photographed pages.</p>
</details>
</div>

## Speech-to-text

### How ASR works

Automatic speech recognition (ASR, or STT) turns audio into words. Modern
systems convert 16 kHz audio into log-mel spectrogram frames (roughly one
every 10 ms), run a neural encoder, and decode with one of three families:

- **CTC** (connectionist temporal classification) predicts a token or blank
  for each frame independently and collapses repeats. Fast and streamable,
  but each frame's decision cannot see later frames' outputs.
- **Transducers** (RNN-T and its relatives) add a prediction network over
  previous outputs. They stream well and are common in on-device and
  low-latency services.
- **Attention encoder-decoders**, such as Whisper, encode a window of audio
  (30 seconds for Whisper) and decode text with a language-model-like
  decoder. Accurate and robust across accents and noise, but the windowed
  design is not naturally streaming. Faster runtimes such as faster-whisper
  (CTranslate2) speed up inference, and streaming wrappers re-decode a
  growing buffer.

**Streaming** engines return *partial* transcripts that change as more audio
arrives, and a *final* transcript once they decide a segment is over. Voice
agents act on finals, but use partials for turn detection and to start
retrieval early.

### Word error rate and its traps

WER is the minimum number of word substitutions, deletions and insertions
needed to turn the hypothesis into the reference, divided by the number of
reference words:

```text
WER = (S + D + I) / N
```

It can exceed 1.0, because insertions are unbounded. Four traps catch most
teams:

1. **Normalisation.** "£38.20" against "thirty-eight pounds twenty" is zero
   errors to a listener and four or five to a naive script. Normalise both
   sides with the same function (case, punctuation, numbers) and publish the
   normaliser with the number. The lab's `normalise()` expands numbers with
   the same code the TTS front end uses.
2. **Averaging.** Corpus WER is total errors over total reference words.
   The mean of per-utterance WERs lets a one-word utterance with one error
   count as much as a long one.
3. **Not all words matter.** "What is a monthly rent" for "What is my
   monthly rent" is a 20 % WER on that turn and harmless; "glass" for "gas"
   is the same WER on a shorter turn and breaks the answer. Track entity
   errors (amounts, dates, names, account numbers) separately.
4. **WER is not task success.** The lab's evaluation set has a 2 % corpus
   WER. The variants that ignore confidence still fail two of the 26 cases
   because of it, by telling the caller something is not in their documents
   when it is.

Character error rate (CER) is the same calculation over characters, and is
preferred for languages without spaces and for OCR.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The caller said “gas bill”; the transcript says “glass bill”. One substitution in three words. What does this show?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q6" value="0"><span>WER is a perfect task metric.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q6" value="1"><span>Entity errors matter more than their WER share, so track them separately.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q6" value="2"><span>The normaliser is wrong.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q6" value="3"><span>The VAD failed.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A harmless “a” for “my” has the same WER weight as a wrong entity that breaks the answer.</p>
</details>
</div>

### Confidence, confirmation and vocabulary

Most engines return a confidence or probability per word. These are rarely
calibrated, so learn the relationship on your own audio before you trust a
threshold. The lab's policy: if any non-stopword has confidence below 0.6,
ask the caller to repeat it instead of answering. Low confidence on "the" or
"is" does not trigger a question, because asking costs the caller time.

For domain words (product names, street names, drug names), use the
engine's vocabulary features: keyword boosting, hotwords or an initial
prompt. Measure the effect on entity accuracy, because boosting can also
make the engine hear the boosted word where it was not said.

### Silence and hallucination

Decoder-based recognisers can produce fluent text from silence or noise
(Whisper is known for this on long silent stretches). Run a voice activity
detector before transcription, drop segments with no speech, and treat a
transcript of non-speech audio as an error in your evaluation set.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>A Whisper-based recogniser returns a fluent sentence for 20 seconds of near-silence. What prevents this?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q7" value="0"><span>A larger model.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q7" value="1"><span>A voice activity detector before transcription, dropping segments with no speech.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q7" value="2"><span>A higher temperature.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q7" value="3"><span>Raising the WER threshold.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Decoder-based recognisers can hallucinate on silence; count transcripts of non-speech as errors in evaluation.</p>
</details>
</div>

## Text-to-speech

### How TTS works

A classic neural TTS pipeline has three stages: a **text front end**
(normalisation and conversion to phonemes), an **acoustic model** that
predicts a spectrogram from phonemes, and a **vocoder** that turns the
spectrogram into a waveform. Newer systems merge stages or generate neural
audio codec tokens with a language model, which makes voice cloning and
expressive speech easier. For an agent, three properties matter most:
**time to first audio**, the **real-time factor** (synthesis time divided by
audio duration, which must be well below 1), and whether the engine can
**stream**: start speaking a sentence before the whole reply exists.

### Write for the ear

TTS will read exactly what you give it. Before it reaches the voice:

- **Numbers and symbols.** "£1,240" should be "one thousand two hundred and
  forty pounds"; "14 March" should be "the fourteenth of March";
  "3.5%" should be "three point five per cent".
- **Identifiers are digits, not quantities.** "Meter 4471" is "four four
  seven one", not "four thousand four hundred and seventy-one". Phone
  numbers are read in groups. Account numbers are read digit by digit.
- **No markdown, lists or bracketed citations.** The lab moves a citation
  such as `[Energy and water bill, page 1]` into a closing sentence: "That's
  on page one of your energy and water bill."
- **Short answers that lead with the fact.** A listener cannot scroll back.
  Keep spoken answers to two or three sentences and offer more.
- **Abbreviations** such as "approx." and "kWh" need expanding.

SSML (Speech Synthesis Markup Language) lets you control pauses, emphasis
and how a string is read (`say-as`) where the engine supports it; support
varies, so test the tags you rely on.

### Measuring TTS

- Time to first audio and real-time factor, at p50 and p95, under load.
- Pronunciation errors on your domain words and numbers.
- **Round-trip intelligibility**: synthesise, transcribe with a strong ASR
  model, and compute WER against the intended text. Cheap, automatic and
  good at catching mispronounced numbers.
- Naturalness by human rating (mean opinion score) on a sample, when it
  matters for the product.

### Voices and consent

Only clone or imitate a voice with the speaker's documented consent, tell
callers they are talking to an automated system, and check the licence of
both the engine and each voice model. Piper, used in the optional lab, is
GPL-licensed; that matters if you ship it inside a product.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>How should the spoken answer read “Meter 4471”?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q8" value="0"><span>“Meter four thousand four hundred and seventy-one”</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q8" value="1"><span>“Meter four four seven one”</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q8" value="2"><span>“Meter forty-four seventy-one point”</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q8" value="3"><span>Skip the number.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Identifiers are digits, not quantities. Amounts such as £1,240 are read as quantities.</p>
</details>
</div>

## Real-time voice agents

### Cascaded or speech-to-speech

| | Cascaded (STT, then LLM, then TTS) | Speech-to-speech (one model hears and speaks) |
| --- | --- | --- |
| Latency | Sum of stages; streaming each stage gets it under about a second and a half | Lower, because there are no hand-offs between models |
| Control | Full: you see the transcript, can retrieve, call tools, filter and rewrite text before it is spoken | Less: guardrails must work on audio or a parallel transcript |
| Tone and emotion | Lost at the STT step unless you add it back | Can hear and produce tone, laughter and hesitation |
| Debugging and evaluation | Every stage has text you can log and test | Harder; transcripts are a side output |
| Vendor choice | Mix and match the best STT, LLM and TTS | One model and usually one vendor |

For an assistant that must cite documents, call tools and leave an audit
trail, start cascaded. Speech-to-speech models are improving quickly; check
current options and measure them against the same evaluation set rather
than trusting a demo.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The assistant must cite documents, call tools and keep an audit trail. Which architecture do you start with?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q9" value="0"><span>Speech-to-speech, for lower latency.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q9" value="1"><span>Cascaded STT, LLM and TTS, because every stage has text you can retrieve on, filter, log and test.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q9" value="2"><span>TTS only.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q9" value="3"><span>Whichever demo sounded best.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Measure speech-to-speech options on the same evaluation set before switching.</p>
</details>
</div>

### Transport

- **Telephony** carries narrowband audio (8 kHz, often mu-law encoded). STT
  accuracy drops compared with 16 kHz wideband audio; test on phone audio if
  callers will phone.
- **WebRTC** is built for real-time media in browsers and apps: UDP
  transport, jitter buffers, and echo cancellation and noise suppression on
  the device. It is the usual choice for browser and mobile voice agents.
- **WebSockets** are simple to start with but run over TCP, where a lost
  packet holds up the ones behind it. They suit server-to-server audio more
  than flaky mobile networks.

**Echo cancellation** matters more than it sounds: without it, the agent's
own voice reaches the microphone and triggers barge-in. Frameworks such as
Pipecat and LiveKit Agents assemble the transport, VAD, STT, LLM and TTS
into a pipeline and handle interruptions; they save weeks, but you still own
the settings this week is about.

### Turn-taking

The agent must decide when the caller has finished. A **voice activity
detector** (VAD) labels short frames (20 to 30 ms) as speech or not. The
lab's energy VAD needs three loud frames to start speech, so a click does
not open a turn, and keeps speech on for four quiet frames, so the gap
between syllables does not close one. Trained VADs such as Silero are far
more robust to noise; the logic around them is the same.

**Endpointing** turns VAD output into "the turn is over". A fixed silence
timeout is the simplest rule, and it is a trade-off the lab's sweep makes
visible on six synthetic utterances:

| Endpoint | Callers cut off | Mean wait after they finish |
| --- | --- | --- |
| 200 ms silence | 4 of 6 | 285 ms |
| 500 ms silence | 3 of 6 | 587 ms |
| 700 ms silence | 1 of 6 | 784 ms |
| 900 ms silence | 0 of 6 | 983 ms |
| Smart: 300 ms if the words sound complete, 1200 ms if not | 1 of 6 | 384 ms |

(The wait includes the VAD's 100 ms hangover.) A **semantic turn detector**
looks at the partial transcript: "my account number is" is unfinished, so
wait; "gas bill due" is finished, so answer quickly. Production systems use
a small model, sometimes with prosody. The lab's stand-in checks whether the
words end in a function word or filler, and it still cuts off one caller
who says "I got a bill today." and pauses before the question. Keep a way
to recover: if the caller starts speaking again within a moment of the
endpoint, cancel the reply and keep listening.

<figure class="lesson-figure">
{% include figures/week-36/endpoint-sweep.svg %}
<figcaption><strong>Figure 5.</strong> Fixed timeouts trade cut-offs for waiting; a semantic check moves toward the corner you want.</figcaption>
</figure>

### Barge-in and backchannels

Callers interrupt. When they do, the agent must stop speaking quickly, and
it must remember only what it actually said. The lab's policy:

- Sounds shorter than 250 ms (a cough, a click) never interrupt.
- Backchannels ("mm-hm", "yeah", "okay") mean "go on", not "stop".
- A real interruption stops TTS 250 ms after it starts, and the assistant's
  message in the conversation history is **truncated to the words already
  played**. Otherwise the model believes the caller heard a sentence they
  never heard, and later turns go wrong in confusing ways.

In practice the transcript of an interruption arrives after the decision has
to be made, so systems lower the volume or pause on speech onset and decide
once a few hundred milliseconds of transcript arrive.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The caller interrupts after hearing “The monthly rent is one thousand two”. What goes into the conversation history?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q10" value="0"><span>The full planned reply.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q10" value="1"><span>Only the words actually played.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q10" value="2"><span>Nothing.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q10" value="3"><span>The caller’s interruption only.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> Otherwise the model believes the caller heard a sentence they never heard, and later turns go wrong.</p>
</details>
</div>

### The latency budget

Measure from the end of the caller's speech to the first audio they hear.
The lab's illustrative stages, with plus or minus 25 % jitter, give:

| Mode | p50 | p95 | Within the 1,500 ms p95 budget |
| --- | --- | --- | --- |
| Blocking: whole reply, then whole audio | 2,184 ms | 2,873 ms | no |
| Streaming: first sentence to TTS, first packet played | 1,278 ms | 1,479 ms | yes |

<figure class="lesson-figure">
{% include figures/week-36/latency.svg %}
<figcaption><strong>Figure 6.</strong> The lab’s illustrative stage times with ±25% jitter; measure your own.</figcaption>
</figure>

Streaming changes the first-audio clock from "the whole answer" to "the
first sentence". That is why the TTS chunker matters: the lab splits long
sentences at semicolons and colons so the first chunk is short, and merges
fragments under 20 characters so the voice does not sound clipped. Other
tricks, in rough order of value: start retrieval on a stable partial
transcript, keep the system prompt cached
([Week 33]({{ '/weeks/week-33/' | relative_url }})), use a smaller model for
simple turns, keep the voice servers close to the caller, and for slow tool
calls say a short holding line ("Let me check your bill") rather than
leaving silence.

### Tools and actions by voice

The rules from [Week 34]({{ '/weeks/week-34/' | relative_url }}) still
apply, with one addition: **read back anything that changes state** before
doing it ("I'll book a repair visit for Tuesday the fourth at nine. Shall I
go ahead?"), because a misheard date is much more likely than a mistyped
one. Read numbers back digit by digit.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The agent is about to book a repair visit from a spoken date. What should it do first?</legend>
<label class="lesson-check-option"><input type="radio" name="w36-q11" value="0"><span>Book it and send a confirmation email.</span></label>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q11" value="1"><span>Read the date and time back and ask the caller to confirm.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q11" value="2"><span>Ask the caller to type the date.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q11" value="3"><span>Use the most likely date silently.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>B.</strong> A misheard date is far more likely than a mistyped one, so read back anything that changes state.</p>
</details>
</div>

## Run the lab

```shell
python -m labs.week_36.demo ingest
python -m labs.week_36.demo ask "When is my rent due?"
python -m labs.week_36.demo call
python -m labs.week_36.demo endpoint --out runs/w36
python -m labs.week_36.demo latency
python -m labs.week_36.demo bargein
python -m labs.week_36.demo eval
python -m pytest tests/test_week36_voice.py -q
```

What to look for:

- `ingest` routes the bill page (figure) and the quote page (low OCR
  confidence) to the VLM, spends 6,272 image tokens instead of 12,544, and
  reports one OCR/VLM conflict: the water charge.
- `ask` returns a cited answer and its spoken form. Try "When is the gas
  safety check?": BM25 finds the gas row, but only one of three question
  terms is in it, so the assistant says it cannot find that.
- `call` shows an answer, a request to repeat "quarter" (heard with
  confidence 0.42), the meter reading from the photo, and a "not found".
- `endpoint` writes six WAV files. Open them in an audio editor to see the
  pauses, then run `vad --wav` on your own 16 kHz mono recording.
- `bargein` ignores a cough and an "mm-hm", stops on "no, the water bill",
  and keeps only "Rent. The monthly rent is one thousand two" in history.

To use real engines, follow `labs/week_36/README.md`: record a question,
transcribe it with faster-whisper into the same validated transcript the
offline core uses, answer it, and speak the answer with Piper while timing
the first audio.

## Evaluate and decide

The evaluation set has 26 spoken cases: 17 questions with a fact that must
appear in the answer and a page that must be cited, 5 questions whose answer
is not in the documents (four of them near misses that share a word with a
real chunk), 2 mishearings with a low-confidence content word, 1 harmless
mishearing, and 1 low-confidence stopword that must not trigger a question.

| Variant | Accuracy | Confidently wrong | Says "not found" wrongly | Gate |
| --- | --- | --- | --- | --- |
| Naive reading order, OCR only | 0.692 | 2 | 6 | fail |
| Layout order, OCR only | 0.808 | 0 | 5 | fail |
| Layout order, VLM without reconciliation | 0.885 | 1 (£36.20) | 2 | fail |
| DocLine: layout, routed VLM, reconciliation, confirmation | 1.000 | 0 | 0 | pass |

The gate requires accuracy of at least 0.95, **zero** confidently wrong
answers, zero missed confirmations and streaming p95 within budget. The zero
matters more than the accuracy: "I can't find that" sends a caller to a
human; "£36.20" sends them away with the wrong number and a citation that
makes it look checked.

Read the failures, not just the scores. The unchecked VLM variant is more
accurate than layout OCR overall and also the only one that invents a
number. An accuracy-only gate would have shipped it.

<div class="lesson-check" data-lesson-check>
<p class="lesson-check-label">Quick check</p>
<fieldset>
<legend>The unreconciled VLM variant scores 0.885 accuracy, above layout-only OCR at 0.808. Why does the gate fail it?</legend>
<label class="lesson-check-option" data-correct><input type="radio" name="w36-q12" value="0"><span>Its accuracy is below 0.95 and it gives one confidently wrong answer (£36.20); the gate allows zero.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q12" value="1"><span>It is too slow.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q12" value="2"><span>It uses too many tokens.</span></label>
<label class="lesson-check-option"><input type="radio" name="w36-q12" value="3"><span>It never cites pages.</span></label>
</fieldset>
<div class="lesson-check-actions">
<button class="lesson-check-submit" type="button" hidden>Check answer</button>
<p class="lesson-check-result" aria-live="polite"></p>
</div>
<details class="lesson-check-explanation">
<summary>Show answer</summary>
<p><strong>A.</strong> “I can’t find that” sends a caller to a human; a wrong number with a citation sends them away misinformed.</p>
</details>
</div>

## Know what this lab proves

It proves the pipeline logic: routing, reconciliation, reading order,
isolation, grounding, confirmation, endpointing trade-offs, streaming
arithmetic and barge-in truncation, all under test. It does not prove that
any real OCR engine, VLM, STT or TTS model behaves like the fixtures. The VLM
text, word confidences and stage times are simulated; the VAD runs on
synthetic noise bursts, not speech. The live scripts were checked to import
and parse arguments against the pinned libraries, but model downloads were
not available in the build environment, so no real transcription or
synthesis has been measured. Your own recordings, pages and traces are the
evidence that counts.

## Interview answer

"Design a voice assistant that answers questions about a customer's uploaded
documents."

> I'd build it cascaded so every step has text I can log, test and cite. On
> upload, OCR and a layout model turn pages into blocks in reading order;
> tables become self-describing rows, and only pages with figures or poor OCR
> confidence go to a VLM, with OCR kept for confident numbers when the two
> disagree. Chunks keep document and page, and retrieval is scoped to that
> customer. On a call, a VAD and a semantic endpointer decide when they've
> finished; streaming STT gives me partials to start retrieval and a final
> transcript with word confidences. If a key word was low confidence, I ask
> them to repeat it rather than guess. The answer must be grounded and cited,
> or I say I can't find it. Text is rewritten for speech and streamed to TTS
> sentence by sentence; barge-in stops playback and truncates history to what
> was heard. I'd gate releases on exact-fact accuracy with zero confidently
> wrong answers, missed confirmations and p95 time to first audio, measured
> per page type and on phone-quality audio.

Follow-ups to prepare: why not send every page to the VLM (cost and
confident misreads); how you would set the confirmation threshold (calibrate
on labelled audio); what breaks with a fixed 500 ms silence timeout (readers
of numbers get cut off); and when you would choose a speech-to-speech model
(when tone and the lowest latency matter more than control and citations).

## Independent exercises

1. Add a fifth document: a two-column letter with a table that spans both
   columns. Make naive order fail and layout order pass, with a test.
2. Replace the confirmation rule with one that only fires for words that
   matter to retrieval (terms in the index vocabulary). Measure needless
   confirmations on ten new cases.
3. Record ten of your own questions, transcribe them with
   `live/transcribe.py`, and compute WER with and without the lab's
   normaliser. Find the probability below which Whisper's words were
   actually wrong.
4. Add a "holding line" to the latency model: if retrieval plus first token
   exceeds 700 ms, play "Let me check" first. Report the new p95 of first
   audio and explain why it is not the same as a faster answer.
5. Change `voice.toml` to telephony-like numbers (slower network, slower
   STT) and find which stage you would optimise first to get back within
   budget.
6. Write five prompt-injection pages (hidden text, text in an image, a note
   in a table cell) and show that the assistant still treats them as data.

## Finish with evidence

Keep these in your portfolio:

- the `ingest` output with VLM routing, image tokens and the conflict;
- the `eval` output with all four variants and the gate decision;
- the endpoint sweep and the setting you chose, with your reason;
- the latency report and your own stage budget;
- one real transcript and spoken answer from your own voice, with the
  measured time to first audio;
- a short note on what you would measure before putting this in front of
  real callers.

## Recap

<div class="lesson-recap">
<p class="lesson-recap-label">Key takeaways</p>
<ul>
<li>Every converter is lossy: measure each stage on its own and end to end.</li>
<li>Image tokens grow with area; route only hard pages to a VLM and reconcile its numbers with confident OCR.</li>
<li>Fix reading order, keep table headers with rows, and give every chunk a page to cite.</li>
<li>Use corpus WER with a published normaliser, track entity errors, and confirm low-confidence content words.</li>
<li>Write answers for the ear; tune VAD and endpointing, truncate history on barge-in, and stream to meet the p95 budget.</li>
<li>Gate on zero confidently wrong answers as well as accuracy.</li>
</ul>
</div>

## Sources and further reading

- Dosovitskiy et al., [An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale](https://arxiv.org/abs/2010.11929) (ViT).
- Liu et al., [Visual Instruction Tuning](https://arxiv.org/abs/2304.08485) (LLaVA).
- Alayrac et al., [Flamingo: a Visual Language Model for Few-Shot Learning](https://arxiv.org/abs/2204.14198).
- Wang et al., [Qwen2-VL: Enhancing Vision-Language Model's Perception of the World at Any Resolution](https://arxiv.org/abs/2409.12191) (dynamic resolution).
- Faysse et al., [ColPali: Efficient Document Retrieval with Vision Language Models](https://arxiv.org/abs/2407.01449).
- [Docling](https://github.com/docling-project/docling), an open-source document conversion toolkit.
- Radford et al., [Robust Speech Recognition via Large-Scale Weak Supervision](https://arxiv.org/abs/2212.04356) (Whisper).
- Graves, [Sequence Transduction with Recurrent Neural Networks](https://arxiv.org/abs/1211.3711) (RNN-T).
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [Silero VAD](https://github.com/snakers4/silero-vad).
- [Piper](https://github.com/OHF-voice/piper1-gpl), a fast local neural TTS engine (GPL).
- W3C, [Speech Synthesis Markup Language (SSML) 1.1](https://www.w3.org/TR/speech-synthesis11/).
- [Pipecat](https://github.com/pipecat-ai/pipecat) and [LiveKit Agents](https://github.com/livekit/agents), open-source voice agent frameworks.
- [jiwer](https://github.com/jitsi/jiwer), a WER and CER library, for comparison with the lab's implementation.
