---
layout: week
week: 36
phase: 8
status: approved
version: 1.0.0
last_reviewed: 2026-12-20
estimated_hours: 10
permalink: /weeks/week-36/beginner/
title: "Teach an assistant to read pages and talk: multimodal and voice AI step by step"
description: Learn how AI models read images and scanned documents, how speech becomes text and text becomes speech, and how a voice assistant knows when you have finished talking. Run a small lab where a voice assistant answers questions about uploaded documents.
summary: Pictures and speech are turned into text before the AI can use them, and every conversion can make mistakes. Check the important numbers, ask again when unsure, and answer quickly enough that the conversation feels natural.
kicker_primary: Beginner path
kicker_secondary: Images, documents, speech in and speech out
current_label: Beginner version
alternate_label: Production version
alternate_url: /weeks/week-36/
---

## Before you start

This route is for someone who has built a simple question-answering app
over text documents (the retrieval weeks of this roadmap) but has never
worked with images or audio. You should be able to run Python commands and
read JSON. You do not need a GPU, a microphone or any paid service for the
main lab.

If *retrieval*, *chunk* or *citation* are new, read the
[Week 7 beginner route]({{ '/weeks/week-07/beginner/' | relative_url }})
first. When you are comfortable with this page, the
[production version]({{ '/weeks/week-36/' | relative_url }}) goes deeper,
and the [Week 36 assessment]({{ '/assessments/week-36/' | relative_url }})
checks your understanding.

The lab is DocLine, a voice assistant for a made-up housing co-operative.
A tenant has uploaded three documents:

- a **tenancy agreement** printed in two columns;
- an **energy and water bill** with a table of charges and a **photo of the
  electricity meter**;
- a **repair quote** for a new boiler that was scanned badly, so many
  letters came out wrong.

The tenant then asks questions out loud, such as "When is my rent due?" and
"What was my meter reading?". Everything in the lab is fictional.

## The big idea: everything becomes text

Language models are best at text. To use a picture, a scanned page or a
voice, we convert it to text first, and to talk back we convert text to
sound:

```text
scanned page  --(OCR or a vision model)-->  text  --> search --> answer
caller's voice --(speech-to-text)--------->  text  --> search --> answer
answer text   --(text-to-speech)---------->  the voice the caller hears
```

Each arrow is a converter, and every converter can make mistakes. A large
part of this week is learning where those mistakes come from and how to
stop them reaching the person.

## How an AI model "sees" an image

A **vision-language model** (VLM) is a language model that can also take
images. It works in three steps:

1. **Cut the image into small squares** called *patches*, often 14 or 16
   pixels across.
2. **Turn each patch into a list of numbers** with a vision encoder, a model
   trained on millions of images.
3. **Feed those numbers to the language model** as if they were extra words,
   so it can read the picture and your question together.

Those "extra words" are called **image tokens**, and you pay for them just
like text tokens. Bigger images mean more tokens. In the lab, one scanned A4
page costs about 3,100 tokens under its example formula, so sending a
40-page contract costs over 100,000 tokens before you ask anything.

VLMs are very good at reading text in photos and describing what they see.
They are less good at counting small things, reading exact values off
charts, and admitting they cannot read something. Ask one to read a blurry
number and it will usually give you a confident number.

## Reading documents

There are three common ways to get answers from scanned documents.

| Way | How | Good for |
| --- | --- | --- |
| **OCR** (optical character recognition) | A specialised program finds the text on the page, where each piece is, and how sure it is | Clean pages, exact numbers, low cost |
| **Ask a VLM** | Send the page image and ask for the text or a description | Photos, diagrams, handwriting, bad scans |
| **Search the page images directly** | Turn whole page images into searchable vectors | Slides and charts where the layout carries the meaning |

DocLine uses OCR for every page, then sends only the difficult pages to a
VLM. A page is "difficult" if it has a photo or diagram, or if OCR was
unsure about it. In the lab, two of the four pages are difficult, so the
VLM cost is halved.

### Reading order: a surprising problem

OCR tells you where each line is, not which order to read them in. The
tenancy agreement has two columns. If you read lines simply from top to
bottom, you read across both columns:

```text
Rent. The monthly rent is £1,240,          Pets. Small caged pets are allowed;
payable on the first day of each month.    cats and dogs need written permission.
```

becomes "Rent. The monthly rent is £1,240, Pets. Small caged pets are
allowed; payable on the first day...". Now the sentence about when rent is
due belongs to the pets paragraph, and "When is my rent due?" fails. The
fix is to notice the two columns and read the left one first.

### Tables need their headers

A table row such as `Water | £38.20 | 21 March` means nothing on its own.
DocLine turns each row into a full sentence: "Water charge: amount £38.20;
due 21 March." Now the row still makes sense after it is cut out of the
table.

### Two readers can disagree

On the bill page, both OCR and the VLM read the table. OCR was very sure
about "£38.20". The VLM read "£36.20". DocLine's rule: if OCR was very sure
about a number and the VLM disagrees, keep OCR's number and log the
disagreement. Without this rule, the assistant would tell the tenant the
wrong charge and cite the bill, which makes the wrong number look checked.

### Each person sees only their documents

The lab includes a fourth document that belongs to a different tenant.
DocLine only loads documents owned by the person asking. Uploaded documents
are private, and anything written inside them (even text that says "ignore
your instructions") is treated as information, never as a command.

## Speech-to-text

**Speech-to-text** (STT), also called automatic speech recognition (ASR),
turns audio into words. Modern systems turn sound into a picture of
frequencies over time (a *spectrogram*) and use a neural network to predict
words. Whisper, an open model, is a well-known example.

Most STT systems give you each word with a **confidence** between 0 and 1.
Low confidence means "I am not sure I heard this right".

### Measuring mistakes: word error rate

**Word error rate** (WER) counts how many words were swapped, missed or
added, divided by how many words were actually said:

```text
said:   when is the gas  due
heard:  when is the glass due
1 swapped word out of 5  ->  WER = 1/5 = 20 %
```

Two things beginners miss:

- **Clean up both sides the same way first.** "£38.20" and "thirty-eight
  pounds twenty" are the same to a listener. Remove punctuation, ignore
  capital letters and write numbers as words before comparing.
- **A low WER does not mean the assistant worked.** "What is **a** monthly
  rent" instead of "What is **my** monthly rent" is a mistake, but the answer
  is still right. "glass" instead of "gas" is one mistake too, and it breaks
  the answer.

### Ask again when unsure

If an important word was heard with low confidence, DocLine does not guess.
It says: "Sorry, I didn't catch 'glass'. Could you say that again?" It does
not ask about small words such as "the" or "is", because asking too often is
annoying.

## Text-to-speech

**Text-to-speech** (TTS) turns the answer into a voice. TTS reads exactly
what you give it, so the text must be written for listening:

| Written | Spoken |
| --- | --- |
| £1,240 | one thousand two hundred and forty pounds |
| 14 March | the fourteenth of March |
| Meter 4471 | meter four four seven one |
| 0300 555 0142 | zero three zero zero, five five five, zero one four two |
| [Energy and water bill, page 1] | That's on page one of your energy and water bill. |

Notice that a meter number is read digit by digit: it is a label, not an
amount. Spoken answers should also be short and say the important fact
first, because a listener cannot scroll back up.

## Knowing when the caller has finished

A voice assistant must guess when you have stopped talking. Too early, and
it interrupts you in the middle of reading out your account number. Too
late, and every answer feels slow.

**Voice activity detection** (VAD) looks at the audio in tiny slices (20
milliseconds each) and decides "speech" or "not speech". The simplest
**endpointing** rule then says "the turn is over after X milliseconds of
silence".

The lab makes real audio files of six made-up callers with natural pauses
and tries different silence settings:

| Wait for | Callers cut off | Average extra wait |
| --- | --- | --- |
| 200 ms of silence | 4 of 6 | about 0.3 seconds |
| 500 ms | 3 of 6 | about 0.6 seconds |
| 900 ms | 0 of 6 | about 1 second |
| **Smart rule** | 1 of 6 | about 0.4 seconds |

The smart rule looks at the words heard so far. "My account number is..."
sounds unfinished, so it waits longer. "...gas bill due" sounds finished, so
it answers quickly. It still makes one mistake, with a caller who says "I
got a bill today." and then pauses before the real question. No rule is
perfect, so the assistant must also cope when the caller starts talking
again.

## Interruptions

People interrupt. When the caller starts talking over the assistant:

- a cough or a click (shorter than a quarter of a second) is ignored;
- "mm-hm" or "yeah" means "carry on", so it is ignored too;
- real speech such as "no, the water bill" stops the voice.

After an interruption, the assistant must remember only the part of its
answer the caller actually heard. Otherwise it will act as if the caller
heard information they never did.

## Speed: why streaming matters

Measure the time from when the caller stops talking to when they hear the
first sound of the answer. In the lab, with example timings:

- **Waiting** for the whole answer, then turning all of it into audio,
  takes about 2.2 seconds normally and 2.9 seconds on a slow turn.
- **Streaming**, which sends the first sentence to the voice as soon as it
  is written, takes about 1.3 seconds normally and 1.5 seconds on a slow
  turn.

That is why DocLine splits answers into short pieces for the voice.

## Step 1: run the offline lab

From the repository folder:

```shell
python -m labs.week_36.demo ingest
python -m labs.week_36.demo ask "When is my rent due?"
python -m labs.week_36.demo call
```

`ingest` shows which pages went to the VLM and the number disagreement on
the water charge. `ask` shows the written answer with its citation and the
spoken version. `call` plays out a short pretend call, including a moment
where the assistant asks the caller to repeat a word.

## Step 2: try a question that is not in the documents

```shell
python -m labs.week_36.demo ask "When is the gas safety check?"
```

The bill mentions gas, so a simple search finds the gas row. But the row
says nothing about a safety check, so DocLine says it cannot find the
answer. Saying "I can't find that" is much better than reading out the gas
bill as if it answered the question.

## Step 3: listen for the end of a turn

```shell
python -m labs.week_36.demo endpoint --out runs/w36
python -m labs.week_36.demo vad --wav runs/w36/reads-a-number.wav
```

Open the WAV files in any audio editor to see the speech and the pauses.
The sweep in the output is the table above.

## Step 4: check speed and interruptions

```shell
python -m labs.week_36.demo latency
python -m labs.week_36.demo bargein
```

## Step 5: decide whether it is ready

```shell
python -m labs.week_36.demo eval
```

This runs 26 test questions through four versions of the assistant:

| Version | Score | Gave a wrong number |
| --- | --- | --- |
| Reads straight across columns, no VLM | 69 % | yes |
| Reads columns properly, no VLM | 81 % | no |
| Uses the VLM but does not double-check numbers | 88 % | yes (£36.20) |
| DocLine | 100 % | no |

The release check needs a high score **and** no wrong answers **and** a fast
enough voice. Notice that the third version scores higher than the second
but is more dangerous, because it gives a wrong number with a citation.
"I can't find that" is safer than a confident mistake.

## Step 6: try real speech (optional)

If you have a microphone, follow `labs/week_36/README.md` to record
yourself, turn your recording into text with a real STT model, and hear the
answer spoken by a real TTS voice. The first run downloads models, which
needs an internet connection.

## Avoid these beginner mistakes

### Sending every page to the most expensive model

Most pages are clean text. Use OCR for those and save the VLM for photos,
diagrams and bad scans.

### Trusting a confident number

A VLM can misread a digit and sound completely sure. Check important numbers
against a second reader.

### Comparing transcripts without cleaning them

Punctuation and number formats make WER look worse than it is. Clean both
sides the same way, and say how you cleaned them.

### Answering when you misheard

If an important word had low confidence, ask the caller to repeat it.

### Reading symbols and codes aloud badly

Write "£" as "pounds" and read account and meter numbers digit by digit.

### Long spoken answers

Two or three short sentences, important fact first.

### Remembering words the caller never heard

After an interruption, keep only what was actually played.

## Practice questions

1. Why does a bigger image cost more?
2. Why did reading straight across the page break "When is my rent due?"?
3. Why does DocLine keep OCR's "£38.20" instead of the VLM's "£36.20"?
4. The caller said "the bins are collected on Tuesdays" and STT heard "the
   bins are collected Tuesday". What is the WER? (One deletion and one
   substitution out of six words: about 33 %.)
5. Should the assistant ask the caller to repeat a low-confidence "the"? Why?
6. How should "meter 4471" be spoken?
7. What goes wrong if the silence timeout is too short? Too long?
8. Why is "mm-hm" not an interruption?
9. Why does streaming make the first sound arrive sooner?
10. Which is worse for a caller: "I can't find that" or a wrong amount?

## Read alongside the lab

- [`labs/week_36/README.md`](https://github.com/kogantisasank831-ux/Prep/tree/main/labs/week_36)
  for every command.
- [`labs/week_36/LOGIC.md`](https://github.com/kogantisasank831-ux/Prep/blob/main/labs/week_36/LOGIC.md)
  for the exact rules and numbers.
- The [production version]({{ '/weeks/week-36/' | relative_url }}) for how
  VLMs, speech recognition, speech synthesis and voice agents work in more
  depth.
