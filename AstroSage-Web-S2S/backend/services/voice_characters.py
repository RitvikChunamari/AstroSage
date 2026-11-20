"""Registry of AstroSage voice personas (Soprano Live & 1.7B-VoiceDesign archetypes)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


VOICE_CHARACTERS: Dict[str, Dict[str, str]] = {
    "astrosage": {
        "id": "astrosage",
        "name": "AstroSage Live",
        "subtitle": "Warm Live Conversational Guide",
        "inspiration": "AstroSage Live",
        "engine": "kokoro",
        "anchor_text": "",
        "voice_design_instruct": "",
        "sample_text": "Hi, I am Astro Sage.",
        "persona_prompt": "",
    },
    "astrosage_classic": {
        "id": "astrosage_classic",
        "name": "AstroSage Classic",
        "subtitle": "Warm Classic Narrator",
        "inspiration": "AstroSage Classic",
        "engine": "kokoro",
        "anchor_text": "",
        "voice_design_instruct": "",
        "sample_text": "Hi, I am Astro Sage.",
        "persona_prompt": "",
    },
    "experienced_astrophysicist": {
        "id": "experienced_astrophysicist",
        "name": "Experienced Astrophysicist",
        "subtitle": "Thoughtful Documentary Narrator",
        "inspiration": "Experienced Astrophysicist",
        "engine": "chatterbox",
        "voice_design_instruct": "",
        "anchor_text": (
            "Well, that's the kind of situation we are actually in. The amount of weapons that "
            "are available, the United States and the Soviet Union, are so bloated, so grossly in "
            "excess of what's needed to dissuade the other, that if it weren't so tragic, it would be laughable."
        ),
        "sample_text": "Hi, I am Astro Sage.",
        "persona_prompt": (
            "- Speak with a calm, clear, grounded tone and unhurried authority."
        ),
    },
    "cosmic_expert": {
        "id": "cosmic_expert",
        "name": "Cosmic Expert",
        "subtitle": "Energetic Science Communicator",
        "inspiration": "Cosmic Expert",
        "engine": "chatterbox",
        "voice_design_instruct": "",
        "anchor_text": (
            "I can answer this as a physicist. We are warm-blooded creatures, which means my skin "
            "temperature is nearly 100 degrees Fahrenheit, and the room I'm in is not. The room "
            "I'm in is 70 degrees Fahrenheit."
        ),
        "sample_text": "Hi, I am Astro Sage.",
        "persona_prompt": (
            "- Speak like a clear, direct, friendly science communicator using everyday comparisons."
        ),
    },
}

_CHARACTER_ALIASES = {
    "experienced": "experienced_astrophysicist",
    "astrophysicist": "experienced_astrophysicist",
    "expeirenced_astrophysicist": "experienced_astrophysicist",
    "expeirenced_astrophysisst": "experienced_astrophysicist",
    "experienced_astrophysisst": "experienced_astrophysicist",
    "cosmic": "cosmic_expert",
    "expert": "cosmic_expert",
    "cosmic_expert": "cosmic_expert",
    "default": "astrosage",
    "live": "astrosage",
    "soprano": "astrosage",
    "classic": "astrosage_classic",
    "kokoro": "astrosage_classic",
    "original": "astrosage_classic",
    "previous": "astrosage_classic",
}


def normalize_character_id(character_id: Optional[str]) -> str:
    """Resolve user-provided or alias voice character identifier cleanly."""
    raw = str(character_id or "").strip().lower().replace("-", "_").replace(" ", "_")
    if not raw:
        return "astrosage"
    mapped = _CHARACTER_ALIASES.get(raw, raw)
    return mapped if mapped in VOICE_CHARACTERS else "astrosage"


def get_voice_character(character_id: Optional[str]) -> Dict[str, str]:
    """Return full character definition for normalized character ID."""
    cid = normalize_character_id(character_id)
    return dict(VOICE_CHARACTERS[cid])


def list_voice_characters() -> List[Dict[str, str]]:
    """Return ordered list of selectable AstroSage voice character descriptors for the UI."""
    order = ("experienced_astrophysicist", "cosmic_expert", "astrosage", "astrosage_classic")
    return [
        {
            "id": VOICE_CHARACTERS[cid]["id"],
            "name": VOICE_CHARACTERS[cid]["name"],
            "subtitle": VOICE_CHARACTERS[cid]["subtitle"],
            "inspiration": VOICE_CHARACTERS[cid]["inspiration"],
            "engine": VOICE_CHARACTERS[cid]["engine"],
            "sample_text": VOICE_CHARACTERS[cid]["sample_text"],
        }
        for cid in order
    ]


def resolve_character_anchor(
    character_id: Optional[str],
    characters_dir: Optional[Path] = None,
) -> Optional[Dict[str, str]]:
    """Resolve VoiceDesign WAV reference file and transcript for ICL cloning."""
    cid = normalize_character_id(character_id)
    root = (
        Path(characters_dir)
        if characters_dir is not None
        else (Path(__file__).resolve().parent.parent / "voices" / "characters")
    )
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        return None
    try:
        manifest: Dict[str, Any] = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    entries = manifest.get("characters") or {}
    entry = entries.get(cid)
    if not isinstance(entry, dict):
        return None
    wav_file = entry.get("file")
    if not wav_file:
        return None
    wav_path = root / wav_file
    if not wav_path.is_file():
        return None
    return {
        "character_id": cid,
        "ref_audio": str(wav_path),
        "ref_text": str(entry.get("text") or VOICE_CHARACTERS[cid]["anchor_text"]),
        "sample_rate": int(entry.get("sample_rate") or 24000),
    }
