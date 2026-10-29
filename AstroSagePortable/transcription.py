"""Accurate local speech-to-text using faster-whisper."""

from __future__ import annotations

import logging
import os
import sys
from functools import lru_cache

if os.name == "nt":
    _dll_directories = []
    for _package_dir in (
        os.path.join(sys.prefix, "Lib", "site-packages", "nvidia", "cublas", "bin"),
        os.path.join(sys.prefix, "Lib", "site-packages", "nvidia", "cuda_nvrtc", "bin"),
        os.path.join(sys.prefix, "Lib", "site-packages", "nvidia", "cudnn", "bin"),
    ):
        if os.path.isdir(_package_dir):
            _dll_directories.append(os.add_dll_directory(_package_dir))

from faster_whisper import WhisperModel


logger = logging.getLogger(__name__)
MODEL_NAME = os.environ.get("ASTROSAGE_STT_MODEL", "small.en")
DEVICE = os.environ.get("ASTROSAGE_STT_DEVICE", "cpu").lower()


class TranscriptionError(RuntimeError):
    """Raised when local transcription cannot process an audio file."""


class NoSpeechDetected(TranscriptionError):
    """Raised when a recording contains no recognizable speech."""


@lru_cache(maxsize=2)
def _get_model(device: str, compute_type: str) -> WhisperModel:
    """Load and cache one local Whisper model configuration."""
    logger.info(
        "Loading local Whisper model %s on %s (%s)...",
        MODEL_NAME,
        device,
        compute_type,
    )
    return WhisperModel(MODEL_NAME, device=device, compute_type=compute_type)


def _transcribe_with(model: WhisperModel, audio_path: str) -> str:
    segments, info = model.transcribe(
        audio_path,
        language="en",
        task="transcribe",
        beam_size=3,
        best_of=3,
        temperature=0.0,
        vad_filter=True,
        vad_parameters={
            "min_speech_duration_ms": 180,
            "min_silence_duration_ms": 450,
            "speech_pad_ms": 300,
        },
        condition_on_previous_text=False,
        compression_ratio_threshold=2.4,
        log_prob_threshold=-1.0,
        no_speech_threshold=0.55,
        initial_prompt=(
            "Astronomy, astrophysics, cosmology, dark matter, stars, galaxies, "
            "black holes, and space science."
        ),
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    text = " ".join(text.split())
    logger.info(
        "Whisper transcription complete: language=%s probability=%.2f text=%r",
        info.language,
        info.language_probability,
        text,
    )
    return text


def transcribe_audio(audio_path: str) -> str:
    """Transcribe a microphone WAV file locally with Whisper VAD filtering."""
    if not audio_path or not os.path.isfile(audio_path):
        raise TranscriptionError(f"Audio file does not exist: {audio_path}")

    try:
        if DEVICE == "cuda":
            try:
                text = _transcribe_with(_get_model("cuda", "int8_float16"), audio_path)
            except Exception as gpu_error:
                logger.warning("CUDA Whisper unavailable (%s); using CPU int8.", gpu_error)
                text = _transcribe_with(_get_model("cpu", "int8"), audio_path)
        else:
            text = _transcribe_with(_get_model("cpu", "int8"), audio_path)
    except TranscriptionError:
        raise
    except Exception as exc:
        raise TranscriptionError(f"Local Whisper transcription failed: {exc}") from exc

    if not text:
        raise NoSpeechDetected("No speech detected.")
    return text


def warm_up() -> None:
    """Load the selected recognizer before the first user turn."""
    try:
        if DEVICE == "cuda":
            try:
                _get_model("cuda", "int8_float16")
                return
            except Exception as exc:
                logger.warning("CUDA Whisper warm-up unavailable: %s", exc)
        _get_model("cpu", "int8")
    except Exception as exc:
        logger.warning("Whisper warm-up deferred until the first turn: %s", exc)
