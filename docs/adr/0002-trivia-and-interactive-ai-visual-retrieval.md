# ADR 0002: Dynamic Multi-Source Visual Retrieval for Trivia & Interactive AI

## Status
Accepted

## Context
AstroSage features an Interactive AI speech-to-speech companion and an Interactive Trivia experience for planetarium visitors.
Visual engagement is essential: when discussing or testing on an astronomical concept (e.g. MAVEN orbiting Mars, Fiske Planetarium's dome, Kepler's exoplanet transit observations, neutron stars, or Saturn's ring structure), users expect accurate, high-definition imagery.

Previously, `backend/visuals/library.py` only matched a hardcoded set of words, falling back to full-sentence text queries against NASA's API that frequently timed out or returned zero matches. Furthermore, the trivia subsystem did not query or transmit visuals, and the frontend defaulted to three static images.

## Decision
1. **Target-Aware Intent Extraction**:
   - Enhance `backend/visuals/relevance.py` to recognize a comprehensive catalog of celestial objects, spacecraft, space observatories, astrophysical phenomena, and CU Boulder astrophysics institutes (Fiske Planetarium, LASP, CASA, JILA, Sommers-Bausch Observatory).
   - In trivia mode, use both the question's `concept` identifier (e.g., `maven-mars-cu`, `fiske-planetarium`, `saturn-rings`, `stellar-fusion`) and its prompt to pinpoint the exact visual subject.

2. **Multi-Source Image Resolution**:
   - **Tier 1 (Curated Mission & Institutional Registry)**: Exact high-resolution imagery for specific institutions and missions (CU Boulder facilities, ISRO Chandrayaan, NASA flagships) to ensure 100% accuracy and instant response.
   - **Tier 2 (NASA Image Library API)**: High-resolution search using extracted celestial target terms, scored against NASA title, description, and keywords.
   - **Tier 3 (Wikimedia Commons API)**: Rich imagery for academic observatories, campus landmarks, and astronomical instruments.
   - **Tier 4 (Curated Offline Planetarium Fallbacks)**: Beautiful, high-resolution imagery for offline or disconnected kiosk operation.

3. **Trivia Integration**:
   - `backend/trivia/session.py` resolves visuals in parallel with Kokoro TTS audio generation, ensuring no latency penalty.
   - `frontend/src/trivia/TriviaView.jsx` renders dynamic visuals with image credit, observatory badge, and lightbox expansion.

## Consequences
- Every question in trivia and every celestial conversation in Interactive AI displays an authentic, closely-related astronomical visual.
- Fallbacks ensure resilience when offline or experiencing transient network latency.
