"""One-time VoiceDesign baker that creates AstroSage's custom Planetarium Docent voice anchors.

Generates 7 cohesive emotional reference WAV clips using Apache-2.0
Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit with one shared docent casting persona,
saves trimmed 24kHz mono PCM WAVs under backend/voices/docent/, and records
their transcripts in manifest.json for instant live ICL cloning via 0.6B-Base-4bit.
"""
from __future__ import annotations

import json
import sys
import time
import wave
from pathlib import Path
from typing import Dict

import numpy as np

DOCENT_PERSONA = (
    "A warm, charismatic, natural 30-year-old female planetarium astronomer with a clear "
    "American English voice, conversational breathing, and smooth medium-warm timbre, "
    "talking right beside a visitor under a starry dome."
)

DOCENT_ANCHOR_SPECS: Dict[str, Dict[str, str]] = {
    "warm_guide": {
        "direction": "Warm, genuine, smiling conversational tone with steady, relaxed human pacing.",
        "text": "Hey there, pull up a seat under the dome with me tonight. Let's see what catches your eye in the sky!",
    },
    "happy": {
        "direction": "Bright, joyful, genuinely smiling delight with buoyant, cheerful warmth.",
        "text": "Oh, look how brightly those newborn stars are shining together! Seriously, isn't that wonderful to see?",
    },
    "excited": {
        "direction": "High-energy thrilled excitement, brisk lively cadence, and amazed human enthusiasm!",
        "text": "Whoa, wait till you see this swirling storm! It is spinning faster than anything on Earth right now!",
    },
    "sad": {
        "direction": "Soft, tender, sorrowful, slow and deeply empathetic poignant human voice.",
        "text": "Someday, billions of years from now, even this warm star will fade quietly into the cold dark.",
    },
    "wonder": {
        "direction": "Hushed, breathless, intimate awestruck whisper filled with quiet cosmic wonder.",
        "text": "Every single tiny speck of light here is an entire galaxy holding hundreds of billions of suns.",
    },
    "curious": {
        "direction": "Intrigued, playful, leaning-in curious tone as if sharing a fascinating secret.",
        "text": "Hmm, see that dark gap right in the middle of the rings? Any guess what carved it out?",
    },
    "dramatic": {
        "direction": "Grounded, suspenseful, dramatic storytelling tone with deliberate weight and intensity.",
        "text": "Cross past that dark horizon and not even a single beam of light can ever escape.",
    },
}


def _trim_and_normalize(samples: np.ndarray, sample_rate: int) -> np.ndarray:
    arr = np.asarray(samples, dtype=np.float32).reshape(-1)
    if arr.size < 64:
        return arr
    pad = int(sample_rate * 0.08)
    above = np.flatnonzero(np.abs(arr) >= 0.006)
    if above.size > 0:
        start = max(0, int(above[0]) - pad)
        end = min(arr.size, int(above[-1]) + pad)
        arr = arr[start:end]
    peak = float(np.max(np.abs(arr)))
    if peak > 1e-5:
        arr = arr * (0.85 / peak)
    return np.clip(arr, -0.98, 0.98).astype(np.float32)


def _write_wav(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm.tobytes())


def bake_docent_anchors(
    output_dir: Path | None = None,
    model_id: str = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit",
    seed: int = 42,
) -> Path:
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model

    backend_dir = Path(__file__).resolve().parent.parent
    out_dir = Path(output_dir) if output_dir else (backend_dir / "voices" / "docent")
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[BakeDocent] Loading VoiceDesign model: {model_id}")
    model = load_model(model_id)
    anchors_meta: Dict[str, Dict[str, object]] = {}

    for emo_id, spec in DOCENT_ANCHOR_SPECS.items():
        mx.random.seed(seed)
        instruct = f"{DOCENT_PERSONA} {spec['direction']}"
        t0 = time.perf_counter()
        chunks = []
        sample_rate = 24000
        for res in model.generate_voice_design(
            text=spec["text"],
            instruct=instruct,
            language="English",
            temperature=0.65,
            top_p=0.9,
            max_tokens=320,
            stream=False,
        ):
            sample_rate = res.sample_rate
            chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
        audio = _trim_and_normalize(np.concatenate(chunks), sample_rate)
        dur = round(audio.size / float(sample_rate), 2)
        filename = f"docent_{emo_id}.wav"
        wav_path = out_dir / filename
        _write_wav(wav_path, audio, sample_rate)
        anchors_meta[emo_id] = {
            "file": filename,
            "text": spec["text"],
            "instruct": instruct,
            "sample_rate": sample_rate,
            "duration_sec": dur,
        }
        print(f"  baked {emo_id}: {dur:.2f}s in {time.perf_counter()-t0:.2f}s -> {wav_path.name}")

    manifest = {
        "persona": DOCENT_PERSONA,
        "designer_model": model_id,
        "target_clone_model": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
        "anchors": anchors_meta,
    }
    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[BakeDocent] Wrote manifest -> {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    bake_docent_anchors()
