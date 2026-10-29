# Voice and latency review — 2026-10-15

## Changes

Active speech engine changed from Qwen3 0.6B / Ryan with random sampling to existing local full-precision Kokoro ONNX / bm_george, fixed speed 1.0. The astronomy model remains astrosage:8b (8B Q4_K_M); there was no switch to a smaller answer model. No paid services were introduced.

Text now streams independently from ordered sentence synthesis. Image requests no longer block the answer. Startup warms speech inference and loads the answer model. Transcription runs in a dedicated worker rather than blocking the event loop. Session histories are isolated. Exact curated first-turn answers can be reused; approximate matching and automatic caching of generated factual claims are no longer used by the server.

## Measurements on this Mac

Warm local runs; seconds from a text submission to events observed over WebSocket. Not a statistically controlled benchmark or a guarantee across hardware, cold starts, or workloads. Wording varies between model runs. Speech durations differ because the engines have different pacing. No answer-result cache was used for these prompts.

| Case | First text | First audio | All response audio generated |
| --- | ---: | ---: | ---: |
| Before: why stars twinkle | 1.05 | 13.37 | 16.55 |
| After: same prompt | 0.43 | 3.35 | 4.92 |
| After: solar eclipse | 0.32 | 3.86 | 5.80 |
| After: satellite orbit | 0.35 | 3.19 | 4.39 |

The same prompt saw about 75% less time to first audio. Text completion is no longer delayed by TTS, even when speech synthesis is slower than text generation. JSON and WAV artifacts alongside this file retain the actual outputs.

## Checks

- 13 unit tests passed: PCM encoding, empty/invalid speech, bounded exact audio cache, decimals and trailing text, text/speech concurrency, cancellation, and error propagation.
- Two independent Kokoro generations of the same Saturn sentence yielded identical sample counts and max absolute sample difference 0.0 (before the application cache was added).
- Browser Moon query: both WAV segments emitted native playing/ended events; no playback errors. About 8 ms between the first ended event and the next playing event (excludes silence encoded in audio).
- Live interrupt acknowledged in 0.003 seconds; no stale event/audio in the subsequent one-second check; a subsequent question successfully spoke.
- Recorded speech → real Whisper → answer model → voice passed, including interruption, in 10.72 seconds to fully generated response. This is a recorded fixture, not a physical-microphone test.

## Limits and follow-up considerations

Voice identity and speed are fixed; pitch still varies naturally by phoneme and sentence. Identical waveform generation is not proof of subjective voice quality. The user should audition the sample for suitability before public use. Full professional pronunciation/intelligibility testing across astronomy names and accents is not covered by these checks.

The unchanged local astronomy model can still make factual mistakes: the twinkling benchmark gave an incomplete/incorrect explanation of why planets twinkle less (angular extent is the relevant distinction). Removing automatic learned-answer reuse prevents those mistakes from becoming persistent cached knowledge; it does not solve model factual accuracy. Do not characterize these performance checks as a factual-accuracy certification.

Each sentence is synthesized before sending its WAV. First speech still depends on first-sentence length. A CPU inference already in progress is not preemptible, although its result is discarded on cancellation. Exact audio reuse is bounded to 32 MiB and cleared on process restart. Images that exceed the deadline do not update the current view. Ollama may need a cold reload after 30 minutes of inactivity.
