import asyncio
import json
import unittest
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from speech_detection import StreamingSileroVAD


def _pcm_chunk(amplitude=0.08, samples=512, freq=220.0):
    t = np.arange(samples, dtype=np.float32) / 16000.0
    wave = (amplitude * np.sin(2 * np.pi * freq * t)).astype(np.float32)
    int16 = np.clip(wave * 32767.0, -32768, 32767).astype('<i2')
    return int16.tobytes()


class StreamingSileroVADTests(unittest.TestCase):
    def test_speech_then_silence_auto_commits_with_preroll(self):
        probs = iter([0.05] * 6 + [0.85] * 10 + [0.05] * 35)
        vad = StreamingSileroVAD(prob_fn=lambda _frame: next(probs, 0.05))

        started = []
        ended = []
        for i in range(51):
            amp = 0.08 if 6 <= i < 16 else 0.0005
            for ev in vad.process_pcm16(_pcm_chunk(amplitude=amp)):
                if ev['type'] == 'speech_start':
                    started.append(ev)
                elif ev['type'] == 'speech_end':
                    ended.append(ev)

        self.assertEqual(len(started), 1)
        self.assertFalse(started[0]['barge_in'])
        self.assertEqual(len(ended), 1)
        self.assertEqual(ended[0]['reason'], 'silence')
        self.assertEqual(ended[0]['audio'].dtype, np.float32)
        # Pre-roll padding + active frames should retain word onset
        self.assertGreaterEqual(len(ended[0]['audio']), 16 * 512)

    def test_solitary_noise_spikes_do_not_hold_listening_forever(self):
        # 10 speech frames, then silence with single-frame 0.42 breath/click glitches every 8 frames
        silence_with_glitches = ([0.05] * 8 + [0.42]) * 6
        probs = iter([0.85] * 10 + silence_with_glitches)
        vad = StreamingSileroVAD(prob_fn=lambda _frame: next(probs, 0.05), silence_duration_ms=900)

        ended = []
        for i in range(len([0.85] * 10 + silence_with_glitches)):
            amp = 0.08 if i < 10 else 0.01
            for ev in vad.process_pcm16(_pcm_chunk(amplitude=amp)):
                if ev['type'] == 'speech_end':
                    ended.append(ev)

        self.assertEqual(len(ended), 1, 'Transient 1-frame noise glitches must not reset silence timer forever')
        self.assertEqual(ended[0]['reason'], 'silence')

    def test_patient_mode_allows_longer_pauses_than_normal_mode(self):
        # 10 frames speech + 40 frames silence (~1280ms) + 40 more frames silence (~2560ms total)
        seq = [0.85] * 10 + [0.05] * 80

        normal_probs = iter(seq)
        normal = StreamingSileroVAD(prob_fn=lambda _: next(normal_probs, 0.05), pause_mode='normal')
        patient_probs = iter(seq)
        patient = StreamingSileroVAD(prob_fn=lambda _: next(patient_probs, 0.05), pause_mode='patient')

        normal_end_at = None
        patient_end_at = None
        for idx in range(len(seq)):
            amp = 0.08 if idx < 10 else 0.0005
            chunk = _pcm_chunk(amplitude=amp)
            if normal_end_at is None and any(e['type'] == 'speech_end' for e in normal.process_pcm16(chunk)):
                normal_end_at = idx
            if patient_end_at is None and any(e['type'] == 'speech_end' for e in patient.process_pcm16(chunk)):
                patient_end_at = idx

        self.assertIsNotNone(normal_end_at)
        self.assertIsNotNone(patient_end_at)
        self.assertLess(normal_end_at, 50)
        self.assertGreater(patient_end_at, 65)

    def test_ai_speaking_suppresses_mic_when_barge_in_disabled_and_allows_duplex_by_default(self):
        # Full-duplex default (allow_barge_in=True): clear speech during AI output interrupts immediately
        vad_duplex = StreamingSileroVAD(prob_fn=lambda _: 0.90, ai_speaking=True, pause_mode='normal')
        self.assertTrue(vad_duplex.allow_barge_in)
        self.assertEqual(vad_duplex.silence_duration_ms, 320)
        duplex_events = []
        for _ in range(6):
            duplex_events.extend(vad_duplex.process_pcm16(_pcm_chunk(amplitude=0.08)))
        self.assertEqual(len([e for e in duplex_events if e['type'] == 'speech_start' and e['barge_in']]), 1)
        self.assertTrue(vad_duplex.speaking)

        # Opt-out half-duplex (allow_barge_in=False): speech suppressed while AI talks
        vad = StreamingSileroVAD(prob_fn=lambda _: 0.90, ai_speaking=True, allow_barge_in=False, pause_mode='normal')
        events_while_speaking = []
        for _ in range(12):
            events_while_speaking.extend(vad.process_pcm16(_pcm_chunk(amplitude=0.10)))
        self.assertEqual(events_while_speaking, [])
        self.assertFalse(vad.speaking)

        # Once AI finishes speaking, fresh user speech must be detected and committed cleanly
        vad.set_options(ai_speaking=False)
        probs = iter([0.85] * 8 + [0.05] * 35)
        vad.prob_fn = lambda _: next(probs, 0.05)
        resumed_events = []
        for idx in range(43):
            amp = 0.08 if idx < 8 else 0.0005
            resumed_events.extend(vad.process_pcm16(_pcm_chunk(amplitude=amp)))

        starts = [e for e in resumed_events if e['type'] == 'speech_start']
        ends = [e for e in resumed_events if e['type'] == 'speech_end']
        self.assertEqual(len(starts), 1)
        self.assertFalse(starts[0]['barge_in'])
        self.assertEqual(len(ends), 1)
        self.assertEqual(ends[0]['reason'], 'silence')

    def test_force_commit_and_max_duration_cap(self):
        vad = StreamingSileroVAD(prob_fn=lambda _: 0.90, max_utterance_ms=640)
        ended = []
        # 25 frames = 800ms > 640ms cap
        for _ in range(25):
            ended.extend(vad.process_pcm16(_pcm_chunk(amplitude=0.08)))
        self.assertTrue(any(e['type'] == 'speech_end' and e['reason'] == 'max_duration' for e in ended))

        # Now test explicit force_commit before silence timeout
        vad2 = StreamingSileroVAD(prob_fn=lambda _: 0.90, silence_duration_ms=2000)
        for _ in range(6):
            vad2.process_pcm16(_pcm_chunk(amplitude=0.08))
        committed = vad2.force_commit()
        self.assertIsNotNone(committed)
        self.assertEqual(committed['type'], 'speech_end')
        self.assertEqual(committed['reason'], 'manual')
        self.assertGreaterEqual(len(committed['audio']), 6 * 512)

    def test_real_silero_onnx_rejects_low_white_noise_stream(self):
        rng = np.random.default_rng(7)
        vad = StreamingSileroVAD()
        started = []
        for _ in range(30):
            noise = (rng.normal(0, 0.001, 512)).astype(np.float32)
            started.extend(vad.process_float32(noise))
        self.assertFalse(any(e['type'] == 'speech_start' for e in started))


class WebSocketBargeInTests(unittest.TestCase):
    def test_streaming_pcm_interrupts_ai_full_duplex_and_captures_barge_in_turn(self):
        import server
        from stt import Recognition

        async def fake_stream_answer(chunks, tts_engine, send_json, send_audio):
            await send_json({'type': 'transcript_start'})
            async for chunk in chunks:
                await send_json({'type': 'transcript_chunk', 'text': chunk})
                await asyncio.sleep(0.05)
                await send_audio(b'RIFFfakewav')
            await send_json({'type': 'transcript_end'})
            await send_json({'type': 'audio_done'})

        class SlowLLM:
            history = [{'role': 'system', 'content': 'ok'}]
            async def warmup(self): return None
            async def generate_response_stream(self, text, context=''):
                if 'Saturn' in text:
                    yield 'Saturn has rings. '
                    await asyncio.sleep(0.25)
                    yield 'They are icy.'
                else:
                    yield 'Mars is red.'

        def fake_recognize(audio, manual=False):
            return Recognition('Tell me about Mars', 'accepted')

        with patch.object(server, 'AstroSageLLM', SlowLLM), \
             patch.object(server, 'stream_answer', fake_stream_answer), \
             patch.object(server, 'recognize_audio', fake_recognize):

            client = TestClient(server.app)
            with client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'voice_settings', 'stream_vad': True, 'pause_mode': 'normal'})
                ws.send_json({'type': 'user_text', 'text': 'Tell me about Saturn'})

                turn1_id = None
                while True:
                    msg = ws.receive_json()
                    if msg.get('type') == 'transcript_start':
                        turn1_id = msg.get('turn_id')
                        break

                self.assertIsNotNone(turn1_id)

                # User speaks mid-reply -> full-duplex barge-in cancels turn 1 and starts turn 2
                ws.send_json({'type': 'playback_state', 'playing': True})
                probs = iter([0.92] * 6 + [0.05] * 25)
                with patch('speech_detection.StreamingSileroVAD._frame_probability', side_effect=lambda *_: next(probs, 0.05)):
                    for idx in range(31):
                        ws.send_bytes(_pcm_chunk(amplitude=0.08 if idx < 6 else 0.0005))

                events = []
                turn2_id = None
                turn2_text = []
                for _ in range(35):
                    raw = ws.receive()
                    if raw.get('text'):
                        ev = json.loads(raw['text'])
                        events.append(ev)
                        if ev.get('type') == 'transcript_start' and ev.get('turn_id') != turn1_id:
                            turn2_id = ev.get('turn_id')
                        elif ev.get('type') == 'transcript_chunk' and ev.get('turn_id') == turn2_id:
                            turn2_text.append(ev.get('text', ''))
                        elif ev.get('type') == 'audio_done' and turn2_id and ev.get('turn_id') == turn2_id:
                            break

                self.assertTrue(any(e.get('type') == 'interrupted' and e.get('turn_id') == turn1_id for e in events))
                self.assertTrue(any(e.get('type') == 'vad_state' and e.get('state') == 'speech_start' and e.get('barge_in') for e in events))
                self.assertIsNotNone(turn2_id)
                self.assertGreater(turn2_id, turn1_id)
                self.assertIn('Mars', ''.join(turn2_text))

    def test_streaming_pcm_half_duplex_opt_out_does_not_interrupt_ai(self):
        import server
        from stt import Recognition

        async def fake_stream_answer(chunks, tts_engine, send_json, send_audio):
            await send_json({'type': 'transcript_start'})
            async for chunk in chunks:
                await send_json({'type': 'transcript_chunk', 'text': chunk})
                await asyncio.sleep(0.05)
                await send_audio(b'RIFFfakewav')
            await send_json({'type': 'transcript_end'})
            await send_json({'type': 'audio_done'})

        class SlowLLM:
            history = [{'role': 'system', 'content': 'ok'}]
            async def warmup(self): return None
            async def generate_response_stream(self, text, context=''):
                if 'Saturn' in text:
                    yield 'Saturn has rings. '
                    await asyncio.sleep(0.15)
                    yield 'They are icy.'
                else:
                    yield 'Mars is red.'

        def fake_recognize(audio, manual=False):
            return Recognition('Tell me about Mars', 'accepted')

        with patch.object(server, 'AstroSageLLM', SlowLLM), \
             patch.object(server, 'stream_answer', fake_stream_answer), \
             patch.object(server, 'recognize_audio', fake_recognize):

            client = TestClient(server.app)
            with client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'voice_settings', 'stream_vad': True, 'pause_mode': 'normal', 'allow_barge_in': False})
                ws.send_json({'type': 'user_text', 'text': 'Tell me about Saturn'})

                # Wait until turn 1 starts streaming
                turn1_id = None
                while True:
                    msg = ws.receive_json()
                    if msg.get('type') == 'transcript_start':
                        turn1_id = msg.get('turn_id')
                        break

                self.assertIsNotNone(turn1_id)

                # Send spoken PCM during active AI speech -> MUST NOT cancel turn 1 when opted out
                ws.send_json({'type': 'playback_state', 'playing': True})
                with patch('speech_detection.StreamingSileroVAD._frame_probability', return_value=0.95):
                    for _ in range(8):
                        ws.send_bytes(_pcm_chunk(amplitude=0.08))

                saw_interrupted = False
                saw_turn1_audio_done = False
                turn1_text = []
                for _ in range(25):
                    raw = ws.receive()
                    if raw.get('text'):
                        ev = json.loads(raw['text'])
                        if ev.get('type') == 'interrupted':
                            saw_interrupted = True
                        elif ev.get('type') == 'transcript_chunk':
                            turn1_text.append(ev.get('text', ''))
                        elif ev.get('type') == 'audio_done' and ev.get('turn_id') == turn1_id:
                            saw_turn1_audio_done = True
                            break

                self.assertFalse(saw_interrupted)
                self.assertTrue(saw_turn1_audio_done)
                self.assertIn('icy', ''.join(turn1_text))

                # Client finishes playing AI audio -> VAD resumes listening for turn 2
                ws.send_json({'type': 'playback_state', 'playing': False})
                probs = iter([0.88] * 6 + [0.05] * 35)
                with patch('speech_detection.StreamingSileroVAD._frame_probability', side_effect=lambda *_: next(probs, 0.05)):
                    for idx in range(41):
                        ws.send_bytes(_pcm_chunk(amplitude=0.08 if idx < 6 else 0.0005))

                turn2_id = None
                turn2_text = []
                for _ in range(25):
                    raw = ws.receive()
                    if raw.get('text'):
                        ev = json.loads(raw['text'])
                        if ev.get('type') == 'transcript_start':
                            turn2_id = ev.get('turn_id')
                        elif ev.get('type') == 'transcript_chunk':
                            turn2_text.append(ev.get('text', ''))
                        elif ev.get('type') == 'audio_done' and turn2_id:
                            break

                self.assertIsNotNone(turn2_id)
                self.assertGreater(turn2_id, turn1_id)
                self.assertIn('Mars', ''.join(turn2_text))

    def test_ws_emits_audio_stream_start_for_streaming_pcm_and_resolves_fast_whisper(self):
        import server
        import stt as stt_mod
        from pathlib import Path
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            hub = Path(tmp)
            snap = hub / 'models--mlx-community--whisper-small-mlx-q4' / 'snapshots' / 's1'
            snap.mkdir(parents=True)
            (snap / 'config.json').write_text('{}')
            resolved = stt_mod._resolve_default_whisper_model(hub_base=hub)
            self.assertEqual(resolved, str(snap))

        class StreamingMockTTS:
            active_engine = 'soprano'
            supports_streaming = True
            supports_emotion = True
            sample_rate = 32000

            async def stream_audio(self, text, emotion=None):
                yield b'\x01\x00' * 160
                yield b'\x02\x00' * 160

        class FastLLM:
            history = [{'role': 'system', 'content': 'ok'}]
            async def warmup(self): return None
            async def generate_response_stream(self, text, context=''):
                yield 'Pulsars spin remarkably fast.'

        with patch.object(server, 'AstroSageLLM', FastLLM), \
             patch.object(server, 'tts', StreamingMockTTS()):
            client = TestClient(server.app)
            with client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'user_text', 'text': 'Tell me about pulsars'})
                events = []
                binary_frames = []
                for _ in range(20):
                    msg = ws.receive()
                    if msg.get('bytes'):
                        binary_frames.append(msg['bytes'])
                    elif msg.get('text'):
                        ev = json.loads(msg['text'])
                        events.append(ev)
                        if ev.get('type') == 'audio_done':
                            break
                stream_starts = [e for e in events if e.get('type') == 'audio_stream_start']
                self.assertEqual(len(stream_starts), 1)
                self.assertEqual(stream_starts[0]['format'], 'pcm_s16le')
                self.assertEqual(stream_starts[0]['sample_rate'], 32000)
                self.assertGreaterEqual(len(binary_frames), 2)

    def test_commit_turn_forces_immediate_stt_and_legacy_float32_still_works(self):
        import server
        from stt import Recognition

        async def fast_stream(chunks, tts_engine, send_json, send_audio):
            await send_json({'type': 'transcript_start'})
            async for chunk in chunks:
                await send_json({'type': 'transcript_chunk', 'text': chunk})
            await send_json({'type': 'transcript_end'})
            await send_json({'type': 'audio_done'})

        class FastLLM:
            history = [{'role': 'system', 'content': 'ok'}]
            async def warmup(self): return None
            async def generate_response_stream(self, text, context=''):
                yield f'Answer:{text}'

        speech_audio = np.ones(8000, dtype=np.float32) * 0.1
        with patch.object(server, 'AstroSageLLM', FastLLM), \
             patch.object(server, 'stream_answer', fast_stream), \
             patch.object(server, 'recognize_audio', return_value=Recognition('How far is Jupiter', 'accepted')), \
             patch('speech_detection.StreamingSileroVAD.process_pcm16', return_value=[{'type': 'speech_start', 'barge_in': False}]), \
             patch('speech_detection.StreamingSileroVAD.force_commit', return_value={'type': 'speech_end', 'audio': speech_audio, 'reason': 'manual'}):

            client = TestClient(server.app)
            with client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'voice_settings', 'stream_vad': True})
                ws.send_bytes(_pcm_chunk(amplitude=0.08))
                ws.send_json({'type': 'commit_turn'})

                seen = []
                for _ in range(15):
                    ev = ws.receive_json()
                    seen.append(ev.get('type'))
                    if ev.get('type') == 'audio_done':
                        break
                self.assertIn('transcript', seen)
                self.assertIn('audio_done', seen)

            # Backwards compatible legacy Float32 whole-utterance upload & text_query alias
            with client.websocket_connect('/ws') as ws_legacy:
                ws_legacy.send_json({'type': 'voice_settings', 'stream_vad': False, 'manual': False})
                ws_legacy.send_bytes(speech_audio.tobytes())
                seen_legacy = []
                for _ in range(15):
                    ev = ws_legacy.receive_json()
                    seen_legacy.append(ev.get('type'))
                    if ev.get('type') == 'audio_done':
                        break
                self.assertIn('transcript', seen_legacy)
                self.assertIn('audio_done', seen_legacy)

                ws_legacy.send_json({'type': 'text_query', 'text': 'Explain pulsars'})
                chunks = []
                for _ in range(15):
                    ev = ws_legacy.receive_json()
                    if ev.get('type') == 'transcript_chunk':
                        chunks.append(ev.get('text'))
                    if ev.get('type') == 'audio_done':
                        break
                self.assertIn('Explain pulsars', ''.join(chunks))

    def test_smart_turn_commits_complete_turns_fast_and_holds_incomplete_dysarthric_pauses(self):
        import server
        from stt import Recognition

        async def fast_stream(chunks, tts_engine, send_json, send_audio):
            await send_json({'type': 'transcript_start'})
            async for chunk in chunks:
                await send_json({'type': 'transcript_chunk', 'text': chunk})
                await send_audio(b'RIFFfakewav')
            await send_json({'type': 'transcript_end'})
            await send_json({'type': 'audio_done'})

        class EchoLLM:
            history = [{'role': 'system', 'content': 'ok'}]
            async def warmup(self, *_a): return None
            async def generate_response_stream(self, text, context=''):
                yield f'Answer for {text}.'

        stt_calls = []
        def smart_recognize(audio, manual=False):
            stt_calls.append(len(audio))
            # First partial snapshot (< 0.85s) is an incomplete pause; full continuation is complete
            if len(stt_calls) == 1:
                return Recognition('Tell me about', 'accepted')
            if len(stt_calls) == 2:
                return Recognition('Tell me about Saturn rings', 'accepted')
            return Recognition('What is a nebula', 'accepted')

        # 1) Patient mode: 10 voiced frames + 13 silent frames (~416ms) triggers speculative STT;
        # incomplete "Tell me about" MUST keep holding until user resumes and finishes cleanly!
        # 2) Then a complete "What is a nebula" commits early via smart_turn reusing prefetched STT.
        with patch.object(server, 'AstroSageLLM', EchoLLM), \
             patch.object(server, 'stream_answer', fast_stream), \
             patch.object(server, 'recognize_audio', smart_recognize):
            client = TestClient(server.app)
            with client.websocket_connect('/ws') as ws:
                ws.send_json({'type': 'voice_settings', 'stream_vad': True, 'pause_mode': 'patient'})

                probs_turn1 = iter([0.85] * 10 + [0.05] * 14 + [0.85] * 10 + [0.05] * 72)
                with patch('speech_detection.StreamingSileroVAD._frame_probability', side_effect=lambda *_: next(probs_turn1, 0.05)):
                    # Phrase 1 + 448ms pause
                    for i in range(24):
                        ws.send_bytes(_pcm_chunk(amplitude=0.06 if i < 10 else 0.0002))
                    # Yield event loop briefly so speculative STT runs during pause
                    import time
                    time.sleep(0.05)
                    # User resumes after breathing -> completes phrase + waits
                    for i in range(82):
                        ws.send_bytes(_pcm_chunk(amplitude=0.06 if i < 10 else 0.0002))

                transcripts = []
                for _ in range(30):
                    raw = ws.receive()
                    if raw.get('text'):
                        ev = json.loads(raw['text'])
                        if ev.get('type') == 'transcript':
                            transcripts.append(ev.get('text'))
                        elif ev.get('type') == 'audio_done':
                            break
                self.assertEqual(transcripts, ['Tell me about Saturn rings'])

                # Turn 2: Complete question triggers early Smart-Turn commit at ~400ms pause (ZERO duplicate STT call!)
                ws.send_json({'type': 'playback_state', 'playing': False})
                calls_before_turn2 = len(stt_calls)
                probs_turn2 = iter([0.85] * 10 + [0.05] * 14)
                with patch('speech_detection.StreamingSileroVAD._frame_probability', side_effect=lambda *_: next(probs_turn2, 0.05)):
                    for i in range(24):
                        ws.send_bytes(_pcm_chunk(amplitude=0.06 if i < 10 else 0.0002))

                t2_events = []
                for _ in range(30):
                    raw = ws.receive()
                    if raw.get('text'):
                        ev = json.loads(raw['text'])
                        t2_events.append(ev)
                        if ev.get('type') == 'audio_done':
                            break
                self.assertTrue(any(e.get('type') == 'vad_state' and e.get('state') == 'speech_end' and e.get('reason') == 'smart_turn' for e in t2_events))
                self.assertTrue(any(e.get('type') == 'transcript' and e.get('text') == 'What is a nebula' for e in t2_events))
                # Only 1 STT execution for turn 2 (prefetched result reused without duplicate recognize_audio!)
                self.assertEqual(len(stt_calls) - calls_before_turn2, 1)


if __name__ == '__main__':
    unittest.main()
