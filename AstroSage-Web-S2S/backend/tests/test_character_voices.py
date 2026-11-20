import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

import numpy as np
from fastapi.testclient import TestClient


def _write_dummy_wav(path: Path, sr: int = 24000, dur_s: float = 0.25):
    t = np.arange(int(sr * dur_s), dtype=np.float32) / sr
    pcm = (np.clip(0.25 * np.sin(2.0 * np.pi * 160.0 * t), -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class CharacterVoiceTests(unittest.IsolatedAsyncioTestCase):
    def test_character_registry_defines_experienced_astrophysicist_and_previous_voices(self):
        from services.voice_characters import (
            VOICE_CHARACTERS,
            get_voice_character,
            list_voice_characters,
            normalize_character_id,
            resolve_character_anchor,
        )

        chars = list_voice_characters()
        ids = [c["id"] for c in chars]
        self.assertIn("experienced_astrophysicist", ids)
        self.assertIn("cosmic_expert", ids)
        self.assertIn("astrosage", ids)
        self.assertIn("astrosage_classic", ids)
        self.assertNotIn("cosmic_poet", ids)
        self.assertNotIn("astrophysicist_host", ids)

        exp = get_voice_character("experienced_astrophysicist")
        cosmic = get_voice_character("cosmic_expert")
        self.assertEqual(exp["name"], "Experienced Astrophysicist")
        self.assertEqual(cosmic["name"], "Cosmic Expert")
        self.assertEqual(exp["engine"], "chatterbox")
        self.assertEqual(cosmic["engine"], "chatterbox")
        self.assertTrue(exp["persona_prompt"])
        self.assertTrue(cosmic["persona_prompt"])
        self.assertEqual(normalize_character_id("Expeirenced astrophysisst"), "experienced_astrophysicist")
        self.assertEqual(normalize_character_id("Cosmic Expert"), "cosmic_expert")
        for c in chars:
            self.assertIn("Astro Sage", c["sample_text"])
            self.assertTrue(c["sample_text"].startswith("Hi"))
            self.assertNotIn("voicedesign", c["subtitle"].lower())
            self.assertNotIn("voicedesign", c["inspiration"].lower())

        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp)
            _write_dummy_wav(cdir / "experienced_astrophysicist.wav")
            (cdir / "manifest.json").write_text(json.dumps({
                "characters": {
                    "experienced_astrophysicist": {
                        "file": "experienced_astrophysicist.wav",
                        "text": "And there are two implacable enemies in that room.",
                        "sample_rate": 24000,
                    }
                }
            }))
            anchor = resolve_character_anchor("experienced_astrophysicist", characters_dir=cdir)
            self.assertIsNotNone(anchor)
            self.assertTrue(anchor["ref_audio"].endswith("experienced_astrophysicist.wav"))
            self.assertIn("implacable enemies", anchor["ref_text"])

    async def test_qwen3_streams_character_anchor_pcm_incrementally(self):
        from tts import Qwen3TTS, ProfessionalTTS

        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp)
            _write_dummy_wav(cdir / "experienced_astrophysicist.wav")
            (cdir / "manifest.json").write_text(json.dumps({
                "characters": {
                    "experienced_astrophysicist": {
                        "file": "experienced_astrophysicist.wav",
                        "text": "And there are two implacable enemies in that room.",
                        "sample_rate": 24000,
                    }
                }
            }))
            qwen = Qwen3TTS(
                model_id="mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit",
                characters_dir=cdir,
            )
            calls = []

            class FakeBaseModel:
                sample_rate = 24000
                config = SimpleNamespace(tts_model_type="base")

                def generate(self, **kwargs):
                    calls.append(kwargs)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * 0.2, sample_rate=24000)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * -0.2, sample_rate=24000)

            qwen.model = FakeBaseModel()
            qwen.set_character("experienced_astrophysicist")
            self.assertTrue(qwen.supports_streaming)
            try:
                pcm_chunks = []
                async for frame in qwen.stream_audio("Every pinprick of starlight tells a story."):
                    pcm_chunks.append(frame)
                self.assertEqual(len(pcm_chunks), 2)
                self.assertEqual(len(b"".join(pcm_chunks)), 4800 * 2)
                self.assertTrue(calls[0]["stream"])
                self.assertLessEqual(calls[0]["streaming_interval"], 0.4)
                self.assertLessEqual(calls[0]["repetition_penalty"], 1.15)
                self.assertEqual(calls[0]["ref_text"], "And there are two implacable enemies in that room.")
            finally:
                qwen.close()

            from tts import _polish_voice_audio
            short = np.array([0.0, 0.1, -0.1], dtype=np.float32)
            self.assertTrue(np.array_equal(_polish_voice_audio(short, 24000), short))
            t_vec = np.arange(4800, dtype=np.float32) / 24000.0
            noisy = 0.05 + 0.15 * np.sin(2.0 * np.pi * 220.0 * t_vec).astype(np.float32)
            polished = _polish_voice_audio(noisy, 24000)
            self.assertEqual(polished.shape, noisy.shape)
            self.assertTrue(np.isfinite(polished).all())
            self.assertLess(abs(float(np.mean(polished))), 0.01)
            self.assertLessEqual(float(np.max(np.abs(polished))), 0.90)

            prof = ProfessionalTTS()
            prof._chatterbox_tts = __import__("tts").ChatterboxTTS(characters_dir=cdir)
            cb_calls = []

            class FakeChatterboxModel:
                sample_rate = 24000
                _conds = None

                def prepare_conditionals(self, path):
                    self._conds = {"path": path}

                def stream_generate(self, **kwargs):
                    cb_calls.append(kwargs)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * 0.25, sample_rate=24000)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * -0.25, sample_rate=24000)

                def generate(self, **kwargs):
                    cb_calls.append(kwargs)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * 0.25, sample_rate=24000)

            prof._chatterbox_tts.model = FakeChatterboxModel()
            prof._qwen_tts = Qwen3TTS(model_id="mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit", characters_dir=cdir)
            prof._qwen_tts.model = FakeBaseModel()
            try:
                engine = prof.set_character("experienced_astrophysicist")
                self.assertEqual(engine, "chatterbox")
                self.assertEqual(prof.active_character, "experienced_astrophysicist")
                self.assertTrue(prof.supports_streaming)
                self.assertEqual(prof.sample_rate, 24000)
                cb_chunks = []
                async for ch in prof.stream_audio("Imagine a dark sky."):
                    cb_chunks.append(ch)
                self.assertEqual(len(cb_chunks), 2)
                self.assertIsNotNone(cb_calls[0])
                prof.set_character("cosmic_expert")
                self.assertEqual(prof.active_engine, "chatterbox")
                self.assertEqual(prof.sample_rate, 24000)
                prof.set_character("astrosage")
                self.assertEqual(prof.active_engine, "kokoro")
                self.assertEqual(prof.sample_rate, 24000)
                prof.set_character("astrosage_classic")
                self.assertEqual(prof.active_engine, "kokoro")
                self.assertEqual(prof.sample_rate, 24000)
            finally:
                prof.close()

    def test_chatterbox_load_requires_and_loads_s3tokenizer_weights(self):
        import mlx.core as mx
        import tts as tts_module

        with tempfile.TemporaryDirectory() as tmp:
            s3_file = Path(tmp) / "s3.safetensors"
            mx.save_safetensors(str(s3_file), {"weight": mx.array([1.0, 2.0], dtype=mx.float32)})
            loaded_calls = []

            class FakeTok:
                def load_weights(self, items, strict=False):
                    loaded_calls.append((dict(items), strict))

                def parameters(self):
                    return []

            cb = tts_module.ChatterboxTTS(model_id=tmp)
            fake_loaded = SimpleNamespace(sample_rate=24000, _s3tokenizer=FakeTok())
            with patch.dict("os.environ", {"ASTROSAGE_S3TOKENIZER_PATH": str(s3_file)}), patch(
                "mlx_audio.tts.utils.load_model", return_value=fake_loaded
            ):
                model = cb._load()
            self.assertIs(model, fake_loaded)
            self.assertEqual(len(loaded_calls), 1)
            self.assertIn("weight", loaded_calls[0][0])

            cb_missing = tts_module.ChatterboxTTS(model_id=tmp)
            with patch.dict("os.environ", {"ASTROSAGE_S3TOKENIZER_PATH": ""}), patch.object(
                tts_module, "_resolve_s3tokenizer_weights_path", return_value=None
            ), patch("mlx_audio.tts.utils.load_model", return_value=SimpleNamespace(_s3tokenizer=FakeTok())):
                with self.assertRaisesRegex(RuntimeError, "S3TokenizerV2 weights missing"):
                    cb_missing._load()

    async def test_llm_persona_prompt_omits_callsign_and_supports_llama3_raw_template(self):
        from llm import AstroSageLLM, format_llama3_chat_prompt

        llm = AstroSageLLM()
        llm.set_persona(character_id="experienced_astrophysicist", explorer_name="Ritvik")
        prompt = llm.SYSTEM_PROMPT
        self.assertLess(len(prompt), 1200)
        self.assertIn("never address the user by any name, username, or callsign", prompt.lower())

        # 1) Standard /api/chat path: persona style cue is present, callsign is NEVER injected
        captured = {}

        class FakeResp:
            status_code = 200
            async def __aenter__(self): return self
            async def __aexit__(self, *a): return False
            async def aiter_lines(self):
                yield json.dumps({"message": {"content": "[emotion:wonder] Stars fuse hydrogen into helium."}, "done": True})

        class FakeClient:
            def stream(self, _m, _u, json=None):
                captured["url"] = _u
                captured["payload"] = json
                return FakeResp()

        llm._model_resolved = True
        llm._get_client = lambda: FakeClient()
        out = [c async for c in llm.generate_response_stream("Why do stars shine?")]
        self.assertIn("Stars fuse hydrogen", "".join(out))
        sys_msg = captured["payload"]["messages"][0]["content"]
        self.assertNotIn("Ritvik", sys_msg)
        self.assertIn("unhurried authority", sys_msg.lower())

        # 2) Llama-3 raw template auto-detection when Ollama model has TEMPLATE {{ .Prompt }}
        llm_raw = AstroSageLLM()
        llm_raw.set_persona(character_id="cosmic_expert", explorer_name="Stargazer")
        raw_captured = {}

        class FakeTagsResp:
            status_code = 200
            def json(self): return {"models": [{"name": "astrosage:8b"}]}

        class FakeShowResp:
            status_code = 200
            def json(self):
                return {"template": "{{ .Prompt }}", "details": {"family": "llama"}, "capabilities": ["completion"]}

        class FakeGenResp:
            status_code = 200
            async def __aenter__(self): return self
            async def __aexit__(self, *a): return False
            async def aiter_lines(self):
                yield json.dumps({"response": "[emotion:excited] Mars is covered in iron rust!", "done": True})

        class FakeRawClient:
            async def get(self, _u, **_kw): return FakeTagsResp()
            async def post(self, _u, **_kw): return FakeShowResp()
            def stream(self, _m, url, json=None):
                raw_captured["url"] = url
                raw_captured["payload"] = json
                return FakeGenResp()

        llm_raw._get_client = lambda: FakeRawClient()
        raw_out = [c async for c in llm_raw.generate_response_stream("Why is Mars red?")]
        self.assertIn("iron rust", "".join(raw_out))
        self.assertTrue(llm_raw._use_llama3_raw_chat)
        self.assertTrue(raw_captured["url"].endswith("/api/generate"))
        self.assertTrue(raw_captured["payload"]["raw"])
        raw_prompt = raw_captured["payload"]["prompt"]
        self.assertTrue(raw_prompt.startswith("<|start_header_id|>system<|end_header_id|>"))
        self.assertNotIn("<|begin_of_text|><|begin_of_text|>", raw_prompt)
        self.assertIn("<|start_header_id|>assistant<|end_header_id|>", raw_prompt)
        self.assertNotIn("The visitor's name is", raw_prompt)
        formatted = format_llama3_chat_prompt([{"role": "system", "content": "Hi"}, {"role": "user", "content": "Yo"}])
        self.assertIn("<|eot_id|><|start_header_id|>user<|end_header_id|>", formatted)

    async def test_chatterbox_emotion_delivery_and_full_sentence_streaming(self):
        from speech_pipeline import stream_answer
        from tts import ChatterboxTTS, ProfessionalTTS

        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp)
            _write_dummy_wav(cdir / "experienced_astrophysicist.wav")
            (cdir / "manifest.json").write_text(json.dumps({
                "characters": {
                    "experienced_astrophysicist": {
                        "file": "experienced_astrophysicist.wav",
                        "text": "Anchor text.",
                        "sample_rate": 24000,
                    }
                }
            }))
            cb = ChatterboxTTS(characters_dir=cdir)
            cb.set_character("experienced_astrophysicist")
            calls = []

            class FakeCB:
                sample_rate = 24000
                _conds = None
                def prepare_conditionals(self, path): self._conds = {"path": path}
                def stream_generate(self, **kwargs):
                    calls.append(kwargs)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * 0.2, sample_rate=24000)
                def generate(self, **kwargs):
                    calls.append(kwargs)
                    yield SimpleNamespace(audio=np.ones(2400, dtype=np.float32) * 0.2, sample_rate=24000)

            cb.model = FakeCB()
            prof = ProfessionalTTS()
            prof._chatterbox_tts = cb
            prof.set_character("experienced_astrophysicist")
            try:
                self.assertFalse(cb.prefers_clause_flush)
                self.assertFalse(prof.prefers_clause_flush)

                # stream_answer must keep the whole sentence intact instead of chopping at the comma,
                # and Chatterbox must keep delivery natural (no theatrical [dramatic]/[surprised]/[whispering] tags)
                async def chunks():
                    yield "A black hole is a region where matter is packed tightly, "
                    yield "stopping even light from escaping."

                async def noop(_x): pass
                await stream_answer(chunks(), prof, noop, noop, emotion="dramatic")
                self.assertEqual(len(calls), 1)
                self.assertFalse(calls[0]["text"].startswith("["))
                self.assertIn("A black hole is a region where matter is packed tightly, stopping even light from escaping.", calls[0]["text"])
                self.assertGreaterEqual(calls[0]["temperature"], 0.63)

                # Different emotions stay natural and non-dramatized while preserving subtle cadence differences
                await cb.generate_audio("Mars is red because iron dust on its surface oxidized over billions of years.", emotion="happy")
                await cb.generate_audio("In about five billion years, the Sun will run low on hydrogen and expand.", emotion="sad")
                self.assertFalse(calls[1]["text"].startswith("["))
                self.assertFalse(calls[2]["text"].startswith("["))
                self.assertGreater(calls[1]["temperature"], calls[2]["temperature"])
            finally:
                prof.close()

    def test_characters_rest_and_ws_set_persona(self):
        import server

        client = TestClient(server.app)
        resp = client.get("/api/voice/characters")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertGreaterEqual(len(body["characters"]), 3)

        prev_char = getattr(server.tts, "active_character", "astrosage")
        try:
            with patch.object(server.tts, "generate_audio", return_value=b"RIFF0000WAVEfmt \x10\x00\x00\x00data\x00\x00\x00\x00"):
                prev_resp = client.post("/api/voice/characters/experienced_astrophysicist/preview")
                self.assertEqual(prev_resp.status_code, 200)
                self.assertEqual(prev_resp.headers["content-type"], "audio/wav")

            with client.websocket_connect("/ws") as ws:
                ws.send_json({"type": "set_persona", "character": "experienced_astrophysicist", "explorer_name": "Ritvik"})
                ack = ws.receive_json()
                self.assertEqual(ack["type"], "persona_state")
                self.assertEqual(ack["character"]["id"], "experienced_astrophysicist")
                self.assertEqual(ack["explorer_name"], "Ritvik")
        finally:
            if hasattr(server.tts, "set_character"):
                server.tts.set_character(prev_char)

    async def test_wsola_stream_continuity_and_warm_raw_kv_cache(self):
        from tts import _wsola_stitch_overlap, _StreamPcmConditioner
        from llm import AstroSageLLM

        # 1) WSOLA stitches a phase-shifted second synthesis chunk with tiny step discontinuity
        sr = 24000
        t0 = np.arange(8000, dtype=np.float32) / float(sr)
        wav0 = 0.4 * np.sin(2.0 * np.pi * 160.0 * t0).astype(np.float32)
        hold = 720
        emit0 = wav0[:-hold]
        tail0 = wav0[-hold:]
        anchor = len(wav0) - hold

        # Shift waveform phase by 27 samples (non-aligned boundary) to simulate independent CFM noise draw
        t1 = np.arange(16000, dtype=np.float32) / float(sr)
        shift_samples = 27
        wav1 = 0.4 * np.sin(2.0 * np.pi * 160.0 * (t1 - (shift_samples / float(sr)))).astype(np.float32)
        naive_step = abs(float(wav1[anchor] - emit0[-1]))
        self.assertGreater(naive_step, 0.08)

        emitted1, _tail1, _next_anchor = _wsola_stitch_overlap(tail0, wav1, anchor, is_final=True)
        stitched = np.concatenate([emit0, emitted1])
        seam_idx = len(emit0)
        seam_step = float(np.max(np.abs(np.diff(stitched[seam_idx - 2 : seam_idx + 400]))))
        self.assertLess(seam_step, 0.025)

        # Stateful conditioner produces continuous boundary without sudden jumps
        cond = _StreamPcmConditioner(sr)
        b0 = np.frombuffer(cond.process(emit0, is_final=False), dtype='<i2').astype(np.float32) / 32767.0
        b1 = np.frombuffer(cond.process(emitted1, is_final=True), dtype='<i2').astype(np.float32) / 32767.0
        self.assertLess(abs(float(b1[0] - b0[-1])), 0.04)

        # 2) LLM warmup pre-populates full system+persona KV prefix without double BOS
        warmed = {}

        class FakeResp:
            status_code = 200
            def raise_for_status(self): pass
            def json(self):
                return {"template": "{{ .Prompt }}", "details": {"family": "llama"}, "capabilities": ["completion"], "models": [{"name": "astrosage:8b"}]}

        class FakeWarmClient:
            def __init__(self, **_kw): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *a): return False
            async def get(self, _u, **_kw): return FakeResp()
            async def post(self, url, json=None, **_kw):
                if url.endswith("/api/show"):
                    return FakeResp()
                warmed["url"] = url
                warmed["payload"] = json
                return FakeResp()

        with patch("httpx.AsyncClient", FakeWarmClient):
            await AstroSageLLM().warmup("experienced_astrophysicist")
        self.assertTrue(warmed["url"].endswith("/api/generate"))
        self.assertTrue(warmed["payload"]["raw"])
        self.assertEqual(warmed["payload"]["options"]["num_predict"], 1)
        self.assertTrue(warmed["payload"]["prompt"].startswith("<|start_header_id|>system<|end_header_id|>"))
        self.assertNotIn("<|begin_of_text|>", warmed["payload"]["prompt"])

    def test_tts_normalizes_numbers_years_units_and_preserves_catalog_ids(self):
        from tts import ChatterboxTTS, ProfessionalTTS, Qwen3TTS, SopranoTTS, normalize_numbers_for_tts

        self.assertEqual(normalize_numbers_for_tts("4,800"), "four thousand eight hundred")
        self.assertEqual(normalize_numbers_for_tts("4800"), "four thousand eight hundred")
        self.assertEqual(
            normalize_numbers_for_tts("It sits 4,800 light-years away."),
            "It sits four thousand eight hundred light-years away.",
        )
        self.assertEqual(normalize_numbers_for_tts("1,250,000 stars"), "one million two hundred fifty thousand stars")
        self.assertEqual(normalize_numbers_for_tts("-273.15°C"), "minus two hundred seventy-three point one five degrees Celsius")
        self.assertEqual(normalize_numbers_for_tts("~5,778K"), "about five thousand seven hundred seventy-eight Kelvin")
        self.assertEqual(normalize_numbers_for_tts("99.9%"), "ninety-nine point nine percent")
        self.assertEqual(normalize_numbers_for_tts("21st century"), "twenty-first century")
        self.assertEqual(normalize_numbers_for_tts("in 1969 and 2026"), "in nineteen sixty-nine and twenty twenty-six")
        self.assertEqual(normalize_numbers_for_tts("2000 light-years"), "two thousand light-years")
        self.assertEqual(normalize_numbers_for_tts("4,000-5,000 km/s"), "four thousand to five thousand kilometers per second")
        self.assertEqual(normalize_numbers_for_tts("3 × 10^8 m/s"), "three times ten to the power of eight meters per second")
        self.assertEqual(normalize_numbers_for_tts("1, 2, 3"), "one, two, three")
        # Preserve exoplanet / telescope designations cleanly without treating "-1e" as negative
        self.assertIn("TRAPPIST-1e", normalize_numbers_for_tts("TRAPPIST-1e orbits at 4,800 km"))
        self.assertIn("four thousand eight hundred kilometers", normalize_numbers_for_tts("TRAPPIST-1e orbits at 4,800 km"))
        self.assertIn("Kepler-22b", normalize_numbers_for_tts("Kepler-22b"))

        sample = "Its core reaches 4,800 K (nearly 1,500°C warmer) over 250,000 km."
        for cls in (ChatterboxTTS, ProfessionalTTS, Qwen3TTS, SopranoTTS):
            cleaned = cls._clean_text(sample, preserve_exclamation=True)
            self.assertNotIn("4,800", cleaned)
            self.assertIn("four thousand eight hundred", cleaned)
            self.assertIn("two hundred fifty thousand kilometers", cleaned)

    async def test_llm_strips_internal_voice_style_labels_and_keeps_before_examples(self):
        from llm import AstroSageLLM, strip_leaked_meta_prefix

        llm = AstroSageLLM()
        llm.set_persona(character_id="cosmic_expert")
        composed = llm._compose_system_prompt("cosmic_expert")
        self.assertNotIn("Voice Style", composed)
        self.assertLess(composed.index("friendly science communicator"), composed.index("# Examples"))

        # Even if model echoes leaked internal labels across streamed tokens, sanitizer removes them cleanly.
        self.assertEqual(
            strip_leaked_meta_prefix("Voice Style — Cosmic Expert: Clear, Jupiter is the largest planet."),
            "Jupiter is the largest planet.",
        )

        class FakeTags:
            status_code = 200
            def json(self): return {"models": [{"name": "astrosage:8b"}]}

        class FakeShow:
            status_code = 200
            def json(self): return {"template": "{{ .Prompt }}", "details": {"family": "llama"}, "capabilities": ["completion"]}

        class FakeStream:
            status_code = 200
            async def __aenter__(self): return self
            async def __aexit__(self, *a): return False
            async def aiter_lines(self):
                for tok in ["Voice ", "Style — ", "Cosmic Expert: ", "Clear, ", "Mars orbits ", "the Sun."]:
                    yield json.dumps({"response": tok, "done": False})

        class FakeClient:
            async def get(self, _u, **_kw): return FakeTags()
            async def post(self, _u, **_kw): return FakeShow()
            def stream(self, *_a, **_kw): return FakeStream()

        llm._get_client = lambda: FakeClient()
        out = "".join([c async for c in llm.generate_response_stream("Tell me about Mars")])
        self.assertNotIn("Voice Style", out)
        self.assertEqual(out, "Mars orbits the Sun.")
