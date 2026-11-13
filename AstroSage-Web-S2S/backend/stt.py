"""Faithful transcription with independent non-speech rejection.

No fuzzy word replacement or inferred intent. This is a general Whisper model,
not a model fine-tuned or clinically validated for dysarthric speech.
"""
import os
import logging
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

def _get_faster_model():
    global _faster_model_instance
    if _faster_model_instance is None and HAS_FASTER:
        model_name = os.getenv('ASTROSAGE_WHISPER_CT2_MODEL') or os.getenv('ASTROSAGE_WHISPER_MODEL', 'small.en')
        candidate = Path(model_name)
        if candidate.exists() and candidate.is_dir() and not (candidate / 'model.bin').exists():
            logger.warning('Whisper directory %s has no CTranslate2 model.bin; falling back to small.en', candidate)
            model_name = 'small.en'
        device = os.getenv('ASTROSAGE_WHISPER_DEVICE', 'cpu')
        compute_type = os.getenv('ASTROSAGE_WHISPER_COMPUTE_TYPE', 'int8')
        _faster_model_instance = WhisperModel(model_name, device=device, compute_type=compute_type)
    return _faster_model_instance

MODEL_NAME = os.getenv('ASTROSAGE_WHISPER_MODEL', 'mlx-community/whisper-large-v3-turbo-q4')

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
    
    if HAS_MLX:
        result = mlx_whisper.transcribe(
            audio, path_or_hf_repo=MODEL_NAME, language='en', task='transcribe',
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
            audio, language='en', task='transcribe',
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
        logger.warning('Neither mlx_whisper nor faster_whisper is available for transcription.')
        return Recognition()

def transcribe_audio(audio_data, sample_rate=16000):
    if sample_rate != 16000:
        raise ValueError('Expected mono 16 kHz audio')
    result = recognize_audio(audio_data)
    return result.text if result.status == 'accepted' else ''


def warmup_stt():
    """Pre-load bundled local Whisper weights so the first voice turn has no cold-start stall."""
    try:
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
        logger.debug('Whisper STT warmup skipped: %s', exc)
