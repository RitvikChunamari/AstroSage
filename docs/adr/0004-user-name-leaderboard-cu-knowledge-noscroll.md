# ADR 0004: User Name Screen, Unique Astro Name Leaderboard, CU Astrophysics Knowledge Layer, and Viewport Fit

## Context
1. Visitors need to enter their name/callsign prior to selecting difficulty level to personalize their astronomy trivia expedition. The name input must never be pre-filled.
2. An engaging leaderboard system with unique astronomical titles (e.g. `Supernova Pioneer [Ritvik]`, `Fiske Dome Luminary [Ritvik]`) creates excitement, honors visitor curiosity, and motivates learning.
3. Visitors and exhibit operators requested that every view fit on the screen without scrolling (`overflow: hidden; height: 100vh`), eliminating cluttered text and ensuring buttery smooth interaction.
4. The voice model identity is standardized on `hexgrad/Kokoro-82M` (82M parameter high-fidelity TTS), while keeping STT / speech recognition untouched.
5. The local LLM and trivia question generator must be deeply educated on University of Colorado Boulder Astrophysics, Fiske Planetarium, LASP, CASA, JILA, space missions, faculty, and alumni, with a daily internet harvester layer for ongoing learning.

## Decisions
1. **Name Step in Trivia Lifecycle**:
   - Insert an empty name entry screen (`phase === 'name'`) before difficulty selection.
   - Support keyboard [Enter], button click, or voice input.
2. **Unique Astro Name & Leaderboard System**:
   - Algorithmic astro title generator mapping performance metrics (score, speed bonus, CU question success) to prestigious titles.
   - Format: `<Astro Title> [<Visitor Name>]`.
   - Stored in persistent `localStorage` and displayed on completion screen with celebratory flair and motivational message.
3. **No-Scroll Viewport Layout**:
   - Set app shell to flex column with `height: 100vh; overflow: hidden;`.
   - Remove bloated text descriptions; keep typography crisp, clear, and high-impact.
4. **Voice Engine Specification**:
   - Standardize `ProfessionalTTS` on `hexgrad/Kokoro-82M` (`af_heart` / `bm_george`), keeping STT untouched.
5. **CU Astrophysics Knowledge & Harvester**:
   - Create `backend/services/cu_knowledge.py` holding verified CU Boulder and Fiske Planetarium knowledge.
   - Augment `DailyKnowledgeHarvester` to pull CU Boulder Today space news and arXiv astro-ph discoveries daily.
   - Inject CU context into LLM prompts and expand seed questions.

## Status
Accepted.
