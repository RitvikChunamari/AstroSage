# VoiceDesign Character Personas & Onboarding Setup Screen Plan

**Goal:** Add a Swiss-editorial Name & AI Voice Setup screen on first launch (with quick top-bar switcher afterward) supporting **Cosmic Poet** (`1.7B-VoiceDesign` inspired by Carl Sagan), **Astrophysicist Host** (`1.7B-VoiceDesign` inspired by Neil deGrasse Tyson), and **AstroSage Live** (`Soprano-80M`), with `< 250 ms` streaming first-chunk audio over the existing `AudioWorklet` pipeline.

## Stages (TDD RED → GREEN)
1. **Character Registry & VoiceDesign Anchor Baker** (`backend/services/voice_characters.py`, `backend/tools/bake_character_voices.py`, `backend/voices/characters/`):
   - Bake single crisp ~4–5s 24 kHz VoiceDesign anchors (`cosmic_poet.wav`, `astrophysicist_host.wav`) + `manifest.json` using local `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit`.
2. **Low-Latency Streaming `Qwen3TTS` Base Character Cloning** (`backend/tts.py`):
   - Stream `24 kHz` `pcm_s16le` frames incrementally (`stream=True, streaming_interval=0.35`, pre-warmed `_icl_cache`), resolve character anchors without pitch shifts, and integrate `set_character` cleanly on `ProfessionalTTS`.
3. **Persona Prompting & WS/REST Endpoints** (`backend/llm.py`, `backend/server.py`):
   - Inject active character persona direction + explorer name cleanly, expose `/api/voice/characters` + `/api/voice/characters/{id}/preview`, and handle WS `set_persona` messages.
4. **Launch Onboarding Screen & Switcher** (`frontend/src/components/WelcomeSetupScreen.jsx`, `frontend/src/App.jsx`, `frontend/src/audio/useS2SVoiceSession.js`, `frontend/src/components/ConversationBox.jsx`, `frontend/src/index.css`):
   - First-launch gate to enter Explorer Name + preview/select AI Voice Character, plus persistent switcher in the masthead & AI view.
5. **Verification & Bundle Sync**:
   - Run full backend (`unittest discover`) + frontend (`node --test tests/*.mjs` & `npm run build`), measure live character TTFA/RTF, sync `/Users/ritvik/Applications/AstroSage.app` (including `voices/characters/`), verify codesign & `HF_HUB_OFFLINE=1` isolated execution.
