import asyncio
import json
import os
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from llm import AstroSageLLM, is_astronomy_topic
from services.cu_knowledge import CUAstrophysicsKnowledgeStore
from services.harvester import DailyKnowledgeHarvester
from speech_detection import StreamingSileroVAD, speech_evidence
from trivia.bank import TriviaBank


class InteractivePerfAndReliabilityTests(unittest.IsolatedAsyncioTestCase):
    def test_domain_guardrail_allows_followups_and_expanded_astronomy_terms(self):
        self.assertTrue(is_astronomy_topic("What causes an eclipse?"))
        self.assertTrue(is_astronomy_topic("Why is Betelgeuse dimming?"))
        self.assertTrue(is_astronomy_topic("What is an aurora?"))
        self.assertTrue(is_astronomy_topic("Explain a white dwarf"))
        self.assertTrue(is_astronomy_topic("Tell me more about that", has_history=True))
        self.assertTrue(is_astronomy_topic("Why does that happen?", has_history=True))

        # Off-topic questions must STILL be rejected even with conversation history
        self.assertFalse(is_astronomy_topic("How do I bake cookies?", has_history=True))
        self.assertFalse(is_astronomy_topic("Write python code to sort a list", has_history=True))

    async def test_llm_unifies_num_ctx_caches_tags_and_uses_compact_prompt(self):
        llm = AstroSageLLM()
        self.assertLess(
            len(llm.SYSTEM_PROMPT),
            1200,
            "SYSTEM_PROMPT should stay concise so Turn-1 prompt eval is fast on local GPUs",
        )

        captured_payloads = []
        tags_calls = 0

        class FakeStreamResponse:
            status_code = 200

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def aiter_lines(self):
                yield json.dumps({"message": {"content": "Stars shine by fusion."}})

        class FakeTagsResponse:
            status_code = 200

            def json(self):
                return {"models": [{"name": "astrosage:8b"}]}

        class FakeAsyncClient:
            def __init__(self, *args, **kwargs):
                self.timeout = kwargs.get("timeout")

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def aclose(self):
                return None

            async def get(self, url, **kwargs):
                nonlocal tags_calls
                tags_calls += 1
                return FakeTagsResponse()

            def stream(self, method, url, json=None, **kwargs):
                captured_payloads.append((json, self.timeout))
                return FakeStreamResponse()

        with patch("llm.httpx.AsyncClient", FakeAsyncClient):
            chunks1 = [c async for c in llm.generate_response_stream("Why do stars shine?")]
            chunks2 = [c async for c in llm.generate_response_stream("Tell me more")]

        self.assertEqual("".join(chunks1), "Stars shine by fusion.")
        self.assertEqual("".join(chunks2), "Stars shine by fusion.")
        self.assertEqual(tags_calls, 1, "Model tag discovery should be cached after first resolution")
        self.assertEqual(len(captured_payloads), 2)
        payload1, timeout1 = captured_payloads[0]
        self.assertEqual(payload1["options"].get("num_ctx"), llm.num_ctx)
        self.assertEqual(llm.num_ctx, 2048)
        self.assertLessEqual(payload1["options"].get("num_predict", 999), 240)
        read_timeout = getattr(timeout1, "read", timeout1)
        self.assertGreaterEqual(read_timeout, 60.0)

    async def test_trivia_bank_uses_unified_num_ctx_2048_and_skips_when_stocked(self):
        tmp = tempfile.TemporaryDirectory()
        try:
            bank = TriviaBank(tmp.name)
            posted = []

            class FakePostResp:
                def raise_for_status(self):
                    return None

                def json(self):
                    return {
                        "message": {
                            "content": json.dumps({
                                "questions": [{
                                    "concept": "test-concept-unified-ctx",
                                    "category": "Stars",
                                    "difficulty": "easy",
                                    "question": "Which star is closest to Earth after the Sun?",
                                    "options": ["Proxima Centauri", "Sirius", "Vega", "Polaris"],
                                    "correct_index": 0,
                                    "explanation": "Proxima Centauri is 4.24 light-years away. It is a small red dwarf star.",
                                    "source_index": -1,
                                    "evidence": "",
                                }]
                            })
                        }
                    }

            class FakeReviewResp:
                def raise_for_status(self):
                    return None

                def json(self):
                    return {"message": {"content": json.dumps({"accurate": True, "unambiguous": True, "unique": True})}}

            class FakeAsyncClient:
                def __init__(self, *args, **kwargs):
                    pass

                async def __aenter__(self):
                    return self

                async def __aexit__(self, *args):
                    return False

                async def post(self, url, json=None, **kwargs):
                    posted.append(json)
                    if len(posted) == 1:
                        return FakePostResp()
                    return FakeReviewResp()

            with patch("trivia.bank.is_interactive_llm_busy", return_value=True), \
                 patch("trivia.bank.httpx.AsyncClient", FakeAsyncClient):
                skipped = await bank.generate([])
            self.assertEqual(skipped, 0)
            self.assertEqual(len(posted), 0, "Background trivia generation must yield when interactive chat is busy")

            with patch("trivia.bank.is_interactive_llm_busy", return_value=False), \
                 patch("trivia.bank.httpx.AsyncClient", FakeAsyncClient):
                added = await bank.generate([])
            self.assertGreaterEqual(added, 1)
            self.assertGreaterEqual(len(posted), 2)
            for payload in posted:
                self.assertEqual(
                    payload["options"].get("num_ctx"),
                    2048,
                    "Trivia Ollama calls must use num_ctx=2048 so they never force a 4.9GB model reload",
                )
            await bank.close()
        finally:
            tmp.cleanup()

    def test_speech_evidence_and_normal_pause_latency(self):
        vad = StreamingSileroVAD(pause_mode="normal")
        self.assertLessEqual(vad.silence_duration_ms, 700)

        # Short 3-frame (96ms) speech burst inside a 3200-sample clip must be accepted
        audio = np.zeros(3200, dtype=np.float32)
        audio[512:2048] = 0.08 * np.sin(2 * np.pi * 220 * np.arange(1536, dtype=np.float32) / 16000.0)
        with patch("speech_detection.detector", return_value=object()), \
             patch("speech_detection._onnx_frame_prob", side_effect=[
                 (0.1, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.85, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.85, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.85, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.1, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.1, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
                 (0.1, np.zeros((2, 1, 128), np.float32), np.zeros((1, 64), np.float32)),
             ]):
            ev = speech_evidence(audio)
        self.assertTrue(ev["valid"])
        self.assertTrue(ev["speech"])

    async def test_startup_background_trivia_skips_when_stocked_or_interactive_busy(self):
        import server

        refill_calls = 0

        async def fake_harvest(_cache):
            return None

        async def fake_replenish(_items):
            nonlocal refill_calls
            refill_calls += 1

        with patch.object(server.harvester, "harvest_all", side_effect=fake_harvest), \
             patch.object(server.trivia_bank, "replenish", side_effect=fake_replenish), \
             patch.object(server.trivia_bank, "all", return_value=[{"concept": f"c{i}"} for i in range(60)]):
            ran = await server.run_background_refresh_once()

        self.assertFalse(ran)
        self.assertEqual(refill_calls, 0)

    def test_commit_turn_during_active_task_does_not_emit_false_speech_rejected(self):
        import server
        import time

        class DummyLLM:
            history = [{"role": "system", "content": "test"}]

            async def generate_response_stream(self, text, context=""):
                yield "Iron oxide."

            async def close(self):
                return None

        async def fake_tts(*args, **kwargs):
            return b"RIFFfake"

        def fake_vad_factory(*args, **kwargs):
            seq = iter([0.85] * 4 + [0.05] * 25)
            return StreamingSileroVAD(prob_fn=lambda _: next(seq, 0.05), silence_duration_ms=650)

        def slow_rec(*a, **k):
            time.sleep(0.15)
            return type("R", (), {"status": "accepted", "text": "Why is Mars red?"})()

        t = np.arange(512, dtype=np.float32) / 16000.0
        chunk = (np.clip(0.08 * np.sin(2 * np.pi * 220 * t), -1, 1) * 32767).astype("<i2").tobytes()

        with patch.object(server, "StreamingSileroVAD", side_effect=fake_vad_factory), \
             patch.object(server, "AstroSageLLM", return_value=DummyLLM()), \
             patch.object(server, "recognize_audio", side_effect=slow_rec), \
             patch.object(server.tts, "generate_audio", side_effect=fake_tts):
            client = TestClient(server.app)
            with client.websocket_connect("/ws") as ws:
                ws.send_json({"type": "voice_settings", "stream_vad": True, "pause_mode": "normal"})
                for _ in range(29):
                    ws.send_bytes(chunk)
                # Drain vad_state events up to speech_end
                events = []
                while True:
                    msg = ws.receive()
                    if "text" in msg:
                        ev = json.loads(msg["text"])
                        events.append(ev)
                        if ev.get("type") == "vad_state" and ev.get("state") == "speech_end":
                            break
                # Immediately send late commit_turn while STT is already running
                ws.send_json({"type": "commit_turn"})
                while True:
                    msg = ws.receive()
                    if "text" in msg:
                        ev = json.loads(msg["text"])
                        events.append(ev)
                        if ev.get("type") == "audio_done":
                            break
                self.assertFalse(
                    any(e.get("type") == "speech_rejected" for e in events),
                    f"Should not emit false speech_rejected when active turn is already running: {events}",
                )

    def test_cu_knowledge_and_harvester_ignore_followup_stopwords(self):
        store = CUAstrophysicsKnowledgeStore()
        self.assertEqual(store.search("Tell me more about that"), [])
        self.assertEqual(store.search("Why do stars shine?"), [])
        self.assertTrue(any("Fiske" in m["category"] for m in store.search("Tell me about Fiske Planetarium")))

        harv = DailyKnowledgeHarvester.__new__(DailyKnowledgeHarvester)
        harv.items = [{
            "source": "NASA APOD",
            "title": "That distant nebula and more about cosmic dust",
            "summary": "Astronomers captured cosmic dust glowing in infrared light across a stellar nursery.",
        }]
        self.assertIsNone(harv.get_recent_context("Tell me more about that"))
        self.assertIsNotNone(harv.get_recent_context("Tell me about that nebula"))
