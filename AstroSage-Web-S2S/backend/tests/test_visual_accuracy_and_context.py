import json
import os
import unittest
from unittest.mock import patch

from visuals import library
from visuals.library import resolve_space_visual
from visuals.relevance import intent, score

PUBLIC_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/public"))


class VisualAccuracyAndContextTests(unittest.TestCase):
    def setUp(self):
        library._CACHE.clear()

    def test_vera_rubin_resolves_verified_local_portrait_not_broken_url(self):
        for q in ("Vera Rubin", "Who was Vera Rubin?", "Tell me about Vera Rubin and dark matter"):
            vis = resolve_space_visual(q)
            self.assertIsNotNone(vis, q)
            img = vis.get("image_url") or ""
            self.assertTrue(img.startswith("/images/"), f"Expected bundled offline-safe portrait for {q}, got {img}")
            local_path = os.path.join(PUBLIC_DIR, img.lstrip("/"))
            self.assertTrue(os.path.exists(local_path), f"Missing local file {local_path}")
            self.assertGreater(os.path.getsize(local_path), 10000)
            self.assertIn("rubin", (vis.get("title", "") + " " + vis.get("target", "")).lower())

    def test_generic_space_query_shows_deep_space_cosmos_not_satellite_or_iss(self):
        for q in ("What is space?", "Tell me about space", "Explain outer space", "What is the universe?"):
            vis = resolve_space_visual(q)
            self.assertIsNotNone(vis, q)
            img = vis.get("image_url") or ""
            title_lower = (vis.get("title") or "").lower()
            self.assertTrue(img.startswith("/images/"), f"Expected local deep-space asset for {q}, got {img}")
            self.assertFalse(
                any(bad in title_lower for bad in ("station", "satellite", "iss", "launch", "rocket", "configuration")),
                f"Space query '{q}' should show deep space/cosmos, not '{vis.get('title')}'",
            )
            local_path = os.path.join(PUBLIC_DIR, img.lstrip("/"))
            self.assertTrue(os.path.exists(local_path), f"Missing local file {local_path}")

    def test_women_in_space_all_phrasings_resolve_combined_group_photo(self):
        phrasings = (
            "women in space",
            "Tell me about women in space",
            "Who were the famous women in space?",
            "Pioneering women astronauts in space exploration",
        )
        for q in phrasings:
            vis = resolve_space_visual(q)
            self.assertIsNotNone(vis, q)
            img = vis.get("image_url") or ""
            self.assertTrue(img.startswith("/images/astronomy/"), f"Expected bundled group portrait for {q}, got {img}")
            local_path = os.path.join(PUBLIC_DIR, img.lstrip("/"))
            self.assertTrue(os.path.exists(local_path), f"Missing local file {local_path}")
            self.assertIn("women", (vis.get("title", "") + " " + vis.get("target", "") + " " + vis.get("caption", "")).lower())

    def test_portrait_scoring_allows_scientist_portraits_but_rejects_coins(self):
        rubin_subjects = intent("Vera Rubin")
        portrait_candidate = {
            "data": [{
                "title": "Portrait of astronomer Vera Rubin",
                "keywords": ["Vera Rubin", "portrait", "astronomer"],
                "description": "Vera Rubin measuring galaxy rotation curves.",
                "media_type": "image",
                "nasa_id": "TEST_RUBIN_PORTRAIT",
            }],
            "links": [{"href": "https://images-assets.nasa.gov/image/TEST/TEST~thumb.jpg", "rel": "preview", "render": "image"}],
        }
        coin_candidate = {
            "data": [{
                "title": "US quarter coin honoring Vera Rubin",
                "keywords": ["Vera Rubin", "quarter", "coin"],
                "description": "Commemorative coin design.",
                "media_type": "image",
                "nasa_id": "TEST_RUBIN_COIN",
            }],
            "links": [{"href": "https://images-assets.nasa.gov/image/COIN/COIN~thumb.jpg", "rel": "preview", "render": "image"}],
        }
        self.assertGreater(score(portrait_candidate, rubin_subjects), 0)
        self.assertEqual(score(coin_candidate, rubin_subjects), 0)

    def test_wikipedia_science_fallback_resolves_exotic_astrophysics_concepts(self):
        fake_wiki = {
            "query": {
                "pages": {
                    "12345": {
                        "index": 1,
                        "title": "Roche limit",
                        "fullurl": "https://en.wikipedia.org/wiki/Roche_limit",
                        "extract": "In celestial mechanics, the Roche limit is the minimum distance to which a celestial body held together only by its own gravity can approach a second body without tidal forces tearing it apart.",
                        "thumbnail": {"source": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a1/Roche_limit.jpg/960px-Roche_limit.jpg"},
                    }
                }
            }
        }
        empty_nasa = {"collection": {"items": []}}
        empty_commons = {"query": {"pages": {}}}

        class FakeResp:
            def __init__(self, payload):
                self._payload = payload

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, *args):
                return json.dumps(self._payload).encode("utf-8")

        def fake_urlopen(req, *args, **kwargs):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "images-api.nasa.gov" in url:
                return FakeResp(empty_nasa)
            if "en.wikipedia.org" in url:
                return FakeResp(fake_wiki)
            return FakeResp(empty_commons)

        with patch.object(library.urllib.request, "urlopen", side_effect=fake_urlopen):
            vis = resolve_space_visual("How does the Roche limit create planetary rings?")
        self.assertIsNotNone(vis)
        self.assertEqual(vis.get("title"), "Roche limit")
        self.assertIn("Roche_limit.jpg", vis.get("image_url") or "")

    def test_contextual_visual_tracks_history_followups_and_skips_off_topic(self):
        resolve_contextual_visual = getattr(library, "resolve_contextual_visual")
        history = [
            {"role": "system", "content": "AstroSage"},
            {"role": "user", "content": "Tell me about Vera Rubin"},
            {"role": "assistant", "content": "Vera Rubin studied galaxy rotation curves and found evidence for dark matter."},
        ]
        followup = resolve_contextual_visual("Tell me more about what she discovered", history)
        self.assertIsNotNone(followup)
        self.assertIn("rubin", (followup.get("title", "") + " " + followup.get("target", "")).lower())
        self.assertTrue((followup.get("image_url") or "").startswith("/images/"))

        self.assertIsNone(resolve_contextual_visual("How do I bake cookies?", history))

    def test_domain_alignment_allows_scientists_exotic_concepts_and_pronoun_followups(self):
        from llm import is_astronomy_topic

        astronomy_inputs = [
            "Who was Vera Rubin?",
            "Who was Cecilia Payne-Gaposchkin?",
            "Tell me about Katherine Johnson",
            "Who was Sally Ride?",
            "What is the Roche limit?",
            "Show me a Hertzsprung-Russell diagram",
            "Explain baryon acoustic oscillations",
            "What is a kilonova?",
            "What is spaghettification near a black hole?",
        ]
        for q in astronomy_inputs:
            self.assertTrue(is_astronomy_topic(q), f"Expected astronomy topic=True for {q!r}")

        self.assertTrue(is_astronomy_topic("What did she discover?", has_history=True))
        self.assertTrue(is_astronomy_topic("Tell me more about her work", has_history=True))
        self.assertFalse(is_astronomy_topic("How do I bake chocolate cookies?", has_history=True))

    def test_wikimedia_rejects_foreign_versions_and_unrelated_filenames(self):
        noisy_commons = {
            "query": {
                "pages": {
                    "1": {
                        "title": "File:Anharmonic Oscillator & Evolution of the Universe.png",
                        "imageinfo": [{
                            "thumburl": "https://upload.wikimedia.org/wikipedia/commons/0/0e/Anharmonic.png",
                            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Anharmonic.png",
                            "extmetadata": {"ImageDescription": {"value": "Mentions Hawking radiation in footnote."}},
                        }],
                    },
                    "2": {
                        "title": "File:Roche derivative, german version.png",
                        "imageinfo": [{
                            "thumburl": "https://upload.wikimedia.org/wikipedia/commons/0/0a/Roche_german.png",
                            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Roche_german.png",
                            "extmetadata": {"ImageDescription": {"value": "Roche limit diagram in German."}},
                        }],
                    },
                }
            }
        }
        empty_nasa = {"collection": {"items": []}}
        empty_wp = {"query": {"pages": {}}}

        class FakeResp:
            def __init__(self, payload):
                self._payload = payload

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

            def read(self, *args):
                return json.dumps(self._payload).encode("utf-8")

        def fake_urlopen(req, *args, **kwargs):
            url = req.full_url if hasattr(req, "full_url") else str(req)
            if "images-api.nasa.gov" in url:
                return FakeResp(empty_nasa)
            if "en.wikipedia.org" in url:
                return FakeResp(empty_wp)
            return FakeResp(noisy_commons)

        with patch.object(library.urllib.request, "urlopen", side_effect=fake_urlopen):
            roche = resolve_space_visual("What is the Roche limit?")
            hawking = resolve_space_visual("Explain Hawking radiation")

        self.assertIsNone((roche or {}).get("image_url"))
        # Hawking radiation may fall back to verified local black hole asset, never the unrelated oscillator PNG
        self.assertIsNotNone(hawking)
        self.assertNotIn("anharmonic", (hawking.get("title") or "").lower())

    def test_visual_proxy_validates_allowlist_and_streams_images(self):
        from fastapi.testclient import TestClient
        import server

        server._VISUAL_PROXY_CACHE.clear()
        client = TestClient(server.app)
        if True:
            for bad_url in (
                "http://upload.wikimedia.org/a.jpg",
                "https://127.0.0.1/secret.png",
                "https://example.com/photo.jpg",
                "https://user:pass@upload.wikimedia.org/a.jpg",
            ):
                r = client.get("/api/visual/proxy", params={"url": bad_url})
                self.assertEqual(r.status_code, 400, f"Expected 400 for {bad_url}, got {r.status_code}")

            class FakeHeaders:
                def __init__(self, ct="image/png", cl=None):
                    self._ct = ct
                    self._cl = cl

                def get(self, key, default=None):
                    if key.lower() == "content-type":
                        return self._ct
                    if key.lower() == "content-length":
                        return self._cl
                    return default

            class FakeImgResp:
                def __init__(self, body=b"\x89PNG\r\n\x1a\nFAKE", ct="image/png", final_url="https://upload.wikimedia.org/wikipedia/commons/6/6b/HRDiagram.png"):
                    self._body = body
                    self.headers = FakeHeaders(ct=ct)
                    self._final_url = final_url

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    return False

                def geturl(self):
                    return self._final_url

                def read(self, n=-1):
                    return self._body

            with patch.object(server.urllib.request, "urlopen", return_value=FakeImgResp()):
                ok_resp = client.get("/api/visual/proxy", params={"url": "https://upload.wikimedia.org/wikipedia/commons/6/6b/HRDiagram.png"})
                self.assertEqual(ok_resp.status_code, 200)
                self.assertEqual(ok_resp.headers["content-type"], "image/png")
                self.assertEqual(ok_resp.content, b"\x89PNG\r\n\x1a\nFAKE")

            server._VISUAL_PROXY_CACHE.clear()
            with patch.object(server.urllib.request, "urlopen", return_value=FakeImgResp(body=b"<html>no</html>", ct="text/html")):
                bad_ct = client.get("/api/visual/proxy", params={"url": "https://upload.wikimedia.org/wikipedia/commons/6/6b/bad.html"})
                self.assertEqual(bad_ct.status_code, 502)

    def test_ws_text_query_aligns_input_text_and_media_hud(self):
        from fastapi.testclient import TestClient
        import server

        async def fake_stream_answer(chunks, tts, send_event, send_audio):
            import asyncio
            await send_event({"type": "transcript_start"})
            full = []
            async for chunk in chunks:
                full.append(chunk)
                await send_event({"type": "transcript_chunk", "text": chunk})
            await asyncio.sleep(0.05)
            await send_event({"type": "transcript_end"})
            await send_event({"type": "audio_done", "empty": True})
            return "".join(full)

        async def fake_generate(self_llm, user_text, rag_context=None):
            from llm import is_astronomy_topic, OFF_DOMAIN_REFUSAL
            if not is_astronomy_topic(user_text, has_history=len(self_llm.history) > 1):
                self_llm.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": OFF_DOMAIN_REFUSAL}])
                yield OFF_DOMAIN_REFUSAL
                return
            reply = f"AstroSage explanation about: {user_text}"
            self_llm.history.extend([{"role": "user", "content": user_text}, {"role": "assistant", "content": reply}])
            yield reply

        def collect_turn(ws, text):
            ws.send_json({"type": "text_query", "text": text})
            events = []
            while True:
                msg = ws.receive()
                if "bytes" in msg and msg["bytes"] is not None:
                    continue
                payload = json.loads(msg["text"])
                events.append(payload)
                if payload.get("type") == "audio_done":
                    break
            return events

        with patch.object(server, "stream_answer", side_effect=fake_stream_answer), \
             patch.object(server.AstroSageLLM, "generate_response_stream", fake_generate), \
             patch.object(server.semantic_cache, "query_exact", return_value=None):
            client = TestClient(server.app)
            if True:
                with client.websocket_connect("/ws") as ws:
                    ev1 = collect_turn(ws, "Who was Vera Rubin?")
                    hud1 = [e["visual"] for e in ev1 if e.get("type") == "media_hud"]
                    txt1 = "".join(e.get("text", "") for e in ev1 if e.get("type") == "transcript_chunk")
                    self.assertTrue(hud1 and "/images/astronomy/vera-rubin.jpg" in hud1[-1]["image_url"])
                    self.assertIn("Vera Rubin", txt1)

                    ev2 = collect_turn(ws, "What did she discover?")
                    hud2 = [e["visual"] for e in ev2 if e.get("type") == "media_hud"]
                    txt2 = "".join(e.get("text", "") for e in ev2 if e.get("type") == "transcript_chunk")
                    self.assertTrue(hud2 and "rubin" in hud2[-1]["image_url"].lower())
                    self.assertNotIn("cannot answer questions outside", txt2.lower())

                    ev3 = collect_turn(ws, "What is space?")
                    hud3 = [e["visual"] for e in ev3 if e.get("type") == "media_hud"]
                    self.assertTrue(hud3 and "station" not in hud3[-1]["title"].lower())
                    self.assertIn("deep", hud3[-1]["title"].lower())

                    ev4 = collect_turn(ws, "Tell me about women in space")
                    hud4 = [e["visual"] for e in ev4 if e.get("type") == "media_hud"]
                    self.assertTrue(hud4 and "/images/astronomy/women-in-space.jpg" in hud4[-1]["image_url"])

                    ev5 = collect_turn(ws, "How do I bake cookies?")
                    hud5 = [e["visual"] for e in ev5 if e.get("type") == "media_hud"]
                    txt5 = "".join(e.get("text", "") for e in ev5 if e.get("type") == "transcript_chunk")
                    self.assertEqual(hud5, [])
                    self.assertIn("outside of space science", txt5.lower())


if __name__ == "__main__":
    unittest.main()
