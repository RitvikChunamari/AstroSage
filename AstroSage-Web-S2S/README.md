# AstroSage Web

React/Vite observatory with a local FastAPI speech pipeline:
16 kHz float32 microphone audio → MLX Whisper → Ollama AstroSage → Kokoro → 24 kHz PCM WAV playback.

## Run on Apple Silicon

```sh
cd backend
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
# Ollama must be running with astrosage:8b installed.
# Place kokoro-v1.0.onnx and voices-v1.0.bin in backend (already present locally).
cd ../frontend
npm install
npm run build
cd ../backend
venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000. Select Use your voice to enable the microphone, or type a question.

## Professional speech

The active engine is local Kokoro ONNX, with fixed speaker `bm_george` (British English) and speed `1.0`. Set `ASTROSAGE_VOICE` before startup to choose another installed English voice. No random speaker selection, pitch effects, or per-sentence speed changes are applied. Natural linguistic intonation remains; a professional voice should not be flattened to a single frequency.

The existing full-precision Kokoro model runs on CPU with four inference threads, leaving the GPU available to the existing 8B astronomy model. Both engines warm up on startup. Ollama remains resident for 30 minutes after use. No subscription, metered inference, or new hosted dependency is used. Qwen3 code remains available for comparison but is not the active engine.

Text production and ordered sentence synthesis run concurrently. Images load independently with a five-second deadline. Speech recognition runs off the server's event loop. Cancelling a response cancels its producer and speech consumer; an already-running native CPU call may finish internally, but its audio is discarded. Each browser connection has separate conversation history.

A 32 MiB in-memory LRU cache reuses exact speech waveforms. Answer reuse is restricted to exact curated first-turn questions. Generated responses are not saved as verified knowledge. Sentence splitting preserves decimals and final text without punctuation.

Resources and licenses: [Kokoro ONNX (MIT)](https://github.com/thewh1teagle/kokoro-onnx), [Kokoro model and voices (Apache 2.0)](https://huggingface.co/hexgrad/Kokoro-82M). Model download links are in the ONNX project's setup instructions.

## Verification

```sh
cd backend
venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
# With the backend running and a spoken "Why do stars shine?" WAV fixture:
venv/bin/python tests/voice_pipeline.py /path/to/input.wav
# Text-to-speech latency measurement:
venv/bin/python work/voice-review/measure.py work/voice-review/latest
```

The live test uses actual Whisper, the application WebSocket pipeline, and actual speech inference. It validates transcription, text, non-silent 24 kHz audio, completion, and interruption. It writes the first response segment to `/tmp/astrosage-professional-response.wav`. Browser playback logs native `playing` and `ended` events.

Measured results and limitations are in `backend/work/voice-review/RESULTS.md`.
