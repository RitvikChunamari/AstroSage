import asyncio
import unittest
from speech_pipeline import stream_answer, take_sentences

class SentenceTests(unittest.TestCase):
    def test_decimal_and_tail(self):
        sentences, tail = take_sentences('It is 13.8 billion years old. The remainder')
        self.assertEqual(sentences, ['It is 13.8 billion years old.'])
        self.assertEqual(take_sentences(tail, final=True), (['The remainder'], ''))

    def test_abbreviation(self):
        self.assertEqual(take_sentences('Dr. Smith studies stars. Next'),
                         (['Dr. Smith studies stars.'], 'Next'))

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
