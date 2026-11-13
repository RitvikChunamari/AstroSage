# Trivia Difficulty Calibration & Scoring Alignment Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Align AstroSage's trivia difficulty tiers (`easy`, `medium`, `hard`, `expert`, `all`) across backend scoring, seeded question calibration, session isolation, offline visuals, and frontend UI/UX while keeping age calibrations strictly hidden from the UI.

**Architecture:** Reconcile `TriviaBank` scoring (`400` base pts for `expert`), LLM question-generation instructions, `seeds.py` audience-calibrated pools across all 4 cosmic modes and CU Boulder questions, and strict `TriviaSession` tier isolation in Python; fix `useTrivia.js` tier notices/fallbacks, `TriviaView.jsx` default selection, and `trivia.css` 5-card symmetric grid + Day/Night contrast in React/CSS. Synchronize built artifacts to both `desktop/runtime/` and `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`.

**Tech Stack:** Python 3.14, FastAPI, SQLite3 (`unittest`), React 18, Vite, CSS (`Archivo` Swiss editorial tokens), Playwright.

**Spec:** [PROJECT_MEMORY.md](../../../PROJECT_MEMORY.md) ("Calibrated Difficulty Tiers" & "Trivia Clean Card Unmounting & Visual Questions")

## Global Constraints

- Exactly five challenge choices in trivia: `easy` (`Stargazer`, `100` base pts), `medium` (`Astronomer`, `150` base pts), `hard` (`Astrophysicist`, `250` base pts), `expert` (`Cosmic Scholar`, `400` base pts), and `all` (`All Levels`, dynamic curated mix).
- Backend question calibration targets: `easy` for young learners (`5+` with visual observation questions and simple vocabulary), `medium` for teens (`13+`), `hard` for advanced high-school/honors students (`17+`), and `expert` for astrophysics undergrad/grad/PhD students.
- Strict UI privacy rule: age numbers (`5+`, `13+`, `17+`, `undergrad`, `grad`, `PhD`) MUST NEVER appear in any rendered frontend component, attribute (`aria-label`, `title`), tooltip, CSS, or client-facing notice.
- Strict `100vh` viewport containment on desktop (`height: 100vh; max-height: 100vh; overflow: hidden`) across all trivia screens, Day & Night themes, zero console errors.
- Offline capability preserved: zero paid/hosted APIs; visual `easy` questions use verified local `/images/...` assets inside `frontend/public/images/`.

## Review Focus

- **Ruling (Expanded Scope from User Feedback):** Re-work and re-calibrate all four question bands in `seeds.py` (not just edge removals) so `easy` genuinely fits ages 5+, `medium` fits ages 13+, `hard` fits ages 17+, and `expert` fits undergrad/grad/PhD astrophysics, and update `TriviaBank.add(sync_curated=True)` in `bank.py` so existing `trivia.sqlite3` files update reworked curated questions instead of retaining stale hard wording or broken image URLs. Why: existing `easy` and `medium` questions contained college/grad-level cosmology and existing SQLite databases only synced `difficulty`/`mode` on conflict. Cost if wrong: pre-existing desktop installs keep miscalibrated questions.
- **Bug 1 (`expert` under-scoring):** Answering an `expert` (`Cosmic Scholar`) question in `TriviaBank.record()` (`bank.py:713-714`) currently awards `150` base pts instead of `400` pts; pinned by `test_expert_tier_awards_400_base_points` in Task 1.
- **Bug 2 (Empty / downgraded `(mode, difficulty)` rounds):** Selecting `Our Solar System + Cosmic Scholar` currently finds `0` `expert` questions and silently downgrades to `difficulty='all'` in `TriviaSession.next()` (`session.py:130`); pinned by `test_all_tiers_and_modes_stay_isolated_and_stocked` in Task 1.
- **Bug 3 (`easy-vis-sun` Earth photo & misleveled `5+` questions):** `easy-vis-sun` (`seeds.py:212`) reuses Earth Blue Marble URL `ARC-1972-AS17-148-22727~medium.jpg` and cosmology jargon (`Olbers' Paradox`, `particle horizon`) sits in `easy`; pinned by `test_easy_visual_questions_are_age_appropriate_and_unique_images` in Task 2.
- **Bug 4 (`Cosmic Scholar` UI mislabeling & orphan 5th grid card):** `useTrivia.js:118,262` displays `"All Levels"` when `expert` is selected, `TriviaView.jsx:174` defaults fallback to `Cosmic Scholar`, and `trivia.css:659` renders `repeat(4, 1fr)` causing an orphan row; pinned by frontend unit test + Playwright DOM assertions in Task 3 and Task 4.
- **Bug 5 (Age leakage into DOM/UI):** Any calibration wording (`5+`, `13+`, `17+`, `PhD`, `undergrad`) accidentally exposed in JSX, `aria-label`, `title`, or websocket notices; pinned by `test_no_age_labels_in_trivia_ui_sources` in Task 3 and Playwright inspection in Task 4.

---

### Task 1: Fix `expert` Scoring, Session Tier Isolation & Cross-Mode `expert` Question Bank

**Files:**
- Modify: `AstroSage-Web-S2S/backend/trivia/bank.py:710-792`
- Modify: `AstroSage-Web-S2S/backend/trivia/session.py:124-137`
- Modify: `AstroSage-Web-S2S/backend/trivia/seeds.py:216-258`
- Test: `AstroSage-Web-S2S/backend/tests/test_trivia.py`

**Interfaces:**
- Consumes: `TriviaBank.all()`, `question_matches_mode(q, mode)`, `get_modes_for_question(category, concept_id)`.
- Produces: `TriviaBank.record(session, q, correct, time_left=0.0)` awarding `400` base pts for `difficulty == 'expert'`; `TriviaSession.next()` preserving strict `difficulty` isolation when `difficulty != 'all'`; >= `18` `expert` questions spanning all 4 modes + >= `2` CU Boulder `expert` questions.

- [ ] **Step 1: Write the failing backend tests for `expert` scoring, coverage, and tier isolation**

Add test methods in `AstroSage-Web-S2S/backend/tests/test_trivia.py`:

```python
    def test_expert_tier_awards_400_base_points(self):
        q = self.bank.take('expert-score-user', difficulty='expert')
        self.assertIsNotNone(q)
        self.assertEqual(q['difficulty'], 'expert')
        res = self.bank.record('expert-score-user', q, True, time_left=0.0)
        self.assertEqual(res['base_points'], 400)
        self.assertEqual(res['points'], 400)

    def test_all_tiers_and_modes_have_depth_and_no_silent_downgrade(self):
        from trivia.bank import question_matches_mode
        for diff in ('easy', 'medium', 'hard', 'expert'):
            diff_qs = [q for q in self.bank.all() if q.get('difficulty') == diff]
            self.assertGreaterEqual(len(diff_qs), 18, f"Expected >= 18 questions for tier {diff}")
            cu_cnt = sum(1 for q in diff_qs if self.bank.is_cu_question(q))
            self.assertGreaterEqual(cu_cnt, 2, f"Expected >= 2 CU questions for tier {diff}")
            for mode in ('everything', 'solar-system', 'galaxy', 'universe'):
                mode_qs = [q for q in diff_qs if question_matches_mode(q, mode)]
                self.assertGreaterEqual(len(mode_qs), 4, f"Expected >= 4 {diff} questions in mode {mode}")

    async def test_session_never_silently_downgrades_chosen_difficulty(self):
        # Exhaust all expert solar-system questions first
        ws = FakeSocket()
        s = TriviaSession(ws, self.bank, FakeTTS(), lambda *args: None, None, SimpleNamespace(items=[]), 'strict-tier-user', mode='solar-system', answer_seconds=.12)
        s.difficulty = 'expert'
        while self.bank.take('strict-tier-user', difficulty='expert', mode='solar-system') is not None:
            pass
        s.phase = 'idle'
        await s.next(allow_recycle=False)
        self.assertEqual(s.phase, 'empty')
        await s.cancel_tasks()
```

- [ ] **Step 2: Run targeted tests to verify they fail**

Run: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests.test_trivia.BankTests.test_expert_tier_awards_400_base_points tests.test_trivia.BankTests.test_all_tiers_and_modes_have_depth_and_no_silent_downgrade tests.test_trivia.SessionTests.test_session_never_silently_downgrades_chosen_difficulty -v`
Expected: FAIL (`base_points` == `150 != 400`, `expert` counts `6 < 18` / `solar-system == 0`, `s.phase == 'answering' != 'empty'`).

- [ ] **Step 3: Fix `TriviaBank.record()` base map and LLM generator prompt in `AstroSage-Web-S2S/backend/trivia/bank.py`**

- Update `base_map` at `bank.py:713` to `{'easy': 100, 'medium': 150, 'hard': 250, 'expert': 400}`.
- Update `instructions` string in `TriviaBank.generate()` (`bank.py:772`) to include `"expert"` (`undergraduate/graduate/PhD astrophysics and quantitative cosmology`) alongside `"easy"`, `"medium"`, and `"hard"`.

- [ ] **Step 4: Enforce strict difficulty isolation in `TriviaSession.next()` (`AstroSage-Web-S2S/backend/trivia/session.py:128-137`)**

- Guard line `129-130` fallback so `self.bank.take(self.session, difficulty='all', mode=self.mode)` ONLY executes when `self.difficulty == 'all'`; when a specific tier (`easy`, `medium`, `hard`, `expert`) is exhausted cleanly without `allow_recycle=True`, transition directly to `self.phase = 'empty'` and send the level-explored notice rather than serving lower/wrong tier questions.
- Verify `parse_difficulty()` (`bank.py:174-209`) also handles `"cosmic scholar"` (`scholar`) cleanly without colliding with `"galaxy"`/`"universe"` mode regexes.

- [ ] **Step 5: Expand `expert` (`Cosmic Scholar`) questions across all 4 modes and CU Boulder in `AstroSage-Web-S2S/backend/trivia/seeds.py`**

Add >= 12 original graduate/undergrad/PhD-level `'expert'` questions covering:
- **Solar System (`solar-system`, >= 4)**: Roche limit rigidity/fluid scaling $d \approx 2.44 R_M (\rho_M/\rho_m)^{1/3}$, Laplace mean-motion orbital resonance (Io–Europa–Ganymede `1:2:4`), Parker spiral interplanetary magnetic field geometry, Poynting-Robertson radiation drag.
- **Universe / Cosmology (`universe`, >= 3 more alongside `expert-friedmann-accel`)**: Sachs-Wolfe gravitational potential redshift on CMB large scales, Sunyaev-Zel'dovich inverse Compton distortion in galaxy clusters, cosmic neutrino freeze-out temperature ratio $(4/11)^{1/3} T_\gamma$.
- **Galaxy / Astrophysics (`galaxy`, >= 3)**: Eddington luminosity limit $L_{\text{Edd}} = 4\pi G M m_p c / \sigma_T$, virial theorem in collisionless stellar systems, Bondi-Hoyle accretion scaling.
- **CU Astrophysics (`CU Astrophysics`, >= 2 mapped cleanly across modes via `get_mode_for_question`)**: Jun Ye / JILA 3D strontium optical lattice magic-wavelength suppression & $10^{-19}$ gravitational redshift millimeter test (`galaxy`), CU/JILA BEC critical phase-space density $n \lambda_{dB}^3 \approx 2.612$ (`galaxy`), and CU/Jack Burns lunar farside EDGES/NESS global 21-cm absorption trough vs cosmic dawn astrophysics (`universe`) + LASP Cassini UVIS stellar occultation optical depth profiling (`solar-system`).

- [ ] **Step 6: Run Task 1 tests to verify they pass**

Run: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests.test_trivia tests.test_cu_knowledge -v`
Expected: PASS (all `BankTests`, `SessionTests`, and `TestCUKnowledge` cases pass).

---

### Task 2: Re-Calibrate `easy`/`medium`/`hard` Audience Depth & Fix `easy` Visual Assets

**Files:**
- Modify/Add Asset: `AstroSage-Web-S2S/frontend/public/images/astronomy/` (local verified NASA Sun image `sun-sdo.jpg` + verified offline images for Saturn/Jupiter/Mars/Earth if missing locally)
- Modify: `AstroSage-Web-S2S/frontend/public/ASSET-CREDITS.md`
- Modify: `AstroSage-Web-S2S/backend/visuals/library.py` (`CELESTIAL_CATALOG["sun"]` and planet URLs matching bundled files)
- Modify: `AstroSage-Web-S2S/backend/trivia/seeds.py`
- Test: `AstroSage-Web-S2S/backend/tests/test_domain_and_visual_fixes.py` and `AstroSage-Web-S2S/backend/tests/test_trivia_visuals.py`

**Interfaces:**
- Consumes: Local image assets in `frontend/public/images/` and `resolve_space_visual` from `visuals/library.py`.
- Produces: Distinct, age-accurate `easy` (5+, visual & plain language), `medium` (13+), and `hard` (17+) distributions in `ROWS`; zero shared/mislabeled `visual_url` across `easy-vis-*` questions; offline `/images/...` URLs for all bundled `easy` visual questions.

- [ ] **Step 1: Write failing tests checking `easy` visual uniqueness, local offline assets, and age calibration**

Add assertions to `AstroSage-Web-S2S/backend/tests/test_domain_and_visual_fixes.py`:

```python
    def test_easy_visual_questions_are_age_appropriate_and_unique_images(self):
        qs = questions()
        easy_vis = [q for q in qs if q.get("difficulty") == "easy" and q.get("visual_url")]
        self.assertGreaterEqual(len(easy_vis), 8)
        urls_by_concept = {q["concept"]: q["visual_url"] for q in easy_vis}
        # Earth and Sun MUST NEVER share the same image URL
        self.assertNotEqual(urls_by_concept.get("easy-vis-sun"), urls_by_concept.get("easy-vis-earth"))
        # Visual easy prompts must use local offline paths (under /images/)
        for cid, url in urls_by_concept.items():
            self.assertTrue(url.startswith("/images/"), f"{cid} visual must be local offline path, got {url}")

        # Advanced cosmology/technical terms must not appear in easy (5+) tier
        jargon = ("olbers", "particle horizon", "relic", "barred spiral", "rotates tilted", "supergiant")
        easy_texts = [f"{q['question']}".lower() for q in qs if q.get("difficulty") == "easy"]
        for term in jargon:
            self.assertFalse(any(term in t for t in easy_texts), f"Jargon '{term}' found in easy tier")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests.test_domain_and_visual_fixes -v`
Expected: FAIL (`urls_by_concept["easy-vis-sun"] == urls_by_concept["easy-vis-earth"]`, remote `https://images-assets.nasa.gov/...` URLs fail local `/images/` check, and jargon `'olbers'` / `'particle horizon'` found in `easy`).

- [ ] **Step 3: Bundle verified local planet/Sun images (if not yet present in `public/images/`) and update `ASSET-CREDITS.md` + `CELESTIAL_CATALOG["sun"]`**

- Download verified public-domain NASA SDO Sun photo (`sun-sdo.jpg`) and local copies for Saturn (`saturn.jpg`), Jupiter (`jupiter.jpg`), Mars globe (`mars-globe.jpg`), and Blue Marble Earth (`earth-blue-marble.jpg`) into `frontend/public/images/astronomy/`, visually inspect each image using `read_file`, and log provenance in `frontend/public/ASSET-CREDITS.md`.
- Add `"sun"` entry in `CELESTIAL_CATALOG` (`library.py`) pointing to `/images/astronomy/sun-sdo.jpg`, and point `"earth"`, `"saturn"`, `"mars"`, `"jupiter"` in `CELESTIAL_CATALOG` to the verified local assets.

- [ ] **Step 4: Re-calibrate `ROWS` in `AstroSage-Web-S2S/backend/trivia/seeds.py`**

- Move misleveled `easy` seeds (`olbers-paradox-resolution`, `cosmic-horizon-limit`, `cosmic-microwave-discovery`, `cosmic-web-structure`, `cosmic-voids-scale`, `milky-way-barred-spiral`, `hot-jupiter-orbit`, `betelgeuse-supergiant-fate`, `pulsar-lighthouse-effect`, `sommers-bausch-telescopes-campus`, `casa-fiske-astronomy-outreach`, `jupiter-great-red-spot-age`) from `'easy'` to `'medium'` or `'hard'` matching 13+ / 17+ depth.
- Move straightforward high-school-level `'hard'` questions (`great-red-spot`, `solar-core-temp`, `white-dwarf`) to `'medium'` so `'hard'` cleanly represents `17+` honors/AP astrophysics.
- Point `easy-vis-saturn`, `easy-vis-moon`, `easy-vis-sun`, `easy-vis-mars`, `easy-vis-earth`, `easy-vis-jupiter` to their distinct local `/images/...` paths (using `sun-sdo.jpg` for `easy-vis-sun`!).
- Add 6+ kid-friendly (`5+`) visual/concrete `'easy'` questions spanning `galaxy` (spiral arms, Milky Way stars, bright Orion Nebula), `universe` (expanding balloon / big beginning of space, glowing deep-field galaxies `/images/deepdive/webb-deep-field-smacs.jpg`), and `CU Astrophysics` (Fiske dome stars, astronaut photos) so every mode keeps >= 10 playful, age-5+ `'easy'` questions!

- [ ] **Step 5: Verify visual resolution and tests pass**

Run: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest tests.test_domain_and_visual_fixes tests.test_trivia_visuals tests.test_trivia -v`
Expected: PASS (all visual checks, age calibration checks, and CU attribution checks pass).

---

### Task 3: Fix Frontend Challenge Labels, Default Fallback, 5-Card Grid & Age-Hiding Guard

**Files:**
- Modify: `AstroSage-Web-S2S/frontend/src/trivia/useTrivia.js:111-128,257-264,411-420`
- Modify: `AstroSage-Web-S2S/frontend/src/trivia/TriviaView.jsx:42-86,174`
- Modify: `AstroSage-Web-S2S/frontend/src/trivia/trivia.css:658-735,1435-1440,1867-1880`
- Test: `AstroSage-Web-S2S/frontend/tests/triviaDifficulty.test.mjs`

**Interfaces:**
- Consumes: Backend WebSocket `difficulty_selected`, `difficulty_changed`, `setup`, `question` events (`difficulty` in `'easy'|'medium'|'hard'|'expert'|'all'`).
- Produces: Pure exported `DIFFICULTY_OPTIONS`, `getDifficultyOption(id)`, and `formatDifficultyLabel(id)` shared by `useTrivia.js` and `TriviaView.jsx` with zero age strings (`5+`, `13+`, `17+`, `undergrad`, `grad`, `PhD`).

- [ ] **Step 1: Write failing frontend node tests for difficulty labels, fallback, and UI age-hiding**

Create `AstroSage-Web-S2S/frontend/tests/triviaDifficulty.test.mjs`:

```javascript
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { DIFFICULTY_OPTIONS, formatDifficultyLabel, getDifficultyOption } from '../src/trivia/difficultyMeta.js';

test('all 5 difficulty tiers resolve exact titles and points', () => {
  assert.equal(DIFFICULTY_OPTIONS.length, 5);
  assert.equal(formatDifficultyLabel('easy'), 'Stargazer');
  assert.equal(formatDifficultyLabel('medium'), 'Astronomer');
  assert.equal(formatDifficultyLabel('hard'), 'Astrophysicist');
  assert.equal(formatDifficultyLabel('expert'), 'Cosmic Scholar');
  assert.equal(formatDifficultyLabel('all'), 'All Levels');
  assert.equal(getDifficultyOption(undefined).id, 'all');
  assert.equal(getDifficultyOption('expert').pointsLabel, '400 pts');
});

test('frontend trivia UI never exposes backend age calibration labels', () => {
  const uiFiles = ['TriviaView.jsx', 'useTrivia.js', 'difficultyMeta.js'];
  const forbidden = /\b(5\+|13\+|17\+|undergrad|grad students|phd|years old)\b/i;
  for (const name of uiFiles) {
    const content = fs.readFileSync(path.resolve('src/trivia', name), 'utf8');
    assert.equal(forbidden.test(content), false, `${name} must never expose age labels`);
  }
});
```

- [ ] **Step 2: Run frontend tests to verify failure**

Run: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs`
Expected: FAIL (`Cannot find module '../src/trivia/difficultyMeta.js'`).

- [ ] **Step 3: Extract `AstroSage-Web-S2S/frontend/src/trivia/difficultyMeta.js` and wire into `useTrivia.js` + `TriviaView.jsx`**

- Define `DIFFICULTY_OPTIONS`, `formatDifficultyLabel(id)`, and `getDifficultyOption(id)` in `difficultyMeta.js` (defaulting unknown/unset to `all` / `'All Levels'`).
- In `useTrivia.js`: replace both hardcoded ternary strings at lines `118` and `262` with `formatDifficultyLabel(difficulty)` / `formatDifficultyLabel(data.difficulty)`; guard setup `[1-5]` key fallback (`if (e.defaultPrevented) return;`) using `['easy', 'medium', 'hard', 'expert', 'all']`.
- In `TriviaView.jsx`: remove dead `DIFFICULTIES` array (lines `42-48`), import `DIFFICULTY_OPTIONS` & `getDifficultyOption`, and fix line `174` to `getDifficultyOption(game.difficulty || 'all')`.

- [ ] **Step 4: Fix 5-column symmetric setup grid and Day/Night `diff-expert` badge contrast in `trivia.css`**

- Update `.difficulty-grid` (`trivia.css:659-663`) to `grid-template-columns: repeat(5, minmax(0, 1fr))` on desktop so all 5 cards fit on one clean Swiss editorial row inside `100vh`; keep `repeat(2, 1fr)` (or 2+3 span) cleanly below `@media (max-width: 900px)`.
- Add accessible Day-mode contrast styling (`#6b21a8` text on `rgba(107, 33, 168, 0.08)` with `rgba(107, 33, 168, 0.3)` border) and Night-mode override (`:root[data-theme=night] .diff-badge.diff-expert`) preserving high readability in both themes.

- [ ] **Step 5: Run frontend unit tests & Vite build to verify pass**

Run: `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs && npm run build`
Expected: PASS (`tests/triviaDifficulty.test.mjs` + existing `.mjs` suites pass, Vite build completes cleanly).

---

### Task 4: Full Verification, Runtime Bundle Sync & Live Playwright Visual Audit

**Files:**
- Sync targets: `AstroSage-Web-S2S/desktop/runtime/` and `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`
- Memory update: `PROJECT_MEMORY.md`

**Interfaces:**
- Consumes: Completed code and built `frontend/dist/` from Tasks 1–3.
- Produces: Passing full test suites, zero-diff synced desktop/App bundles, live screenshot/DOM verification across desktop (`1440x900`) & mobile (`390x844`), Day & Night themes.

- [ ] **Step 1: Run the complete backend test suite**

Run: `cd AstroSage-Web-S2S/backend && ./venv/bin/python3 -m unittest discover -s tests -p "test_*.py" -v`
Expected: PASS (`0` failures, `0` errors).

- [ ] **Step 2: Run frontend tests, Vite build, and sync both runtimes**

Run `cd AstroSage-Web-S2S/frontend && node --test tests/*.mjs && npm run build`, then `rsync -a --delete` backend & `frontend/dist` to `AstroSage-Web-S2S/desktop/runtime/` and `/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/`, and assert `diff -rq` reports zero differences.

- [ ] **Step 3: Verify rendered UI and live WebSocket behavior with Playwright**

Start the bundled runtime server on a scratch port and verify via Playwright:
1. Trivia setup screen shows all 5 cards in 1 clean desktop row within `100vh` (zero vertical scrollbar, Day & Night readable badges), zero age labels (`5+`, `13+`, `17+`, `PhD`) anywhere in DOM text.
2. Selecting **Cosmic Scholar (`expert`)** displays `"Starting Cosmic Scholar…"` / `"Cosmic Scholar"`, serves an `expert` question across any chosen mode (`Our Solar System`, `Our Galaxy`, `Universe & Multiverse`, `Everything Under the Sun`), and awards `400` base pts + speed bonus on a correct answer.
3. Playing **Stargazer (`easy`)** `easy-vis-sun` displays the authentic Sun image (`/images/astronomy/sun-sdo.jpg`), NOT Earth Blue Marble.
4. Mobile `390x844` has zero horizontal overflow (`scrollWidth <= innerWidth`), `0` console errors.
5. Kill the test server cleanly and record verification outcomes in `PROJECT_MEMORY.md`.

---

## Self-Review

1. **Spec coverage:** Covers every tier (`Stargazer`/`100`, `Astronomer`/`150`, `Astrophysicist`/`250`, `Cosmic Scholar`/`400`, `All Levels`), backend-only age calibrations (`5+`, `13+`, `17+`, undergrad/grad/PhD), `easy` visual questions, strict age-hiding on UI, and runtime sync.
2. **Step scan:** Every step specifies an exact file path, line range, test assertion, or shell command and expected result with zero placeholders (`TBD`, `handle edge cases`).
3. **Type consistency:** Difficulty keys (`'easy'`, `'medium'`, `'hard'`, `'expert'`, `'all'`), base points (`100`, `150`, `250`, `400`), and shared helper names (`DIFFICULTY_OPTIONS`, `formatDifficultyLabel`, `getDifficultyOption`) match across backend, frontend, CSS, and tests.
4. **Review Focus:** All 5 failure modes (`expert` 150-pt bug, silent `difficulty='all'` downgrade / empty Solar System `expert` pool, `easy-vis-sun` Earth photo + misleveled jargon, `useTrivia.js`/`TriviaView.jsx`/`trivia.css` mismatches, and age leakage) are explicitly covered by named unit tests and Playwright assertions.
5. **Proportion:** Concise task and interface specifications; avoids dumping full CSS sheets or question lists inline while giving unambiguous targets.
