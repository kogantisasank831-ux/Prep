# Week 36 multimodal and voice lab

Build DocLine, a voice assistant that answers a caller's questions about the
documents they uploaded, and decide with evidence whether it is ready. The
co-operative, the energy company, the heating firm and every person and
number are fictional. The rules are in [`LOGIC.md`](LOGIC.md).

## Offline core (runs in CI, no models)

```shell
python -m labs.week_36.demo ingest                      # VLM routing, image tokens, OCR/VLM conflicts
python -m labs.week_36.demo ask "When is my rent due?"  # cited answer and its spoken form
python -m labs.week_36.demo call                        # a simulated call: answer, confirm, not found
python -m labs.week_36.demo endpoint --out runs/w36     # VAD and endpointing sweep; writes WAVs
python -m labs.week_36.demo vad --wav runs/w36/hesitates.wav
python -m labs.week_36.demo latency                     # blocking versus streaming first audio
python -m labs.week_36.demo bargein                     # coughs, backchannels and a real interruption
python -m labs.week_36.demo eval                        # four variants and the release gate
python -m pytest tests/test_week36_voice.py -q
```

The VLM, STT confidences and stage timings are simulated so the lab is
reproducible. They show how the pipeline decides; they are not measurements.

## Real speech engines (optional, CPU is enough)

```shell
python -m venv .venv-w36 && . .venv-w36/bin/activate
pip install -r requirements.txt -r labs/week_36/live/requirements.txt

# Record a 16 kHz mono WAV of yourself asking a question, for example:
#   ffmpeg -f avfoundation -i ":0" -ar 16000 -ac 1 -t 5 question.wav   (macOS)
#   arecord -f S16_LE -r 16000 -c 1 -d 5 question.wav                 (Linux)
python -m labs.week_36.demo vad --wav question.wav
python -m labs.week_36.live.transcribe question.wav --out question.json
python -m labs.week_36.demo transcript --file question.json

python -m piper_tts.download_voices en_US-lessac-medium --download-dir voices
python -m labs.week_36.live.speak "When is my rent due?" --voice voices/en_US-lessac-medium.onnx --out answer.wav
```

`transcribe` writes the same validated transcript the offline core uses, with
Whisper word probabilities as confidences. `speak` sends the answer to Piper
one chunk at a time and prints the time to first audio.

## What has and has not been verified

Verified on 2026-12-20: the offline core, its tests and the CLI; that both
`live/` scripts import against faster-whisper 1.2.1 and piper-tts 1.9.2 and
parse their arguments, and that the library objects they use have the fields
the scripts read (word start, end, word and probability; audio chunk sample
rate, width, channels and int16 bytes).

Not verified here: model and voice downloads (the build environment could not
reach the model host), transcription quality, real timings, and whether
Whisper's word probabilities suit the 0.6 confirmation floor. Measure these
on your own recordings and record what you see.
