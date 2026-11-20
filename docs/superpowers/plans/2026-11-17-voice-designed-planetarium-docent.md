# Voice-Designed Planetarium Docent (Option A) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (or subagent-driven-development) to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Design a cohesive, natural human **Planetarium Docent voice persona** once using VoiceDesign (`Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit` / optional `Breeze-TTS-2` comparison spike) into 7 emotion-matched reference audio anchors (`backend/voices/docent/`), and clone that designed docent persona live in real time via `Qwen3-TTS-12Hz-0.6B-Base-4bit` paired with our topic/response-type Auto Tone Mapper.

**Architecture:**
Rather than paying 3B + 2x Classifier-Free Guidance latency per utterance at runtime, we separate **Voice Creation** (one-time VoiceDesign bake producing consistent single-speaker emotional anchors stored in `backend/voices/docent/manifest.json`) from **Live Real-Time Synthesis** (`Qwen3TTS` loading `mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit` directly from its cached snapshot and routing each utterance/sentence to the matching `ref_audio` + `ref_text` anchor via `map_response_tone`, with automatic fallback to `0.6B-CustomVoice-4bit` and `Kokoro Expressive`).

**Tech Stack:** Python 3.14, `mlx_audio.tts` (`Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit`, `Qwen3-TTS-12Hz-0.6B-Base-4bit`, `Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit`), `kokoro-onnx`, FastAPI WebSocket `/ws`, `unittest`.

## Global Constraints
- Apache-2.0 end-to-end for bundled shipping weights (`Qwen3-TTS` VoiceDesign + Base + Kokoro).
- 16 GB Apple Silicon Unified Memory budget alongside `astrosage:8b` (`4.9 GB`) and `Whisper` (`1.5 GB`).
- All offline runtime model resolution must bypass `AstroSage.app`'s `HF_HOME` override by resolving exact snapshot paths under `~/.cache/huggingface/hub/` or bundled app resources.
- Existing contracts (`test_tts.py`, `test_professional_tts.py`, `test_docent_emotion_and_pointing.py`) must remain 100% green.
- Never touch `/Applications/AstroSage 2.app` or leave duplicate staging bundles in `desktop/release/`.

## Review Focus
1. Missing or corrupted `backend/voices/docent/manifest.json` or missing `0.6B-Base-4bit` weights on a clean/Windows machine -> must seamlessly fall back to `CustomVoice` -> `Kokoro Expressive` without raising during startup or speech.
2. Long reference clips (>8s) slowing ICL prefill -> keep each designed docent anchor crisp (`3.5s–6.0s`, mono `24kHz` PCM WAV, trimmed silence) and benchmark warm RTF before bundling.
3. Unit tests injecting `Mock()` into `Qwen3TTS.model` or `ProfessionalTTS.model` -> must not fail iterating `Mock` attributes or mistaking `Mock` for a real MLX model.
4. Locked manual UI emotion (`Sad`, `Happy`, `Excited`, etc.) vs `Auto` mode -> must select the matching designed docent anchor (`docent_sad.wav`, `docent_happy.wav`, etc.).
5. Re-opening `/Users/ritvik/Applications/AstroSage.app` -> must copy `backend/voices/docent/` into `Contents/Resources/runtime/backend/voices/docent/` cleanly and pass `codesign --verify --verbose`.

---

### Task 1: Download & Benchmark VoiceDesign (`1.7B-VoiceDesign-4bit`) + Base Clone (`0.6B-Base-4bit`) Offline

**Files:**
- Modify/Verify: `~/.cache/huggingface/hub/` cached snapshots

- [ ] **Step 1: Pull `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit` and `mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit` cleanly into local HuggingFace cache**

Run:
```bash
"/Users/ritvik/antigravity/AstroSage copy/AstroSage-Web-S2S/backend/venv/bin/python" -c "
from mlx_audio.tts.utils import load_model
vd = load_model('mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit')
print('VoiceDesign ready:', vd.config.tts_model_type)
base = load_model('mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit')
print('Base clone ready:', base.config.tts_model_type)
"
```
Expected: Both models cache locally and print `voice_design` and `base`.

---

### Task 2: Create Offline Docent Voice Designer Script & Bake 7 Cohesive Emotion Anchors (`backend/voices/docent/`)

**Files:**
- Create: `AstroSage-Web-S2S/backend/tools/bake_docent_voice.py`
- Create: `AstroSage-Web-S2S/backend/voices/docent/manifest.json` and 7 trimmed WAV anchors (`docent_<emotion>.wav`)

- [ ] **Step 1: Implement `bake_docent_voice.py` using one cohesive Planetarium Docent identity**

Define a single consistent human persona (`"A warm, charismatic late-20s astronomer guiding a friend under a starry planetarium dome, clear natural American English, genuine human breath and conversational cadence"`) modulated across all 7 emotions (`warm_guide`, `happy`, `excited`, `sad`, `wonder`, `curious`, `dramatic`), trim leading/trailing silence below `-42 dB`, verify `3.0s–6.5s` duration, write mono 24kHz PCM WAVs + `manifest.json` under `backend/voices/docent/`, and run a quick ICL benchmark via `0.6B-Base-4bit` to confirm clean cloning quality and fast `<0.6x` RTF.

---

### Task 3: Add Docent Voice Registry & Anchor Lookup (`services/emotion_engine.py`) with TDD

**Files:**
- Modify: `AstroSage-Web-S2S/backend/services/emotion_engine.py`
- Test: `AstroSage-Web-S2S/backend/tests/test_docent_emotion_and_pointing.py`

- [ ] **Step 1: Write failing test `test_docent_anchor_resolution_returns_valid_wav_and_transcript`** in `tests/test_docent_emotion_and_pointing.py` asserting `resolve_docent_anchor(emotion, voices_dir=...)` returns existing `.wav` path + matching `ref_text` for every canonical emotion (`warm_guide`, `happy`, `excited`, `sad`, `wonder`, `curious`, `dramatic`) and gracefully returns `None` when the directory is missing.
- [ ] **Step 2: Run test to verify RED**
- [ ] **Step 3: Implement `resolve_docent_anchor(emotion_id: Optional[str], voices_dir: Optional[Path] = None) -> Optional[Dict[str, str]]`** in `services/emotion_engine.py` reading `manifest.json` safely.
- [ ] **Step 4: Run test to verify GREEN**

---

### Task 4: Wire Designed Docent Cloning Into `Qwen3TTS` (`tts.py`) with TDD & Automatic Fallback

**Files:**
- Modify: `AstroSage-Web-S2S/backend/tts.py`
- Test: `AstroSage-Web-S2S/backend/tests/test_tts.py`, `AstroSage-Web-S2S/backend/tests/test_docent_emotion_and_pointing.py`

- [ ] **Step 1: Write failing test `test_qwen3_tts_clones_designed_docent_anchor_on_base_model`** in `tests/test_docent_emotion_and_pointing.py` verifying that when `Qwen3TTS.model` has `config.tts_model_type == "base"` and a designed anchor exists, `_generate_wav_sync` calls `model.generate(text=..., lang_code=..., ref_audio=..., ref_text=...)` with the resolved `docent_<emotion>.wav` anchor and transcript, while falling back cleanly to `generate_custom_voice` on `custom_voice` models.
- [ ] **Step 2: Run test to verify RED**
- [ ] **Step 3: Update `_resolve_default_qwen3_model_id()` and `Qwen3TTS` in `tts.py`**:
  - Prefer `models--mlx-community--Qwen3-TTS-12Hz-0.6B-Base-4bit` snapshot when `backend/voices/docent/manifest.json` is present (so the designed docent voice speaks live!), else `models--mlx-community--Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit`.
  - Detect `getattr(getattr(model, "config", None), "tts_model_type", None) == "base"` and resolve `(ref_audio, ref_text) = resolve_docent_anchor(emotion_id)` to invoke `model.generate(text=..., lang_code=self.language, ref_audio=..., ref_text=..., stream=False, ...)`, keeping `generate_custom_voice` cleanly intact for `custom_voice` / unit test mocks.
- [ ] **Step 4: Run test to verify GREEN**

---

### Task 5: Full Verification, Live Docent Speech Check, and `AstroSage.app` Bundle Sync

**Files:**
- Sync into: `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/backend/`
- Update: `PROJECT_MEMORY.md`, `walkthrough.md`

- [ ] **Step 1: Run full backend test suite (`55+` tests) and frontend tests (`24/24`)**
- [ ] **Step 2: Run live end-to-end test (`AstroSageLLM` + `stream_answer(..., auto_tone=True)` + `ProfessionalTTS` cloning the VoiceDesign docent anchors via `0.6B-Base-4bit`)** measuring latency, WAV byte sizes, and complete-sentence delivery across 3 distinct emotions.
- [ ] **Step 3: Sync `backend/voices/docent/`, `backend/services/emotion_engine.py`, `backend/tts.py` into `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/backend/`, codesign, and verify `/Applications/AstroSage 2.app` untouched.**
