"""Offline text-to-speech adapter using the operating system voice engine."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import threading

import pyttsx3

try:
    import pygame
except ImportError:
    pygame = None


class TTSError(RuntimeError):
    """Raised when speech synthesis fails."""


class TTS:
    """Small reusable wrapper around pyttsx3."""

    def __init__(self, rate: int = 175, volume: float = 1.0) -> None:
        try:
            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", rate)
            self._engine.setProperty("volume", volume)
        except Exception as exc:
            raise TTSError(f"Could not initialize the speech engine: {exc}") from exc

    def speak(self, text: str) -> None:
        """Speak text synchronously, so turns remain ordered."""
        try:
            self._engine.say(text)
            self._engine.runAndWait()
        except Exception as exc:
            raise TTSError(f"Could not speak response: {exc}") from exc

    def close(self) -> None:
        """Release the speech engine if its backend supports stopping."""
        try:
            self._engine.stop()
        except Exception:
            pass


class LocalTTSEngine(TTS):
    """Natural local Piper voice with a pyttsx3 fallback."""

    def __init__(self, rate: int = 220, volume: float = 1.0) -> None:
        self._lock = threading.Lock()
        self._piper = shutil.which("piper")
        self._piper_model = os.environ.get(
            "ASTROSAGE_PIPER_MODEL",
            os.path.join(os.path.dirname(__file__), "voices", "en_US-lessac-medium.onnx"),
        )
        self._fallback = TTS(rate=rate, volume=volume)

    def speak(self, text: str) -> None:
        with self._lock:
            if self._piper and os.path.isfile(self._piper_model):
                output_path = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
                try:
                    subprocess.run(
                        [
                            self._piper,
                            "--model",
                            self._piper_model,
                            "--output_file",
                            output_path,
                        ],
                        input=text,
                        text=True,
                        check=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.PIPE,
                        timeout=30,
                    )
                    self._play_wav(output_path)
                    return
                except (OSError, subprocess.SubprocessError) as exc:
                    raise TTSError(f"Piper voice failed: {exc}") from exc
                finally:
                    if os.path.exists(output_path):
                        os.unlink(output_path)
            self._fallback.speak(text)

    @staticmethod
    def _play_wav(path: str) -> None:
        if pygame is None:
            raise TTSError("pygame is required to play Piper audio.")
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            channel = pygame.mixer.find_channel()
            if channel is None:
                raise TTSError("No audio channel is available for the Piper voice.")
            channel.play(pygame.mixer.Sound(path))
            while channel.get_busy():
                pygame.time.Clock().tick(60)
        except pygame.error as exc:
            raise TTSError(f"Could not play Piper audio: {exc}") from exc

    def close(self) -> None:
        self._fallback.close()
