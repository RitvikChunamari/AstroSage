# AstroSage for Mac

A self-contained Apple Silicon application with the Swiss planetarium interface,
local astronomy model, speech recognition, and fixed professional voice.

## Requirements

- Apple Silicon Mac (M1 or later), macOS 26.2 or later. The packaged MLX 0.32.3 native libraries establish this minimum; Intel Macs are not supported.
- 16 GB memory recommended. The same astronomy and recognition models are included, without reducing their precision for packaging.
- Approximately 8 GB for the app; allow additional space while installing.
- Internet is needed for new NASA/archive imagery and news feeds. Local conversation, speech recognition, speech synthesis, and the bundled opening image do not require model downloads or hosted inference.

## Install and use

Open the disk image and drag AstroSage to Applications. Launch AstroSage and wait
for its local models to initialize. Type a question, or choose Use your voice and
grant microphone access when macOS asks. Stop interrupts speech. Quit AstroSage
with Command-Q to stop the services that it started.

This is an ad-hoc signed local distribution, not a notarized Developer ID release.
Another Mac may require a deliberate Open Anyway approval in System Settings →
Privacy & Security. No paid Apple Developer membership was purchased. Do not
disable Gatekeeper globally.

Settings, pronunciation data, and service logs are stored under
`~/Library/Application Support/AstroSage`. The app never requires a developer's
project directory, Python installation, Ollama installation, or Hugging Face cache.
The model files remain inside the app bundle. It runs its own Ollama service on a
private loopback port and does not stop an independently installed Ollama service.

## Rebuild on the development Mac

```sh
npm ci --prefix frontend
npm run build --prefix frontend
npm ci --prefix desktop
node desktop/node_modules/electron/install.js
python3 desktop/stage-runtime.py
swift desktop/make-icon.swift desktop/icon-1024.png
# The checked-in iconset/ICNS already contains the generated sizes.
node desktop/package.cjs
```

`stage-runtime.py` copies the installed Python 3.14 runtime, project packages,
Ollama runtime, exact astronomy model manifest/blobs, Kokoro files, and Whisper
weights. It relocates framework dependencies and checks for unresolved native
libraries. Packaging source uses explicit runtime paths and separate writable
application data. Distribution is not uploaded anywhere.

## Included components and notices

- React, Electron, Python, FastAPI, Ollama, MLX, Whisper, Kokoro and supporting packages retain their upstream licenses in the bundle.
- Built with Llama. The existing AstroSage model is derived from Llama 3.1 and uses its community license, not an OSI open-source license. It runs locally without inference charges; redistribution remains subject to that license.
- Kokoro model: Apache 2.0; Kokoro ONNX: MIT; eSpeak NG pronunciation components: GPL-3.0-or-later.
- Self-hosted Archivo font: SIL Open Font License, included with the frontend assets.
- Cosmic Cliffs imagery: NASA, ESA, CSA, and STScI, credited in the interface and frontend asset notes.

The desktop package preserves the existing model's capabilities and limitations;
packaging does not establish scientific factual accuracy. Native physical-microphone
capture and operation on a second Mac need independent user validation.

## Image relevance

NASA results are ranked against the requested subjects using their titles and keywords.
Caption-only mentions, event photos, and untrusted preview hosts are rejected.
Comparisons require all detected subjects. This is metadata verification, not pixel-level
authentication. Ambiguous or missing results display a no-match state.
Lookups run independently of text and speech, with a 3-second network timeout,
a bounded 128-entry cache (one hour for matches, 30 seconds for misses), and
the existing 5-second asynchronous deadline. No hosted AI or additional model is used.

## Microphone and personal speech setup

Automatic listening now uses adaptive onset detection and local Silero VAD before
Whisper. It pauses during replies to prevent acoustic feedback; press Stop before
speaking to interrupt. Uncertain transcripts are placed in the text box for review.
Choose Allow longer pauses or Choose when to send before turning on the mic.
Manual recording avoids forced silence-based endpoints and keeps low-confidence
speech available for review. Nearby human speech is not reliably distinguishable
from the intended speaker; use manual recording in shared rooms.

Speech setup records only explicitly consented samples and saves reviewed audio
and transcripts locally. No fine-tuned dysarthric model is claimed or installed.
See `backend/tools/SPEECH_PERSONALIZATION.md` for collection, deletion, held-out
session splitting, and baseline/candidate evaluation. Ordinary conversations and
personal recordings are excluded from the distributed app. Silero model license
and pinned source are included under `runtime/backend/models` (MIT).

Image matching distinguishes photos, diagrams, and scientific graphs. General
Chandrayaan requests use a visually reviewed ISRO photograph of Chandrayaan-3's
integrated hardware, explicitly captioned as a representative programme image.
Numbered mission requests and specific component/view requests do not silently
inherit this photograph. Diagram requests can select the reviewed ISRO lander
diagram. The official source links remain visible. Remote imagery still needs
internet access; no images or scientific metadata are generated by the model.
