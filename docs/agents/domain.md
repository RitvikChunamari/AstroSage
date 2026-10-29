# Domain Docs

How the engineering skills should consume this repo's domain documentation when exploring the codebase.

## Before exploring, read these

- **`GLOSSARY.md`** at the repo root
- **`docs/adr/`**: read ADRs that touch the area you're about to work in

If any of these files don't exist, proceed silently. The `/domain-modeling` skill creates them lazily when terms or decisions actually get resolved.

## File structure

Single-context repo:

```
/
├── GLOSSARY.md
├── docs/adr/
│   └── 0001-trivia-rounds-and-cu-astrophysics.md
├── docs/agents/
│   ├── issue-tracker.md
│   ├── triage-labels.md
│   └── domain.md
└── AstroSage-Web-S2S/
```

## Use the glossary's vocabulary

When naming domain concepts, use the terms defined in `GLOSSARY.md` (e.g. TriviaSession, QuestionBank, Round, StreakMultiplier, CU Astrophysics).
