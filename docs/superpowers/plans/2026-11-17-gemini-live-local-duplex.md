# Gemini-Live Local Full-Duplex Voice Pipeline Implementation Plan

> **For agentic execution:** Execute strictly via TDD (RED → GREEN → VERIFY) across each slice. Preserve existing mock contracts (`test_tts.py`, `test_professional_tts.py`, `test_speech_pipeline.py`, `test_streaming_bargein.py`, `test_docent_emotion_and_pointing.py`) and offline standalone runtime in `/Users/ritvik/Applications/AstroSage.app`.

**Goal:** Eliminate inter-sentence pitch shifting, voice dragging, audio stuttering, and post-text wait stalls so local offline AstroSage feels like Google Gemini Live: immediate spoken start during LLM generation (~750–1,050 ms end-of-speech to first audio vs 5,000–7,000 ms previously), one consistent charismatic conversational voice, continuous jitter-free WebAudio `AudioWorklet` PCM playback, and full-duplex hands-free barge-in interruption.

---

## Root-Cause Measurements (Verified 2026-11-17 on M4)

| Symptom | Measured Root Cause |
| :--- | :--- |
| **Pitch shifts across sentences** | 7 VoiceDesign anchors varied up to `+111 Hz` (`docent_warm_guide.wav` `161.1 Hz` → `docent_excited.wav` `272.7 Hz`); `CustomVoice` also swapped between `Vivian`, `Serena`, and `Ryan` mid-reply, and `0.6B` had `F0 ± 42–61 Hz` with `8–24` sudden jumps/sentence. |
| **Voice drags (`10.0–12.5 cps`)** | Both `0.6B-Base-4bit` (`10.6–12.2 cps`) and `0.6B-CustomVoice-4bit` (`10.0–12.5 cps`) spoke ~35–40% slower than crisp conversation (`16–22 cps`); `docent_sad.wav` (`11.49s`, `37.3%` silence) dragged every conditioned turn down. |
| **Stuttering & clicks** | Frontend created a new `new Audio(URL.createObjectURL(blob))` HTMLMediaElement on every chunk (`onended` → decode → play), resetting Chromium audio output and stalling between chunks, while `allow_barge_in=False` blocked natural speech interruption. |
| **Wait until text finishes** | `480 ms` VAD pause + `957 ms` `whisper-large-v3-turbo-q4` + waiting for FULL sentence terminators (`. ! ?`) in `speech_pipeline.py` + `2,700–4,310 ms` synchronous `stream=False` TTS (`5–7 s` silent stall after text already finished on screen). |

## Measured Replacement Stack (100% Local & Apache-2.0)

- **Streaming TTS Primary**: `mlx-community/Soprano-80M-bf16` (`210 MB`, `Apache-2.0`, `32 kHz` Vocos):
  - `206–280 ms` total for `3.65s–4.61s` speech (`RTF = 0.049–0.068`, **20× real-time**), **`114 ms`** for a 31-char opening clause, **`19.2–22.1 cps`** crisp human pacing, consistent single persona F0 (`202–220 Hz`), zero dead-air drags.
  - True streaming token generator (`model.stream_generate` → sliding-window or rapid clause Vocos decoding) + Kokoro-82M fallback + optional Qwen3 engine selector preserved.
- **Fast Local STT**: Default to locally cached `mlx-community/whisper-small-mlx-q4` (**`197 ms`** vs `957 ms` = **4.8× faster**), configurable via `ASTROSAGE_WHISPER_MODEL`.
- **LLM Clause Streaming**: Keep `astrosage:8b` pre-warmed (`256 ms` TTFT); flush first natural spoken clause (`>= 5 words` on `, ; : —` or `. ! ?`) immediately into TTS instead of waiting for full sentence punctuation (~`450–750 ms` warm first clause).
- **Gemini-Live Browser Audio Architecture**: `AudioWorkletNode` (`pcm-player-worklet.js`, continuous `Float32` ring buffer, sample-rate agnostic via linear resample or `32 kHz` match + instant `clear` on `interrupted`) + continuous echo-cancelled mic with full-duplex barge-in (`allow_barge_in=True` in `automatic`/`patient` modes, mic active during `SPEAKING`).

---

### Task 1: Fast Clause Flushing & Streaming Audio Protocol (`backend/speech_pipeline.py`)
- Add `take_clauses(buffer, final=False, first_chunk=False)`:
  - When `first_chunk=True`: flush early on first natural clause boundary (`, ; : —` with `>= 5 words`, or any sentence boundary `. ! ?` with `>= 3 words`, avoiding splits inside decimals/abbreviations/`Mr.`).
  - Subsequent chunks: flush on sentence boundaries OR long clauses (`>= 12 words` at punctuation) to overlap LLM + TTS continuously while keeping natural prosody boundaries.
- Support streaming TTS generators (`tts.stream_audio(clause, emotion=...)` yielding raw PCM16 frames OR falling back seamlessly to `tts.generate_audio(...)` for existing WAV mocks/Kokoro), emitting ordered audio packets via `send_audio` with zero sentence-boundary blocking.
- Unit tests in `backend/tests/test_speech_pipeline.py` & `test_gemini_live_pipeline.py` confirming clause flushing triggers before `.` arrives, short interjections (`"Whoa!"`) merge cleanly, and cancellation halts mid-clause.

### Task 2: `SopranoLiveTTS` Engine (`backend/tts.py`, `backend/services/emotion_engine.py`)
- Add `SopranoTTS` (`mlx-community/Soprano-80M-bf16` offline snapshot resolver → HuggingFace fallback) inside `backend/tts.py`:
  - `sample_rate = 32000`, single warm consistent persona (`temperature=0.3`, `top_p=0.95`, `repetition_penalty=1.2`), subtle text-punctuation prosody shaping rather than jarring speaker switches or artificial white-noise DSP.
  - Implement both `generate_audio(text, emotion=None)` (WAV bytes for REST/audition/DeepDive compatibility) and `stream_pcm(text, cancelled, emotion=None)` (yields incremental `pcm_s16le` chunks using `stream_generate` + incremental sliding hidden-state Vocos decode with overlap-add crossfade so even long sentences begin emitting PCM in `~80–120 ms`).
- Default `ProfessionalTTS.active_engine = "soprano"` (supporting `"soprano" | "kokoro" | "qwen3"` via `set_engine`), with clean pre-warmup on startup and automatic fallback to `Kokoro Expressive` when offline/unavailable.
- Keep `Qwen3TTS` & `test_tts.py` / `test_professional_tts.py` mock contracts 100% green.

### Task 3: Full-Duplex Barge-In, Fast STT & Binary PCM Streaming (`backend/stt.py`, `backend/speech_detection.py`, `backend/server.py`)
- **`stt.py`**: Default `MODEL_NAME` to local snapshot of `mlx-community/whisper-small-mlx-q4` (`~197 ms`) if present (else fallback `whisper-large-v3-turbo-q4`), honoring `ASTROSAGE_WHISPER_MODEL`. Call `warmup_stt()` in server lifespan so first spoken turn has zero cold compile stall.
- **`speech_detection.py`**: Set `normal` mode `silence_duration_ms = 320` (with strong resume protection so rapid natural breaths aren't clipped, `patient` stays `1600–2000 ms`), and tune `barge_in_threshold = 0.62`, `barge_in_rms_threshold = 0.008`, `onset_frames_barge_in = 4` so user speech interrupts cleanly while speaker output stays suppressed by hardware AEC.
- **`server.py`**:
  - Default `allow_barge_in=True` on `/ws` (`automatic` & `patient` voice modes, configurable via `voice_settings`).
  - On `vad_state: speech_start (barge_in=True)`: cancel `current_task`, abort active TTS stream cleanly, emit `{type: "interrupted", turn_id}`, and immediately capture the interrupting utterance!
  - Stream binary audio over `/ws` cleanly: emit `{type: "audio_stream_start", format: "pcm_s16le", sample_rate: 32000, turn_id}` followed by raw `pcm_s16le` frames (or keep WAV compatibility for `audition_emotion` / mocks), ending with `{type: "audio_done", turn_id}`.
  - Remove artificial `stream_answer` post-blocking stalls; run visual lookup purely asynchronously off the critical speech path.

### Task 4: Gemini-Live `AudioWorklet` Gapless Player & Duplex Turn State (`frontend/public/audio/pcm-player-worklet.js`, `frontend/src/audio/pcmPlayer.js`, `frontend/src/audio/turnState.js`, `frontend/src/audio/useS2SVoiceSession.js`)
- Create `frontend/public/audio/pcm-player-worklet.js`:
  - `AudioWorkletProcessor` maintaining a lock-free float32 ring buffer with automatic linear resampling from source rate (`32000`/`24000`) to `AudioContext.sampleRate`, smooth `3 ms` fade-in/fade-out on start/interrupt, automatic `"drained"` notification to main thread when buffer hits empty after `audio_done`, and zero-gap continuous playback across multi-clause turns (**kills `<audio>` decode stutter permanently**).
- Update `turnState.js` & `useS2SVoiceSession.js`:
  - Keep echo-cancelled mic open during `SPEAKING` in `automatic`/`patient` modes (while suppressing raw frames only in `manual` mode or during external Deep Dive `<audio>` playback unless user triggers Stop), matching Gemini Live half-to-full-duplex interruptible feel!
  - On `{type: "interrupted"}` or local barge-in: send `clear` to `pcm-player-worklet` immediately (`< 5 ms` silence).
  - Preserve existing WAV blob fallback for `audition_emotion` or legacy WAV messages so `DeepDiveView` & all `24/24` frontend tests keep working and add unit tests in `frontend/tests/` covering `pcmPlayer` ring-buffer/interrupt & duplex turn-state transitions.

### Task 5: End-to-End Verification & `/Users/ritvik/Applications/AstroSage.app` Deployment
- Run full backend test suite (`unittest discover -s tests -p "test_*.py" -v`) + frontend test suite (`node --test tests/*.mjs`) + `npm run build`.
- Run a live offline latency harness on real `astrosage:8b` + `Soprano-80M` + `whisper-small-mlx-q4` verifying end-to-end TTFA < 1.1s warm, `F0` consistency, `>= 17 cps` speaking pace, and instant barge-in cancellation.
- Run headless browser verification (Chrome/Playwright if available) on interactive Q&A + voice engine state transitions.
- Sync `frontend/dist` and `backend/` into `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`, verify `codesign --verify --deep --strict`, update `PROJECT_MEMORY.md` & `walkthrough.md`.
