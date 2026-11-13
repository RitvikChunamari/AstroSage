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

## Speech & Half-Duplex Turn-Taking Architecture
- **Streaming Neural VAD (`StreamingSileroVAD`, `AudioWorklet`, & Post-Reply Auto-Listening)**:
  - **Voice interruption disabled by default (November 2026)**: Automatic microphone barge-in was removed in favor of reliable half-duplex turn-taking. While AstroSage is thinking (`PROCESSING`) or speaking (`SPEAKING`, `SPEAKING_TAIL`), mic streaming is muted client-side (`canAcceptSpeechTrigger`) and `StreamingSileroVAD(allow_barge_in=False)` ignores incoming mic audio and clears uncommitted buffers. Explicit manual **Stop** (`{"type": "interrupt"}`) remains available as a UI button.
  - **Automatic post-reply listening**: Once AI playback drains (`PLAYBACK_ENDED` / `audio_done`), the client enforces a `300ms` post-playback echo guard, notifies `/ws` (`playback_state: false`), resets Silero VAD state cleanly, and automatically returns to `LISTENING` for the next spoken question.
  - **Audio capture (`frontend/public/audio/pcm-worklet.js`, `frontend/src/audio/pcm.js`)**: Streams `16kHz` mono `Int16` PCM in `512`-sample (`32ms`) frames via `AudioWorkletNode` (with `ScriptProcessorNode` fallback), `autoGainControl: false`, `echoCancellation: true`, and `noiseSuppression: true`.
  - **Turn state machine (`frontend/src/audio/turnState.js`, `InteractiveAI.jsx`, `server.py`, `AcousticDock.jsx`, `DeepDiveView.jsx`)**:
    - Monotonic `turn_id` fencing and `acceptingAudio` tracking prevent stale/post-Stop chunks or late events from clobbering `RECORDING` or `LISTENING`.
    - `AcousticDock.jsx` renders **"Done / Send now"** (`commit_turn`) during active automatic recording.
    - `DeepDiveView.jsx` mirrors half-duplex `/ws` streaming PCM + post-playback auto-listening cleanly.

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
