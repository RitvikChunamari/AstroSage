import asyncio
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
import numpy as np
from unittest.mock import Mock
import tts as tts_module
from tts import ProfessionalTTS, SopranoTTS, _resolve_hf_snapshot

class ProfessionalVoiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tts=ProfessionalTTS()
        self.tts.model=Mock()
        self.tts.model.create.return_value=(np.array([0.,.1,-.1],dtype=np.float32),24000)
    def tearDown(self): self.tts.close()
    async def test_repeat_uses_identical_audio_and_fixed_delivery(self):
        a=await self.tts.generate_audio('Hello.')
        b=await self.tts.generate_audio('Hello.')
        self.assertEqual(a,b)
        self.tts.model.create.assert_called_once_with('Hello.',voice=self.tts.voice,lang=self.tts.language,speed=1.0)
    async def test_cache_is_bounded(self):
        self.tts.cache_limit=52
        await self.tts.generate_audio('One.')
        await self.tts.generate_audio('Two.')
        self.assertLessEqual(self.tts.cache_bytes,52)
        self.assertEqual(len(self.tts.cache),1)
    async def test_invalid_audio_rejected(self):
        self.tts.model.create.return_value=(np.array([np.nan]),24000)
        with self.assertRaises(RuntimeError): await self.tts.generate_audio('Hello.')
    async def test_empty_skips_model(self):
        self.assertEqual(await self.tts.generate_audio('  '),b'')
        self.tts.model.create.assert_not_called()


class SopranoStreamingTests(unittest.IsolatedAsyncioTestCase):
    def test_resolve_hf_snapshot_finds_cached_soprano_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            hub = Path(tmp)
            snap = hub / "models--mlx-community--Soprano-80M-bf16" / "snapshots" / "abc123"
            snap.mkdir(parents=True)
            (snap / "config.json").write_text("{}")
            (snap / "model.safetensors").write_bytes(b"stub")
            resolved = _resolve_hf_snapshot(
                ["models--mlx-community--Soprano-80M-bf16"],
                "mlx-community/Soprano-80M-bf16",
                hub_base=hub,
            )
            self.assertEqual(resolved, str(snap))

    async def test_soprano_streams_pcm_incrementally_and_builds_valid_wav(self):
        soprano = SopranoTTS(model_id="mlx-community/Soprano-80M-bf16")
        token_size = 8
        fake_model = SimpleNamespace(
            sample_rate=32000,
            config=SimpleNamespace(decoder_config=SimpleNamespace(token_size=token_size, receptive_field=1)),
            _preprocess_text=lambda texts: [(texts[0], 0, 0)],
            _tokenize=lambda text: [1, 2, 3],
        )

        def fake_stream_generate(_ids, **_kwargs):
            # Prefill + 10 generated steps (so 10 * token_size = 80 output samples)
            for idx in range(11):
                yield (None if idx == 0 else idx), np.full((1, 1, 4), float(idx + 1), dtype=np.float32)

        def fake_decoder(win):
            # Decode hidden_states window shape (1, T, C) -> (1, T * token_size)
            steps = win.shape[1]
            t = np.linspace(0.0, 1.0, steps * token_size, endpoint=False, dtype=np.float32)
            return (0.25 * np.sin(2.0 * np.pi * t))[None, :]

        fake_model.stream_generate = fake_stream_generate
        fake_model.decoder = fake_decoder
        soprano.model = fake_model
        soprano._chunk_tokens = 3

        try:
            pcm_chunks = []
            async for frame in soprano.stream_audio("Jupiter holds the oldest storm in the sky.", emotion="wonder"):
                pcm_chunks.append(frame)
            self.assertGreaterEqual(len(pcm_chunks), 2)
            total_pcm = b"".join(pcm_chunks)
            self.assertEqual(len(total_pcm), 10 * token_size * 2)

            wav_bytes = await soprano.generate_audio("Jupiter holds the oldest storm in the sky.", emotion="warm_guide")
            self.assertTrue(wav_bytes.startswith(b"RIFF"))
            self.assertEqual(int.from_bytes(wav_bytes[24:28], "little"), 32000)
        finally:
            soprano.close()

    async def test_professional_tts_defaults_to_kokoro_gemini_live_and_soprano_streams(self):
        prof = ProfessionalTTS()
        self.assertEqual(prof.active_engine, "kokoro")
        prof.set_engine("soprano")
        self.assertEqual(prof.active_engine, "soprano")
        self.assertTrue(prof.supports_streaming)
        fake_soprano = Mock()
        fake_soprano.sample_rate = 32000

        async def fake_stream(_text, emotion=None):
            yield b"\x01\x00" * 160
            yield b"\x02\x00" * 160

        fake_soprano.stream_audio = fake_stream
        fake_soprano.generate_audio = Mock(return_value=b"RIFF" + b"\x00" * 64)
        fake_soprano.close = Mock()
        prof._soprano_tts = fake_soprano
        try:
            frames = []
            async for frame in prof.stream_audio("Saturn rings shine.", emotion="wonder"):
                frames.append(frame)
            self.assertEqual(len(frames), 2)
        finally:
            prof.close()

    def test_soprano_repetition_penalty_breaks_stuck_vowel_attractor_tokens(self):
        # Verify repetition_penalty=1.2 penalizes recently emitted tokens so a 9.0 vs 8.2 stop attractor breaks immediately
        class FakeKVModel:
            _stop_token_id = 7
            tokenizer = None
            config = SimpleNamespace(num_hidden_layers=1)

            def _forward_with_hidden_states(self, token_ids, _cache):
                seq = len(token_ids[0]) if isinstance(token_ids[0], (list, tuple)) else int(token_ids.shape[1])
                logits = np.full((1, seq, 64), -5.0, dtype=np.float32)
                logits[0, -1, 42] = 9.0  # Stuck vowel attractor before penalty
                logits[0, -1, 7] = 8.2   # Stop token wins once 42 is penalized (9.0 / 1.2 = 7.5)
                hs = np.ones((1, seq, 4), dtype=np.float32)
                return logits, hs

        tokens = []
        for tok, _hs in tts_module._stream_soprano_tokens(
            FakeKVModel(),
            [1, 2, 3],
            max_tokens=30,
            temperature=0.0,
            top_p=1.0,
            repetition_penalty=1.2,
            kv_cache_cls=lambda: object(),
        ):
            if tok is not None:
                tokens.append(int(np.asarray(tok).item()))
        self.assertEqual(len(tokens), 1, f"Expected vowel attractor loop to stop cleanly, got {len(tokens)} tokens")

    async def test_soprano_real_model_speaks_ah_opener_without_sustained_vowel_loop(self):
        import mlx.core as mx
        mx.random.seed(42)
        soprano = SopranoTTS()
        try:
            await soprano.initialize()
            for phrase in (
                "Ah, look at Saturn's bright rings.",
                "Ah, the stunning Saturn! Look at those bright icy rings.",
            ):
                chunks = []
                async for ch in soprano.stream_audio(phrase, emotion="excited"):
                    chunks.append(ch)
                pcm = np.frombuffer(b"".join(chunks), dtype="<i2").astype(np.float32) / 32768.0
                dur_s = len(pcm) / 32000.0
                self.assertLessEqual(dur_s, 5.5, f"Sustained vowel stall suspected on {phrase!r}: dur={dur_s:.2f}s")
                win = int(0.2 * 32000)
                specs = []
                for idx in range(0, len(pcm) - win + 1, win):
                    seg = pcm[idx:idx + win]
                    if np.sqrt(np.mean(seg * seg)) < 0.025:
                        continue
                    mag = np.abs(np.fft.rfft(seg * np.hanning(win)))
                    specs.append(mag / (np.linalg.norm(mag) + 1e-8))
                adj_sims = [float(np.dot(specs[k], specs[k + 1])) for k in range(len(specs) - 1)]
                max_adj = max(adj_sims) if adj_sims else 0.0
                self.assertLess(max_adj, 0.975, f"Frozen spectral vowel loop on {phrase!r}: max_adj={max_adj:.3f}")
        finally:
            soprano.close()
