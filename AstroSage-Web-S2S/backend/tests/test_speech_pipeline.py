import asyncio
import unittest
from speech_pipeline import stream_answer, take_clauses, take_sentences


class SentenceTests(unittest.TestCase):
    def test_decimal_and_tail(self):
        sentences, tail = take_sentences('It is 13.8 billion years old. The remainder')
        self.assertEqual(sentences, ['It is 13.8 billion years old.'])
        self.assertEqual(take_sentences(tail, final=True), (['The remainder'], ''))

    def test_abbreviation(self):
        self.assertEqual(take_sentences('Dr. Smith studies stars. Next'),
                         (['Dr. Smith studies stars.'], 'Next'))

    def test_take_clauses_flushes_opening_clause_and_protects_numbers(self):
        clauses, tail = take_clauses(
            'High above the ringed equator, icy moons sweep clean lanes ',
            first_chunk=True,
        )
        self.assertEqual(clauses, ['High above the ringed equator,'])
        self.assertEqual(tail, 'icy moons sweep clean lanes ')

        # Comma numbers like 13,800 or short <5-word openers must stay buffered.
        clauses_num, tail_num = take_clauses(
            'About 13,800 million years, still waiting',
            first_chunk=True,
        )
        self.assertEqual(clauses_num, [])
        self.assertEqual(tail_num, 'About 13,800 million years, still waiting')

        clauses_short, _ = take_clauses('Well, look closely at ', first_chunk=True)
        self.assertEqual(clauses_short, [])

class PipelineTests(unittest.IsolatedAsyncioTestCase):
    async def test_text_finishes_while_speech_waits_and_audio_stays_in_order(self):
        release = asyncio.Event(); text_done = asyncio.Event()
        events=[]; audio=[]
        class Voice:
            async def generate_audio(self, text):
                await release.wait()
                return text.encode()
        async def chunks():
            yield 'One sentence. '
            yield 'Another without punctuation'
        async def event(e):
            events.append(e['type'])
            if e['type']=='transcript_end': text_done.set()
        async def send(a): audio.append(a)
        task=asyncio.create_task(stream_answer(chunks(),Voice(),event,send))
        await asyncio.wait_for(text_done.wait(), 1)
        self.assertEqual(audio, [])
        release.set(); await task
        self.assertEqual(audio,[b'One sentence.', b'Another without punctuation'])
        self.assertEqual(events[-1], 'audio_done')

    async def test_cancel_stops_speech_and_does_not_send_completion(self):
        entered=asyncio.Event(); cancelled=asyncio.Event(); events=[]
        class Voice:
            async def generate_audio(self,text):
                entered.set()
                try: await asyncio.Event().wait()
                finally: cancelled.set()
        async def chunks(): yield 'A sentence. '
        async def send(e): events.append(e)
        task=asyncio.create_task(stream_answer(chunks(),Voice(),send,send))
        await asyncio.wait_for(entered.wait(),1)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError): await task
        self.assertTrue(cancelled.is_set())
        self.assertNotIn({'type':'audio_done'},events)

    async def test_speech_failure_cancels_producer(self):
        class Voice:
            async def generate_audio(self,text): raise RuntimeError('failed')
        async def chunks():
            for i in range(100): yield 'A sentence. '
        async def send(e): pass
        with self.assertRaises(ExceptionGroup):
            await asyncio.wait_for(stream_answer(chunks(),Voice(),send,send),1)

    async def test_streaming_tts_emits_opening_clause_before_sentence_end_or_text_finish(self):
        gate = asyncio.Event()
        first_audio_seen = asyncio.Event()
        audio = []
        spoken_clauses = []

        class StreamingVoice:
            supports_streaming = True
            supports_emotion = True

            async def stream_audio(self, text, emotion=None):
                spoken_clauses.append((text, emotion))
                yield b"PCM1:" + text.encode()
                yield b"PCM2"

        async def chunks():
            yield "Deep inside a collapsing core, "
            await gate.wait()
            yield "gravity crushes protons and electrons together."

        async def event(_e):
            pass

        async def send_audio(chunk):
            audio.append(chunk)
            if len(audio) >= 2:
                first_audio_seen.set()

        task = asyncio.create_task(stream_answer(chunks(), StreamingVoice(), event, send_audio, emotion="dramatic"))
        await asyncio.wait_for(first_audio_seen.wait(), 1.0)
        # First clause began emitting streaming PCM before the LLM even released the rest of the sentence!
        self.assertEqual(spoken_clauses, [("Deep inside a collapsing core,", "dramatic")])
        self.assertEqual(audio[:2], [b"PCM1:Deep inside a collapsing core,", b"PCM2"])
        gate.set()
        await task
        self.assertEqual(spoken_clauses[1][0], "gravity crushes protons and electrons together.")
        self.assertEqual(len(audio), 4)

    async def test_cancel_halts_streaming_tts_mid_generator(self):
        started = asyncio.Event()
        aborted = asyncio.Event()

        class SlowStreamVoice:
            supports_streaming = True

            async def stream_audio(self, text):
                yield b"FIRST"
                started.set()
                try:
                    await asyncio.Event().wait()
                finally:
                    aborted.set()

        async def chunks():
            yield "High above the northern horizon, "
            await asyncio.Event().wait()

        async def noop(_x):
            pass

        task = asyncio.create_task(stream_answer(chunks(), SlowStreamVoice(), noop, noop))
        await asyncio.wait_for(started.wait(), 1.0)
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertTrue(aborted.is_set())
