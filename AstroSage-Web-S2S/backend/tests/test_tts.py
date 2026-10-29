"""Fast contract tests; live model coverage is in voice_pipeline.py."""
import asyncio
import io
import threading
import unittest
import wave
from unittest.mock import Mock
from types import SimpleNamespace
import numpy as np
from tts import Qwen3TTS

class TTSContractTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tts = Qwen3TTS()
        self.tts.model = Mock()

    def tearDown(self):
        self.tts.close()

    async def test_pcm_clipping_and_chunk_concatenation(self):
        self.tts.model.generate_custom_voice.return_value = iter(())
        def generate(**kwargs):
            yield SimpleNamespace(audio=np.array([-2.,0.,2.]), sample_rate=24000)
            yield SimpleNamespace(audio=np.array([0.5]), sample_rate=24000)
        self.tts.model.generate_custom_voice.side_effect = generate
        audio = await self.tts.generate_audio('A star shines.')
        with wave.open(io.BytesIO(audio)) as wav:
            self.assertEqual((wav.getnchannels(),wav.getsampwidth(),wav.getframerate()), (1,2,24000))
            self.assertEqual(np.frombuffer(wav.readframes(4),dtype='<i2').tolist(),[-32767,0,32767,16383])

    async def test_empty_text_skips_inference(self):
        self.assertEqual(await self.tts.generate_audio('  '), b'')
        self.tts.model.generate_custom_voice.assert_not_called()

    async def test_inference_errors_propagate(self):
        self.tts.model.generate_custom_voice.side_effect=RuntimeError('inference failed')
        with self.assertRaisesRegex(RuntimeError, 'inference failed'):
            await self.tts.generate_audio('hello')

    async def test_cancelled_request_skips_inference(self):
        cancelled=threading.Event(); cancelled.set()
        self.assertEqual(self.tts._generate_wav_sync('hello',cancelled),b'')
        self.tts.model.generate_custom_voice.assert_not_called()

if __name__ == '__main__': unittest.main()
