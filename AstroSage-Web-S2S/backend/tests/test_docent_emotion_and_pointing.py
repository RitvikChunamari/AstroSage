"""Tests for human docent emotion/voice engine and interactive visual pointing."""
import asyncio
import json
import unittest
from unittest.mock import Mock, patch

import numpy as np
from fastapi.testclient import TestClient

from llm import AstroSageLLM, format_visual_context, is_astronomy_topic
from services.emotion_engine import (
    EMOTION_PROFILES,
    apply_emotional_prosody_dsp,
    blend_kokoro_voice,
    classify_docent_emotion,
    extract_inline_directives,
    list_emotion_profiles,
    map_response_tone,
    normalize_emotion_id,
    resolve_docent_anchor,
)
from speech_pipeline import stream_answer
from tts import ProfessionalTTS, Qwen3TTS
from types import SimpleNamespace
from visuals.annotations import enrich_visual_with_regions, resolve_visual_callout
from visuals.library import resolve_space_visual
import server as app_server


class EmotionAndVoiceEngineTests(unittest.IsolatedAsyncioTestCase):
    def test_classify_docent_emotion_profiles(self):
        self.assertEqual(set(EMOTION_PROFILES.keys()), {
            "warm_guide", "happy", "excited", "sad", "wonder", "curious", "dramatic",
        })
        for prof in EMOTION_PROFILES.values():
            self.assertTrue(prof.get("instruct"))
            self.assertTrue(prof.get("sample_text"))
        self.assertEqual(len(list_emotion_profiles()), 7)
        self.assertEqual(normalize_emotion_id("whisper"), "wonder")
        self.assertEqual(normalize_emotion_id("joyful"), "happy")
        self.assertEqual(normalize_emotion_id("sorrowful"), "sad")
        self.assertIsNone(normalize_emotion_id("auto"))

        self.assertEqual(classify_docent_emotion("Wow that supernova exploded!"), EMOTION_PROFILES["dramatic"])
        self.assertEqual(classify_docent_emotion("Whoa that pulsar spins so fast!"), EMOTION_PROFILES["excited"])
        self.assertEqual(classify_docent_emotion("What pure joyful delight to smile at these stars!"), EMOTION_PROFILES["happy"])
        self.assertEqual(classify_docent_emotion("How sad and lonely that dying star fades alone"), EMOTION_PROFILES["sad"])
        self.assertEqual(classify_docent_emotion("Tell me about this cosmic nebula and galaxies"), EMOTION_PROFILES["wonder"])
        self.assertEqual(classify_docent_emotion("What is right here in the spot?"), EMOTION_PROFILES["curious"])
        self.assertEqual(classify_docent_emotion("Hi AstroSage"), EMOTION_PROFILES["warm_guide"])
        self.assertEqual(classify_docent_emotion("anything", explicit_emotion="whisper")["id"], "wonder")

    def test_extract_inline_directives_preserves_chunk_spacing(self):
        clean1, emo1, pt1 = extract_inline_directives("[emotion:excited] Look")
        clean2, _, _ = extract_inline_directives(" at")
        clean3, emo3, pt3 = extract_inline_directives(" the ring [point:great_red_spot] now!")
        self.assertEqual((clean1 + clean2 + clean3), "Look at the ring now!")
        self.assertEqual(emo1, "excited")
        self.assertIsNone(pt1)
        self.assertIsNone(emo3)
        self.assertEqual(pt3, "great_red_spot")
        bare_clean, bare_emo, _ = extract_inline_directives("[Excited] Look at Saturn!")
        self.assertEqual(bare_clean, "Look at Saturn!")
        self.assertEqual(bare_emo, "excited")

    def test_blend_kokoro_voice_blends_float32_vectors_and_safely_falls_back(self):
        fake_voices = {
            "af_heart": np.ones((4, 1, 8), dtype=np.float32) * 1.0,
            "af_bella": np.ones((4, 1, 8), dtype=np.float32) * 3.0,
        }

        class RealLikeModel:
            voices = fake_voices

            def get_voice_style(self, name):
                return self.voices[name]

        blended = blend_kokoro_voice(RealLikeModel(), [("af_heart", 0.75), ("af_bella", 0.25)], "af_heart")
        self.assertIsInstance(blended, np.ndarray)
        self.assertEqual(blended.dtype, np.float32)
        self.assertTrue(np.allclose(blended, 1.5))
        self.assertEqual(blend_kokoro_voice(Mock(), [("af_heart", 0.75)], "af_heart"), "af_heart")

    async def test_professional_tts_emotion_uses_expressive_speed_and_exclamations(self):
        tts = ProfessionalTTS()
        tts.model = Mock()
        tts.model.create.return_value = (np.array([0.0, 0.2, -0.2], dtype=np.float32), 24000)
        try:
            audio = await tts.generate_audio("Look at that storm!", emotion="excited")
            self.assertGreater(len(audio), 44)
            tts.model.create.assert_called_once_with(
                "Look at that storm!",
                voice=tts.voice,
                lang=tts.language,
                speed=EMOTION_PROFILES["excited"]["speed"],
            )
        finally:
            tts.close()

    async def test_stream_answer_strips_split_directives_and_passes_emotion(self):
        events = []
        spoken = []

        class EmotionVoice:
            supports_emotion = True

            async def generate_audio(self, text, emotion=None):
                spoken.append((text, emotion))
                return b"WAV"

        async def chunks():
            for part in ["[emo", "tion:wonder] Look", " right ", "there! [po", "int:great_red_spot]"]:
                yield part

        async def send_ev(ev):
            events.append(ev)

        async def send_audio(_bytes):
            pass

        directives = []

        async def on_dir(e, p):
            directives.append((e, p))

        await stream_answer(chunks(), EmotionVoice(), send_ev, send_audio, emotion="warm_guide", on_directive=on_dir)
        streamed_text = "".join(e["text"] for e in events if e.get("type") == "transcript_chunk")
        self.assertNotIn("[", streamed_text)
        self.assertNotIn("]", streamed_text)
        self.assertEqual(streamed_text.strip(), "Look right there!")
        self.assertIn(("wonder", None), directives)
        self.assertIn((None, "great_red_spot"), directives)
        self.assertEqual(spoken, [("Look right there!", "wonder")])

    async def test_qwen3_tts_passes_instruct_for_emotions_and_falls_back_in_professional_tts(self):
        qwen = Qwen3TTS(model_id="Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice")
        qwen.model = Mock()
        captured_kwargs = []

        def fake_gen(**kwargs):
            captured_kwargs.append(kwargs)
            yield SimpleNamespace(audio=np.array([0.0, 0.25, -0.25], dtype=np.float32), sample_rate=24000)

        qwen.model.generate_custom_voice.side_effect = fake_gen
        try:
            audio = await qwen.generate_audio("Oh, look how joyful the clusters glow!", emotion="happy")
            self.assertGreater(len(audio), 44)
            self.assertEqual(len(captured_kwargs), 1)
            self.assertEqual(captured_kwargs[0]["instruct"], EMOTION_PROFILES["happy"]["instruct"])
            self.assertTrue(captured_kwargs[0]["text"].startswith("Oh, look"))
        finally:
            qwen.close()

        # Verify ProfessionalTTS delegates to Qwen3 when selected, and falls back to Kokoro if Qwen3 raises
        prof = ProfessionalTTS()
        prof.model = Mock()
        prof.model.create.return_value = (np.array([0.0, 0.15, -0.15], dtype=np.float32), 24000)
        fake_qwen = Mock()
        async def fail_qwen(*_args, **_kwargs):
            raise RuntimeError("qwen offline")
        fake_qwen.generate_audio = fail_qwen
        fake_qwen.close = Mock()
        prof._qwen_tts = fake_qwen
        prof.set_engine("qwen3")
        try:
            fallback_audio = await prof.generate_audio("Even stars eventually fade quietly.", emotion="sad")
            self.assertGreater(len(fallback_audio), 44)
            prof.model.create.assert_called_once()
        finally:
            prof.close()

    def test_scrapped_af_heart_and_prosody_dsp_shaping(self):
        prof = ProfessionalTTS()
        try:
            self.assertNotEqual(prof.voice, "af_heart")
            for p in EMOTION_PROFILES.values():
                self.assertNotIn("af_heart", [spk for spk, _ in p["blend"]])
                self.assertNotEqual(p["fallback_voice"], "af_heart")
        finally:
            prof.close()

        sr = 24000
        t = np.arange(int(sr * 0.4), dtype=np.float32) / sr
        tone = (0.3 * np.sin(2 * np.pi * 220 * t) + 0.1 * np.sin(2 * np.pi * 3200 * t)).astype(np.float32)
        excited = apply_emotional_prosody_dsp(tone, sr, "excited")
        sad = apply_emotional_prosody_dsp(tone, sr, "sad")
        self.assertEqual(excited.shape, tone.shape)
        self.assertTrue(np.isfinite(excited).all())
        self.assertTrue(np.isfinite(sad).all())
        # Excited boost vs sad mellow filter must produce genuinely distinct audio envelopes/spectra
        self.assertFalse(np.allclose(excited, sad, atol=1e-2))

    async def test_stream_answer_completes_full_thought_and_merges_short_interjections(self):
        spoken = []
        events = []

        class FastVoice:
            supports_emotion = True

            async def generate_audio(self, text, emotion=None):
                spoken.append(text)
                return b"WAV"

        async def chunks():
            yield "Whoa! "
            yield "That crimson vortex is Jupiter's Great Red Spot, a storm wider than Earth. "
            yield "Want to see what powers its winds?"

        async def send_ev(e):
            events.append(e)

        async def send_audio(_a):
            pass

        await stream_answer(chunks(), FastVoice(), send_ev, send_audio, emotion="excited")
        transcript = "".join(e["text"] for e in events if e.get("type") == "transcript_chunk")
        self.assertEqual(
            transcript.strip(),
            "Whoa! That crimson vortex is Jupiter's Great Red Spot, a storm wider than Earth. Want to see what powers its winds?",
        )
        # Short 1-word exclamation "Whoa!" merges into the next sentence so TTS speaks it in one natural breath
        self.assertEqual(len(spoken), 2)
        self.assertTrue(spoken[0].startswith("Whoa! That crimson vortex"))
        self.assertEqual(spoken[1], "Want to see what powers its winds?")

    def test_auto_tone_mapper_combines_topic_domain_and_response_type(self):
        bh = map_response_tone(
            "What happens if you cross the event horizon?",
            "Cross past that boundary and not even light can ever escape the crushing gravity.",
        )
        self.assertEqual(bh["id"], "dramatic")
        self.assertEqual(bh["topic_domain"], "cataclysm_gravity")
        self.assertEqual(bh["response_type"], "suspense_warning")
        self.assertEqual(bh["qwen_speaker"], "Ryan")
        self.assertIn("suspense", bh["instruct"].lower())

        dying_star = map_response_tone(
            "What happens when our Sun dies?",
            "Someday its fuel will run out, leaving a lonely ember fading quietly into the cold dark.",
        )
        self.assertEqual(dying_star["id"], "sad")
        self.assertEqual(dying_star["topic_domain"], "cosmic_twilight")
        self.assertEqual(dying_star["response_type"], "poignant_reflection")
        self.assertEqual(dying_star["qwen_speaker"], "Serena")

        nursery = map_response_tone(
            "What is inside the Carina Nebula?",
            "Brand-new baby stars are lighting up this nursery together!",
        )
        self.assertEqual(nursery["id"], "happy")
        self.assertEqual(nursery["topic_domain"], "stellar_birth_and_joy")

        storm = map_response_tone(
            "Tell me about Jupiter",
            "Whoa! That crimson storm spins at four hundred miles an hour!",
        )
        self.assertEqual(storm["id"], "excited")
        self.assertEqual(storm["response_type"], "exclamation_reveal")

        deep_field = map_response_tone(
            "What is in the Webb Deep Field?",
            "Every tiny speck of light here is an entire ancient galaxy billions of light-years away.",
        )
        self.assertEqual(deep_field["id"], "wonder")
        self.assertEqual(deep_field["topic_domain"], "deep_cosmos_scale")

        mystery = map_response_tone(
            "How do we know dark matter is there?",
            "Hmm, what invisible mass could be holding those spinning outer stars together?",
        )
        self.assertEqual(mystery["id"], "curious")
        self.assertEqual(mystery["topic_domain"], "cosmic_mystery")
        self.assertEqual(mystery["response_type"], "puzzle_invitation")

    async def test_professional_tts_defaults_to_kokoro_and_qwen3_passes_dynamic_tone_instruct(self):
        prof = ProfessionalTTS()
        self.assertEqual(prof.active_engine, "kokoro")
        prof.set_engine("qwen3")
        fake_qwen = Qwen3TTS(model_id="mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit")
        fake_qwen.model = Mock()
        fake_qwen.model.supported_speakers = ["Vivian", "Serena", "Ryan"]
        captured = []

        def fake_custom_voice(**kwargs):
            captured.append(kwargs)
            yield SimpleNamespace(audio=np.array([0.0, 0.2, -0.2] * 30, dtype=np.float32), sample_rate=24000)

        fake_qwen.model.generate_custom_voice.side_effect = fake_custom_voice
        prof._qwen_tts = fake_qwen
        try:
            audio = await prof.generate_audio("Cross that event horizon and light cannot escape.", emotion=None)
            self.assertGreater(len(audio), 44)
            self.assertEqual(len(captured), 1)
            self.assertEqual(captured[0]["speaker"], "Ryan")
            self.assertIn("dramatic", captured[0]["instruct"].lower())
        finally:
            prof.close()

    async def test_stream_answer_auto_tone_maps_response_dynamically_across_sentences(self):
        spoken = []
        directed_emotions = []

        class CaptureVoice:
            supports_emotion = True

            async def generate_audio(self, text, emotion=None):
                spoken.append((text, emotion))
                return b"WAV"

        async def chunks():
            yield "Someday its fuel will run out, leaving a lonely ember fading quietly into the cold dark. "
            yield "What do you think triggers that final quiet glow?"

        async def on_dir(emo, _pt):
            if emo:
                directed_emotions.append(emo)

        async def noop(_x):
            pass

        await stream_answer(
            chunks(),
            CaptureVoice(),
            noop,
            noop,
            user_text="What happens when our Sun dies?",
            auto_tone=True,
            on_directive=on_dir,
        )
        self.assertEqual(len(spoken), 2)
        self.assertEqual(spoken[0][1], "sad")
        self.assertEqual(spoken[1][1], "curious")
        self.assertEqual(directed_emotions, ["sad", "curious"])

    def test_docent_anchor_resolution_returns_valid_wav_and_transcript(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(resolve_docent_anchor("happy", voices_dir=root))
            wav_file = root / "docent_sad.wav"
            wav_file.write_bytes(b"RIFF0000WAVEfmt ")
            (root / "manifest.json").write_text(json.dumps({
                "persona": "Fiske Docent",
                "anchors": {
                    "sad": {"file": "docent_sad.wav", "text": "Even stars fade."}
                }
            }), encoding="utf-8")
            anchor = resolve_docent_anchor("sad", voices_dir=root)
            self.assertIsNotNone(anchor)
            self.assertEqual(anchor["ref_audio"], str(wav_file))
            self.assertEqual(anchor["ref_text"], "Even stars fade.")

    async def test_qwen3_tts_clones_designed_docent_anchor_on_base_model(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wav_file = root / "docent_dramatic.wav"
            wav_file.write_bytes(b"RIFF0000WAVEfmt ")
            (root / "manifest.json").write_text(json.dumps({
                "anchors": {
                    "dramatic": {"file": "docent_dramatic.wav", "text": "Cross past that dark horizon."}
                }
            }), encoding="utf-8")

            qwen = Qwen3TTS(model_id="mlx-community/Qwen3-TTS-12Hz-0.6B-Base-4bit", docent_voices_dir=root)
            qwen.model = Mock()
            qwen.model.config = SimpleNamespace(tts_model_type="base")
            qwen.model.supported_speakers = []
            calls = []

            def fake_base_gen(**kwargs):
                calls.append(kwargs)
                yield SimpleNamespace(audio=np.array([0.0, 0.25, -0.25] * 30, dtype=np.float32), sample_rate=24000)

            qwen.model.generate.side_effect = fake_base_gen
            try:
                audio = await qwen.generate_audio("Cross that event horizon and light cannot escape.", emotion="dramatic")
                self.assertGreater(len(audio), 44)
                self.assertEqual(len(calls), 1)
                self.assertEqual(calls[0]["ref_audio"], str(wav_file))
                self.assertEqual(calls[0]["ref_text"], "Cross past that dark horizon.")
            finally:
                qwen.close()


class VisualPointingAndDocentTests(unittest.TestCase):
    def test_catalog_and_dynamic_visuals_receive_regions(self):
        jupiter = resolve_space_visual("Jupiter")
        self.assertIsNotNone(jupiter)
        region_ids = [r["id"] for r in jupiter.get("regions", [])]
        self.assertIn("great_red_spot", region_ids)
        self.assertIn("moon_shadow_transit", region_ids)

        dynamic = enrich_visual_with_regions({"title": "NGC 628", "target": "Phantom Galaxy", "image_url": "/x.jpg"})
        self.assertGreaterEqual(len(dynamic["regions"]), 3)

    def test_resolve_visual_callout_by_text_and_coordinates(self):
        jupiter = resolve_space_visual("Jupiter")
        callout = resolve_visual_callout("Point out the Great Red Spot in the image", visual=jupiter)
        self.assertEqual(callout["region_id"], "great_red_spot")
        self.assertAlmostEqual(callout["x"], 67.0)
        self.assertAlmostEqual(callout["y"], 66.0)

        dot_callout = resolve_visual_callout("What is that dark dot on the lower left?", visual=jupiter)
        self.assertEqual(dot_callout["region_id"], "moon_shadow_transit")

        click_callout = resolve_visual_callout("What is right here?", visual=jupiter, click_xy=(12.0, 15.0))
        self.assertEqual(click_callout["region_id"], "custom_spot")
        self.assertEqual(click_callout["position_hint"], "upper-left quadrant")

    def test_llm_docent_prompt_size_deictic_allowlist_and_visual_context(self):
        self.assertLess(len(AstroSageLLM.SYSTEM_PROMPT), 1200)
        jupiter = resolve_space_visual("Jupiter")
        callout = resolve_visual_callout("", visual=jupiter, requested_region_id="great_red_spot")
        ctx = format_visual_context(jupiter, callout)
        self.assertIn("Great Red Spot", ctx)
        self.assertIn("lower-right", ctx)
        self.assertTrue(is_astronomy_topic("What is that dark dot in the image?", has_history=True))
        self.assertFalse(is_astronomy_topic("How do I bake cookies?", has_history=True))


class DocentWebsocketPointingTests(unittest.TestCase):
    def test_ws_emits_media_hud_callout_and_emotion_for_visual_inspection(self):
        async def fake_stream(self, user_text, rag_context=None, exhibit_context=None, active_visual=None, active_callout=None):
            yield "Look right there in the lower-right — that spinning crimson eye is the Great Red Spot! Want to check the icy moon shadow nearby?"

        with patch.object(app_server.AstroSageLLM, "generate_response_stream", fake_stream), \
             patch.object(app_server.tts, "generate_audio", return_value=b"RIFF0000WAVEfmt "):
            client = TestClient(app_server.app)
            with client.websocket_connect("/ws") as ws:
                ws.send_text(json.dumps({
                    "type": "user_text",
                    "text": "Show me Jupiter and point out the Great Red Spot",
                }))
                seen = []
                while True:
                    msg = ws.receive()
                    if "text" in msg and msg["text"]:
                        payload = json.loads(msg["text"])
                        seen.append(payload)
                        if payload.get("type") == "audio_done":
                            break
                types = [p["type"] for p in seen]
                self.assertIn("media_hud", types)
                self.assertIn("visual_callout", types)
                self.assertIn("docent_emotion", types)
                callout_ev = next(p for p in seen if p["type"] == "visual_callout")
                self.assertEqual(callout_ev["callout"]["region_id"], "great_red_spot")

                ws.send_text(json.dumps({
                    "type": "visual_inspect",
                    "x": 37,
                    "y": 67,
                    "text": "What is this dark dot right here?",
                }))
                seen2 = []
                while True:
                    msg = ws.receive()
                    if "text" in msg and msg["text"]:
                        payload = json.loads(msg["text"])
                        seen2.append(payload)
                        if payload.get("type") == "audio_done":
                            break
                callout_ev2 = next(p for p in seen2 if p["type"] == "visual_callout")
                self.assertEqual(callout_ev2["callout"]["region_id"], "moon_shadow_transit")

    def test_ws_set_emotion_audition_and_emotions_api(self):
        client = TestClient(app_server.app)
        resp = client.get("/api/voice/emotions")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()
        self.assertEqual(len(body["emotions"]), 7)

        prev_engine = getattr(app_server.tts, "active_engine", "kokoro")
        with patch.object(app_server.tts, "generate_audio", return_value=b"RIFF0000WAVEfmt \x10\x00\x00\x00data"):
            try:
                with client.websocket_connect("/ws") as ws:
                    ws.send_text(json.dumps({"type": "set_emotion", "emotion": "sad", "engine": "kokoro"}))
                    ack = json.loads(ws.receive()["text"])
                    self.assertEqual(ack["type"], "docent_emotion")
                    self.assertEqual(ack["emotion"]["id"], "sad")
                    self.assertEqual(ack["override"], "sad")
                    self.assertEqual(ack["engine"], "kokoro")

                    ws.send_text(json.dumps({"type": "audition_emotion", "emotion": "happy"}))
                    events = []
                    got_bytes = False
                    while True:
                        msg = ws.receive()
                        if msg.get("bytes"):
                            got_bytes = True
                        elif msg.get("text"):
                            ev = json.loads(msg["text"])
                            events.append(ev)
                            if ev.get("type") == "audio_done":
                                break
                    self.assertTrue(got_bytes)
                    emo_ev = next(e for e in events if e["type"] == "docent_emotion")
                    self.assertEqual(emo_ev["emotion"]["id"], "happy")
                    self.assertTrue(emo_ev.get("audition"))
            finally:
                if hasattr(app_server.tts, "set_engine"):
                    app_server.tts.set_engine(prev_engine)
