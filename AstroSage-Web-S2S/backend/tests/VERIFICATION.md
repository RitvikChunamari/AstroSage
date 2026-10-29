# Qwen3 integration verification

Tested on the local Apple Silicon Mac on October 15, 2026 (America/Denver).

- Production frontend build: passed.
- Python dependency consistency (`pip check`): passed.
- Four TTS contract tests: passed (PCM clipping/format, empty input, inference error propagation, cancelled work).
- Real Qwen3 model synthesis: valid mono 24 kHz PCM WAV; existing Whisper recognized “Why do stars shine?” correctly.
- Live WebSocket speech input → Whisper → uncached Ollama answer → Qwen3 audio: passed, four speech segments, 57.65 seconds including visual lookup and concurrent browser test.
- Final backend retest through cache path: passed, four segments, 30.51 seconds. Explicit interruption acknowledged.
- Actual in-app browser query “How old is the universe?”: three native `playing` events and three `ended` events, no audio playback errors. Conversation and visual metadata updated.
- App currently running on http://127.0.0.1:8000.

## Remaining manual check

Live physical microphone capture is NOT verified. Clicking VOICE in the Codex in-app browser left the app in STANDBY with the microphone request pending. Native Codex permission dialogs are inaccessible to the automation tools. The user must allow microphone access, then speak inside the app and confirm a reply. Sending the phrase to Codex chat does not exercise the app microphone.

This is not a claim that every existing app feature has been exhaustively tested. External astronomy image loading depends on upstream services; NASA APOD returned HTTP 429 during startup. No changes were made to those integrations.
