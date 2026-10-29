# ADR 0003: Centered Trivia Layout, Unified Telemetry HUD & Accessibility Polish

## Status
Accepted

## Context
Initial trivia iterations placed a dynamic visual in a sidebar to the left of the question. Feedback indicated that for an interactive trivia game at an exhibit or kiosk:
1. The sidebar image competed with the question text and forced multiple-choice options into a narrower, harder-to-read right column.
2. Visitors require larger, highly legible typography that is readable from several feet away.
3. Kiosk visitors benefit from having score, round progress, and streak telemetry clearly anchored in a single cohesive view above the question.
4. Interactive AI remains the dedicated visual observatory exploration mode, where full-screen NASA imagery and telescope observations are primary.

## Decision
1. **Remove Trivia Art**: Remove the visual image box from the trivia game while leaving the visual telemetry system fully operational for Interactive AI (`ObservatoryViewport`).
2. **Single Centered Column**: Center the trivia layout on screen (`max-width: 880px`, `margin: 0 auto`), creating generous breathing room and focus on the question.
3. **Unified Horizontal HUD**: Place an integrated telemetry bar directly above the question featuring:
   - Round progression (`Round {N} · Q{M} of 6`) and 6 high-visibility status pips.
   - Category and CU Boulder indicator badge.
   - Live total score and streak multiplier badge.
   - Session accuracy and reset control.
4. **Accessibility & Sizing Upgrades**:
   - Question prompt scaled to `clamp(30px, 3.5vw, 42px)` with `1.3` line-height.
   - Multiple-choice buttons scaled to `min-height: 72px`, `font-size: 19px`, `36px` option badges.
   - High-contrast color palette meeting WCAG AAA for large text and WCAG AA for body copy.
   - Prominent focus rings and keyboard accelerators `[1]–[4]` and `[Enter]`.

## Consequences
- Clean, focused, and distraction-free kiosk trivia gameplay.
- Vastly superior legibility and ergonomic tap targets for visitors of all ages.
- Clean separation: Trivia is focused on knowledge challenge and scoring; Interactive AI is focused on visual observatory dialogue.
