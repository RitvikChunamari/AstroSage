"""Local Qwen3-TTS on Apple Silicon; emits browser-compatible mono PCM WAV."""
import asyncio
import io
import logging
import os
import re
import threading
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

logger = logging.getLogger("uvicorn.error")


class Qwen3TTS:
    def __init__(self):
        self.model_id = os.getenv("QWEN3_TTS_MODEL", "mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit")
        self.voice = os.getenv("QWEN3_TTS_VOICE", "Ryan")
        self.language = os.getenv("QWEN3_TTS_LANGUAGE", "English")
        # MLX model loading and inference stay on the same serialized worker.
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="qwen3-tts")
        self.model = None

    def _load(self):
        if self.model is None:
            from mlx_audio.tts.utils import load_model
            self.model = load_model(self.model_id)
            if self.voice.lower() not in [s.lower() for s in self.model.supported_speakers]:
                raise ValueError(f"Unsupported Qwen3 voice: {self.voice}")
        return self.model

    async def initialize(self):
        await asyncio.get_running_loop().run_in_executor(self.executor, self._load)
        logger.info("Qwen3-TTS ready: %s, voice=%s", self.model_id, self.voice)

    @staticmethod
    def _clean_text(text):
        text = re.sub(r'^(ah|oh|well|alas|hmm)[,\s!.-]+', '', text.strip(), flags=re.I)
        text = re.sub(r'\b(ah|alas)[,\s!.-]+', ' ', text, flags=re.I)
        return text.replace("’", "'").replace("—", ", ").replace("--", ", ").strip()

    def _generate_wav_sync(self, text, cancelled):
        if cancelled.is_set():
            return b""
        model = self._load()
        chunks = []
        sample_rate = None
        generation = model.generate_custom_voice(
            text=text, speaker=self.voice, language=self.language,
            temperature=0.7, max_tokens=2048, verbose=False,
            stream=True, streaming_interval=0.5,
        )
        try:
            for result in generation:
                if cancelled.is_set():
                    return b""
                sample_rate = result.sample_rate
                chunks.append(np.asarray(result.audio, dtype=np.float32).reshape(-1))
        finally:
            generation.close()
        if not chunks:
            raise RuntimeError("Qwen3-TTS produced no audio")
        samples = np.concatenate(chunks)
        if not samples.size or not np.isfinite(samples).all():
            raise RuntimeError("Qwen3-TTS produced invalid audio")
        pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype('<i2')
        output = io.BytesIO()
        with wave.open(output, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm.tobytes())
        logger.info("Qwen3-TTS generated %.2fs of speech", samples.size / sample_rate)
        return output.getvalue()

    async def generate_audio(self, text):
        text = self._clean_text(text)
        if not text:
            return b""
        cancelled = threading.Event()
        try:
            return await asyncio.get_running_loop().run_in_executor(
                self.executor, self._generate_wav_sync, text, cancelled
            )
        except asyncio.CancelledError:
            cancelled.set()
            raise

    def close(self):
        self.executor.shutdown(wait=True, cancel_futures=True)


class ProfessionalTTS:
    """Standardized high-fidelity voice synthesis powered by hexgrad/Kokoro-82M.

    Fixed Kokoro speaker and pace, CPU inference, bounded exact-audio reuse.
    Emits browser-compatible mono PCM WAV without touching STT / dysarthric transcription.
    """
    MODEL_ID = "hexgrad/Kokoro-82M"

    def __init__(self):
        from pathlib import Path
        from collections import OrderedDict
        self.base_dir = Path(__file__).resolve().parent
        self.voice = os.getenv('ASTROSAGE_VOICE', 'af_heart')
        self.language = 'en-gb' if self.voice.startswith('b') else 'en-us'
        self.speed = 1.0
        self.model = None
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix='planetarium-voice')
        self.cache = OrderedDict()
        self.cache_bytes = 0
        self.cache_limit = 32 * 1024 * 1024

    def _load(self):
        if self.model is None:
            import onnxruntime as ort
            from kokoro_onnx import Kokoro
            from kokoro_onnx.config import EspeakConfig
            options = ort.SessionOptions()
            # Avoid competing with the language model for every CPU core.
            options.intra_op_num_threads = 4
            options.inter_op_num_threads = 1
            session = ort.InferenceSession(
                str(self.base_dir / 'kokoro-v1.0.onnx'), sess_options=options,
                providers=['CPUExecutionProvider'],
            )
            self.model = Kokoro.from_session(
                session, str(self.base_dir / 'voices-v1.0.bin'),
                espeak_config=EspeakConfig(data_path=os.getenv('ASTROSAGE_ESPEAK_DATA')),
            )
            if self.voice not in self.model.get_voices():
                # Fallback to first available voice if specified voice missing
                voices = self.model.get_voices()
                self.voice = 'af_heart' if 'af_heart' in voices else (voices[0] if voices else self.voice)
        return self.model

    async def initialize(self):
        await asyncio.get_running_loop().run_in_executor(self.executor, self._load)
        # Warm up kernels before accepting a visitor's first question.
        await self.generate_audio('Welcome to the planetarium.')
        logger.info('Planetarium voice ready: hexgrad/Kokoro-82M, voice=%s, lang=%s, pace=%.2f', self.voice, self.language, self.speed)

    @staticmethod
    def _clean_text(text):
        text = text.replace('’', "'").replace('—', ', ').replace('…', '.')
        text = re.sub(r'[!]+', '.', text)
        text = re.sub(r'\.{2,}', '.', text)
        return re.sub(r'\s+', ' ', text).strip()

    def _generate_wav_sync(self, text, cancelled):
        if cancelled.is_set():
            return b''
        key = (self.voice, self.language, self.speed, text)
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        samples, rate = self._load().create(
            text, voice=self.voice, lang=self.language, speed=self.speed,
        )
        if cancelled.is_set():
            return b''
        samples = np.asarray(samples, dtype=np.float32).reshape(-1)
        if not samples.size or not np.isfinite(samples).all():
            raise RuntimeError('Speech engine produced invalid audio')
        pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype('<i2')
        output = io.BytesIO()
        with wave.open(output, 'wb') as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(pcm.tobytes())
        audio = output.getvalue()
        if len(audio) <= self.cache_limit:
            while self.cache and self.cache_bytes + len(audio) > self.cache_limit:
                _, evicted = self.cache.popitem(last=False)
                self.cache_bytes -= len(evicted)
            self.cache[key] = audio
            self.cache_bytes += len(audio)
        return audio

    async def generate_audio(self, text):
        text = self._clean_text(text)
        if not text:
            return b''
        cancelled = threading.Event()
        try:
            return await asyncio.get_running_loop().run_in_executor(
                self.executor, self._generate_wav_sync, text, cancelled,
            )
        except asyncio.CancelledError:
            cancelled.set()
            raise

    def close(self):
        self.executor.shutdown(wait=True, cancel_futures=True)
