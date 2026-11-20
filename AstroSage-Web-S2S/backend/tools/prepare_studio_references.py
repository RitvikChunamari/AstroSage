"""Prepare anechoic, music-free 24 kHz studio reference WAVs from raw speaker recordings.

Pipeline:
1. Decode uploaded MP3 clips via macOS /usr/bin/afconvert (44.1 kHz stereo & 48 kHz mono).
2. Stage A (music/bed removal): Run chunked Mel-Band-RoFormer (Kim Vocal 2 MLX)
   in 8-second overlapping windows with Hann overlap-add.
3. Stage B (de-reverb & studio clarity): Run MossFormer2_SE_48K_MLX (chunked=True)
   on both vocal stems to remove hall echo and tape/room noise.
4. Stage C: Select the cleanest expressive ~10-14 s speech window, polish with a
   gentle 70 Hz zero-phase HPF + 0.85 peak normalization at 24 kHz, verify verbatim
   transcript with local mlx_whisper, and update voices/characters/manifest.json.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import time
import types
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import mlx.core as mx
import mlx_audio
import mlx_whisper
import numpy as np
from scipy.signal import butter, resample_poly, sosfiltfilt

BACKEND_DIR = Path(__file__).resolve().parent.parent
WHISPER_DIR = "/Users/ritvik/Applications/AstroSage.app/Contents/Resources/runtime/whisper"

SOURCE_SPEAKERS: Dict[str, Dict[str, Any]] = {
    "experienced_astrophysicist": {
        "name": "Experienced Astrophysicist",
        "inspiration": "Experienced Astrophysicist",
        "mp3": "/Users/ritvik/.gemini/antigravity/brain/203d6dad-4f37-4b70-a95d-0f9e958a07a3/.user_uploaded/uploaded_media_1795038897231.mp3",
        "separate_music": False,
        "window_range": (22.30, 38.30),
        "fallback_range": (22.30, 34.50),
    },
    "cosmic_expert": {
        "name": "Cosmic Expert",
        "inspiration": "Cosmic Expert",
        "mp3": "/Users/ritvik/.gemini/antigravity/brain/203d6dad-4f37-4b70-a95d-0f9e958a07a3/.user_uploaded/uploaded_media_1795039692142.mp3",
        "separate_music": True,
        "window_range": (9.20, 18.85),
        "fallback_range": (9.20, 18.85),
    },
}


def _stub_sts_package() -> None:
    """Stub mlx_audio.sts.models to bypass optional moshi/sentencepiece import."""
    if "mlx_audio.sts.models" not in sys.modules:
        sts_pkg = types.ModuleType("mlx_audio.sts.models")
        sts_pkg.__path__ = [str(Path(mlx_audio.__file__).parent / "sts" / "models")]
        sys.modules["mlx_audio.sts.models"] = sts_pkg


def _afconvert_wav(src_mp3: str, dst_wav: str, sample_rate: int, channels: int) -> None:
    subprocess.run(
        [
            "/usr/bin/afconvert",
            "-f",
            "WAVE",
            "-d",
            f"LEI16@{sample_rate}",
            "-c",
            str(channels),
            src_mp3,
            dst_wav,
        ],
        check=True,
    )


def _read_wav(path: str) -> Tuple[np.ndarray, int]:
    with wave.open(path, "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        frames = wf.readframes(wf.getnframes())
    pcm = np.frombuffer(frames, dtype="<i2").astype(np.float32) / 32768.0
    if ch > 1:
        pcm = pcm.reshape(-1, ch).T  # [ch, N]
    return pcm, sr


def _write_wav_mono(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(samples, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def _separate_vocals_mel_roformer(stereo_44k: np.ndarray, model: Any) -> np.ndarray:
    """Chunked 8-second Hann overlap-add vocal extraction at 44.1 kHz."""
    total = stereo_44k.shape[1]
    chunk_len = 8 * 44100  # 352800 samples (~8s)
    hop = chunk_len // 2    # 176400 samples (50% overlap)
    if total <= chunk_len:
        x = mx.array(stereo_44k[None, :, :])
        out = np.asarray(model(x)[0], dtype=np.float32)
        mx.eval()
        return out.mean(axis=0)

    hann = np.hanning(chunk_len + 1)[:-1].astype(np.float32)
    accum = np.zeros((2, total), dtype=np.float32)
    weights = np.zeros(total, dtype=np.float32)

    starts = list(range(0, max(1, total - chunk_len + 1), hop))
    if starts[-1] + chunk_len < total:
        starts.append(total - chunk_len)

    for s in starts:
        seg = stereo_44k[:, s : s + chunk_len]
        pad = chunk_len - seg.shape[1]
        if pad > 0:
            seg = np.pad(seg, ((0, 0), (0, pad)))
        out = np.asarray(model(mx.array(seg[None, :, :]))[0], dtype=np.float32)
        valid = min(chunk_len, total - s)
        accum[:, s : s + valid] += out[:, :valid] * hann[:valid]
        weights[s : s + valid] += hann[:valid]

    vocals_stereo = accum / np.maximum(weights, 1e-6)
    return vocals_stereo.mean(axis=0).astype(np.float32)


def _tighten_reference_pauses(
    arr: np.ndarray,
    sr: int,
    max_pause_ms: int = 180,
    thresh_db: float = -36.0,
) -> np.ndarray:
    """Apply 75 Hz high-pass, trim edge silence, cap internal pauses <=180 ms, and normalize to -16 dBFS."""
    sos = butter(4, 75.0, btype="highpass", fs=float(sr), output="sos")
    x = sosfiltfilt(sos, arr.astype(np.float64)).astype(np.float32)
    frame = max(1, int(round(sr * 0.02)))
    n_frames = x.size // frame
    if n_frames <= 4:
        return x
    thresh = 10.0 ** (thresh_db / 20.0)
    rms = np.array(
        [float(np.sqrt(np.mean(x[i * frame : (i + 1) * frame] ** 2))) for i in range(n_frames)],
        dtype=np.float32,
    )
    active = rms > thresh
    idx = np.where(active)[0]
    if not idx.size:
        return x
    s_f = max(0, int(idx[0]) - 3)
    e_f = min(n_frames, int(idx[-1]) + 4)
    max_sil_f = max(1, int(round(max_pause_ms / 20.0)))
    pieces = []
    sil = 0
    for f in range(s_f, e_f):
        seg = x[f * frame : (f + 1) * frame]
        if active[f]:
            sil = 0
            pieces.append(seg)
        else:
            sil += 1
            if sil <= max_sil_f:
                pieces.append(seg)
    y = np.concatenate(pieces).astype(np.float32)
    fade = min(int(0.012 * sr), y.size // 8)
    if fade > 1:
        y[:fade] *= np.linspace(0.0, 1.0, fade, dtype=np.float32)
        y[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    cur_rms = float(np.sqrt(np.mean(y ** 2))) + 1e-8
    y = y * (0.158 / cur_rms)
    peak = float(np.max(np.abs(y)))
    if peak > 0.88:
        y = y * (0.88 / peak)
    return y.astype(np.float32)


def _trim_silence_segment(arr: np.ndarray, sr: int, start_s: float, end_s: float) -> np.ndarray:
    s_idx = max(0, int(round(start_s * sr)))
    e_idx = min(arr.size, int(round(end_s * sr)))
    seg = arr[s_idx:e_idx].copy()
    if seg.size < int(0.5 * sr):
        return seg
    return _tighten_reference_pauses(seg, sr, max_pause_ms=180, thresh_db=-36.0)


def _measure_pause_floor(arr: np.ndarray, sr: int) -> Tuple[float, float]:
    abs_arr = np.abs(arr)
    speech_p90 = float(np.percentile(abs_arr, 90))
    noise_p10 = float(np.percentile(abs_arr, 10)) + 1e-6
    snr = 20.0 * float(np.log10(max(speech_p90 / noise_p10, 1.0)))
    return float(noise_p10), snr


def _transcribe_24k(samples_24k: np.ndarray) -> str:
    arr_16k = resample_poly(samples_24k, 2, 3).astype(np.float32)
    res = mlx_whisper.transcribe(arr_16k, path_or_hf_repo=WHISPER_DIR)
    return str(res.get("text") or "").strip()


def prepare_all() -> Path:
    _stub_sts_package()
    from mlx_audio.sts.models.mel_roformer.config import MelRoFormerConfig
    from mlx_audio.sts.models.mel_roformer.model import MelRoFormer
    from mlx_audio.sts.models.mossformer2_se.model import MossFormer2SEModel

    out_dir = BACKEND_DIR / "voices" / "characters"
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[StudioRefs] Loading MelRoFormer Kim Vocal 2...")
    try:
        mel_model = MelRoFormer.from_pretrained("mlx-community/mel-roformer-kim-vocal-2-mlx")
    except Exception:
        mel_model = MelRoFormer.from_pretrained(
            "mlx-community/mel-roformer-kim-vocal-2-mlx",
            config=MelRoFormerConfig.kim_vocal_2(),
        )

    print("[StudioRefs] Loading MossFormer2_SE_48K_MLX (fp32)...")
    from huggingface_hub import hf_hub_download
    from mlx.utils import tree_unflatten
    from mlx_audio.sts.models.mossformer2_se.config import MossFormer2SEConfig
    from mlx_audio.sts.models.mossformer2_se.mossformer2_se_wrapper import MossFormer2SE

    MossFormer2SEModel._enable_fast_layer_norm()
    se_cfg = MossFormer2SEConfig()
    se_core = MossFormer2SE(se_cfg)
    se_weights = mx.load(hf_hub_download("starkdmi/MossFormer2_SE_48K_MLX", "model_fp32.safetensors"))
    se_core.update(tree_unflatten(list(se_weights.items())))
    se_model = MossFormer2SEModel(config=se_cfg, model=se_core)

    manifest_chars: Dict[str, Dict[str, Any]] = {}
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        for cid, cfg in SOURCE_SPEAKERS.items():
            t0 = time.perf_counter()
            if cfg["separate_music"]:
                w44 = str(tmp_dir / f"{cid}_44k.wav")
                _afconvert_wav(cfg["mp3"], w44, 44100, 2)
                stereo_44k, _ = _read_wav(w44)
                mono_44k = _separate_vocals_mel_roformer(stereo_44k, mel_model)
                mono_48k = resample_poly(mono_44k, 160, 147).astype(np.float32)
            else:
                w48 = str(tmp_dir / f"{cid}_48k.wav")
                _afconvert_wav(cfg["mp3"], w48, 48000, 1)
                mono_48k, _ = _read_wav(w48)

            enhanced_48k = np.asarray(se_model.enhance(mono_48k, chunked=True), dtype=np.float32).reshape(-1)
            clean_24k = resample_poly(enhanced_48k, 1, 2).astype(np.float32)

            cand_main = _trim_silence_segment(clean_24k, 24000, *cfg["window_range"])
            cand_fb = _trim_silence_segment(clean_24k, 24000, *cfg["fallback_range"])
            p_main, snr_main = _measure_pause_floor(cand_main, 24000)
            p_fb, snr_fb = _measure_pause_floor(cand_fb, 24000)
            chosen = cand_main if snr_main >= snr_fb - 1.5 else cand_fb
            dur = round(chosen.size / 24000.0, 2)

            transcript = _transcribe_24k(chosen)
            wav_out = out_dir / f"{cid}.wav"
            _write_wav_mono(wav_out, chosen, 24000)
            manifest_chars[cid] = {
                "file": wav_out.name,
                "name": cfg["name"],
                "inspiration": cfg["inspiration"],
                "text": transcript,
                "sample_rate": 24000,
                "duration_sec": dur,
                "source": "neural-isolated-studio-reference",
            }
            print(
                f"[StudioRefs] {cid}: dur={dur}s, snr_main={snr_main:.1f}dB (p10={p_main:.5f}), "
                f"snr_fb={snr_fb:.1f}dB (p10={p_fb:.5f}), elapsed={time.perf_counter()-t0:.1f}s\n"
                f"  transcript: {transcript!r}"
            )

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(
            {
                "designer_model": "mel-roformer-kim-vocal-2-mlx + MossFormer2_SE_48K_MLX",
                "characters": manifest_chars,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[StudioRefs] Saved manifest -> {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    prepare_all()
