# AstroSage ✦ Standalone Planetarium & Astronomy Experience

> An offline-capable, standalone planetarium and astronomy experience combining speech-to-speech AI, interactive voiced trivia, deep astrophysical knowledge dossiers, and a Swiss editorial design aesthetic.

---

## ✦ One-Click Quick Start (Zero Manual Setup)

AstroSage is packaged for **zero-configuration, one-click installation and launch**. All dependencies, pre-built web assets, and neural model files are automated.

### macOS (One-Click Standalone Desktop App — Apple Silicon — Recommended)
1. Go to the [**AstroSage Releases**](https://github.com/RitvikChunamari/AstroSage/releases/latest) page.
2. Under **Assets**, download **`Install-AstroSage-macOS-AppleSilicon.dmg`**:
   - **If this repository is Public** (or you have `gh` CLI authenticated): downloading **`Install-AstroSage-macOS-AppleSilicon.dmg`** alone is enough — Setup automatically downloads, SHA-256 verifies, and installs the Mac runtime (`astrosage-mac-arm64-app.tar.gz.part-*`) and shared offline 8B astronomy brain (`astrosage-llm-8b.part-00`–`02`).
   - **If this repository is Private**: download `Install-AstroSage-macOS-AppleSilicon.dmg`, all `astrosage-mac-arm64-app.tar.gz.part-*` files, and `astrosage-llm-8b.part-00`–`02` while signed into GitHub into your **`Downloads`** folder. Setup detects and verifies them locally with zero extra downloads.
3. Open **`Install-AstroSage-macOS-AppleSilicon.dmg`** and double-click **`Install AstroSage.app`**.
   - If **macOS Gatekeeper** blocks an ad-hoc build, click **Done** → **System Settings → Privacy & Security** → **Open Anyway** *(or Control-click `Install AstroSage.app` → **Open**)*. Setup automatically clears quarantine from the installed `AstroSage.app`.
4. Click **Install AstroSage**. It installs the standalone `/Applications/AstroSage.app` (bundled Python 3.14, MLX Parakeet/Whisper STT, Qwen3/Chatterbox/Soprano/Kokoro voices, and Ollama `astrosage:8b` model — no Python, Node.js, or Ollama install needed). Click **Launch AstroSage** when ready; everything works **100% offline** afterward.
   - **Optional Checksum Check**: Verify downloaded files against `SHA256SUMS-macOS-AppleSilicon.txt`.
   - **From Source (Git Clone)**: Developers running from a local clone can also double-click **`Install-AstroSage.command`** / **`Start-AstroSage.command`** (or `./install.sh`).

### Windows (One-Click Standalone Desktop App — Recommended)
1. Go to the [**AstroSage Releases**](https://github.com/RitvikChunamari/AstroSage/releases/latest) page.
2. Under **Assets**, download **`Install-AstroSage-Windows-x64.exe`** (~245 KB):
   - **If this repository is Public** (or you have `gh` CLI authenticated): downloading **`Install-AstroSage-Windows-x64.exe`** alone is enough — Setup automatically fetches, SHA-256 verifies, and installs the rest during installation.
   - **If this repository is Private**: download all 5 release payload files (`Install-AstroSage-Windows-x64.exe`, `astrosage-win64-app.zip`, `astrosage-llm-8b.part-00`, `astrosage-llm-8b.part-01`, `astrosage-llm-8b.part-02`) while signed into GitHub into the **same folder** (such as `Downloads`), then double-click `Install-AstroSage-Windows-x64.exe`. Setup finds them in your `Downloads` or installer folder automatically without re-downloading.
3. Double-click **`Install-AstroSage-Windows-x64.exe`**.
   - If **Windows Defender SmartScreen** shows *"Windows protected your PC"*, click **More info** → **Run anyway**.
4. Click **Next** to install. Setup installs the standalone Electron app, bundled Python 3.12 runtime, Faster-Whisper STT, Kokoro neural TTS voices, and the offline 8B astronomy brain into `%LOCALAPPDATA%\Programs\AstroSage`, plus creates **Desktop** and **Start Menu** shortcuts (no Admin prompt, Python, Node.js, or Ollama install required).
5. Launch **AstroSage** from your Desktop or Start Menu. After installation, **everything works 100% offline**.
   - **Optional Checksum Check**: Verify downloaded files against `SHA256SUMS-Windows-x64.txt`.
   - **From Source (Git Clone)**: Developers running from a local repository clone can also use **`Install-AstroSage.bat`** / **`Start-AstroSage.bat`**.

### Linux / POSIX
```bash
chmod +x install.sh start.sh
./install.sh
```

---

## ✦ Key Features

### 1. Interactive Conversational AI with Voice Barge-In
- **Real-Time Speech-to-Speech**: Conversational interface powered by local speech-to-text (Whisper), astronomy LLMs (Ollama / `astrosage:8b` or `llama3.2`), and Kokoro-82M neural TTS.
- **Voice Interruption / Barge-In**: Interrupt the AI naturally at any time while it is speaking. The system immediately pauses playback, flushes audio buffers, and captures the user's speech.
- **Live Observatory Imagery**: Synchronized visual telemetry pulling high-resolution imagery from NASA, JPL, and space archives with full-viewport modal lightbox inspection.

### 2. Fully Voiced Interactive Trivia
- **Pre-Game Voice Difficulty Selection**: Select difficulty tiers (*Easy / Stargazer*, *Medium / Voyager*, *Hard / Astrophysicist*, or *All / Deep Field*) by voice command or direct click.
- **6 Questions Per Round with CU Astrophysics**: Every round features 6 carefully curated questions, including guaranteed questions exploring University of Colorado Boulder astrophysics, LASP planetary missions, and Fiske Planetarium discoveries.
- **10-Second Answering Windows**: Focused countdown timer with circular progress indicators and streak bonus multipliers.
- **Distraction-Free Spoken Delivery**: Questions are voiced naturally without reading spoiler answer choices or unnecessary preamble.

### 3. Explorer Callsigns & Cosmic Hall of Fame
- **Personalized Callsign Registration**: Clean, pre-game name entry with zero pre-filled placeholders.
- **Astronomical Title Engine**: Generates dynamic titles recognizing the user's achievement (e.g. `Supernova Pioneer [Ritvik]`, `Quasar Cartographer [Alex]`, `Fiske Dome Luminary [Sam]`).
- **Dedicated Completion Milestone Screen**: Celebrates cosmic performance with glowing rank medals (🥇, 🥈, 🥉), accuracy breakdowns, and a persistent Hall of Fame leaderboard.

### 4. University of Colorado Boulder & Fiske Planetarium Knowledge Engine
- **Fiske Planetarium**: 65-foot (20m) dome (one of the largest in the US), 8K Digistar 7 fulldome projection, Megastar IIA optical projector with 10 million stars.
- **LASP (Laboratory for Atmospheric and Space Physics)**: The only academic institute to send instruments to every planet in the Solar System, Pluto, and the Sun (including NASA MAVEN Mars orbiter, New Horizons Student Dust Counter, Cassini UVIS, Kepler, and TSIS-1 on the ISS).
- **JILA**: Nobel Prize-winning home of the world's first Bose-Einstein Condensate (2001) and the world's most accurate optical strontium atomic clock (accurate to 1 second in 30 billion years).
- **Astronaut Heritage**: 20 NASA astronaut alumni including Kalpana Chawla, Scott Carpenter, Ellison Onizuka, Vance Brand, and John Grunsfeld.
- **Autonomous Daily Harvester**: Continually checks space discovery feeds daily to expand and refine local knowledge caches.

### 5. Neural Voice Engine: `hexgrad/Kokoro-82M`
- High-fidelity offline neural speech synthesis powered by `kokoro-onnx` and the `af_heart` voice model.
- Preserves natural cadence and dysarthric speech transcription fidelity without fuzzy alterations.

### 6. Swiss Editorial Design Architecture
- **Strict 100vh Viewport Containment**: Every screen fits comfortably in a single viewport without vertical page scrolling.
- **High-Legibility Typography**: Clean Archivo typography, high-contrast dark cosmos theme, crisp daytime gallery mode, and fluid buttery-smooth animations.

---

## ✦ System Architecture

```
AstroSage/
├── Install-AstroSage.command     # One-click installer & launcher (macOS)
├── Start-AstroSage.command       # One-click instant launcher (macOS)
├── Install-AstroSage.bat         # One-click installer & launcher (Windows)
├── Start-AstroSage.bat           # One-click instant launcher (Windows)
├── install.sh / start.sh         # POSIX scripts for Linux & macOS
├── AstroSage-Web-S2S/
│   ├── backend/                  # Python FastAPI/Uvicorn backend
│   │   ├── server.py             # HTTP & WebSocket real-time server
│   │   ├── llm.py                # Astronomy LLM integration & fallback resolver
│   │   ├── stt.py                # Whisper STT & speech detection
│   │   ├── tts.py                # Kokoro-82M neural TTS synthesis
│   │   ├── trivia/               # Trivia bank, sessions & scoring logic
│   │   ├── services/             # CU knowledge dossiers & daily harvester
│   │   └── visuals/              # NASA & Wikimedia celestial catalog
│   ├── frontend/                 # React 18 + Vite SPA
│   │   ├── dist/                 # Pre-built production web bundle
│   │   └── src/                  # React source components & trivia hooks
│   └── desktop/                  # Electron desktop wrapper & packager
├── docs/                         # Architecture Decision Records & agent guides
├── screenshots/                  # Gallery of UI captures & milestones
└── DESIGN.md                     # Swiss editorial design specification
```

---

## ✦ Manual Developer Setup

If you prefer to run the components manually:

### 1. Python Backend
```bash
cd AstroSage-Web-S2S/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -m uvicorn server:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend Development Server
```bash
cd AstroSage-Web-S2S/frontend
npm install
npm run dev
```

### 3. Automated Test Suite
```bash
cd AstroSage-Web-S2S/backend
source venv/bin/activate
python -m unittest discover tests -v
```

---

## ✦ Hardware & Environment Requirements
- **macOS**: macOS 12+ (Apple Silicon M1/M2/M3/M4 or Intel x86_64).
- **Windows**: Windows 10/11 (64-bit).
- **Linux**: Ubuntu 20.04+, Debian 11+, Fedora 36+, or Arch Linux.
- **Python**: Python 3.10, 3.11, 3.12, 3.13, or 3.14.
- **Optional LLM Acceleration**: [Ollama](https://ollama.ai) with `astrosage:8b` or `llama3.2` for offline conversational AI (Trivia works 100% offline without Ollama).

---

## ✦ License

Crafted for astronomical discovery, public science education, and accessible exploration. Distributed under the MIT License.
