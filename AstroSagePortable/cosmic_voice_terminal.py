"""CosmicVoiceTerminal: a fully local Gradio voice interface."""

from __future__ import annotations

import logging
import os
import struct
import tempfile
import threading
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor
from typing import Any

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")
import gradio as gr
import numpy as np

from llm_client import LLMClientError, LocalLLMClient
from ambient_music import AmbientMusic
from transcription import NoSpeechDetected, TranscriptionError, transcribe_audio, warm_up
from tts import LocalTTSEngine, TTSError


LOG_FILE = os.path.join(os.path.dirname(__file__), "cosmic_voice_terminal.log")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler(LOG_FILE, encoding="utf-8")],
)
logger = logging.getLogger(__name__)

CSS = """
body, .gradio-container {
    background: #030308 !important;
    color: #e6f7ff !important;
    font-family: Inter, ui-sans-serif, system-ui, sans-serif;
}
.cosmic-shell {
    max-width: 1100px;
    margin: 0 auto;
    padding: 24px;
    background: radial-gradient(circle at 50% -20%, #18235c 0%, #030308 52%);
}
.cosmic-card {
    background: rgba(13, 17, 23, 0.8) !important;
    border: 1px solid #4f46e5 !important;
    box-shadow: 0 0 24px rgba(0, 242, 254, 0.16), inset 0 0 28px rgba(79, 70, 229, 0.08);
    border-radius: 16px !important;
}
.cosmic-title {
    color: #00f2fe;
    letter-spacing: .08em;
    text-shadow: 0 0 14px rgba(0, 242, 254, .65);
}
.cosmic-subtitle, .status-box {
    color: #a5b4fc;
}
button {
    border-color: #00f2fe !important;
}
"""


class CosmicVoiceTerminal:
    """Owns local model, TTS, and the Gradio event handler."""

    def __init__(self) -> None:
        self.llm = LocalLLMClient(model_name="astrosage-8b-q4")
        self.tts = LocalTTSEngine()
        self.ambient = AmbientMusic(
            os.path.join(os.path.dirname(__file__), "ambient_cosmic_loop.wav")
        )
        self.ambient.create_loop(self.ambient.path)
        self._turn_lock = threading.Lock()
        self._worker_pool = ThreadPoolExecutor(max_workers=1)
        self._jobs: dict[str, tuple[list[dict[str, str]], str, str]] = {}
        self._jobs_lock = threading.Lock()
        threading.Thread(target=warm_up, name="whisper-warmup", daemon=True).start()

    def process_voice_turn(
        self, audio_path: str | None, history: list[dict[str, str]] | None
    ) -> tuple[list[dict[str, str]], str, str]:
        """Transcribe, answer, speak synchronously, and update the chat log."""
        history = list(history or [])
        if not audio_path:
            return history, "Awaiting a microphone transmission...", ""

        if not self._turn_lock.acquire(blocking=False):
            return history, "Still completing the previous cosmic transmission.", ""
        try:
            logger.info("Transcribing audio locally with Whisper: %s", audio_path)
            user_text = transcribe_audio(audio_path)
            logger.info("Transcript: %s", user_text)
            history.append({"role": "user", "content": user_text})
            logger.info("Processing stellar data...")
            response = self.llm.send_message(user_text)
            history.append({"role": "assistant", "content": response})
            logger.info("Synthesizing cosmic voice...")
            self.ambient.duck(True)
            try:
                self.tts.speak(response)
            finally:
                self.ambient.duck(False)
            return history, "Transmission complete. Ask another question.", user_text
        except NoSpeechDetected:
            logger.info("No speech detected; keeping the conversation unchanged.")
            return history, "I did not catch that. Take your time and try again.", ""
        except (TranscriptionError, LLMClientError, TTSError) as exc:
            logger.error("Voice turn failed: %s", exc)
            history.append({"role": "assistant", "content": f"Local system error: {exc}"})
            return history, f"Transmission interrupted: {exc}", ""
        finally:
            self._turn_lock.release()

    @staticmethod
    def recording_started() -> str:
        return "Hands-free mode active. Speak naturally; silence sends each turn."

    @staticmethod
    def _write_audio_chunk(chunks: list[np.ndarray], sample_rate: int) -> str:
        samples = np.concatenate(chunks).astype(np.float32)
        samples = np.clip(samples, -1.0, 1.0)
        pcm = (samples * 32767).astype(np.int16)
        output = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
        output.close()
        with wave.open(output.name, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(struct.pack(f"<{len(pcm)}h", *pcm))
        return output.name

    def process_stream_audio(
        self,
        audio_data: tuple[int, np.ndarray] | None,
        history: list[dict[str, str]] | None,
        vad_state: dict[str, Any] | None,
    ) -> tuple[list[dict[str, str]], str, str, dict[str, Any]]:
        """Continuously detect speech, submit after silence, and keep listening."""
        history = list(history or [])
        state = vad_state or {
            "chunks": [],
            "sample_rate": 16000,
            "speech_started": False,
            "silent_chunks": 0,
            "last_transcript": "",
            "job_id": "",
        }
        last_transcript = state.get("last_transcript", "")
        job_id = state.get("job_id", "")
        if job_id:
            with self._jobs_lock:
                completed = self._jobs.pop(job_id, None)
            if completed is not None:
                history, status, transcript = completed
                state["job_id"] = ""
                state["last_transcript"] = transcript
                last_transcript = transcript
                return history, status, transcript, state
            return history, "Processing your cosmic answer...", last_transcript, state
        if not audio_data:
            return history, "Hands-free mode active. Listening...", last_transcript, state

        sample_rate, samples = audio_data
        samples = np.asarray(samples)
        if samples.ndim > 1:
            samples = samples.mean(axis=1)
        samples = samples.astype(np.float32)
        if samples.size == 0:
            return history, "Hands-free mode active. Listening...", last_transcript, state
        if np.max(np.abs(samples)) > 1.5:
            samples /= 32768.0

        rms = float(np.sqrt(np.mean(np.square(samples))))
        state["sample_rate"] = int(sample_rate)
        state["chunks"].append(samples)
        # Keep the client-side state bounded during pauses and long turns.
        state["chunks"] = state["chunks"][-160:]
        voice_threshold = 0.018
        if rms >= voice_threshold:
            state["speech_started"] = True
            state["silent_chunks"] = 0
            return history, "Listening to your cosmic query...", last_transcript, state

        if not state["speech_started"]:
            state["chunks"] = state["chunks"][-2:]
            return history, "Hands-free mode active. Listening...", last_transcript, state

        state["silent_chunks"] += 1
        if state["silent_chunks"] < 4:
            return (
                history,
                "I hear you. Waiting for the end of your sentence...",
                last_transcript,
                state,
            )

        utterance_path = self._write_audio_chunk(state["chunks"], state["sample_rate"])
        state = {
            "chunks": [],
            "sample_rate": 16000,
            "speech_started": False,
            "silent_chunks": 0,
            "last_transcript": last_transcript,
            "job_id": uuid.uuid4().hex,
        }
        job_id = state["job_id"]

        def run_turn() -> None:
            try:
                result = self.process_voice_turn(utterance_path, history)
                with self._jobs_lock:
                    self._jobs[job_id] = result
            finally:
                if os.path.exists(utterance_path):
                    os.unlink(utterance_path)

        self._worker_pool.submit(run_turn)
        return (
            history,
            "Processing your cosmic transmission...",
            last_transcript,
            state,
        )

    def build(self) -> gr.Blocks:
        self.ambient.start()
        with gr.Blocks(title="CosmicVoiceTerminal") as demo:
            with gr.Column(elem_classes="cosmic-shell"):
                gr.Markdown(
                    "# 🌌 ASTRALSAGE: COSMIC INTELLIGENCE TERMINAL\n"
                    "### 100% offline cosmological assistant — your voice stays local.",
                    elem_classes="cosmic-title",
                )
                with gr.Column(elem_classes="cosmic-card"):
                    chatbot = gr.Chatbot(
                        label="COSMIC DIALOGUE LOG",
                        height=520,
                    )
                    status = gr.Textbox(
                        value="Awaiting a microphone transmission...",
                        label="SYSTEM STATUS",
                        interactive=False,
                        elem_classes="status-box",
                    )
                    transcript = gr.Textbox(
                        label="LAST TRANSCRIPTION (LOCAL)",
                        placeholder="Your recognized speech will appear here...",
                        interactive=False,
                    )
                    audio = gr.Audio(
                        sources="microphone",
                        type="numpy",
                        streaming=True,
                        label="VOICE UPLINK",
                    )
                    audio.start_recording(
                        self.recording_started,
                        outputs=status,
                    )
                    vad_state = gr.State(
                        {
                            "chunks": [],
                            "sample_rate": 16000,
                            "speech_started": False,
                            "silent_chunks": 0,
                            "job_id": "",
                        }
                    )
                    audio.stream(
                        self.process_stream_audio,
                        inputs=[audio, chatbot, vad_state],
                        outputs=[chatbot, status, transcript, vad_state],
                        stream_every=0.30,
                        show_progress="hidden",
                    )
        return demo.queue(default_concurrency_limit=1, max_size=8)


def main() -> None:
    CosmicVoiceTerminal().build().launch(
        css=CSS,
        theme=gr.themes.Base(),
        server_name="127.0.0.1",
        server_port=7860,
        share=False,
        show_error=True,
    )


if __name__ == "__main__":
    main()
