# Project Memory: AstroSage

## Purpose & Architecture
AstroSage is an offline-capable, standalone planetarium and astronomy experience built on a Swiss editorial design grid (`DESIGN.md`). It provides three primary modes of exploration:
1. **Interactive Trivia**: Fully voiced astronomy trivia with 4 distinct cosmic domains ("Everything Under the Sun", "Our Solar System", "Our Galaxy", "Universe & Multiverse"), 4 challenge tiers (Stargazer 100 pts, Astronomer 150 pts, Astrophysicist 250 pts, All Levels Dynamic), guaranteed CU Boulder questions, zero repeated questions in a session, immediate timed answering windows (question TTS readout turned off by default for rapid interactive play; 10s countdown starts immediately upon question presentation), score keeping with streak multipliers, dedicated completion milestone screens, unique astronomical titles, persistent leaderboard, and a clean, decluttered Swiss editorial setup screen (32px icons, 17px titles, 3-word punchy taglines, strict 100vh containment).
2. **Deep Dive**: Curated astrophysical frontiers with pre-saved high-resolution local imagery, chaptered narratives with auto-voiced Kokoro-82M TTS, key insights dossiers, and live spoken Q&A with voice barge-in. Covers 6 core topics:
   - Supermassive Black Holes (Sagittarius A*, M87*, relativistic jets, Hawking radiation)
   - Origin of the Cosmos (Big Bang, CMB radiation, cosmic dark ages, cosmic web)
   - Quest to Find Other Life (Habitable zones, biosignatures, Europa & Enceladus ocean moons, Fermi Paradox)
   - Great Buff Astronomers (CU Boulder LASP, JILA Nobel laureates, Fiske & CASA, 20 astronaut alumni)
   - Space Travel in the Years Ahead (Artemis lunar base, Gateway station, crewed Mars architecture, interstellar lightsails)
   - The Dark Side of the Moon (Tidal locking, lunar dichotomy, South Pole-Aitken ice, radio quiet zone / LuSEE-Night)
3. **Interactive AI**: Speech-to-speech conversational exploration of astrophysics, cosmology, and deep space imagery using local `astrosage:8b` via Ollama, local Whisper speech recognition (MLX/faster-whisper), Kokoro neural TTS, and dynamic multi-tier visual telemetry with live full-viewport observatory imagery and lightbox modal inspection.

## Tech Stack
- **Frontend**: React 18, Vite, Lucide Icons, Swiss editorial styling in CSS (`Archivo` font, custom design tokens, strict 100vh viewport constraint).
- **Backend**: Python 3.14 / FastAPI, Uvicorn, SQLite3 (`cache/trivia.sqlite3`), Kokoro ONNX neural TTS (`hexgrad/Kokoro-82M`, voice `af_heart`), local MLX Whisper STT (dysarthric speech handling preserved), daily knowledge harvester (`services/harvester.py`), CU Boulder & Fiske Planetarium knowledge base (`services/cu_knowledge.py`), NASA Image and Video Library API integration, Wikimedia Commons API.
- **Desktop Runtime**: Electron 32+, packaged as relocatable native macOS app (`.app` / `.dmg`) and Windows portable bundle (`.zip`).

## User Name / Callsign Entry & Leaderboard System
- **Callsign Registration Screen**:
  - Presented before difficulty selection when beginning an expedition.
  - **Strict Constraint**: The input field **MUST NOT be pre-filled**. Always mounts with `""` (empty string) and clean placeholder `"Enter your name or callsign..."`.
  - Supports keyboard `[Enter]`, button click, or "Explore as Guest".
  - Callsign is displayed in the top navigation bar and in-game HUD (`👤 Explorer: [Name]`) with a 1-click `(change)` link.
- **Unique Astronomical Title Engine (`leaderboard.js`)**:
  - Dynamically computes an appreciative, unique title formatting the user's name in brackets: `<Unique Astro Title> [<User Name>]` (e.g. `Supernova Pioneer [Ritvik]`, `Quasar Cartographer [Ritvik]`, `Fiske Dome Luminary [Ritvik]`, `LASP Deep Space Specialist [Ritvik]`).
  - Factors in accuracy, round points, and CU Boulder mastery.
- **Persistent Hall of Fame Leaderboard**:
  - Stored in `localStorage` (`astrosage-trivia-leaderboard-v2`).
  - Displays top explorers with rank medals (🥇, 🥈, 🥉, #4, #5), title, score, and accuracy.
  - Highlights current user with glowing row accent and "You" badge.
- **Post-Trivia Excitement & Motivation**:
  - Dedicated milestone screen featuring glowing Cosmic Distinction badge, large Astro Title banner, user rank badge, appreciative congratulatory text celebrating CU Boulder & astrophysics pursuit, 4 compact metric cards, CU knowledge badge, and Hall of Fame table.

## No-Scroll 100vh Viewport Architecture
- **Strict 100vh Viewport Containment**:
  - The entire application across every screen (Welcome, Callsign Entry, Difficulty Selection, Active Question, Milestone & Leaderboard, and Interactive AI) is contained in `height: 100vh; max-height: 100vh; overflow: hidden;`.
  - Zero vertical scrollbars are visible or necessary.
- **Decluttered Information Hierarchy**:
  - Bulky multi-sentence paragraphs on difficulty cards were eliminated and replaced with crisp, punchy tags (e.g. `★ EASY` · `Stargazer` · `Solar System & Planetary Wonders` · `100 base pts`).
  - Compact 1-line voice status bar and 1-line keyboard shortcuts hint.
  - Fluid, buttery smooth CSS transitions (`cubic-bezier(0.16, 1, 0.3, 1)`).

## Voice Engine: `hexgrad/Kokoro-82M`
- TTS engine standardized on **`hexgrad/Kokoro-82M`** using `kokoro-onnx` with `kokoro-v1.0.onnx` and `voices-v1.0.bin`.
- Flagship voice set to `af_heart` (with `bm_george` as fallback).
- Speech-to-text (Whisper) and dysarthric speech transcription pipelines are strictly preserved and untouched.

## CU Boulder Astrophysics & Fiske Planetarium Knowledge + Daily Harvester
- **Dedicated Knowledge Dossiers (`services/cu_knowledge.py`)**:
  - Fiske Planetarium: 65ft dome, 8K Digistar 7 projection, Megastar (10M stars), Wallace Fiske endowment.
  - LASP (Laboratory for Atmospheric and Space Physics): Only academic lab visiting every planet; MAVEN Mars orbiter, Student Dust Counter (SDC on New Horizons), Cassini UVIS (Enceladus geysers), Kepler photometer, TSIS-1 (ISS solar irradiance).
  - JILA: Bose-Einstein Condensate (Nobel Prize 2001, Cornell & Wieman), Jun Ye's strontium 3D optical lattice atomic clock (1 second error in 30 billion years), Jan Hall optical frequency comb (Nobel Prize 2005).
  - CASA & Sommers-Bausch Observatory: Hubble Cosmic Origins Spectrograph (COS), 18-inch and 24-inch research telescopes.
  - 20 Astronaut Alumni: Kalpana Chawla, Scott Carpenter, Ellison Onizuka, Vance Brand, John Grunsfeld (Hubble repair specialist).
- **Daily Internet Harvester (`services/harvester.py`)**:
  - Automatically queries arXiv `astro-ph` daily for CU Boulder, LASP, and JILA preprints and NASA discoveries.
  - Ingests new findings dynamically into the semantic cache and LLM knowledge prompt.
- **Round Composition**:
  - Every 6-question round randomly features 1 guaranteed CU Boulder astrophysics question (`cu_slot = random.randint(1, 6)`).

## Speech Interruption & Voice Barge-in Architecture
- **Interactive AI Barge-in**:
  - The Web Audio `ScriptProcessor` / `ForegroundGate` continuously monitors microphone input even while the AI assistant is actively speaking (`SPEAKING`, `SPEAKING_TAIL`, `isPlayingAudioRef.current`) or generating (`PROCESSING`).
  - Upon detecting speech onset (`evidence.onset` exceeding 160ms energy threshold with echo cancellation), the system triggers immediate barge-in:
    - Audio playback is halted instantly via `currentAudioRef.pause()`, clearing all pending audio turn chunks and queues.
    - An immediate `{"type": "interrupt"}` message is sent to the backend.
    - State switches directly to `RECORDING` (`setAppState('RECORDING')`) with notice `"Listening to your question…"`, capturing the user's speech seamlessly.
  - The backend (`server.py`) cancels any in-flight task upon receiving `{"type": "interrupt"}` or new incoming audio bytes, halts LLM generation and Kokoro synthesis, and acknowledges `{"type": "interrupted"}` before processing the user's new question.
  - The Stop button (`AcousticDock`) provides manual one-click speech cancellation and immediately primes the microphone in `LISTENING` mode.

## Resilient Trivia WebSocket Session & Auto-Reconnection
- **`TriviaBank.take` Signature Compatibility**:
  - Standardized `take(self, session, difficulty='all', cu_only=False, exclude_cu=False, exclude_category=None, category=None, **kwargs)` with `take_cu` alias delegating to `take_cu_question`.
  - Defensive `try...except` wrappers in `TriviaSession.next()` ensure question selection never raises an uncaught `TypeError` or crashes the WebSocket.
- **Frontend Auto-Reconnection & Recovery (`useTrivia.js` / `TriviaView.jsx`)**:
  - Automatically attempts socket reconnection on unexpected drops.
  - Exposes `actions.current.reconnect()` and renders a visible, prominent `[Reconnect now]` button when `phase === 'disconnected'`, preserving user score and question history.

## GitHub Repository & Zero-Touch One-Click Installation
- **Remote Repository**: `https://github.com/RitvikChunamari/AstroSage` (Private).
- **One-Click Installation Architecture**:
  - macOS: `Install-AstroSage.command` & `Start-AstroSage.command` (and `./install.sh` / `./start.sh`).
    - Provisions isolated Python venv, handles architecture detection (`arm64` vs `x86_64`), installs pip dependencies (`requirements.txt` / `requirements-windows.txt`), automatically downloads Kokoro-82M neural TTS model (`kokoro-v1.0.onnx`, 325MB) and voices (`voices-v1.0.bin`, 28MB) from GitHub releases, verifies Silero VAD, checks Ollama (`ollama pull llama3.2` / `astrosage:8b`), serves pre-built frontend SPA from `frontend/dist` without requiring Node.js, and launches the browser application.
  - Windows: `Install-AstroSage.bat` & `Start-AstroSage.bat`.
    - Zero-configuration batch setup automating virtual environment, pip packages, model downloads, and browser launch.
- **Git Hygiene**:
  - Zero files over 2.3MB are tracked in git (largest tracked file is `silero_vad.onnx` at 2.3MB).
  - All heavy model blobs (>100MB) are excluded via `.gitignore` and retrieved automatically on initial run.

## Digital Token & Celestial Sorting System (November 2026)
- **Name Entry Flickering & Blank Screen Fix**:
  - Root cause: `useTrivia` auto-enabled the microphone during initial setup, causing keyboard clatter to register as speech onset (`phase: 'recognizing'`). In `TriviaView.jsx`, name entry was previously gated on `phase === 'setup'`, causing the form to unmount and go blank mid-keystroke.
  - Fix: Decoupled name entry rendering from WebSocket `phase` fluctuations (`!hasEnteredName` evaluated first and unconditionally). Disabled auto-microphone activation in setup so typing never triggers `recognizing`.
- **Platform Entry Explorer Identity (`App.jsx`)**:
  - Global `explorerName` state stored in `localStorage.getItem('astrosage-explorer-name')`.
  - Prominent Masthead callsign pill (`👤 [Name]`) with 1-click modal editor.
  - Welcome screen features an initial callsign onboarding prompt for first-time visitors with "Continue as Guest" fallback.
- **The Celestial Sorting Rite & Observatory Houses**:
  - 4 distinguished astronomical houses rooted in CU Boulder & Fiske Planetarium astrophysics:
    - **The Order of the Pulsar** (`pulsar`): Relativistic chronometrists, JILA strontium atomic clocks, neutron stars. (Electric Cyan `#00e5ff` / Pulsar Violet `#7c4dff`).
    - **The Nebula Concord** (`nebula`): Stellar cradles, spectroscopy, stardust nucleosynthesis, JWST. (Cosmic Rose `#ff4081` / Amber Gold `#ffab40`).
    - **The Event Horizon Vanguard** (`horizon`): Supermassive black holes, gravitational lensing, singularity physics. (Obsidian Gold `#ffd700` / Accretion Orange `#ff6d00`).
    - **The Heliosphere Dominion** (`heliosphere`): Solar wind, planetary magnetospheres, LASP deep space missions. (Solar Emerald `#00e676` / Sunflare Gold `#ffd600`).
  - 4-question interactive Celestial Sorting Rite with keyboard navigation [1–4].
  - Dramatic alignment ceremony with orbital ring animation and Kokoro-82M neural TTS heraldic proclamation (`/api/token/proclaim`).
- **Collectible Digital Token & Certificate**:
  - Swiss editorial certificate with verified unique Token ID (e.g. `FSK-PULS-EFA02C`), official Fiske Planetarium seal, house crest, Latin creed, and academic affiliation.
  - 1-click Print/Save certificate, copy token ID, and audio proclamation replay.
- **Strict Privacy Email Dispatching (`/api/token/dispatch`)**:
  - User can send their digital token certificate to their email address.
  - **STRICT PRIVACY CONTRACT**: The email address is used purely in transient memory during SMTP transmission and is **NEVER saved in SQLite, logs, cache, or disk**.
  - Database table `digital_tokens` has ZERO email columns (`token_id`, `user_name`, `association_id`, `association_title`, `created_at`).
  - Graceful fallback for offline planetarium kiosks with simulated dispatch confirmation.

## Verification Commands
- **Full Backend Test Discovery Suite (79 tests)**:
  `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py"` (79 passing tests with 0 failures/errors).
- **Token System & Privacy Invariant Tests**:
  `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests/test_token_system.py` (5 passing tests).
- **Domain Guardrails & Visual Accuracy Tests**:
  `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests/test_domain_and_visual_fixes.py tests/test_visual_relevance.py` (Passing tests).
- **CU Knowledge Unit Tests**:
  `cd AstroSage-Web-S2S/backend && PYTHONPATH=. ./venv/bin/python3 -m unittest tests.test_cu_knowledge` (4 passing tests).
- **Professional Kokoro TTS Unit Tests**:
  `cd AstroSage-Web-S2S/backend && PYTHONPATH=. ./venv/bin/python3 -m unittest tests.test_professional_tts` (4 passing tests).
- **Visual Relevance & Trivia Unit Tests**:
  `cd AstroSage-Web-S2S/backend && PYTHONPATH=. ./venv/bin/python3 -m unittest tests/test_visual_relevance.py tests/test_trivia.py tests/test_trivia_visuals.py` (35 passing tests).

## Calibrated Difficulty Tiers & Domain Integrity Update (November 2026)
- **Interactive AI Speech Detection Fix**:
  - Implemented 4-frame hangover smoothing in `foreground.js` to prevent momentary unvoiced consonant drops from resetting speech detection mid-sentence.
  - Increased `PRE_SPEECH_FRAMES` from 12 (768ms) to 32 (2.04s) and audio silence cutoff from 1.2s to 2.0s with `autoGainControl: true` in `InteractiveAI.jsx`.
- **Strict Astrophysics Domain Boundaries (`llm.py`)**:
  - Embedded `is_astronomy_topic()` pre-validator with comprehensive astrophysics keywords and negative rejection patterns.
  - Automatic polite refusal for out-of-domain queries (cooking, finance, personal advice, etc.) directing users back to the cosmos.
- **Pioneering Astronomers Visual Relevance (`visuals/relevance.py` & `visuals/library.py`)**:
  - Enforced strict negative filters rejecting coins, quarters, banknotes, stamps, medals, and currency across Wikimedia queries.
  - Pre-mapped pioneering astronomers (Dr. Vera Rubin measuring galaxy spectra at Carnegie Institution, Carl Sagan, Edwin Hubble, Subrahmanyan Chandrasekhar, Jocelyn Bell Burnell) ensuring laboratory portraits over numismatic or commercial tokens.
- **Trivia Clean Card Unmounting & Visual Questions**:
  - Wrapped question presentation in `<div className="active-question-container" key={q.id}>` to force complete React unmount and mount, eliminating any question overlap or blank screen glitches.
  - Added visual question cards in Stargazer (Easy) mode for younger explorers (5+), featuring high-resolution space photography with targeted observational prompts.
- **Calibrated Difficulty Tiers**:
  - Stargazer (Easy, 100 pts) calibrated for young learners (5+) with visual questions.
  - Astronomer (Medium, 150 pts) calibrated for teens (13+).
  - Astrophysicist (Hard, 250 pts) calibrated for advanced students (17+).
  - Cosmic Scholar (Expert, 400 pts) calibrated for astrophysics undergrad/grad/PhD students.
  - Age numbers remain strictly backend calibrations and are never displayed on the UI.

## UI/UX Deslopping & Emil Kowalski Design Engineering
- **Radical Deslopping Pass**:
  - Removed all generic AI marketing clichés, cheesy slogans, redundant call-to-actions, and walls of bullet points across the entire application:
    - Welcome screen: replaced bloated slogans ("Listen. Choose. Discover.", "A conversation with the cosmos", "Six curated cosmic frontiers", "A universe of questions") with restrained Swiss editorial typography ("Explore the cosmos.", "Select an experience to begin.", 3 numbered cards).
    - Deep Dive catalog: eliminated pulsing green indicator ("Voice enabled..."), meta-slop footer, and verbose card badges; streamlined to 6 clean, cinematic topic cards.
    - Deep Dive exhibit: removed quotation box slop, replaced shouty uppercase `VERIFIED ASTROPHYSICAL DOSSIER` and bullet walls with clean `Key Observations & Data` with hairline dashes, removed the prompt chip wall, and unified the input dock with tactile feedback.
    - Trivia screens: replaced grandiose copy ("Cosmic Expedition Registration", "Official Astronomical Designation", "celebrate your cosmic pursuit") with clear, understated terminology.
- **Emil Kowalski Design Principles**:
  - Tactile button press feedback: `:active { transform: scale(0.97); }` with `transition: transform 160ms cubic-bezier(0.16, 1, 0.3, 1)`.
  - Enter states start at `scale(0.96); opacity: 0` (never from `scale(0)`).
  - All UI animations capped under 200–300ms for perceived speed and responsiveness.
  - Hover animations gated behind `@media (hover: hover) and (pointer: fine)`.
  - Strict 100vh viewport containment with Day/Night mode support.
- **Deep Dive Unit Tests**:
  `cd AstroSage-Web-S2S/backend && PYTHONPATH=. ./venv/bin/python3 -m unittest tests/test_deepdive.py` (3 passing tests: 6 topics, catalog structure, local images).
- **All Backend Unit Tests**:
  `cd AstroSage-Web-S2S/backend && PYTHONPATH=. ./venv/bin/python3 -m unittest discover tests -v` (62 passing tests).
- **Frontend Build**:
  `cd AstroSage-Web-S2S/frontend && npm run build` (Vite production build to `dist/`).
- **Package Mac App**:
  `cd AstroSage-Web-S2S/desktop && node package.cjs`.

## Runtime Fixes & Verification (November 2026)
- **Trivia View ReferenceError**: Resolved missing `Orbit` import from `lucide-react` in `AstroSage-Web-S2S/frontend/src/trivia/TriviaView.jsx`.
- **Zero-Error Full Navigation Verification**: Verified end-to-end with Playwright MCP on native app instance (PID 33593):
  1. Home Menu (0 errors)
  2. Trivia Callsign + 4 Domains & 4 Difficulties + Question answering & scoring (0 errors)
  3. Deep Dive Catalog + Topic detail + Spectral bands + Dossier/Lab (0 errors)
  4. Interactive AI Observatory + S2S WebSocket connection (0 errors)

## Digital Token System: QR Code, ReportLab PDF & Voice Input (November 2026)
- **Email Collection Completely Scrapped**:
  - Removed all email inputs, state, and forms from Celestial Sorting.
  - Strict zero-storage privacy guarantee maintained: only token ID, explorer name, association ID/title, and timestamp are stored in SQLite (`digital_tokens`).
- **QR Code & Vector PDF Download**:
  - `POST /api/token/issue`: Issues token record and returns `token_id`, `download_url`, `qr_url`.
  - `GET /api/token/{id}/pdf`: Returns dynamically generated ReportLab PDF in landscape Letter format (792x612pt), styled according to the Swiss Editorial design system (obsidian `#101417`, hairline rules `#343D42`, amber `#E5B77B` corner registration brackets, Fiske Planetarium crests, official archival record ID, and embedded verification QR code).
  - `GET /api/token/{id}/qr`: Returns high-contrast PNG QR code with mobile camera resolution to local LAN IP for seamless phone download on local Wi-Fi.
  - UI provides an instant direct "Download Induction Diploma (PDF)" button and framed QR code.
- **Voice Name Entry (`useVoiceInput.js` & `VoiceNameButton.jsx`)**:
  - Added microphone button for speech transcription across:
    1. Home Screen Welcome Callsign bar & Masthead Callsign modal (`App.jsx`).
    2. Trivia Name Entry Screen (`TriviaView.jsx`).
    3. Celestial Sorting Callsign Confirmation (`CelestialSortingView.jsx`).
  - Automatically title-cases and trims speech input with active visual feedback (`listening` pulse).
- **Comprehensive Quality Assurance**:
  - 82 passing backend unit tests (`python3 -m unittest discover tests`).
  - Playwright E2E tests verified across all 4 modes (Home, Sorting, Trivia, Deep Dive) with 0 console errors.
  - Production build compiled and synchronized to `/Users/ritvik/Applications/AstroSage.app`.
