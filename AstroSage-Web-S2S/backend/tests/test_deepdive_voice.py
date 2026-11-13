import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from llm import AstroSageLLM, OFF_DOMAIN_REFUSAL, format_exhibit_context


class DeepDiveVoiceBackendTests(unittest.IsolatedAsyncioTestCase):
    def test_format_exhibit_context_compacts_summary_and_handles_empty(self):
        self.assertEqual(format_exhibit_context(None), "")
        self.assertEqual(format_exhibit_context({}), "")
        long_summary = "Relativistic jets extract rotational energy via twisted magnetic fields. " * 10
        formatted = format_exhibit_context(
            {
                "topic_id": "black-holes",
                "topic_title": "Into the Abyss: Black Holes",
                "chapter_title": "Frame Dragging and Relativistic Jets",
                "chapter_summary": long_summary,
            }
        )
        self.assertIn("Into the Abyss: Black Holes", formatted)
        self.assertIn("Frame Dragging and Relativistic Jets", formatted)
        self.assertLessEqual(len(formatted), 340)

    async def test_exhibit_context_enables_followup_and_blocks_off_topic(self):
        llm = AstroSageLLM()
        llm.set_exhibit_context(
            {
                "topic_id": "black-holes",
                "topic_title": "Into the Abyss: Black Holes",
                "chapter_title": "Time Dilation at the Rim",
                "chapter_summary": "Clocks near the event horizon tick slowly compared to distant observers.",
            }
        )

        captured_payloads = []

        class FakeStreamResponse:
            status_code = 200

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def aiter_lines(self):
                yield json.dumps({"message": {"content": "Gravity bends spacetime so clocks run slower near the horizon."}})

        class FakeTagsResponse:
            status_code = 200

            def json(self):
                return {"models": [{"name": "astrosage:8b"}]}

        class FakeAsyncClient:
            def __init__(self, *args, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *args):
                return False

            async def aclose(self):
                return None

            async def get(self, url, **kwargs):
                return FakeTagsResponse()

            def stream(self, method, url, json=None, **kwargs):
                captured_payloads.append(json)
                return FakeStreamResponse()

        with patch("llm.httpx.AsyncClient", FakeAsyncClient):
            chunks = [c async for c in llm.generate_response_stream("Why does that happen there?")]
            off_topic = [c async for c in llm.generate_response_stream("How do I bake chocolate chip cookies?")]

        self.assertIn("spacetime", "".join(chunks))
        self.assertEqual("".join(off_topic), OFF_DOMAIN_REFUSAL)
        self.assertEqual(len(captured_payloads), 1)
        last_user_msg = captured_payloads[0]["messages"][-1]["content"]
        self.assertIn("Into the Abyss: Black Holes", last_user_msg)
        self.assertIn("Time Dilation at the Rim", last_user_msg)

    def test_websocket_deepdive_context_shapes_answer_and_visual_history_and_clears(self):
        import server

        recorded_contexts = []
        recorded_visual_histories = []

        async def fast_stream(chunks, tts_engine, send_json, send_audio):
            await send_json({"type": "transcript_start"})
            async for chunk in chunks:
                await send_json({"type": "transcript_chunk", "text": chunk})
            await send_json({"type": "transcript_end"})
            await send_json({"type": "audio_done"})

        class SpyLLM:
            def __init__(self):
                self.history = [{"role": "system", "content": "ok"}]
                self.exhibit_context = None

            def set_exhibit_context(self, ctx):
                self.exhibit_context = ctx

            async def warmup(self):
                return None

            async def close(self):
                return None

            async def generate_response_stream(self, text, context=""):
                recorded_contexts.append({"text": text, "context": context or "", "exhibit": self.exhibit_context})
                yield f"ExhibitAnswer:{text}"

        def spy_visual(query, history, assistant_text="", allow_fallback=False):
            recorded_visual_histories.append(list(history or []))
            return {
                "title": "Lunar Polar Craters",
                "target": "Moon",
                "image_url": "/images/deepdive/moon/lroc_farside.jpg",
            }

        with patch.object(server, "AstroSageLLM", SpyLLM), \
             patch.object(server, "stream_answer", fast_stream), \
             patch.object(server, "resolve_contextual_visual", spy_visual):
            client = TestClient(server.app)
            with client.websocket_connect("/ws") as ws:
                ws.send_json(
                    {
                        "type": "deepdive_context",
                        "topic_id": "dark-side-moon",
                        "topic_title": "The Dark Side of the Moon",
                        "chapter_title": "Extreme Thermal Swings",
                        "chapter_summary": "Shadowed lunar polar craters trap water ice below 100 Kelvin.",
                    }
                )
                ws.send_json({"type": "text_query", "text": "Why is it so cold there?"})

                chunks = []
                media_events = []
                for _ in range(15):
                    ev = ws.receive_json()
                    if ev.get("type") == "transcript_chunk":
                        chunks.append(ev.get("text", ""))
                    elif ev.get("type") == "media_hud":
                        media_events.append(ev.get("visual"))
                    elif ev.get("type") == "audio_done":
                        break

                self.assertIn("ExhibitAnswer:Why is it so cold there?", "".join(chunks))
                self.assertEqual(len(recorded_contexts), 1)
                self.assertIn("The Dark Side of the Moon", recorded_contexts[0]["context"])
                self.assertIn("Extreme Thermal Swings", recorded_contexts[0]["context"])
                self.assertTrue(len(recorded_visual_histories) >= 1)
                self.assertTrue(
                    any("The Dark Side of the Moon" in msg.get("content", "") for msg in recorded_visual_histories[0])
                )

                # Clear context when exiting Deep Dive
                ws.send_json({"type": "deepdive_context", "topic_id": None})
                ws.send_json({"type": "text_query", "text": "Explain pulsars"})
                for _ in range(15):
                    ev = ws.receive_json()
                    if ev.get("type") == "audio_done":
                        break

                self.assertEqual(len(recorded_contexts), 2)
                self.assertNotIn("The Dark Side of the Moon", recorded_contexts[1]["context"])
                self.assertIsNone(recorded_contexts[1]["exhibit"])


if __name__ == "__main__":
    unittest.main()
