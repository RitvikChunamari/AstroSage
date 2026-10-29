# AstroSage Glossary

This glossary defines standard domain terms used across AstroSage engineering, trivia, and AI systems.

## Domain Terms

- **TriviaSession**: The stateful, server-authoritative WebSocket session managing question delivery, 10-second countdown timing, answer evaluation, and score persistence.
- **Round**: A structured set of 6 consecutive trivia questions. Each round concludes with a round summary screen showing accuracy and points earned before advancing to the next round.
- **CU Astrophysics**: Questions dedicated to astronomical discoveries, instruments, and missions created or led by the University of Colorado Boulder (e.g., Fiske Planetarium, LASP, CASA, JILA, MAVEN, Kepler operations, and the Cosmic Origins Spectrograph). Guaranteed to appear once per 6-question round.
- **Difficulty Tier**:
  - `easy` (**Stargazer**): Solar System, planetary wonders, moon missions, observational astronomy.
  - `medium` (**Astronomer**): Stellar evolution, planetary nebulae, exoplanets, space observatories.
  - `hard` (**Astrophysicist**): General relativity, black holes, gravitational lensing, cosmic inflation, deep cosmology.
  - `all` (**All Levels**): A curated mix across all tiers.
- **Answering Window**: A strict 10-second interactive answering period initiated only after audio narration of the question finishes.
- **Streak Multiplier**: Score bonus applied to consecutive correct answers (1.25× for streaks >= 3; 1.5× for streaks >= 5).
- **ObservatoryVisual**: Dynamic visual telemetry pulled from NASA, Wikimedia, or reviewed mission archives depicting the celestial body, observatory, spacecraft, or phenomenon currently under discussion or tested in trivia.
