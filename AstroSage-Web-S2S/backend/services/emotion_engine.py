"""Open-source emotional voice & docent prosody engine for AstroSage.

Pairs lightweight lexical/contextual emotion detection with real-time
hexgrad/Kokoro-82M multi-speaker style-vector blending and speaking-rate
adaptation, so AstroSage sounds warm, curious, excited, dramatic, or
awestruck rather than monotone.
"""
from __future__ import annotations

import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

# Each profile scraps neutral af_heart in favor of expressive character Kokoro-82M voices
# (af_bella, af_sky, af_nova, bf_emma, af_nicole, af_sarah, bm_fable, bm_george),
# pairs with Qwen3-TTS CustomVoice speakers & acting instructions, and adds real acoustic DSP prosody.
EMOTION_PROFILES: Dict[str, Dict[str, Any]] = {
    "warm_guide": {
        "id": "warm_guide",
        "label": "Warm Docent",
        "badge": "Warm Guide",
        "color": "#E03C31",
        "speed": 1.04,
        "pitch_semitones": 0.4,
        "brightness_db": 1.2,
        "bass_db": 0.5,
        "breathiness": 0.0,
        "rising_tail": False,
        "preserve_exclamation": True,
        "qwen_speaker": "Vivian",
        "instruct": "Speak in a lively, warm, smiling, natural human planetarium guide voice with genuine personality.",
        "blend": [("af_bella", 0.60), ("bf_emma", 0.40)],
        "fallback_voice": "af_bella",
        "sample_text": "Hey, look right up there! Pull up any planet or nebula and let's explore what makes it tick.",
    },
    "happy": {
        "id": "happy",
        "label": "Happy & Joyful",
        "badge": "Happy",
        "color": "#10B981",
        "speed": 1.09,
        "pitch_semitones": 1.4,
        "brightness_db": 3.0,
        "bass_db": 0.0,
        "breathiness": 0.0,
        "rising_tail": False,
        "preserve_exclamation": True,
        "qwen_speaker": "Vivian",
        "instruct": "Speak in a very happy, bright, smiling, joyful human voice bursting with warm delight.",
        "blend": [("af_bella", 0.65), ("af_sky", 0.35)],
        "fallback_voice": "af_bella",
        "sample_text": "Oh, look at how bright those baby stars are shining together! Seriously, isn't that breathtaking?",
    },
    "excited": {
        "id": "excited",
        "label": "Excited & Thrilled",
        "badge": "Excited",
        "color": "#FF5A36",
        "speed": 1.12,
        "pitch_semitones": 2.0,
        "brightness_db": 3.8,
        "bass_db": 0.0,
        "breathiness": 0.0,
        "rising_tail": False,
        "preserve_exclamation": True,
        "qwen_speaker": "Vivian",
        "instruct": "Speak with thrilled high-energy excitement, upbeat punchiness, and amazed human enthusiasm!",
        "blend": [("af_sky", 0.60), ("af_bella", 0.40)],
        "fallback_voice": "af_sky",
        "sample_text": "Whoa, wait till you see this—that storm spins faster than a hurricane and it's wider than Earth!",
    },
    "sad": {
        "id": "sad",
        "label": "Sad & Poignant",
        "badge": "Sad",
        "color": "#6366F1",
        "speed": 0.86,
        "pitch_semitones": -1.7,
        "brightness_db": -3.5,
        "bass_db": 1.5,
        "breathiness": 0.008,
        "rising_tail": False,
        "preserve_exclamation": False,
        "qwen_speaker": "Serena",
        "instruct": "Speak in a soft, gentle, sorrowful, and deeply poignant sad human voice, slow and heavy-hearted.",
        "blend": [("bf_emma", 0.60), ("af_nicole", 0.40)],
        "fallback_voice": "bf_emma",
        "sample_text": "Someday, billions of years from now, even this warm star will run dry and fade into cold silence.",
    },
    "wonder": {
        "id": "wonder",
        "label": "Awestruck & Hushed",
        "badge": "Wonder",
        "color": "#F59E0B",
        "speed": 0.91,
        "pitch_semitones": 0.5,
        "brightness_db": 1.8,
        "bass_db": 0.0,
        "breathiness": 0.014,
        "rising_tail": False,
        "preserve_exclamation": True,
        "qwen_speaker": "Serena",
        "instruct": "Speak in a hushed, breathless, intimate awestruck whisper filled with deep human wonder.",
        "blend": [("af_nicole", 0.70), ("af_sky", 0.30)],
        "fallback_voice": "af_nicole",
        "sample_text": "Think about this—every tiny speck glowing here is an entire galaxy of a hundred billion suns.",
    },
    "curious": {
        "id": "curious",
        "label": "Curious & Playful",
        "badge": "Curious",
        "color": "#38BDF8",
        "speed": 1.05,
        "pitch_semitones": 1.0,
        "brightness_db": 2.0,
        "bass_db": 0.0,
        "breathiness": 0.0,
        "rising_tail": True,
        "preserve_exclamation": True,
        "qwen_speaker": "Vivian",
        "instruct": "Speak in an intrigued, playful, curious human voice, leaning in like you're sharing a secret.",
        "blend": [("af_sarah", 0.65), ("af_bella", 0.35)],
        "fallback_voice": "af_sarah",
        "sample_text": "Hmm, see that dark gap slicing cleanly through Saturn's rings—any guess what carved it out?",
    },
    "dramatic": {
        "id": "dramatic",
        "label": "Deeply Dramatic",
        "badge": "Dramatic",
        "color": "#A855F7",
        "speed": 0.90,
        "pitch_semitones": -1.8,
        "brightness_db": -1.0,
        "bass_db": 3.5,
        "breathiness": 0.0,
        "rising_tail": False,
        "preserve_exclamation": True,
        "qwen_speaker": "Ryan",
        "instruct": "Speak with deep, suspenseful cinematic intensity and dramatic human gravitas.",
        "blend": [("bm_george", 0.65), ("af_nicole", 0.35)],
        "fallback_voice": "bm_george",
        "sample_text": "Step past that black rim and not even a single flash of light ever makes it back out.",
    },
}

EMOTION_ALIASES: Dict[str, str] = {
    "whisper": "wonder",
    "awestruck": "wonder",
    "joy": "happy",
    "joyful": "happy",
    "cheerful": "happy",
    "delighted": "happy",
    "sorrow": "sad",
    "sorrowful": "sad",
    "melancholy": "sad",
    "poignant": "sad",
    "thrilled": "excited",
    "warm": "warm_guide",
    "guide": "warm_guide",
}

_DIRECTIVE_RE = re.compile(r"\s*\[(emotion|point)\s*:\s*([a-z0-9_ -]+)\]\s*", re.IGNORECASE)
_BARE_EMOTION_RE = re.compile(
    r"\s*\[(excited|wonder|curious|warm|warm_guide|happy|sad|dramatic|awe|joy|serious)\]\s*",
    re.IGNORECASE,
)

_HAPPY_RE = re.compile(
    r"\b(happy|joy|joyful|smile|smiling|delight|delighted|cheerful|glad|love|lovely|"
    r"wonderful|yay|celebrate|celebrating|brightly|sunshine|sparkling|blossom|"
    r"baby stars?|newborn|brand[- ]?new|lighting up|shining together|waking up)\b",
    re.IGNORECASE,
)
_SAD_RE = re.compile(
    r"\b(sad|sorrow|sorrowful|lonely|alone|dying|dies|death|fade|fading|cold dark|lost|"
    r"tragic|farewell|tears|extinct|mourning|graveyard|ghost|abandon|abandoned|empty|"
    r"run out|running out|ember|silence|quietly)\b",
    re.IGNORECASE,
)
_EXCITED_RE = re.compile(
    r"\b(whoa|wow|incredible|amazing|wild|blast|fast|speed|fastest|huge|massive|giant|"
    r"thrilling|unbelievable|mind[- ]?blowing|roaring|racing|zipping|super|brightest|record|"
    r"spins|miles an hour|mph)\b",
    re.IGNORECASE,
)
_DRAMATIC_RE = re.compile(
    r"\b(black hole|singularity|event horizon|supernova|explode|exploded|explosion|crush|crushing|"
    r"tear|spaghettification|collide|collision|swallow|abyss|violent|collapse|ripples|"
    r"never escape|escape|no return|boundary)\b",
    re.IGNORECASE,
)
_WONDER_RE = re.compile(
    r"\b(nebula|pillars|cosmos|universe|galaxy|galaxies|deep field|billions|ancient|"
    r"stardust|nursery|beautiful|vast|cosmic|glowing|shimmer|tapestry|horizon|dawn|"
    r"speck|light[- ]?years?|earliest)\b",
    re.IGNORECASE,
)
_CURIOUS_RE = re.compile(
    r"\b(hmm|what if|imagine|secret|mystery|hidden|invisible|clue|look closer|look right|notice|"
    r"point out|right there|spot|zoom|why|how|wonder|guess|spot that|what do you think|triggers)\b",
    re.IGNORECASE,
)

# Topic-domain & discourse response-type classifiers for Qwen3-TTS Auto Tone Mapping
_DOMAIN_RULES: List[Tuple[str, re.Pattern[str], str]] = [
    (
        "cataclysm_gravity",
        re.compile(r"\b(black hole|event horizon|singularity|supernova|explod|spaghettification|collid|crushing|quasar|pulsar jet)\b", re.I),
        "dramatic",
    ),
    (
        "cosmic_twilight",
        re.compile(r"\b(dies|dying|white dwarf|red giant|run out|running out|lonely ember|cold dark|fading|extinct|farewell|burn out)\b", re.I),
        "sad",
    ),
    (
        "stellar_birth_and_joy",
        re.compile(r"\b(baby stars?|newborn stars?|brand[- ]?new|lighting up|shining together|celebrat|joy|happy|delight|smile|aurora dance)\b", re.I),
        "happy",
    ),
    (
        "planetary_action",
        re.compile(r"\b(great red spot|jupiter|storm|spinning|spins|miles an hour|mph|cyclone|geyser|eruption|rover|mars|saturn|rings)\b", re.I),
        "excited",
    ),
    (
        "deep_cosmos_scale",
        re.compile(r"\b(deep field|billions|light[- ]?years?|ancient galaxy|galaxies|cosmic microwave|webb|pillars of creation|tiny speck|vast)\b", re.I),
        "wonder",
    ),
    (
        "cosmic_mystery",
        re.compile(r"\b(dark matter|dark energy|invisible mass|mystery|unexplained|secret|clue|puzzle|anomaly)\b", re.I),
        "curious",
    ),
]

_SUSPENSE_WARN_RE = re.compile(r"\b(cross past|not even light|never escape|point of no return|crushing gravity|swallow|tear you apart)\b", re.I)
_POIGNANT_RE = re.compile(r"\b(someday|billions of years from now|run out|lonely|fading quietly|cold dark|farewell)\b", re.I)
_EXCLAIM_RE = re.compile(r"^\s*(?:whoa|wow|oh|yay|amazing|incredible)[!,\s]|!", re.I)
_GREETING_RE = re.compile(r"^(?:hi|hello|hey|welcome|good morning|good evening)\b", re.I)


def _detect_topic_domain(
    user_text: str = "",
    assistant_text: str = "",
    visual: Optional[Dict[str, Any]] = None,
    callout: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str]:
    vis_title = ""
    if isinstance(visual, dict):
        vis_title = f"{visual.get('title', '')} {visual.get('target', '')}".strip()
    callout_txt = ""
    if isinstance(callout, dict):
        callout_txt = f"{callout.get('label', '')} {callout.get('detail', '')}".strip()
    # Weight assistant_text highest (what we are saying right now), then visual/callout, then user_text
    corpus = f"{assistant_text} {assistant_text} {vis_title} {callout_txt} {user_text}".strip()
    best_domain = "general_astronomy"
    best_emotion = "warm_guide"
    best_hits = 0
    for domain, pat, emo in _DOMAIN_RULES:
        hits = len(pat.findall(corpus))
        if hits > best_hits:
            best_hits = hits
            best_domain = domain
            best_emotion = emo
    return best_domain, best_emotion


def _detect_response_type(
    assistant_text: str = "",
    user_text: str = "",
    callout: Optional[Dict[str, Any]] = None,
) -> Tuple[str, Optional[str]]:
    asst = (assistant_text or "").strip()
    usr = (user_text or "").strip()
    target = asst or usr
    if not target:
        return "guided_explanation", None
    if asst and asst.endswith("?"):
        return "puzzle_invitation", "curious"
    if _SUSPENSE_WARN_RE.search(target):
        return "suspense_warning", "dramatic"
    if _POIGNANT_RE.search(target):
        return "poignant_reflection", "sad"
    if callout and isinstance(callout, dict) and callout.get("label"):
        return "spatial_pointing", "curious"
    if _GREETING_RE.match(asst) and len(asst.split()) <= 14:
        return "greeting_welcome", "happy"
    if _EXCLAIM_RE.search(asst):
        return "exclamation_reveal", "excited"
    return "guided_explanation", None


def map_response_tone(
    user_text: str = "",
    assistant_text: str = "",
    visual: Optional[Dict[str, Any]] = None,
    callout: Optional[Dict[str, Any]] = None,
    explicit_emotion: Optional[str] = None,
) -> Dict[str, Any]:
    """Auto-map response type and conversation topic into an expressive Qwen3-TTS tone profile."""
    topic_domain, domain_emotion = _detect_topic_domain(user_text, assistant_text, visual, callout)
    response_type, response_emotion = _detect_response_type(assistant_text, user_text, callout)

    norm_explicit = normalize_emotion_id(explicit_emotion)
    if norm_explicit:
        selected = dict(EMOTION_PROFILES[norm_explicit])
        selected["topic_domain"] = topic_domain
        selected["response_type"] = response_type
        return selected

    asst = assistant_text or ""
    usr = user_text or ""
    if not asst.strip() and not usr.strip():
        selected = dict(EMOTION_PROFILES["warm_guide"])
        selected["topic_domain"] = topic_domain
        selected["response_type"] = response_type
        return selected

    # Lexical scoring: weight assistant_text (what is being spoken now) 3x over prior user_text context
    scores: Dict[str, int] = {
        "sad": len(_SAD_RE.findall(asst)) * 3 + len(_SAD_RE.findall(usr)),
        "happy": len(_HAPPY_RE.findall(asst)) * 3 + len(_HAPPY_RE.findall(usr)),
        "excited": len(_EXCITED_RE.findall(asst)) * 3 + len(_EXCITED_RE.findall(usr)) + (2 if "!" in asst or "!" in usr else 0),
        "dramatic": len(_DRAMATIC_RE.findall(asst)) * 3 + len(_DRAMATIC_RE.findall(usr)) * 2,
        "wonder": len(_WONDER_RE.findall(asst)) * 3 + len(_WONDER_RE.findall(usr)) * 2,
        "curious": len(_CURIOUS_RE.findall(asst)) * 3 + len(_CURIOUS_RE.findall(usr)) + (1 if (not asst and "?" in usr) else 0),
    }
    if domain_emotion in scores:
        scores[domain_emotion] += 2
    if response_emotion in scores:
        boost = 5 if response_type in ("puzzle_invitation", "suspense_warning", "poignant_reflection") else 3
        scores[response_emotion] += boost

    best_id = max(scores, key=lambda k: scores[k])
    if scores[best_id] <= 0:
        best_id = "warm_guide"

    selected = dict(EMOTION_PROFILES[best_id])
    selected["topic_domain"] = topic_domain
    selected["response_type"] = response_type

    nuances = {
        "suspense_warning": "Lean into hushed dramatic tension and deliberate weight on key words.",
        "poignant_reflection": "Keep the pacing tender, unhurried, and softly reflective.",
        "exclamation_reveal": "Open with lively human sparkle and crisp upward energy.",
        "puzzle_invitation": "End with an intrigued, playful upward inflection inviting curiosity.",
        "spatial_pointing": "Sound like an engaged friend pointing right at the image beside them.",
        "greeting_welcome": "Sound brightly welcoming and genuinely glad to explore together.",
    }
    extra = nuances.get(response_type)
    if extra:
        selected["instruct"] = f"{selected['instruct']} {extra}"
    return selected


def normalize_emotion_id(emotion: Optional[str]) -> Optional[str]:
    """Normalize an emotion tag or alias to a canonical EMOTION_PROFILES key."""
    if not emotion:
        return None
    key = re.sub(r"[\s-]+", "_", str(emotion).strip().lower())
    if not key or key == "auto":
        return None
    key = EMOTION_ALIASES.get(key, key)
    return key if key in EMOTION_PROFILES else None


def list_emotion_profiles() -> List[Dict[str, Any]]:
    """Return frontend-serializable metadata for all supported docent emotions."""
    keys = ("happy", "excited", "sad", "wonder", "curious", "dramatic", "warm_guide")
    out: List[Dict[str, Any]] = []
    for key in keys:
        prof = EMOTION_PROFILES[key]
        out.append({
            "id": prof["id"],
            "label": prof["label"],
            "badge": prof["badge"],
            "color": prof["color"],
            "speed": prof["speed"],
            "instruct": prof["instruct"],
            "sample_text": prof["sample_text"],
        })
    return out


def extract_inline_directives(text: str) -> Tuple[str, Optional[str], Optional[str]]:
    """Strip inline [emotion:...] and [point:...] directives from model text."""
    if not text:
        return "", None, None
    if "[" not in text:
        return text, None, None
    emotion_tag: Optional[str] = None
    point_tag: Optional[str] = None

    def _collect(match: re.Match[str]) -> str:
        nonlocal emotion_tag, point_tag
        kind = match.group(1).lower().strip()
        raw_val = re.sub(r"[\s-]+", "_", match.group(2).strip().lower())
        if kind == "emotion":
            norm = normalize_emotion_id(raw_val)
            if norm:
                emotion_tag = norm
        elif kind == "point" and raw_val:
            point_tag = raw_val
        # Preserve a single space if the tag bridged two words mid-sentence.
        raw = match.group(0)
        start, end = match.span()
        had_leading = start > 0 and raw[0].isspace()
        had_trailing = end < len(text) and raw[-1].isspace()
        return " " if (had_leading and had_trailing) else ""

    cleaned = _DIRECTIVE_RE.sub(_collect, text)

    def _collect_bare(match: re.Match[str]) -> str:
        nonlocal emotion_tag
        norm = normalize_emotion_id(match.group(1))
        if norm:
            emotion_tag = norm
        raw = match.group(0)
        start, end = match.span()
        had_leading = start > 0 and raw[0].isspace()
        had_trailing = end < len(cleaned) and raw[-1].isspace()
        return " " if (had_leading and had_trailing) else ""

    cleaned = _BARE_EMOTION_RE.sub(_collect_bare, cleaned)
    return cleaned, emotion_tag, point_tag


def classify_docent_emotion(
    user_text: str = "",
    assistant_text: str = "",
    explicit_emotion: Optional[str] = None,
) -> Dict[str, Any]:
    """Select the docent emotion profile for the turn and voice synthesizer."""
    mapped = map_response_tone(user_text, assistant_text, explicit_emotion=explicit_emotion)
    return dict(EMOTION_PROFILES[mapped["id"]])


def blend_kokoro_voice(
    kokoro_model: Any,
    blend_spec: List[Tuple[str, float]],
    fallback_voice: str = "af_bella",
) -> Any:
    """Compute a normalized float32 Kokoro voice style tensor from speaker weights.

    Safely falls back to `fallback_voice` string when running against mocks or when
    any style embedding table is unavailable.
    """
    if kokoro_model is None or not blend_spec:
        return fallback_voice
    voices_table = getattr(kokoro_model, "voices", None)
    if voices_table is None:
        return fallback_voice
    is_real_table = isinstance(voices_table, Mapping) or isinstance(getattr(voices_table, "files", None), list)
    if not is_real_table:
        return fallback_voice

    accum = None
    total_weight = 0.0
    for speaker, weight in blend_spec:
        if weight <= 0:
            continue
        try:
            if speaker not in voices_table:
                continue
            style = kokoro_model.get_voice_style(speaker)
        except Exception:
            continue
        arr = np.asarray(style, dtype=np.float32)
        if arr.ndim < 2 or not np.isfinite(arr).all():
            continue
        accum = arr * float(weight) if accum is None else (accum + arr * float(weight))
        total_weight += float(weight)

    if accum is None or total_weight <= 0.0:
        return fallback_voice
    return (accum / total_weight).astype(np.float32)


def apply_emotional_prosody_dsp(
    samples: np.ndarray,
    sample_rate: int,
    emotion: Optional[str] = None,
) -> np.ndarray:
    """Apply clean, zero-artifact FFT spectral warmth/brightness and emotional cadence shaping."""
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size < 64 or sample_rate <= 0:
        return arr

    emo_id = normalize_emotion_id(emotion) or "warm_guide"
    profile = EMOTION_PROFILES.get(emo_id, EMOTION_PROFILES["warm_guide"])
    y = arr.copy()

    brightness_db = float(profile.get("brightness_db", 0.0))
    bass_db = float(profile.get("bass_db", 0.0))
    if abs(brightness_db) >= 0.1 or abs(bass_db) >= 0.1:
        freqs = np.fft.rfftfreq(y.size, d=1.0 / float(sample_rate)).astype(np.float32)
        gain = np.ones_like(freqs, dtype=np.float32)
        if abs(bass_db) >= 0.1:
            low_blend = 1.0 - np.clip((freqs - 120.0) / 220.0, 0.0, 1.0)
            gain *= (10.0 ** ((bass_db * low_blend) / 20.0)).astype(np.float32)
        if abs(brightness_db) >= 0.1:
            high_blend = np.clip((freqs - 1800.0) / 2800.0, 0.0, 1.0)
            gain *= (10.0 ** ((brightness_db * high_blend) / 20.0)).astype(np.float32)
        spec = np.fft.rfft(y) * gain
        y = np.fft.irfft(spec, n=y.size).astype(np.float32)

    breathiness = float(profile.get("breathiness", 0.0))
    if breathiness > 0.0:
        rng = np.random.default_rng(17)
        env = np.convolve(np.abs(y), np.ones(128, dtype=np.float32) / 128.0, mode="same")
        air = rng.normal(0.0, 1.0, size=y.size).astype(np.float32)
        air[1:] = air[1:] - 0.85 * air[:-1]
        y = y + air * (env * breathiness)

    if emo_id == "sad" and y.size > int(sample_rate * 0.25):
        tail_start = int(y.size * 0.72)
        taper = np.linspace(1.0, 0.74, y.size - tail_start, dtype=np.float32)
        y[tail_start:] *= taper
    elif profile.get("rising_tail") and y.size > int(sample_rate * 0.25):
        tail_start = int(y.size * 0.72)
        lift = np.linspace(1.0, 1.12, y.size - tail_start, dtype=np.float32)
        y[tail_start:] *= lift

    in_peak = float(np.max(np.abs(arr)))
    out_peak = float(np.max(np.abs(y)))
    if out_peak > 1e-6 and in_peak > 1e-6:
        y = y * (min(0.95, in_peak * 1.04) / out_peak)
    return np.clip(y, -0.98, 0.98).astype(np.float32)


def resolve_docent_anchor(
    emotion_id: Optional[str] = None,
    voices_dir: Optional[Path] = None,
) -> Optional[Dict[str, str]]:
    """Resolve the baked VoiceDesign docent reference clip + transcript for an emotion."""
    base_dir = Path(voices_dir) if voices_dir is not None else (Path(__file__).resolve().parent.parent / "voices" / "docent")
    manifest_path = base_dir / "manifest.json"
    if not manifest_path.is_file():
        return None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    anchors = manifest.get("anchors") if isinstance(manifest, Mapping) else None
    if not isinstance(anchors, Mapping) or not anchors:
        return None

    target_key = normalize_emotion_id(emotion_id) or "warm_guide"
    for candidate in (target_key, "warm_guide", *anchors.keys()):
        entry = anchors.get(candidate)
        if not isinstance(entry, Mapping):
            continue
        rel_file = str(entry.get("file") or "").strip()
        ref_text = str(entry.get("text") or "").strip()
        if not rel_file or not ref_text:
            continue
        wav_path = base_dir / rel_file
        if wav_path.is_file():
            return {
                "emotion_id": str(candidate),
                "ref_audio": str(wav_path),
                "ref_text": ref_text,
            }
    return None
