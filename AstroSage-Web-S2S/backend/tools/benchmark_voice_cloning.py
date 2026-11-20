"""Head-to-head benchmark of free open-source Apple Silicon MLX voice-cloning models.

Tests Chatterbox Turbo (8-bit), Chatterbox (5-bit), Qwen3-TTS 1.7B Base (4-bit),
VoxCPM2 (4-bit), and Qwen3-TTS 0.6B Base (4-bit) on the isolated studio references
for Experienced Astrophysicist and Cosmic Expert, logging latency, RTF, peak MLX RAM,
pause noise floor, and Whisper transcription accuracy.
"""
from __future__ import annotations

import argparse
import gc
import json
import sys
import time
import wave
from pathlib import Path
from typing import Any, Dict, List

import mlx.core as mx
import mlx_whisper
import numpy as np
from scipy.signal import resample_poly

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

WHISPER_DIR = "/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/whisper"
OUT_ROOT = Path("/tmp/voice_bench")

PROMPTS = {
    "preview": "Hi, I am Astro Sage.",
    "doc_long": (
        "Imagine standing beneath a dark desert sky. Every tiny point of light you see "
        "has journeyed across thousands of light-years, carrying the ancient story of a distant sun."
    ),
    "phys_long": (
        "Think about this for a second. Why do massive stars explode at the end of their lives? "
        "Because gravity finally wins, crushing the core until it rebounds in a brilliant supernova!"
    ),
}

EXAGGERATION_MAP = {
    "experienced_astrophysicist": {"exaggeration": 0.45, "cfg_weight": 0.50},
    "cosmic_expert": {"exaggeration": 0.65, "cfg_weight": 0.45},
}


def _save_wav(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _word_match_ratio(target: str, hyp: str) -> float:
    import re
    norm = lambda s: re.findall(r"[a-z0-9]+", s.lower())
    t_words = norm(target)
    h_words = set(norm(hyp))
    if not t_words:
        return 1.0
    hits = sum(1 for w in t_words if w in h_words)
    return round(hits / float(len(t_words)), 3)


def _transcribe_array(samples: np.ndarray, sample_rate: int) -> str:
    arr_16k = resample_poly(samples.astype(np.float32), 16000, int(sample_rate)).astype(np.float32)
    res = mlx_whisper.transcribe(arr_16k, path_or_hf_repo=WHISPER_DIR)
    return str(res.get("text") or "").strip()


def _bench_model(tag: str, repo_id: str, chars: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    from mlx_audio.tts.utils import load_model
    import soundfile as sf

    mx.reset_peak_memory() if hasattr(mx, "reset_peak_memory") else None
    t_load = time.perf_counter()
    model = load_model(repo_id)
    load_sec = round(time.perf_counter() - t_load, 2)
    sample_rate = int(getattr(model, "sample_rate", 24000) or 24000)
    print(f"\n=== [{tag}] loaded {repo_id} in {load_sec}s (sr={sample_rate}) ===")

    # Quick warmup on short utterance so timings reflect warm synthesis
    first_cid, first_entry = next(iter(chars.items()))
    first_wav = str(BACKEND_DIR / "voices" / "characters" / first_entry["file"])
    first_arr, _ = sf.read(first_wav, dtype="float32")
    first_mx = mx.array(np.asarray(first_arr, dtype=np.float32).reshape(-1))
    try:
        if "qwen3" in tag:
            list(model.generate(
                text="Ready.", lang_code="English", ref_audio=first_mx,
                ref_text=first_entry["text"], temperature=0.50, top_p=0.90, top_k=40,
                repetition_penalty=1.08, max_tokens=48, verbose=False,
            ))
        elif tag == "voxcpm2_4bit":
            list(model.generate(
                text="Ready.", prompt_audio=first_mx, prompt_text=first_entry["text"],
                ref_audio=first_mx, inference_timesteps=10, cfg_value=2.0,
            ))
        else:
            list(model.generate(text="Ready.", ref_audio=first_wav, stream=False))
    except Exception as exc:
        print(f"  [warmup note] {exc}")

    rows: List[Dict[str, Any]] = []
    for cid, entry in chars.items():
        wav_path = str(BACKEND_DIR / "voices" / "characters" / entry["file"])
        ref_arr, _ = sf.read(wav_path, dtype="float32")
        ref_mx = mx.array(np.asarray(ref_arr, dtype=np.float32).reshape(-1))
        ref_text = str(entry["text"])
        cb_opts = EXAGGERATION_MAP.get(cid, {"exaggeration": 0.5, "cfg_weight": 0.5})

        for pkey, text in PROMPTS.items():
            t0 = time.perf_counter()
            chunks = []
            gen_sr = sample_rate
            if tag in ("qwen3_1.7b_4bit", "qwen3_0.6b_4bit"):
                gen = model.generate(
                    text=text, lang_code="English", ref_audio=ref_mx, ref_text=ref_text,
                    temperature=0.50, top_p=0.90, top_k=40, repetition_penalty=1.08,
                    max_tokens=320, verbose=False, stream=False,
                )
            elif tag == "chatterbox_turbo_8bit":
                gen = model.generate(
                    text=text, ref_audio=wav_path, temperature=0.65,
                    repetition_penalty=1.15, top_p=0.92, norm_loudness=True, stream=False,
                )
            elif tag == "chatterbox_5bit":
                gen = model.generate(
                    text=text, ref_audio=wav_path, exaggeration=cb_opts["exaggeration"],
                    cfg_weight=cb_opts["cfg_weight"], temperature=0.70,
                    repetition_penalty=1.15, top_p=0.95, stream=False, verbose=False,
                )
            elif tag == "voxcpm2_4bit":
                gen = model.generate(
                    text=text, prompt_audio=ref_mx, prompt_text=ref_text,
                    ref_audio=ref_mx, inference_timesteps=10, cfg_value=2.0,
                )
            else:
                raise ValueError(tag)

            for res in gen:
                gen_sr = int(getattr(res, "sample_rate", gen_sr) or gen_sr)
                arr = np.asarray(res.audio, dtype=np.float32).reshape(-1)
                if arr.size:
                    chunks.append(arr)
            gen_sec = time.perf_counter() - t0
            full = np.concatenate(chunks) if chunks else np.zeros(0, dtype=np.float32)
            dur_sec = full.size / float(gen_sr) if full.size else 0.0
            rtf = round(gen_sec / dur_sec, 3) if dur_sec > 0 else 999.0
            peak_gb = round(mx.get_peak_memory() / 1e9, 2) if hasattr(mx, "get_peak_memory") else 0.0
            noise_p10 = float(np.percentile(np.abs(full), 10)) if full.size else 1.0
            hyp = _transcribe_array(full, gen_sr) if full.size > 1600 else ""
            wacc = _word_match_ratio(text, hyp)
            out_wav = OUT_ROOT / f"{tag}_{cid}_{pkey}.wav"
            _save_wav(out_wav, full, gen_sr)
            row = {
                "model": tag,
                "character": cid,
                "prompt": pkey,
                "dur_s": round(dur_sec, 2),
                "gen_s": round(gen_sec, 2),
                "rtf": rtf,
                "peak_gb": peak_gb,
                "noise_p10": round(noise_p10, 5),
                "word_acc": wacc,
                "whisper": hyp,
                "wav": str(out_wav),
            }
            rows.append(row)
            print(f"  {cid}/{pkey}: dur={row['dur_s']}s gen={row['gen_s']}s rtf={rtf} ram={peak_gb}GB wacc={wacc} | {hyp!r}")

    del model
    gc.collect()
    if hasattr(mx, "clear_cache"):
        mx.clear_cache()
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="*", default=[
        "chatterbox_turbo_8bit",
        "chatterbox_5bit",
        "qwen3_1.7b_4bit",
        "voxcpm2_4bit",
        "qwen3_0.6b_4bit",
    ])
    args = parser.parse_args()
    repos = {
        "chatterbox_turbo_8bit": "mlx-community/chatterbox-turbo-8bit",
        "chatterbox_5bit": "mlx-community/chatterbox-5bit",
        "qwen3_1.7b_4bit": "mlx-community/Qwen3-TTS-12Hz-1.7B-Base-4bit",
        "voxcpm2_4bit": "mlx-community/VoxCPM2-4bit",
        "qwen3_0.6b_4bit": "mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
    }
    manifest = json.loads((BACKEND_DIR / "voices" / "characters" / "manifest.json").read_text(encoding="utf-8"))
    chars = manifest["characters"]

    all_rows = []
    for tag in args.models:
        try:
            all_rows.extend(_bench_model(tag, repos[tag], chars))
        except Exception as exc:
            print(f"!!! FAILED {tag}: {exc}")

    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    summary_path = OUT_ROOT / "benchmark_summary.json"
    summary_path.write_text(json.dumps(all_rows, indent=2), encoding="utf-8")
    print(f"\nSaved full benchmark results -> {summary_path}")


if __name__ == "__main__":
    main()
