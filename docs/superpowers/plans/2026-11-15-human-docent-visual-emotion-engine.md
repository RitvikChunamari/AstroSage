# Human Planetarium Docent, Interactive Visual Pointing & Emotion/Voice Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Interactive AI (`InteractiveAI.jsx`, `ObservatoryViewport.jsx`, `ConversationBox.jsx`, `llm.py`, `tts.py`, `visuals/library.py`, `server.py`) into a warm, charismatic human planetarium docent with short emotional turns, an open-source emotional voice & prosody engine, and interactive spatial image pointing where the AI pulls up observations, points out/zooms into features inside the image when asked, and lets the user click directly on regions in the image to ask about them.

**Architecture:**
1. Open-Source Emotion & Expressive Voice Engine (`AstroSage-Web-S2S/backend/services/emotion_engine.py`, `tts.py`, `speech_pipeline.py`) performing real-time Kokoro-82M multi-speaker style-vector blending (`af_heart`, `af_bella`, `af_sky`, `af_sarah`, `bm_george`, `af_nicole`) + expressive pace & punctuation across 5 emotion states (`wonder`, `excited`, `curious`, `dramatic`, `warm_guide`).
2. Spatial Image Annotation & Visual Pointing Engine (`AstroSage-Web-S2S/backend/visuals/annotations.py`, `visuals/library.py`) giving every observatory image interactive `(x%, y%, zoom, radius)` regions and keyword/coordinate callout resolution.
3. Human Docent Answering Engine (`llm.py`, `server.py`) with concise 35–55 word turns, spatial awareness of displayed images/regions, curiosity hooks, and WebSocket `visual_callout` + `docent_emotion` events.
4. Frontend Interactive Reticle, Focal Pan/Zoom & Docent Mood UI (`ObservatoryViewport.jsx`, `ConversationBox.jsx`, `InteractiveAI.jsx`, `useS2SVoiceSession.js`, `index.css`).

**Tech Stack:** Python 3.14, FastAPI, Kokoro-82M (`kokoro-onnx`), Ollama (`astrosage:8b`), React 18, Vite, Lucide Icons.

---

### Task 1: Open-Source Emotion & Expressive Voice Engine
- [ ] Create `AstroSage-Web-S2S/backend/services/emotion_engine.py`
- [ ] Update `AstroSage-Web-S2S/backend/tts.py` and `AstroSage-Web-S2S/backend/speech_pipeline.py`
- [ ] Add unit tests in `AstroSage-Web-S2S/backend/tests/test_docent_emotion_and_pointing.py`

### Task 2: Spatial Image Annotations & Visual Pointing Engine
- [ ] Create `AstroSage-Web-S2S/backend/visuals/annotations.py`
- [ ] Update `AstroSage-Web-S2S/backend/visuals/library.py`

### Task 3: Human Docent Persona, Image-Grounded LLM Context & WebSocket Protocol
- [ ] Update `AstroSage-Web-S2S/backend/llm.py` and `AstroSage-Web-S2S/backend/server.py`

### Task 4: Frontend Interactive Visual Pointing Reticle, Click-to-Ask & Docent Emotion UI
- [ ] Update `useS2SVoiceSession.js`, `ObservatoryViewport.jsx`, `ConversationBox.jsx`, `InteractiveAI.jsx`, `index.css`
- [ ] Add `AstroSage-Web-S2S/frontend/tests/docentPointing.test.mjs`

### Task 5: End-to-End Verification & macOS App Sync
- [ ] Run backend unittest suite, frontend unit tests, Vite build, live browser verification, and sync `/Users/ritvik/Applications/AstroSage.app`
