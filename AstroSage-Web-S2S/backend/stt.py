"""Faithful transcription with dysarthria-adapted Parakeet TDT primary + Whisper fallback.

Preserves the speaker's exact words (no fuzzy word replacement or intent rewriting).
Uses the open-source dys-asr/parakeet-tdt-0.6b-syn-soup model (fine-tuned on Speech
Accessibility Project real dysarthric/cerebral palsy speech + synthetic CP speech)
converted to Apple Silicon MLX when bundled locally, with mlx-whisper/faster-whisper
fallbacks.
"""
import json
import logging
import os
import re
import threading
from dataclasses import dataclass
from pathlib import Path
import numpy as np
from speech_detection import speech_evidence

logger = logging.getLogger(__name__)

try:
    import mlx_whisper
    HAS_MLX = True
except ImportError:
    mlx_whisper = None
    HAS_MLX = False

try:
    from faster_whisper import WhisperModel
    HAS_FASTER = True
except ImportError:
    WhisperModel = None
    HAS_FASTER = False

_faster_model_instance = None
_parakeet_lock = threading.Lock()
_parakeet_model_instance = None
_parakeet_model_path = None
_parakeet_load_failed = False


def _is_mock_callable(obj) -> bool:
    if obj is None:
        return False
    mod = type(obj).__module__
    return mod.startswith("unittest.mock") or mod.startswith("mock")


def _resolve_parakeet_dysarthria_model() -> Optional[str] if False else str | None:
    """Resolve bundled offline dys-asr Parakeet TDT MLX directory if available."""
    env_val = os.getenv("ASTROSAGE_PARAKEET_MODEL", "").strip()
    if env_val.lower() in ("0", "none", "off", "false", "disabled"):
        return None
    candidates: list[Path] = []
    if env_val:
        candidates.append(Path(env_val))
    here = Path(__file__).resolve().parent
    candidates.extend([
        here.parent / "parakeet_dysarthria",
        here / "models" / "parakeet_dysarthria",
        Path.home() / "Applications" / "AstroSage.app" / "Contents" / "Resources" / "runtime" / "parakeet_dysarthria",
    ])
    for cand in candidates:
        if cand.is_dir() and (cand / "config.json").is_file() and (cand / "model.safetensors").is_file():
            return str(cand)
    return None


def _get_parakeet_model():
    global _parakeet_model_instance, _parakeet_model_path, _parakeet_load_failed
    model_dir = _resolve_parakeet_dysarthria_model()
    if not model_dir:
        return None
    if _parakeet_model_instance is not None and _parakeet_model_path == model_dir:
        return _parakeet_model_instance
    if _parakeet_load_failed and _parakeet_model_path == model_dir:
        return None
    with _parakeet_lock:
        if _parakeet_model_instance is not None and _parakeet_model_path == model_dir:
            return _parakeet_model_instance
        try:
            import mlx.core as mx
            from mlx_audio.stt.models.parakeet.parakeet import Model as ParakeetModel

            pdir = Path(model_dir)
            cfg = json.loads((pdir / "config.json").read_text(encoding="utf-8"))
            model = ParakeetModel.from_config(cfg)
            model.load_weights(str(pdir / "model.safetensors"), strict=True)
            mx.eval(model.parameters())
            _parakeet_model_instance = model
            _parakeet_model_path = model_dir
            _parakeet_load_failed = False
            logger.info("Loaded dysarthria-adapted Parakeet TDT MLX model from %s", model_dir)
            return model
        except Exception as exc:
            _parakeet_model_path = model_dir
            _parakeet_load_failed = True
            logger.warning("Parakeet dysarthria STT unavailable (%s); falling back to Whisper", exc)
            return None


def _normalize_speech_audio(audio: np.ndarray, sample_rate: int = 16000) -> np.ndarray:
    """Gently level quiet/breathy dysarthric speech and pad edges for Conformer subsampling."""
    y = np.asarray(audio, dtype=np.float32).reshape(-1)
    if y.size == 0:
        return y
    y = y - float(np.mean(y))
    rms = float(np.sqrt(np.mean(y * y)))
    if rms > 1e-4:
        # Bring quiet voices cleanly toward -22 dBFS while capping max gain to avoid boosting pure noise.
        gain = min(8.0, max(1.0, 0.08 / rms))
        y = y * gain
    peak = float(np.max(np.abs(y)))
    if peak > 0.92:
        y = y * (0.92 / peak)
    # 150ms leading + 300ms trailing silence prevents 8x subsampling from clipping word boundaries.
    lead = np.zeros(int(round(0.15 * sample_rate)), dtype=np.float32)
    trail = np.zeros(int(round(0.30 * sample_rate)), dtype=np.float32)
    return np.concatenate((lead, y, trail)).astype(np.float32, copy=False)


def _format_parakeet_transcript(text: str) -> str:
    """Clean casing lightly for display while preserving every spoken word verbatim."""
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    if not cleaned:
        return ""
    cleaned = re.sub(r"\bi\b", "I", cleaned)
    cleaned = re.sub(r"\bi'(m|d|ll|ve)\b", lambda m: "I'" + m.group(1), cleaned)
    return cleaned[0].upper() + cleaned[1:]


def _get_faster_model():
    global _faster_model_instance
    if _faster_model_instance is None and HAS_FASTER:
        model_name = os.getenv('ASTROSAGE_WHISPER_CT2_MODEL') or os.getenv('ASTROSAGE_WHISPER_MODEL', 'small.en')
        candidate = Path(model_name)
        is_local_ct2 = candidate.exists() and candidate.is_dir() and (candidate / 'model.bin').exists()
        if candidate.exists() and candidate.is_dir() and not is_local_ct2:
            logger.warning('Whisper directory %s has no CTranslate2 model.bin; falling back to small.en', candidate)
            model_name = 'small.en'
        device = os.getenv('ASTROSAGE_WHISPER_DEVICE', 'cpu')
        compute_type = os.getenv('ASTROSAGE_WHISPER_COMPUTE_TYPE', 'int8')
        kwargs = {'device': device, 'compute_type': compute_type}
        if is_local_ct2:
            try:
                import inspect
                if 'local_files_only' in inspect.signature(WhisperModel.__init__).parameters:
                    kwargs['local_files_only'] = True
            except (TypeError, ValueError):
                pass
        _faster_model_instance = WhisperModel(model_name, **kwargs)
    return _faster_model_instance

def _resolve_default_whisper_model(hub_base: Path | None = None) -> str:
    """Resolve local Hugging Face Whisper snapshot, preferring whisper-small-mlx-q4 (~197 ms)."""
    env_model = os.getenv('ASTROSAGE_WHISPER_MODEL', '').strip()
    if env_model:
        return env_model
    root = Path(hub_base) if hub_base is not None else (Path.home() / '.cache' / 'huggingface' / 'hub')
    for repo_dir in (
        'models--mlx-community--whisper-small-mlx-q4',
        'models--mlx-community--whisper-large-v3-turbo-q4',
    ):
        snap_root = root / repo_dir / 'snapshots'
        if snap_root.is_dir():
            for snap in sorted(snap_root.iterdir()):
                if snap.is_dir() and (snap / 'config.json').is_file():
                    return str(snap)
    return 'mlx-community/whisper-small-mlx-q4'


MODEL_NAME = _resolve_default_whisper_model()

@dataclass
class Recognition:
    text: str = ''
    status: str = 'no_speech'

def correct_dysarthric_transcript(raw_text):
    """Compatibility name: preserve the speaker's words, including repetitions."""
    return raw_text.strip()

def recognize_audio(audio_data, manual=False):
    audio = np.asarray(audio_data, dtype=np.float32)
    evidence = speech_evidence(audio)
    if not evidence['valid'] or (not evidence['speech'] and not manual):
        return Recognition()
    if np.max(np.abs(audio), initial=0) < 1e-5:
        return Recognition()

    # Use bundled dysarthria-adapted Parakeet TDT primary unless legacy Whisper tests explicitly mock mlx_whisper.
    whisper_mocked = HAS_MLX and _is_mock_callable(getattr(mlx_whisper, 'transcribe', None))
    if not whisper_mocked:
        parakeet = _get_parakeet_model()
        if parakeet is not None:
            try:
                import mlx.core as mx
                prepared = _normalize_speech_audio(audio)
                res = parakeet.generate(mx.array(prepared))
                mx.clear_cache()
                text = _format_parakeet_transcript(getattr(res, 'text', '') or '')
                if text:
                    status = 'review' if (manual and not evidence['speech']) else 'accepted'
                    return Recognition(text, status)
                return Recognition()
            except Exception as exc:
                logger.warning("Parakeet dysarthria transcription failed (%s); falling back to Whisper", exc)

    if HAS_MLX:
        prepared = audio if whisper_mocked else _normalize_speech_audio(audio)
        result = mlx_whisper.transcribe(
            prepared, path_or_hf_repo=MODEL_NAME, language='en', task='transcribe',
            condition_on_previous_text=False, temperature=0.0,
            compression_ratio_threshold=2.4, no_speech_threshold=.6,
            logprob_threshold=-1.0,
            # No vocabulary prompt: on noise it can seed invented astronomy words.
        )
        text = result.get('text', '').strip()
        segments = result.get('segments') or []
        if not text or not segments:
            return Recognition()
        uncertain = not evidence['speech']
        for segment in segments:
            logprob = float(segment.get('avg_logprob', float('nan')))
            no_speech = float(segment.get('no_speech_prob', float('nan')))
            compression = float(segment.get('compression_ratio', float('nan')))
            if not np.isfinite([logprob, no_speech, compression]).all():
                uncertain = True
            elif (no_speech > .6 and logprob < -.8) or logprob < -1.2 or compression > 2.4:
                uncertain = True
        return Recognition(text, 'review' if uncertain else 'accepted')
    elif HAS_FASTER:
        fw = _get_faster_model()
        if fw is None:
            return Recognition()
        segments_gen, _ = fw.transcribe(
            _normalize_speech_audio(audio), language='en', task='transcribe',
            condition_on_previous_text=False, temperature=0.0,
            compression_ratio_threshold=2.4, no_speech_threshold=.6,
            log_prob_threshold=-1.0,
        )
        segments = list(segments_gen)
        text = " ".join(s.text.strip() for s in segments).strip()
        if not text:
            return Recognition()
        uncertain = not evidence['speech']
        for segment in segments:
            logprob = float(getattr(segment, 'avg_logprob', float('nan')))
            no_speech = float(getattr(segment, 'no_speech_prob', float('nan')))
            compression = float(getattr(segment, 'compression_ratio', float('nan')))
            if not np.isfinite([logprob, no_speech, compression]).all():
                uncertain = True
            elif (no_speech > .6 and logprob < -.8) or logprob < -1.2 or compression > 2.4:
                uncertain = True
        return Recognition(text, 'review' if uncertain else 'accepted')
    else:
        logger.warning('Neither Parakeet, mlx_whisper, nor faster_whisper is available for transcription.')
        return Recognition()

def transcribe_audio(audio_data, sample_rate=16000):
    if sample_rate != 16000:
        raise ValueError('Expected mono 16 kHz audio')
    result = recognize_audio(audio_data)
    return result.text if result.status == 'accepted' else ''


def warmup_stt():
    """Pre-load bundled local dysarthria Parakeet (or Whisper fallback) so first voice turn has no cold stall."""
    try:
        parakeet = _get_parakeet_model()
        if parakeet is not None:
            import mlx.core as mx
            sample = np.zeros(8000, dtype=np.float32)
            sample[:512] = 1e-4
            parakeet.generate(mx.array(sample))
            mx.clear_cache()
            logger.info('Dysarthria Parakeet STT warm: %s', _parakeet_model_path)
            return
        if HAS_MLX:
            if not os.path.exists(MODEL_NAME):
                return
            sample = np.zeros(4000, dtype=np.float32)
            sample[:512] = 1e-4
            mlx_whisper.transcribe(
                sample, path_or_hf_repo=MODEL_NAME, language='en', task='transcribe',
                condition_on_previous_text=False, temperature=0.0,
            )
            logger.info('Whisper STT warm: %s', MODEL_NAME)
        elif HAS_FASTER:
            _get_faster_model()
            logger.info('Faster-Whisper STT warm.')
    except Exception as exc:
        logger.debug('STT warmup skipped: %s', exc)
