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

    def test_dysarthria_parakeet_normalization_formatting_and_patient_vad(self):
        from speech_detection import StreamingSileroVAD
        from types import SimpleNamespace

        # Quiet speech gets leveled gently and padded without clipping
        quiet = (0.005 * np.sin(2.0 * np.pi * 220.0 * np.arange(16000) / 16000.0)).astype(np.float32)
        norm = stt._normalize_speech_audio(quiet)
        self.assertGreater(len(norm), len(quiet) + 6000)
        self.assertLessEqual(float(np.max(np.abs(norm))), 0.93)
        self.assertGreater(float(np.sqrt(np.mean(norm * norm))), float(np.sqrt(np.mean(quiet * quiet))))

        # Formatting cleans capitalization without altering spoken words
        self.assertEqual(stt._format_parakeet_transcript("i want to know about mars"), "I want to know about mars")
        self.assertEqual(stt._format_parakeet_transcript("i'm asking about black holes"), "I'm asking about black holes")

        # Patient mode allows 2.2s pauses and softer dysarthric speech onset (0.34, 2 frames)
        vad = StreamingSileroVAD(prob_fn=lambda _: 0.36, pause_mode='patient')
        self.assertEqual(vad.silence_duration_ms, 2200)
        pcm = (np.clip(0.05 * np.sin(2.0 * np.pi * 220.0 * np.arange(512) / 16000.0), -1.0, 1.0) * 32767).astype('<i2').tobytes()
        events = vad.process_pcm16(pcm) + vad.process_pcm16(pcm)
        self.assertTrue(any(e['type'] == 'speech_start' for e in events))

        # recognize_audio uses Parakeet dysarthria model cleanly when available
        class FakeParakeet:
            def generate(self, _arr):
                return SimpleNamespace(text="what is a black hole")

        with patch.object(stt, 'speech_evidence', return_value={'valid': True, 'speech': True}), \
             patch.object(stt, '_get_parakeet_model', return_value=FakeParakeet()):
            rec = stt.recognize_audio(np.ones(16000, dtype=np.float32) * 0.02)
            self.assertEqual(rec.status, 'accepted')
            self.assertEqual(rec.text, 'What is a black hole')

    def test_smart_turn_completeness_and_barge_in_echo_rejection(self):
        from speech_detection import StreamingSileroVAD, is_complete_spoken_turn

        # Incomplete dysarthric pause phrases must NOT trigger early Smart-Turn commit
        for incomplete in ['Tell me about', 'What is', 'Why do stars and', 'The Moon has a', 'um', 'Black']:
            self.assertFalse(is_complete_spoken_turn(incomplete), f"Expected incomplete hold for: {incomplete!r}")

        # Complete questions and standalone greetings commit promptly
        for complete in ['What is a black hole?', 'Why does Mars look red', 'Hello', 'Thank you']:
            self.assertTrue(is_complete_spoken_turn(complete), f"Expected early commit for: {complete!r}")

        # Soft speaker leak / background echo during AI playback must NOT fire false barge-in
        leak_frame = (0.014 * np.sin(2.0 * np.pi * 220.0 * np.arange(512) / 16000.0)).astype(np.float32)
        vad = StreamingSileroVAD(prob_fn=lambda _: 0.72, ai_speaking=True, allow_barge_in=True, pause_mode='patient')
        events = []
        for _ in range(10):
            events.extend(vad.process_float32(leak_frame))
        self.assertFalse(any(e['type'] == 'speech_start' for e in events))

        # Intentional louder human barge-in fires cleanly after sustained speech onset
        user_frame = (0.08 * np.sin(2.0 * np.pi * 220.0 * np.arange(512) / 16000.0)).astype(np.float32)
        vad_human = StreamingSileroVAD(prob_fn=lambda _: 0.90, ai_speaking=True, allow_barge_in=True, pause_mode='patient')
        human_events = []
        for _ in range(6):
            human_events.extend(vad_human.process_float32(user_frame))
        self.assertTrue(any(e['type'] == 'speech_start' and e['barge_in'] for e in human_events))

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
