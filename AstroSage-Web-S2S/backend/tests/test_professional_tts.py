import unittest
import numpy as np
from unittest.mock import Mock
from tts import ProfessionalTTS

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
