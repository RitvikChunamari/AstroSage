import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import stt
from speech_detection import speech_evidence
from speech_samples import save_sample
from tools.evaluate_speech import prepare, errors

class DetectionTests(unittest.TestCase):
    def test_silence_and_invalid(self):
        for audio in [np.zeros(32000), np.full(32000,np.nan), np.zeros(10), np.zeros(960001)]:
            self.assertFalse(speech_evidence(audio)['speech'])

    def test_noise_does_not_invoke_whisper(self):
        rng=np.random.default_rng(42)
        for audio in [rng.normal(0,.01,32000), .02*np.sin(np.arange(32000)*2*np.pi*60/16000)]:
            with patch.object(stt.mlx_whisper,'transcribe') as decode:
                self.assertEqual(stt.recognize_audio(audio).status,'no_speech')
                decode.assert_not_called()

    def test_uncertain_words_are_reviewed_not_answered(self):
        evidence={'valid':True,'speech':True}
        result={'text':"So, I'm going to go to the next slide.", 'segments':[{'avg_logprob':-1.4,'no_speech_prob':.8,'compression_ratio':1.2}]}
        with patch.object(stt,'speech_evidence',return_value=evidence), patch.object(stt.mlx_whisper,'transcribe',return_value=result):
            self.assertEqual(stt.recognize_audio(np.ones(16000)*.01).status,'review')
            self.assertEqual(stt.transcribe_audio(np.ones(16000)*.01),'')

    def test_legitimate_slide_phrase_is_not_blacklisted(self):
        result={'text':"So, I'm going to go to the next slide.", 'segments':[{'avg_logprob':-.2,'no_speech_prob':.02,'compression_ratio':1.2}]}
        with patch.object(stt,'speech_evidence',return_value={'valid':True,'speech':True}), patch.object(stt.mlx_whisper,'transcribe',return_value=result):
            self.assertEqual(stt.recognize_audio(np.ones(16000)*.01).status,'accepted')

    def test_manual_bypasses_vad_veto_but_requires_review(self):
        result={'text':'Tell me about Mars', 'segments':[{'avg_logprob':-.2,'no_speech_prob':.02,'compression_ratio':1.2}]}
        with patch.object(stt,'speech_evidence',return_value={'valid':True,'speech':False}), patch.object(stt.mlx_whisper,'transcribe',return_value=result):
            self.assertEqual(stt.recognize_audio(np.ones(16000)*.01,manual=True).status,'review')

    def test_no_intent_rewriting(self):
        for phrase in ['I I want to know about the Sun', 'So I need mercy', 'Is Saturn cold?', 'someone is talking']:
            self.assertEqual(stt.correct_dysarthric_transcript(phrase),phrase)

class SampleTests(unittest.TestCase):
    def test_consent_validation_and_session_split(self):
        payload={'consent':True,'transcript':'The Moon','session':'session-one','audio':base64.b64encode(np.zeros(16000,dtype='<f4').tobytes()).decode()}
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'samples'
            with self.assertRaises(ValueError):save_sample({**payload,'consent':False},root)
            for session in ['session-one','session-two']:
                save_sample({**payload,'session':session},root)
            manifest=Path(tmp)/'split.json'
            self.assertEqual(prepare(root,manifest),{'train':1,'eval':1})
            with self.assertRaises(ValueError):prepare(root,manifest)
        self.assertEqual(errors('The Moon is bright','Moon is bright'),(1,4))

if __name__ == '__main__':unittest.main()
