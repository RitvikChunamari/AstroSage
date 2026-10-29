# Speech personalization: collection and evaluation

No cerebral-palsy-specific weights have been trained. Whisper is a general model;
confidence thresholds and vocabulary substitution are not fine-tuning. The old
fuzzy substitutions have been removed to preserve the speaker's intended words.

## Collect locally

In AstroSage, turn off the conversation microphone and choose Speech setup.
Obtain the speaker's agreement, record a comfortable short utterance, listen back,
and write an accurate transcript. Preserve repetitions; never guess unclear words.
Discard unclear samples. Save only after review. A communication partner may help.
Record multiple short sessions on different days and under representative microphone
conditions; avoid fatigue. There is no assumed minimum that guarantees accuracy.
Closing and reopening setup starts a new session. No diagnosis or name is required.

The Mac app stores samples in `~/Library/Application Support/AstroSage/cache/speech-samples`.
The development app defaults to `backend/cache/speech-samples`. Each UUID directory
contains `audio.wav` and `metadata.json`. Delete that directory to remove a sample.
These recordings are not uploaded, automatically collected from conversations,
or included by the app packaging script. Back them up privately if desired.

## Lock an evaluation split

Run from the backend directory using its Python environment:

```sh
venv/bin/python tools/evaluate_speech.py prepare --samples /path/to/speech-samples --manifest /path/to/split.json
venv/bin/python tools/evaluate_speech.py evaluate --samples /path/to/speech-samples --manifest /path/to/split.json --output /path/to/baseline.json
```

At least two recording sessions are needed to separate training and evaluation.
The split is by session and refuses to overwrite an existing manifest. Keep evaluation
samples out of training, including augmentations. Audio hashes detect later changes.
Reports include word error rate and the share of utterances needing review/rejection.
Also assess whole-question meaning, short utterances, pauses, quiet speech, and realistic
background noise with the intended speaker. WER alone cannot establish usability.

When sufficient representative data exists, train a personalized candidate using
only the training portion, convert it to an MLX-compatible Whisper checkpoint,
and evaluate against this same held-out set by setting `ASTROSAGE_WHISPER_MODEL`
to the local candidate path. Do not replace the production model merely because
training loss improves. Compare failures and practical use with the speaker first.
Actual training and severe-dysarthria validation remain pending real recordings.

## Recording choices

Automatic capture uses browser echo/noise suppression, a gentle high-pass filter,
adaptive loudness onset, then local Silero speech verification before Whisper.
Longer pauses waits 3.5 seconds instead of 1.2 seconds. Manual capture keeps audio
until Send recording (up to 59 seconds), disables browser noise suppression, and
allows low-VAD-confidence speech to reach transcription for review. Automatic gain
is disabled to avoid amplifying room noise. No hard decoder phrase blacklist is used.

Automatic listening pauses during the app's spoken answer and for a short tail;
press Stop to interrupt, then speak. A single microphone cannot reliably identify
who intended to speak or separate nearby human speech. Use manual recording in
shared rooms. These controls are accommodations, not evidence of clinical efficacy.
