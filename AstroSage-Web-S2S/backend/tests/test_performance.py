import asyncio
import time
import unittest
from types import SimpleNamespace
import tempfile

from trivia.bank import TriviaBank
from trivia.session import TriviaSession
from visuals.library import resolve_space_visual

class FakeSocket:
    def __init__(self):
        self.events = []
        self.audio = []
    async def send_json(self, d): self.events.append(d)
    async def send_bytes(self, d): self.audio.append(d)

class FakeTTS:
    async def generate_audio(self, text): return b'RIFF-test'

class TriviaOptimizationBenchmarkTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.bank = TriviaBank(self.tmp.name)
        self.ws = FakeSocket()
        self.s = TriviaSession(
            self.ws, self.bank, FakeTTS(),
            lambda *args: SimpleNamespace(status='accepted', text=''),
            None, SimpleNamespace(items=[]),
            'benchmark-session', answer_seconds=10
        )

    async def asyncTearDown(self):
        await self.s.cancel_tasks()
        await self.bank.close()
        self.tmp.cleanup()

    def test_visual_lookup_benchmark_latency_under_100ms(self):
        """Visual resolution for any trivia question must be instant (<100ms) without blocking on external network calls."""
        queries = [
            ("What is dark energy?", "cosmology-1"),
            ("How does Fiske Planetarium show the stars?", "fiske-1"),
            ("Which planet has the most moons?", "jupiter-1"),
            ("What is an arbitrary exotic astronomy concept that has no pre-defined keyword?", "unknown-concept-xyz"),
        ]
        start = time.perf_counter()
        for q_text, cid in queries:
            vis = resolve_space_visual(q_text, concept_id=cid, allow_fallback=True)
            self.assertIsNotNone(vis)
            self.assertIn('image_url', vis)
        elapsed = time.perf_counter() - start
        avg_latency_ms = (elapsed / len(queries)) * 1000
        print(f"\n[Benchmark] Average visual lookup latency: {avg_latency_ms:.2f}ms (total {elapsed*1000:.2f}ms for {len(queries)} queries)")
        # Must resolve in under 100ms total, proving no blocking synchronous NASA HTTP requests
        self.assertLess(avg_latency_ms, 50.0, f"Visual lookup too slow ({avg_latency_ms:.2f}ms > 50ms) - causes screen freeze/blanking!")

    async def test_session_next_instant_dispatch_under_150ms(self):
        """Next question dispatch must complete immediately (<150ms) without stalling for 1-2 seconds."""
        start = time.perf_counter()
        await self.s.next()
        elapsed_ms = (time.perf_counter() - start) * 1000
        print(f"\n[Benchmark] session.next() elapsed: {elapsed_ms:.2f}ms")
        self.assertEqual(self.s.phase, 'answering')
        self.assertLess(elapsed_ms, 150.0, f"next() stalled for {elapsed_ms:.2f}ms (>150ms) - causes 1-2s blank freeze!")
        await self.s.cancel_tasks()
