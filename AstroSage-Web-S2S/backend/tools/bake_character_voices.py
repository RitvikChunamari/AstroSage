"""One-time VoiceDesign baker for AstroSage's bespoke VoiceDesign character anchors.

Uses local Apache-2.0 mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit to synthesize
one clean, consistent 24 kHz reference WAV per character archetype under
backend/voices/characters/ for ultra-fast (<200ms TTFA) streaming via 0.6B-Base-4bit.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path
from typing import Dict

import numpy as np

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from services.voice_characters import VOICE_CHARACTERS
from tools.bake_docent_voice import _write_wav
from tts import _polish_voice_audio, _resolve_hf_snapshot


def _score_clean_candidate(audio: np.ndarray, sample_rate: int) -> tuple[float, float]:
    """Score duration window fit, quiet edge floor, and speech-to-silence SNR."""
    dur = audio.size / float(sample_rate)
    in_window = 1.0 if 5.0 <= dur <= 11.5 else max(0.0, 1.0 - min(abs(dur - 5.0), abs(dur - 11.5)) * 0.25)
    edge = max(1, min(int(sample_rate * 0.10), audio.size // 4))
    edge_rms = float(max(
        np.sqrt(np.mean(audio[:edge] ** 2)),
        np.sqrt(np.mean(audio[-edge:] ** 2)),
    ))
    abs_arr = np.abs(audio)
    speech_p90 = float(np.percentile(abs_arr, 90))
    noise_p10 = float(np.percentile(abs_arr, 10)) + 1e-5
    snr = min(60.0, 20.0 * np.log10(max(speech_p90 / noise_p10, 1.0)))
    score = in_window * 20.0 + snr - edge_rms * 120.0
    return score, dur


def _resolve_designer_model(model_id: str) -> str:
    if Path(model_id).exists():
        return model_id
    return _resolve_hf_snapshot(
        ["models--mlx-community--Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit"],
        model_id,
    )


def bake_character_anchors(
    output_dir: Path | None = None,
    model_id: str = "mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-4bit",
    seed: int = 108,
) -> Path:
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model

    out_dir = Path(output_dir) if output_dir else (BACKEND_DIR / "voices" / "characters")
    out_dir.mkdir(parents=True, exist_ok=True)

    parser_redesign = "--redesign" in sys.argv
    existing_manifest = out_dir / "manifest.json"
    existing_chars = {}
    if existing_manifest.is_file() and not parser_redesign:
        try:
            existing_chars = json.loads(existing_manifest.read_text(encoding="utf-8")).get("characters") or {}
        except Exception:
            existing_chars = {}

    model = None
    meta: Dict[str, Dict[str, object]] = {}

    for idx, (cid, spec) in enumerate(VOICE_CHARACTERS.items()):
        if spec.get("engine") != "qwen3":
            continue
        filename = f"{cid}.wav"
        wav_path = out_dir / filename
        if not parser_redesign and wav_path.is_file() and isinstance(existing_chars.get(cid), dict):
            meta[cid] = dict(existing_chars[cid])
            print(f"[BakeCharacters] Preserved replicated anchor {cid} ({wav_path.name})")
            continue
        if model is None:
            resolved_model = _resolve_designer_model(model_id)
            print(f"[BakeCharacters] Loading VoiceDesign model: {resolved_model}")
            model = load_model(resolved_model)

        t0 = time.perf_counter()
        best_audio = None
        best_sr = 24000
        best_score = -1e9
        best_dur = 0.0
        for cand_seed in (seed + idx * 17, seed + idx * 17 + 31, seed + idx * 17 + 67):
            mx.random.seed(cand_seed)
            chunks = []
            sample_rate = 24000
            for res in model.generate_voice_design(
                text=spec["anchor_text"],
                instruct=spec["voice_design_instruct"],
                language="English",
                temperature=0.55,
                top_p=0.90,
                top_k=40,
                repetition_penalty=1.06,
                max_tokens=240,
                stream=False,
            ):
                sample_rate = res.sample_rate
                chunks.append(np.asarray(res.audio, dtype=np.float32).reshape(-1))
            mastered = _polish_voice_audio(
                np.concatenate(chunks),
                sample_rate,
                trim_silence=True,
                hp_order=4,
                mud_dip_db=-1.5,
                presence_db=1.8,
                fade_ms=15.0,
                target_peak=0.85,
            )
            score, dur = _score_clean_candidate(mastered, sample_rate)
            print(f"[BakeCharacters]   candidate {cid} seed={cand_seed}: dur={dur:.2f}s score={score:.2f}")
            if score > best_score:
                best_score = score
                best_audio = mastered
                best_sr = sample_rate
                best_dur = round(dur, 2)

        _write_wav(wav_path, best_audio, best_sr)
        meta[cid] = {
            "file": filename,
            "name": spec["name"],
            "inspiration": spec["inspiration"],
            "text": spec["anchor_text"],
            "instruct": spec["voice_design_instruct"],
            "sample_rate": best_sr,
            "duration_sec": best_dur,
        }
        print(f"[BakeCharacters] Baked {cid}: {best_dur}s ({time.perf_counter() - t0:.1f}s)")

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "designer_model": model_id,
                "target_clone_model": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
                "characters": meta,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[BakeCharacters] Saved manifest -> {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    bake_character_anchors()
