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

## Voice Engine & Gemini-Live Low-Latency Streaming Pipeline (November 2026)
- **Primary Streaming TTS & VoiceDesign Character Personas (`backend/tts.py`, `backend/services/voice_characters.py`, `backend/voices/characters/`)**:
  - **First-launch Explorer Name & AI Voice Setup Screen (`frontend/src/components/WelcomeSetupScreen.jsx`, `frontend/src/App.jsx`)**: Presents an onboarding gate on initial launch (`astrosage-setup-complete !== '1'`) to register Explorer Name (`astrosage-explorer-name`) and preview/select between:
    - **Cosmic Poet** (`cosmic_poet`): `1.7B-VoiceDesign-4bit` anchor inspired by Carl Sagan’s unhurried poetic documentary cadence, streamed at `~205 ms` TTFA (`RTF ≈ 0.38`, `24 kHz` `pcm_s16le`) via cached ICL cloning in `Qwen3-TTS-12Hz-0.6B-Base-4bit` + matching `AstroSageLLM` persona direction.
    - **Astrophysicist Host** (`astrophysicist_host`): `1.7B-VoiceDesign-4bit` anchor inspired by Neil deGrasse Tyson’s vibrant baritone storytelling cadence, streamed at `~198 ms` TTFA (`RTF ≈ 0.39`, `24 kHz` `pcm_s16le`) + matching `AstroSageLLM` persona direction.
    - **AstroSage Live** (`astrosage`): `mlx-community/Soprano-80M-bf16` (`32 kHz` sliding-window Vocos PCM streaming with `repetition_penalty=1.2` + freeze guards).
  - Returns to main experiences cleanly and exposes a persistent masthead switcher (`Name & Voice`) plus an inline character switcher in `ConversationBox.jsx`.
  - Voice characters and explorer name sync via `/ws` (`set_persona`) and `/api/voice/characters` / `/api/voice/characters/{id}/preview`.
- **Fast Local STT (`backend/stt.py`)**: Defaults to cached/bundled `mlx-community/whisper-small-mlx-q4` (~`197–233 ms`) with startup `warmup_stt()` and `ASTROSAGE_WHISPER_MODEL` override.
- **Clause Flushing & Prompt Cleanliness (`backend/speech_pipeline.py`, `backend/services/emotion_engine.py`)**: `take_clauses(..., first_chunk=True)` flushes natural opening clauses (`>= 5` words at `, ; : —` or `. ! ?`) straight into streaming TTS while `astrosage:8b` streams tokens; `extract_inline_directives` strips both `[emotion:...]`/`[point:...]` and bare `[Excited]` tags before display/TTS.
- **Gapless WebAudio Player & Full-Duplex Barge-In (`frontend/public/audio/pcm-player-worklet.js`, `frontend/src/audio/pcmPlayer.js`, `frontend/src/audio/turnState.js`, `frontend/src/audio/useS2SVoiceSession.js`, `backend/speech_detection.py`)**:
  - `StreamPcmPlayer` drives an `AudioWorkletProcessor` circular `Float32` ring buffer with continuous linear resampling (`32 kHz`/`24 kHz` -> device rate), click-free fade-in/out, and `< 5 ms` `clear` on barge-in (preserving WAV fallback for audition/Deep Dive).
  - Full-duplex barge-in (`allow_barge_in=True` in `automatic`/`patient` modes, `normal` silence pause `320 ms`, AEC-tuned `barge_in_threshold=0.62`, `barge_in_rms_threshold=0.008`, `onset_frames_barge_in=4`): user speech interrupts mid-reply seamlessly and emits `{"type": "interrupted"}`; explicit Stop button & `manual` half-duplex opt-out preserved.
- **Offline App Bundle (`/Users/ritvik/Applications/AstroSage.app`)**: Synced `frontend/dist`, backend modules, `voices/characters/`, dereferenced `Soprano-80M-bf16` (`runtime/soprano`), `Qwen3-TTS-12Hz-0.6B-Base-4bit` (`runtime/qwen3`), and `whisper-small-mlx-q4` (`runtime/whisper`), verified with ad-hoc deep codesign and isolated `HF_HUB_OFFLINE=1` execution.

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

## Speech & Full-Duplex Turn-Taking Architecture
- **Streaming Neural VAD (`StreamingSileroVAD`, `AudioWorklet` Capture & Playback)**:
  - **Full-duplex barge-in enabled in `automatic`/`patient` modes (November 2026)**: Echo-cancelled mic streaming (`16 kHz` `512`-sample `Int16` frames, `echoCancellation: true`, `noiseSuppression: true`, `autoGainControl: false`) stays active during `SPEAKING` and `SPEAKING_TAIL` (`canAcceptSpeechTrigger` with `allowBargeIn: true`), while explicit Stop (`{"type": "interrupt"}`) and `manual` half-duplex opt-out remain available.
  - **Turn state machine (`frontend/src/audio/turnState.js`, `InteractiveAI.jsx`, `server.py`, `AcousticDock.jsx`, `DeepDiveView.jsx`)**:
    - Monotonic `turn_id` fencing and `acceptingAudio` tracking prevent stale/post-Stop chunks or late events from clobbering `RECORDING` or `LISTENING`.
    - `AcousticDock.jsx` renders **"Done / Send now"** (`commit_turn`) during active recording.
    - `DeepDiveView.jsx` shields Deep Dive chapter `<audio>` narration via `externalPlaying` while sharing unified `/ws` streaming.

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

## Text Field, Callsign Modal & Voice Input Bug Fixes (November 2026)
- **Home Callsign Modal (`tokens.css`, `App.jsx`)**:
  - Restored Swiss-editorial fixed overlay styling for `.callsign-modal-backdrop`, `.callsign-modal-card`, `.modal-header`, `.modal-close-btn`, `.modal-input-group`, `.modal-input`, `.modal-hint`, `.modal-actions`, and `.masthead-callsign-btn` across Day & Night themes.
  - Added dialog ARIA roles (`role="dialog"`, `aria-modal="true"`), `Escape` key dismissal, explicit `type="button"` controls, and whitespace trimming with `'Stargazer'` fallback on inline submission.
- **Single-Outline Composite Focus & Theme Fixes (`index.css`, `trivia.css`, `tokens.css`, `deepdive.css`)**:
  - Suppressed colliding inner `input:focus-visible` outlines inside `:focus-within` containers (`.welcome-callsign-bar`, `.modal-input-group`, `.name-input-wrapper`, `.swiss-input-group`, `.input-row`).
  - Wrapped Celestial Sorting's `.swiss-input-group` in `<form>` so `Enter` submits the callsign directly, removed overriding inline flex styles, and aligned button heights.
  - Fixed Day-mode `.dock-input:focus` cascade override (`#8c4d19`), aligned `.dock-form` control heights, and converted `.speech-dialog` and `#sample-transcript` textarea to theme variables.
  - Returned focus to Trivia `nameInputRef` when clearing input or filling via voice, and stacked Home callsign bar & experience grid cleanly below `960px`/`600px` with `16px` mobile input typography.
- **Voice Name Input Hardening (`useVoiceInput.js`, `VoiceNameButton.jsx`)**:
  - Replaced undefined `--text-muted` token with `--muted` and moved button/tooltip styles into CSS classes anchored right-aligned so error tooltips do not clip off-screen.
  - Added unmount `SpeechRecognition.abort()` cleanup, ignored intentional `'aborted'` errors, auto-cleared error banners after 4.5s (or `Escape`), and clamped transcripts to 24 characters.

## Interactive AI Speed, Ollama Contention & Reliability Overhaul (November 2026)
- **Root Causes Resolved**:
  - **Ollama GPU contention & context-window thrashing (`server.py`, `trivia/bank.py`, `llm.py`)**: Background `TriviaBank.replenish()` sent `num_ctx: 8192` on every startup while `astrosage:8b` Modelfile specifies `num_ctx: 2048`, forcing single-parallel (`OLLAMA_NUM_PARALLEL=1`) Ollama to unload and reload the 4.9GB model and blocking interactive requests past the old 30s timeout. Unified all `llm.py` and `trivia/bank.py` calls to `ASTROSAGE_NUM_CTX` (`2048`), added `MIN_STOCKED_TRIVIA=40` (`run_background_refresh_once()` skips background refill when stocked), added `is_interactive_llm_busy()` so trivia generation yields to live visitors, kept a persistent `httpx.AsyncClient` with cached `/api/tags` model resolution and `90s` read timeout, trimmed `SYSTEM_PROMPT`, and capped rolling history to 8 messages.
  - **Follow-up topic & guardrail fixes (`llm.py`, `services/cu_knowledge.py`, `services/harvester.py`)**: Expanded `ASTRONOMY_PATTERNS` + added `FOLLOWUP_PATTERNS` for multi-turn follow-ups (`"Tell me more about that"`) while preserving `OFF_TOPIC_PATTERNS` rejection. Fixed stopword substring matching in `cu_knowledge.py` & `harvester.py` via shared whole-word `extract_content_terms()` so generic follow-up phrases never inject unrelated Fiske/LASP or article snippets. Set `num_predict=220` to avoid mid-sentence truncation.
  - **STT, VAD & UI pipeline smoothing (`stt.py`, `speech_detection.py`, `server.py`, `turnState.js`, `InteractiveAI.jsx`, `AcousticDock.jsx`)**: Pre-warmed local bundled Whisper (`warmup_stt()` on startup when local weights exist), lowered `speech_evidence` acceptance from `0.128s` to `0.096s` and `'normal'` Silero silence pause from `950ms` to `650ms`, ensured `ensure_stt_executor()` recovers safely across lifespans, suppressed false `speech_rejected` when `commit_turn` hits an already-active turn, advanced `ignoredTurnId` on `LOCAL_TEXT_QUERY` / `LOCAL_START_MANUAL_RECORDING`, and reused the shared `AudioContext` in `AcousticDock`.
- **Verified Post-Fix Checks**:
  - **Full Backend Test Suite**: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py" -v` (`107` passing tests, 0 failures/errors; supersedes the earlier `97`-test run below).
  - **Frontend State Machine Tests**: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs` (`10` passing tests, 0 failures).
  - **Live End-to-End Voice & Text + Playwright Check**: Verified against `/Users/ritvik/Applications/AstroSage.app` runtime (`ASTROSAGE_WHISPER_MODEL`, offline Ollama `astrosage:8b` at `-c 2048` with zero reloads, Kokoro TTS): Turn 1 TTFT `1.16s` (`8.65s` total), Follow-up TTFT `0.72s` (`13.13s` total), spoken `"Why is Mars red?"` over `/ws` STT `1.09s` / LLM TTFT `0.83s` / post-speech total `8.19s`, and headless Chromium Playwright checks passing.

## Observatory Visual Engine & Input-Text-Image Alignment (November 2026)
- **Visual Intent & Scoring (`backend/visuals/relevance.py`)**:
  - Added `deep space`, `women in space`, 14 astronomer/physicist groups, `international space station`, `space shuttle`, `spacecraft`, `kepler telescope`, and astrophysics/cosmology phenomena (`big bang`, `dark energy`, `gravitational waves`, `hawking radiation`, `white dwarf`, `red giant`, `brown dwarf`, `red dwarf`, `hertzsprung russell`, `binary star`, `wormhole`, etc.) to `GROUPS`.
  - Updated `intent()` so compound phrases, named individuals (over `women in space`), and named missions (`_MISSIONS` over generic `spacecraft`) take precedence, and generic `deep space` suppresses when a specific non-instrument subject matches.
  - Added `is_person_query`, `NON_PORTRAIT_EVENT`, `PORTRAIT_TERMS`, `_has_word`, and `_token_in_meta`, allowing scientist `portrait`/`headshot` images while still rejecting coins/quarters/stamps/press events (`REJECT_TERRESTRIAL`).
- **Multi-Source Lookup & Curated Bundle Assets (`backend/visuals/library.py`, `frontend/public/images/`)**:
  - Added `_WIKIMEDIA_USER_AGENT`, `_title_has_subject_token`, foreign-language rejection in `_WIKI_REJECT_RE`, `fetch_wikipedia_astronomy_image_sync` (checked before Wikimedia Commons in `fetch_nasa_open_image_sync`), `_TERTIARY_FALLBACK_ALIASES` (preserving strict `None` for `Europa` on `TimeoutError`), and `resolve_contextual_visual(query_text, history=None, assistant_reply='', allow_fallback=False)`.
  - Replaced mislabeled bundled images (`deepdive/webb-deep-field-smacs.jpg` now authentic SMACS 0723 galaxy cluster; `astronomy/pillars-of-creation.jpg` now authentic JWST Pillars of Creation) and added 19 bundled photos (`astronomy/vera-rubin.jpg`, `astronomy/women-in-space.jpg`, `astronomy/perseverance-rover.jpg`, etc.) plus matching `CELESTIAL_CATALOG` & `frontend/public/ASSET-CREDITS.md` updates.
- **Domain Alignment, Background Visual Decoupling & Safe Proxy (`backend/llm.py`, `backend/server.py`, `frontend/src/components/ObservatoryViewport.jsx`, `frontend/src/InteractiveAI.jsx`)**:
  - Expanded `ASTRONOMY_PATTERNS` and `FOLLOWUP_PATTERNS` in `llm.py` and added `_matches_known_visual_subject(text)` delegating to `visuals.relevance.intent`.
  - Decoupled background visual lookup into `active_visual_task` at `websocket_endpoint` scope (`cancel_visual_task()` on new turn/interrupt/disconnect) with an `answer_ready` `asyncio.Event` handoff (Stage 1 `allow_fallback=False` immediately; Stage 2 `allow_fallback=True` with `assistant_text` after `answer_ready.set()`), preventing `current_task.done()` from blocking post-playback mic listening in `sync_vad_state()`.
  - Hardened `GET /api/visual/proxy` with strict host allowlisting (`images-assets.nasa.gov`, `upload.wikimedia.org`, `thumb.wikimedia.org`, `www.isro.gov.in`), HTTPS/port-443/no-credentials/post-redirect checks, `image/*` validation, 8MB cap, and a 64-entry SHA-256 LRU cache.
- **Trivia SQLite `:memory:` Isolation Fix (`backend/trivia/bank.py`, `backend/tests/test_cu_knowledge.py`)**:
  - Fixed `TriviaBank.__init__` so `str(directory) == ':memory:'` uses true SQLite `:memory:` instead of creating an on-disk `:memory:/trivia.sqlite3` directory, and closed `self.bank.db` in `test_cu_knowledge.py` `tearDown`.
- **Verified Post-Fix Checks**:
  - **Full Backend Test Suite**: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py" -v` (`107` passing tests in `91.106s`, including `test_visual_accuracy_and_context.py`).
  - **Frontend Tests & Production Build**: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs && npm run build` (`10` passing tests, Vite build to `dist/`).
  - **Bundled Runtime Sync & Live Playwright Verification**: Zero-diff `rsync` to `desktop/runtime/` and `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`, verified live in Chromium against `astrosage:8b` (`"What is space?"` -> `/images/deepdive/webb-deep-field-smacs.jpg`, `"Tell me about Pillars of Creation"` -> `/images/astronomy/pillars-of-creation.jpg`, `0` console errors; earlier pre-asset-swap live checks on the same code verified `"Who was Vera Rubin?"`, `"Tell me about women in space"`, and `"What is the Roche limit?"`).

## Trivia Difficulty Rework, Scoring & Visual Preservation (November 2026)
- **Difficulty Calibration & Bank Integrity (`backend/trivia/seeds.py`, `backend/trivia/bank.py`, `backend/trivia/session.py`)**:
  - Re-calibrated all 227 curated seed questions cleanly across 4 tiers (`easy`: 45 total / 14 visual / 6 CU, max question length 114 chars; `medium`: 90 total / 14 CU; `hard`: 65 total / 12 CU; `expert`: 27 total / 5 CU), ensuring genuine 5-year-old concrete vocabulary in `Stargazer` (`easy`) while promoting middle-school concepts (`universe-growing-balloon`, `universe-age`, `light-year`, `light-year-time-dimension`, `galaxy-cluster-definition`, `universe-planets-everywhere`, `proxima-centauri-neighbor`, `sirius-brightest-night-star`, `venus-heat`, `earth-seasons`, `asteroid-belt-position`, `star-color`, `fiske-megastar`) cleanly into `Astronomer` (`medium`) without dropping any curated seed concepts.
  - Replaced abstract 5+ questions (`nebula`, `supernova`, `weightlessly`/`orbit`, expanding space, billion-year ages, light-years) with concrete everyday space wonder across all 4 cosmic modes (`everything`, `solar-system`, `galaxy`, `universe`) plus CU Boulder, backed by expanded regression guards (`easy_forbidden` + `<= 125` char limit) in `backend/tests/test_domain_and_visual_fixes.py`.
  - Fixed `expert-friedmann-accel` normalized option collisions so all `227 / 227` curated seeds load cleanly into SQLite without silent drops.
  - Added `'expert': 400` to `TriviaBank.record()` `base_map` and `'expert'` tier guidance to LLM question generation.
  - Expanded `TriviaBank.add(sync_curated=True)` to refresh rewritten curated fields (`concept`, `category`, `difficulty`, `mode`, `modes`, `question`, `options`, `correct_index`, `explanation`, `visual`, `visual_url`, `is_cu`) on existing SQLite databases.
  - Restricted `TriviaSession.next()` `'all'` fallback so selecting a specific tier never silently downgrades to easier questions, and prevented `resolve_space_visual` from overwriting curated `visual` payloads on visual trivia questions.
- **Offline Visual Assets & UI Alignment (`backend/visuals/library.py`, `frontend/public/images/astronomy/`, `frontend/src/trivia/`)**:
  - Bundled `sun-sdo.jpg`, `earth-blue-marble.jpg`, `saturn.jpg`, `mars-globe.jpg`, and `jupiter.jpg` under `frontend/public/images/astronomy/`, updated `CELESTIAL_CATALOG` + `ASSET-CREDITS.md`, and fixed `easy-vis-sun` previously reusing Earth's image.
  - Extracted shared `difficultyMeta.js` (`DIFFICULTY_OPTIONS`, `formatDifficultyLabel`, `getDifficultyOption`) with no age labels exposed in UI; wired into `useTrivia.js` (`1–5` keys & status notices) and `TriviaView.jsx` (`All Levels` default fallback).
  - Updated `trivia.css` to a balanced 5-column desktop grid (`repeat(5, minmax(0, 1fr))`), Day/Night contrast-safe `.diff-badge` colors, and mobile responsive grid (`All Levels` full-width tail card).
- **Verified Post-Fix Checks**:
  - **Full Backend Test Suite**: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py" -v` (`113` passing tests in `190.878s`, `0` failures).
  - **Frontend Tests & Production Build**: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs` (`12` passing JS tests, Vite build to `dist/` verified prior to backend seed refinements).
  - **Bundled Runtime Sync**: Zero-diff `rsync` (`diff -rq` clean) of `backend/trivia/` and `backend/tests/` into `desktop/runtime/` and `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`.

## Deep Dive Voice Parity, Exhibit Context & UI Refinement (November 2026)
- **Shared Voice Architecture (`frontend/src/audio/wsProtocol.js`, `useS2SVoiceSession.js`, `visuals/proxyUrl.js`, `components/AcousticDock.jsx`, `InteractiveAI.jsx`)**:
  - Extracted shared `/ws` turn-taking, multi-chunk FIFO `createAudioTurnQueue()` (fixing Deep Dive's bug where incoming WAV chunks called `stopAudioPlayback()` mid-reply), `resolveWsUrl()` (Vite `:5173` -> `:8000/ws` + auto-reconnect), `SpeechSetup`, waveform `<canvas>`, all 3 voice modes (`automatic`, `patient`, `manual` + `Done / Send now`), `externalPlaying` echo suppression, and trusted HTTPS visual proxy helpers into reusable modules shared by `InteractiveAI.jsx` and `DeepDiveView.jsx`.
- **Exhibit-Aware Backend Context (`backend/llm.py`, `backend/server.py`, `backend/tests/test_deepdive_voice.py`)**:
  - Added `deepdive_context` WebSocket event (`topic_id`, `topic_title`, `chapter_title`, `chapter_summary`), `format_exhibit_context()` + `AstroSageLLM.set_exhibit_context()`, and visual history seeding in `server.py` so exhibit Q&A follow-ups stay anchored in the active Deep Dive exhibit while preserving `OFF_DOMAIN_REFUSAL` and `FastLLM` mock compatibility.
- **Deep Dive UI, Lightbox & Interactive Lab Refinements (`frontend/src/deepdive/DeepDiveView.jsx`, `TopicInteractiveLab.jsx`, `deepDiveHelpers.js`, `deepdive.css`)**:
  - Wired full Interactive AI voice parity (`<AcousticDock variant="compact" />` + `<SpeechSetup />`), chapter narration coordination (`playback_state` suppression + blob URL cleanup), full scrollable Q&A history (`Clear`/`Undo`, starter prompt pills, replay `Listen`, inline `media_hud` thumbnails + fullscreen Inspect), native `dialog.showModal()` Lightbox with spectral filter parity + gallery navigation + Escape/focus restoration, responsive `<1024px`/`<720px` layouts, `htmlFor`/`id` + `aria-pressed` lab controls, clickable epoch ticks, bounded black-hole observer marker, `"Ask AstroSage"` lab bridge buttons, and WCAG AA Day-mode green contrast (`#1c6b36`) without infinite pulse animations.
- **Verified Post-Fix Checks**:
  - **Backend Suite**: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py" -v` (`116` passing tests, `0` failures).
  - **Frontend Suite & Build**: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs && npm run build` (`18` passing JS tests, Vite build to `dist/` in `1.06s`).
  - **Browser & Visual Audit**: Live headless Chromium inspection on `http://127.0.0.1:8012` confirmed Catalog (`Night`/`Day`), Exhibit split stage, Lightbox `<dialog>`, Interactive Lab (`Night`/`Day`), full voice controls (`Speech setup`, mode selector, live Q&A stream + inline visual card), Interactive AI parity, and mobile `390x844` responsiveness.

## Self-Contained Windows x64 Release & Cross-Platform Parity (November 2026)
- **Windows Dependency & STT Fixes (`backend/requirements-windows.txt`, `backend/stt.py`)**:
  - Updated `requirements-windows.txt` to include `certifi`, `feedparser`, `qrcode`, `pillow`, `reportlab`, `espeakng-loader`, and pinned `kokoro-onnx==0.4.7` (matching macOS `EspeakConfig` / `espeakng-loader` layout).
  - Updated `stt.py` `_get_faster_model()` to guard against macOS MLX directories (`weights.npz` without `model.bin`) and load `ASTROSAGE_WHISPER_CT2_MODEL` / `ASTROSAGE_WHISPER_MODEL` cleanly.
- **Launcher & Packaging Pipeline (`desktop/main.cjs`, `desktop/stage-runtime-win.py`, `desktop/package-win.cjs`, `Install-AstroSage.bat`, `Start-AstroSage.bat`)**:
  - Fixed `main.cjs` Windows launch guards (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, conditional `PYTHONHOME` only for non-venv standalone Python, conditional `ASTROSAGE_ESPEAK_DATA` verified via `phontab`, hidden `taskkill`, Windows `PATH` injection for `python`/`DLLs` and `ollama/lib/ollama`).
  - Upgraded `stage-runtime-win.py` to build a zero-setup Windows bundle inside `desktop/release/AstroSage-win32-x64/`: standalone `python-build-standalone` Python 3.12 (`x86_64-pc-windows-msvc`) with 72 `win_amd64` packages pre-installed, offline CTranslate2 `Systran/faster-whisper-small.en` (`model.bin`), Ollama `v0.40.16` CPU + Vulkan runners (`ollama.exe` + `lib/ollama/*.dll`), `astrosage:8b` blobs, Kokoro weights, cleaned `backend/` & `frontend/` (`dist/`), and `--zip` packaging with updated `SHA256SUMS.txt`.
- **Verified Post-Fix Checks**:
  - **Backend & Frontend Suites**: `122` Python tests (`OK`, including `tests/test_windows_packaging.py`) + `18` JS tests (`0` failures) + Vite build (`977ms`).
  - **Windows Artifact Verification**: Built `AstroSage-win32-x64` (`app.asar` `687K`) and `AstroSage-1.0.0-Windows-x64.zip` (`5.6G`, `10,800` zip entries verified: `python.exe`, `ollama.exe`, `ggml-base.dll`, `whisper/model.bin`, `espeak-ng.dll`, zero `.so`/`.dylib`/`.win-cache` leaks). Note: native execution of `.exe` on live Windows 10/11 remains unverified from the macOS host.

## Deep Dive Interactive Lab Icon Import Fix (November 2026)
- **Root Cause (`frontend/src/deepdive/TopicInteractiveLab.jsx`)**:
  - Cleanup in `af57c26` removed `Clock`, `Compass`, and `Activity` from the `lucide-react` named import list while JSX in `cosmos-origin` (`<Clock size={13} />`), `other-life` (`<Activity size={13} />`), and `buff-astronomers` (`<Compass size={13} />`) still rendered them, causing a runtime `ReferenceError` caught by `ErrorBoundary` (`"Cosmic Sensor Interruption"`).
- **Fix & Permanent Guard (`frontend/src/deepdive/TopicInteractiveLab.jsx`, `frontend/tests/deepDiveLabs.test.mjs`)**:
  - Restored `Clock`, `Compass`, and `Activity` in `TopicInteractiveLab.jsx` imports.
  - Added `frontend/tests/deepDiveLabs.test.mjs` using `esbuild` + `react-dom/server` (`renderToStaticMarkup`) across all 6 `DEEP_DIVE_TOPICS` plus a static check ensuring every `src/**/*.jsx` file declares every capitalized JSX tag it renders.
- **Verified Checks**:
  - **Frontend Suite & Build**: `20` passing JS tests (`0` failures) + Vite production build (`dist/`).
  - **Backend Suite**: `122` passing Python tests (`OK` in `207.754s`).
  - **Live Browser & Installed Mac App**: Verified all 6 Deep Dive Interactive Labs interactively in headless Chromium (`0` ErrorBoundary screens, `0` console/page errors) and synced `/Users/ritvik/Applications/AstroSage.app` (`diff -rq` clean vs `frontend/dist`, codesigned, bundled runtime `/healthz` + SPA served cleanly). Note: Windows `AstroSage-1.0.0-Windows-x64.zip` and GitHub Release `v1.0.0` were built prior to this frontend fix (`55ce4ed`).

## Interactive Trivia Viewport Shell, Scaling & Pinned Bottom Actions (November 2026)
- **Root Cause (`frontend/src/trivia/TriviaView.jsx`, `frontend/src/trivia/trivia.css`, `frontend/src/index.css`)**:
  - `TriviaView` previously returned a top-level React fragment directly inside `#root` without `.app-shell`, while `html, body` had `height: 100vh; overflow: hidden;`, `#root` lacked bounded height, and `.trivia-play` lacked flex-constrained scrolling containers. Tall visual questions and feedback banners pushed `.trivia-actions` (`Next question`, `Pause game`, `Voice answers`, `Change domain & level`) and `"Launch Expedition"` below the clipped viewport with no user scroll path.
- **Fix**:
  - Wrapped `TriviaView.jsx` in `<div className="app-shell trivia-shell">` and split `.trivia-play` into `.is-stage-scroll` (Name Entry, Domain & Difficulty Setup, Paused/Empty/Disconnected, Completion & Leaderboard) and `.is-question-active` (fixed `.trivia-hud-bar` + internal `.trivia-question-scroll` + pinned `.trivia-bottom-dock`).
  - Added `#root { height: 100%; overflow: hidden; }` and `@media (max-height: 740px)` compact masthead/footer rules in `index.css`.
  - Updated `trivia.css` with `.trivia-shell`, 2-column `.question-stage-grid.has-visual` above `760px`, 2x2 `.trivia-options` preserved down to `680px`, clamp fluid typography/visuals, 2-line overflow-safe `.trivia-visual-caption`, compact `@media (max-height: 780px)` spacing, and 3-column mobile control row + full-width primary CTA under `720px`.
  - Updated `frontend/tests/triviaLayout.test.mjs` asserting `.app-shell.trivia-shell`, `#root`, `.trivia-question-scroll`, `.trivia-bottom-dock`, and `.completion-actions`.
- **Verified Checks**:
  - **Frontend Suite & Build**: `22/22` JS tests pass (`node --test tests/*.mjs`) and Vite production build succeeds (`dist/assets/index-D5XPJvlI.css`, `dist/assets/index-BYXTh0kl.js`).
  - **Live Browser Verification**: Tested across `1440x960`, `1280x800`, `850x650`, and `390x844`: setup stage scrolls `"Launch Expedition"` into view cleanly, `.trivia-bottom-dock` stays pinned inside `window.innerHeight` (`646 <= 650` at `850x650`, `840 <= 844` at `390x844`) with zero scroll drift when `.trivia-question-scroll` scrolls internally, caption clamps cleanly to 2 lines without bleeding, and `0` console/network errors.
  - **Installed Mac App (`/Users/ritvik/Applications/AstroSage.app`)**: Re-staged and packaged `darwin-arm64`, synced cleanly (`diff -rq` empty vs `frontend/dist`), removed staging copy so Spotlight lists only `/Users/ritvik/Applications/AstroSage.app` and untouched `/Applications/AstroSage 2.app`, verified `codesign --verify --deep --strict` on both apps, and smoke-tested bundled Python `/healthz` + `index-D5XPJvlI.css` / `index-BYXTh0kl.js` with `PYTHONDONTWRITEBYTECODE=1`. Note: local working tree changes (`TopicInteractiveLab.jsx`, Trivia responsive layout) are not yet pushed to `origin/main` or rebuilt into the Windows zip.

## Human Planetarium Docent, Interactive Visual Pointing & Emotion/Voice Engine (November 2026)
- **Open-Source Emotion & Expressive Voice Engine (`backend/services/emotion_engine.py`, `backend/tts.py`, `backend/speech_pipeline.py`)**:
  - Uses bundled open-source **Kokoro-82M** (`hexgrad/Kokoro-82M` Apache-2.0 via `kokoro-onnx` + 54-speaker `voices-v1.0.bin`) with real-time **float32 multi-speaker style-vector blending** (`blend_kokoro_voice`), emotion-driven speaking pace (`0.94x`–`1.05x`), and exclamation/pause prosody preservation across 5 docent emotion states: `warm_guide` (`Warm Docent`), `wonder` (`Filled with Wonder`), `excited` (`Excited Discovery`), `curious` (`Curious Guide`), and `dramatic` (`Deeply Dramatic`). Optionally supports Apple Silicon `Qwen3-TTS` via `ASTROSAGE_TTS_BACKEND=qwen3`.
  - Upgraded `stream_answer` with chunk-safe `[emotion:...]` / `[point:...]` inline directive extraction (`extract_inline_directives`) preserving whitespace between streaming tokens. Preserves legacy 1-arg `generate_audio(text)` and 4-arg `stream_answer(...)` test/mock contracts via `supports_emotion` and `_invoke_stream_answer`.
- **Spatial Image Annotation & Pointing Engine (`backend/visuals/annotations.py`, `backend/visuals/library.py`)**:
  - Annotated 13 curated NASA/ESA/JWST/EHT/SDO catalog images (`cosmic_cliffs`, `jupiter`, `saturn`, `sun`, `mars`, `earth`, `moon`, `black_hole`, `supermassive_black_hole`, `pillars_of_creation`, `dark_matter`, `gravitational_lensing`, `solar_eclipse`) with percentage `(x, y)` coordinates, zoom scales, radii, keywords, and docent details verified against actual local assets (e.g., Jupiter Great Red Spot at `(67, 66)`, Moon Shadow Transit at `(37, 67)`, Saturn Cassini Division at `(34, 50)`, M87 plasma jet at `(76, 53)`), plus dynamic fallback regions for NASA Open Image results.
  - Added fast local single-target catalog lookup (`skip_network=True`) supporting sub-features (e.g., `"Show me Jupiter and point out the Great Red Spot"`) and `resolve_visual_callout(...)` matching text cues, `region_id`, and clicked `[x, y]` coordinates.
- **Charismatic Docent Persona & WebSocket Pointing (`backend/llm.py`, `backend/server.py`)**:
  - Updated `AstroSageLLM` (`SYSTEM_PROMPT`, `set_visual_context`, `format_visual_context`) to converse warmly and concisely (2 punchy spoken sentences with explicit image location cues and intriguing curiosity questions, `temperature: 0.45`, `num_predict: 180`), and expanded deictic visual allowlist patterns while preserving off-topic guardrails.
  - Extended `/ws` with `media_hud`, `visual_callout`, `docent_emotion`, and incoming `visual_inspect` / `region_id` / `click_xy`.
- **Interactive Observatory UI (`frontend/src/components/ObservatoryViewport.jsx`, `ConversationBox.jsx`, `InteractiveAI.jsx`, `frontend/src/audio/useS2SVoiceSession.js`, `frontend/src/index.css`)**:
  - Added clickable `.hotspot-pin` buttons, clamped focal pan/zoom (`scale(zoom) translate(tx%, ty%)`), inverse-scaled crisp `.observatory-reticle`, floating `.callout-hud-card`, `[Reset view]`, single-row scrollable `.region-chip-bar`, click-anywhere coordinate asking, live `.docent-emotion-pill` badge, and `.conversation-point-strip` chips.
- **Verified Checks**:
  - **Backend**: All `131` tests pass (`unittest discover`, `OK` in `200.27s`); post-polish targeted suite (`test_docent_emotion_and_pointing.py`, `test_interactive_perf_and_reliability.py`, `test_domain_and_visual_fixes.py`, `test_professional_tts.py`, `test_speech_pipeline.py`) passed `31/31`.
  - **Frontend**: `24/24` JS tests pass (`node --test tests/*.mjs`, including `docentPointing.test.mjs`), Vite production build succeeds (`index-CQF04bPw.css`, `index-B0pMTCyu.js`).
  - **Live Browser & Installed Mac App**: Verified live Cosmic Cliffs pins, Jupiter Great Red Spot & Moon Shadow Transit reticle/pan-zoom, `Curious Guide` emotion badge, `[Reset view]`, and `1440x960` / `1280x800` / `390x844` responsiveness (`0` console/network errors). Synced `/Users/ritvik/Applications/AstroSage.app`, removed staging release app, verified `diff -rq` clean vs `frontend/dist`, verified `codesign --verify --deep --strict` on both `/Users/ritvik/Applications/AstroSage.app` and untouched `/Applications/AstroSage 2.app`, and smoke-tested `/healthz` + SPA bundle. Note: local changes are not yet pushed to `origin/main` or rebuilt into `AstroSage-1.0.0-Windows-x64.zip`.

## 7-Emotion Voice Acting Engine, Qwen3-TTS Auto Tone Mapper & Live Audition Bar (November 2026)
- **Qwen3-TTS Primary Voice Engine & Kokoro Expressive Fallback (`backend/tts.py`)**:
  - `ProfessionalTTS` now defaults to `active_engine="qwen3"`, pre-warming `mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit` (`0.34x–0.36x` RTF warm, direct snapshot path bypassing `HF_HOME` overrides in `AstroSage.app`) with a `32 MB` WAV cache and per-emotion character speakers (`Vivian`, `Serena`, `Ryan`). Falls back seamlessly to Kokoro Expressive (`af_bella` blends + spectral DSP) on error or when `Mock` is injected into `tts.model`.
  - Frontend `useS2SVoiceSession.js` defaults `ttsEngine` to `'qwen3'` (`Qwen3 Neural` toggle).
- **Topic & Response-Type Auto Tone Mapper (`backend/services/emotion_engine.py`, `backend/speech_pipeline.py`, `backend/server.py`)**:
  - Added deep `map_response_tone(user_text, assistant_text, visual=None, callout=None, explicit_emotion=None)` scoring both cosmic topic domain (`cataclysm_gravity`, `cosmic_twilight`, `stellar_birth_and_joy`, `planetary_action`, `deep_cosmos_scale`, `cosmic_mystery`) and discourse response type (`exclamation_reveal`, `poignant_reflection`, `suspense_warning`, `spatial_pointing`, `puzzle_invitation`, `greeting_welcome`, `guided_explanation`) to select emotion profile, Qwen3 speaker, and nuanced `instruct` prompt.
  - Enabled sentence-by-sentence `auto_tone` mapping inside `stream_answer` when `emotion_override` is `'auto'`, dynamically updating both Qwen3 synthesis instructions and UI mood badges mid-reply.
- **Verified Checks**:
  - **Backend Test Suite**: `53/53` OK (`3.842s`) across `test_tts`, `test_professional_tts`, `test_speech_pipeline`, `test_interactive_perf_and_reliability`, `test_docent_emotion_and_pointing`, `test_domain_and_visual_fixes`, `test_deepdive_voice`, and `test_streaming_bargein`.
  - **Frontend Suite & Build**: `node --test tests/*.mjs && npm run build` -> `24/24` OK (`229ms`), Vite built `index-O4Q03d6U.css` + `index-pLTyDSj0.js` (`987ms`).
  - **Live Qwen3-TTS Auto-Tone Synthesis (`HF_HUB_OFFLINE=1`)**: Verified offline synthesis across `dramatic` (`Ryan`, `cataclysm_gravity`/`suspense_warning`), `sad` (`Serena`, `cosmic_twilight`/`poignant_reflection`), `excited` (`Vivian`, `planetary_action`/`exclamation_reveal`, `1.82s`), `wonder` (`Serena`, `deep_cosmos_scale`), and `curious` (`Vivian`, `puzzle_invitation`, `1.95s`).
  - **Mac App Bundle**: Synced `frontend/dist/` and updated backend modules into `/Users/ritvik/Applications/AstroSage.app`, verified codesign, and left `/Applications/AstroSage 2.app` untouched.

## Voice-Designed Planetarium Docent Anchors + Qwen3-TTS 0.6B-Base Cloning (November 2026)
- **Offline Baker Tool (`backend/tools/bake_docent_voice.py`, `backend/voices/docent/manifest.json`)**:
  - Uses `mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit` (`Apache-2.0`) once offline to generate one cohesive, conversational American female planetarium astronomer persona (`DOCENT_PERSONA`) across all 7 emotional anchor WAVs (`docent_warm_guide.wav`, `docent_happy.wav`, `docent_excited.wav`, `docent_sad.wav`, `docent_wonder.wav`, `docent_curious.wav`, `docent_dramatic.wav`; `5.50s`–`11.49s` at `24 kHz`, total ~2.5 MB).
- **Runtime Voice Cloning & Seamless Fallback (`backend/services/emotion_engine.py`, `backend/tts.py`)**:
  - Added `resolve_docent_anchor(emotion_id=None, voices_dir=None)` reading `manifest.json` and returning the verified WAV path + transcript for the emotion chosen by `map_response_tone`.
  - Updated `_resolve_default_qwen3_model_id` and `Qwen3TTS` (`docent_voices_dir`) to automatically prefer local `mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit` (`tts_model_type == "base"`) when `backend/voices/docent/manifest.json` exists, running ICL voice cloning via `model.generate(..., ref_audio=..., ref_text=...)` (`0.51x–0.56x` RTF live on M4), while preserving `0.6B-CustomVoice-4bit`, `Kokoro Expressive`, and mock unit test contracts.
- **Verified Checks**:
  - **Backend Test Suite**: `55/55` OK (`3.933s`) across `test_tts`, `test_professional_tts`, `test_speech_pipeline`, `test_interactive_perf_and_reliability`, `test_docent_emotion_and_pointing` (including `test_docent_anchor_resolution_returns_valid_wav_and_transcript` and `test_qwen3_tts_clones_designed_docent_anchor_on_base_model`), `test_domain_and_visual_fixes`, `test_deepdive_voice`, and `test_streaming_bargein`.
  - **Frontend Suite & Build**: `24/24` OK (`node --test tests/*.mjs`, `364.61ms`) and `vite build` (`1.29s`).
  - **Live Offline Synthesis (`HF_HUB_OFFLINE=1`)**: Verified real `0.6B-Base-4bit` ICL voice cloning via `ProfessionalTTS` across auto-mapped `excited` (`5.28s` audio in `2.70s`), `sad` (`7.68s` in `4.31s`), and `dramatic` (`4.64s` in `2.53s`) prompts (`active_engine=qwen3`, `tts_model_type=base`, `init_sec=6.00`).
  - **Installed Mac App**: Synced `backend/voices/docent/`, `services/emotion_engine.py`, `tts.py`, and `tools/bake_docent_voice.py` into `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/backend/`, re-signed cleanly (`codesign --verify --verbose` -> `valid on disk`, `satisfies its Designated Requirement`), confirmed `frontend/dist` zero-diff parity, and left `/Applications/AstroSage 2.app` untouched.

## Natural Speech Fixes, Trivia Audio-First Timer & One-Click Windows GitHub Installer (November 2026)
- **TTS Number Normalization & Character Presets (`backend/tts.py`, `backend/services/voice_characters.py`, `backend/llm.py`)**:
  - Added `normalize_numbers_for_tts()` across all active TTS engines (reading `4,800` as `"four thousand eight hundred"`, years, ordinals, and units while preserving catalog IDs such as `TRAPPIST-1e` and `Kepler-22b`), `_CHARACTER_KOKORO_PRESETS` for Windows Kokoro character synthesis, and `strip_leaked_meta_prefix()` output filtering so internal voice style headers never appear or speak aloud.
- **UI & Trivia Fixes (`frontend/src/components/ConversationBox.jsx`, `AcousticDock.jsx`, `audio/useS2SVoiceSession.js`, `backend/trivia/session.py`, `frontend/src/trivia/useTrivia.js`)**:
  - Removed live backend status banners (`Preparing your answer…`, `Listening to you…`) during interaction; defaulted `read_questions=True` and gated the trivia countdown timer (`phase: 'reading'`, `deadline: 0`) until question narration playback completes.
- **One-Click GitHub Windows x64 Installer (`desktop/fetch-payload.ps1`, `desktop/installer.nsi`, `desktop/build-win-installer.py`, `README.md`)**:
  - Deleted the legacy `v1.0.0` split-batch release (`Unpack-AstroSage-Windows.bat` + `AstroSage-1.0.0-Windows-x64.zip.part-00..03`) and local `win-release-parts/`.
  - Built native NSIS Setup wizard (`Install-AstroSage-Windows-x64.exe`, `251,741` bytes) + `< 1.8 GB` verified GitHub Release parts (`astrosage-win64-app.zip` + `astrosage-llm-8b.part-00..02`, combined SHA-256 `4b0836f5386582ed84c5cc20bf11610daa7b26cbd6294b28cb3ee3715702764e`) + offline `AstroSage-1.0.0-Windows-x64-Setup.iso` (`5.72 GiB`). Note: `RitvikChunamari/AstroSage` is currently `PRIVATE`, so unauthenticated HTTPS asset downloads return HTTP 404 unless the repository is made Public, GitHub CLI (`gh.exe`) is authenticated on Windows, or all 5 payload files sit together in the installer/Downloads folder. Windows `.exe` runtime execution inside live Windows OS could not be run from macOS; verified PE headers (`MZ`), zip integrity (`10,818` entries, `testzip() == None`), combined chunk SHA-256, and UDF ISO mount contents.
- **Verified Checks**: `163/163` backend tests OK (`138.147s`), `33/33` frontend tests OK (`310.117ms`).

## Latest Apple Silicon macOS One-Click GitHub Release (`v1.0.0`, November 2026)
- **Full Apple Silicon Staging (`desktop/stage-runtime.py`, `desktop/package.cjs`)**:
  - Updated `stage-runtime.py` to bundle `backend/voices/`, `parakeet_dysarthria` (`1.2G`), `whisper-small-mlx-q4` (`187M`), `qwen3` (`0.6B-Base-4bit`), `chatterbox` (`turbo-8bit`), `s3tokenizer` (`S3TokenizerV2`), `soprano` (`80M-bf16`), refreshed Ollama (`Nov 12`), refreshed `frontend/dist`, and Mach-O relocated Python 3.14 (`311` Mach-O files audited, `0` external deps). Set `LSMinimumSystemVersion: '14.0'` in `package.cjs`.
- **Native Cocoa Installer & Split Archive (`desktop/mac-installer.swift`, `desktop/build-mac-installer.py`)**:
  - Built native `arm64` Cocoa app (`Install AstroSage.app` wrapped in `Install-AstroSage-macOS-AppleSilicon.dmg`, `1,057,364` bytes) with `CC_SHA256` verification, streaming `tar -xzf -` extraction, `Downloads` / `gh` CLI / HTTPS resolution, automatic reuse of existing verified `astrosage-llm-8b.part-00..02`, and `com.apple.quarantine` cleanup into `/Applications/AstroSage.app`.
## Cross-Platform Installer & Runtime Hardening + Public GitHub Release (`v1.0.0`, November 28, 2026)
- **Public Release Access (`RitvikChunamari/AstroSage`)**:
  - Audited entire git history with `gitleaks detect` (`25 commits scanned`, `0 leaks`), then switched repository visibility from `PRIVATE` to `PUBLIC` so unauthenticated one-click macOS and Windows downloads work without GitHub CLI login or HTTP 404 failures.
- **Shared Runtime, Voice & Electron Fixes (`backend/server.py`, `backend/tts.py`, `backend/stt.py`, `desktop/main.cjs`, `frontend/src/audio/useS2SVoiceSession.js`, `frontend/src/trivia/useTrivia.js`, `frontend/src/components/SpeechSetup.jsx`)**:
  - `main.cjs`: Added `prepareWritableOllamaModels()` (mirrors `manifests/` + symlinks/junctions `blobs/` into `userData/ollama-models`) so Ollama never writes metadata inside `AstroSage.app` (keeping `codesign --verify --deep --strict` permanently valid); fixed Electron microphone permission origin matching (`normalizeOrigin` + `audio`/`unknown` mediaType); expanded Windows `engineEnv.PATH` with VC++/eSpeak/ONNX/CT2 DLL dirs; added child stderr tail capture and 180s readiness timeout.
  - `server.py`: Added Windows `_register_windows_dll_dirs()` (`os.add_dll_directory` before importing `onnxruntime`/`stt`/`tts`) and moved `AstroSageLLM().warmup(...)` to a non-blocking background task (`_warmup_llm_background`) so `/healthz` answers in ~8.65s instead of blocking up to 120s.
  - `tts.py` & `stt.py`: Added `_has_mlx_audio()` so Windows/non-MLX platforms route `Experienced Astrophysicist` and `Cosmic Expert` cleanly to `_CHARACTER_KOKORO_PRESETS` without MLX import failures; hardened Windows `espeakng_loader` library/data paths and `faster-whisper` `local_files_only=True`; removed hardcoded `/Users/ritvik` paths; added `AudioContext({ sampleRate: 16000 })` hardware-rate fallback + resampling in frontend voice/trivia/setup hooks.
- **Windows x64 Installer & Runtime (`desktop/stage-runtime-win.py`, `desktop/fetch-payload.ps1`, `desktop/installer.nsi`, `desktop/build-win-installer.py`, `install-windows.ps1`)**:
  - Bundled `msvcp140.dll`, `msvcp140_1.dll`, `msvcp140_2.dll`, `concrt140.dll`, `vccorlib140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`, `vcruntime140_threads.dll` directly alongside `resources/runtime/python/python.exe` so `onnxruntime`, `ctranslate2`, and `espeak-ng` load on clean Windows 10/11 PCs without Visual C++ Redistributable.
  - Replaced long NSIS CLI hash flags with embedded `manifest.json` (`MANIFEST_JSON`) to eliminate NSIS 1024-char truncation; replaced raw `& curl.exe` with `System.Diagnostics.Process` (`Invoke-NativeTool`) + streaming `.NET HttpClient` live progress/retries so PowerShell 5.1 never crashes on stderr; added `error.txt` surfaced in NSIS error dialog and zero-SmartScreen `install-windows.ps1`.
- **macOS Apple Silicon Installer & DMG (`desktop/mac-installer.swift`, `desktop/build-mac-installer.py`, `desktop/package.cjs`, `desktop/stage-runtime.py`, `install-mac.sh`)**:
  - Lowered `LSMinimumSystemVersion` to `13.0`, compiled `Install AstroSage.app` as Universal 2 (`x86_64` + `arm64`) with clear Intel guidance, added `NSDownloadsFolderUsageDescription`/`NSDesktopFolderUsageDescription`, `SIGPIPE` ignore, `URLSessionDownloadDelegate` live MB/% progress bar, `Local Folder…` picker, `ditto` cross-volume install with `~/Applications` fallback, Gatekeeper helper README inside DMG, and zero-Gatekeeper `install-mac.sh`.
- **Verified Checks**: `165/165` backend tests OK (`135.975s`), `33/33` frontend tests OK (`328.43ms`), `bash -n`, `swiftc` arm64+x86_64, `node --check`, `py_compile`, Windows ZIP (`10,825` entries, `testzip() == None`, VC++ DLLs present), macOS Universal DMG + split tar stream (`35,223` entries), clean-HOME Mac boot (`/healthz` ready in `8.65s`, post-run `codesign --verify --deep --strict` PASS). Note: live execution of the Windows `.exe` inside Windows OS could not be performed on this macOS host.
