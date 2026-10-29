# ADR 0001: 6-Question Rounds, 10-Second Countdown, and CU Astrophysics Integration

## Status
Accepted

## Context
Visitors and exhibit operators need a structured, energetic trivia pace:
1. 15 seconds per question felt too prolonged for fast-paced planetarium kiosk play; 10 seconds creates the right urgency.
2. An unbounded stream of questions lacked milestone satisfaction. Structuring play into 6-question rounds provides natural pauses, round summaries, and accomplishment checkpoints while still allowing infinite rounds.
3. As an exhibit at or affiliated with the University of Colorado Boulder, highlighting CU Boulder's profound contributions to planetary science and astrophysics (LASP, Fiske Planetarium, CASA, JILA, MAVEN, Kepler) provides unique local relevance.

## Decision
1. **10-Second Timer**: Set the server-authoritative and client countdown timer to 10 seconds.
2. **6 Questions Per Round**: Each round consists of 6 questions with step progress tracking (`Question X of 6`) and a milestone summary screen upon completing question 6.
3. **Guaranteed CU Astrophysics Question**: Every 6-question round guarantees exactly 1 question sourced from the CU Astrophysics bank across the active difficulty level.

## Consequences
- Faster tempo and greater engagement.
- Clean round breakdown with cumulative score persistence.
- Curated CU Boulder astrophysics content highlighted reliably in every round.
