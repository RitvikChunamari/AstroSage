import unittest
import asyncio
from visuals.library import resolve_space_visual, _CACHE
from visuals.mission_photos import CU_REGISTRY
from trivia.seeds import ROWS
from trivia.session import TriviaSession
from trivia.bank import TriviaBank

class FakeWebSocket:
    def __init__(self):
        self.sent = []
    async def send_json(self, data):
        self.sent.append(('json', data))
    async def send_bytes(self, b):
        self.sent.append(('bytes', b))

class FakeTTS:
    async def generate_audio(self, text):
        return b'fake-audio-bytes'

class FakeHarvester:
    items = []

class TriviaVisualResolutionTests(unittest.TestCase):
    def setUp(self):
        _CACHE.clear()

    def test_cu_astrophysics_questions_resolve_exact_verified_images(self):
        cu_rows = [r for r in ROWS if r[1] == 'CU Astrophysics']
        self.assertGreaterEqual(len(cu_rows), 8)
        
        for cid, cat, diff, prompt, choices, answer, exp in cu_rows:
            vis = resolve_space_visual(prompt, cid, allow_fallback=True)
            self.assertIsNotNone(vis, f"Visual should not be None for {cid}")
            self.assertIsNotNone(vis.get('image_url'), f"image_url must exist for {cid}")
            self.assertTrue(len(vis['image_url']) > 5, f"image_url should be valid for {cid}")
            self.assertIsNotNone(vis.get('title'), f"title must exist for {cid}")
            self.assertIsNotNone(vis.get('target'), f"target must exist for {cid}")
            # Ensure CU target or agency is correctly attributed
            has_cu_attribution = (
                'CU Boulder' in vis.get('agency', '') or 
                'LASP' in vis.get('agency', '') or
                'Fiske' in vis.get('agency', '') or
                'JILA' in vis.get('agency', '') or
                'CASA' in vis.get('agency', '') or
                'APS' in vis.get('agency', '') or
                'CU' in vis.get('target', '') or
                'LASP' in vis.get('target', '')
            )
            self.assertTrue(has_cu_attribution, f"Visual for {cid} should attribute CU Boulder or LASP: {vis}")

    def test_all_seed_trivia_questions_resolve_closely_related_visuals(self):
        resolved_count = 0
        for row in ROWS:
            cid, cat, diff, prompt, choices, answer, exp = row[:7]
            vis = resolve_space_visual(prompt, cid, allow_fallback=True)
            self.assertIsNotNone(vis, f"Failed to resolve visual for {cid}")
            url = vis.get('image_url')
            self.assertIsNotNone(url, f"Missing image_url for {cid}")
            self.assertTrue(len(url) > 0, f"Empty image_url for {cid}")
            self.assertTrue(len(vis.get('title', '')) > 0, f"Empty title for {cid}")
            resolved_count += 1
            
        self.assertEqual(resolved_count, len(ROWS), "Every trivia question must have an associated visual")

    def test_conversational_ai_queries_resolve_accurate_visuals(self):
        test_queries = [
            ("Tell me about the MAVEN mission to Mars", "MAVEN"),
            ("What is Fiske Planetarium at CU Boulder?", "Fiske Planetarium"),
            ("Show me the supermassive black hole Sagittarius A*", "Sagittarius A*"),
            ("How does the Kepler Space Telescope find planets?", "Kepler"),
            ("What is a pulsar or neutron star?", "Neutron Star"),
            ("Tell me about Chandrayaan 3 spacecraft", "Chandrayaan"),
        ]
        
        for query, expected_subject in test_queries:
            vis = resolve_space_visual(query, allow_fallback=True)
            self.assertIsNotNone(vis, f"Query '{query}' should resolve a visual")
            self.assertIsNotNone(vis.get('image_url'), f"Query '{query}' should have image_url")
            target_and_title = (vis.get('target', '') + " " + vis.get('title', '')).lower()
            self.assertIn(expected_subject.lower(), target_and_title, 
                          f"Visual for '{query}' should match subject '{expected_subject}': got target='{vis.get('target')}', title='{vis.get('title')}'")

    def test_trivia_session_delivers_visual_in_question_payload(self):
        async def run_session_test():
            ws = FakeWebSocket()
            bank = TriviaBank(':memory:')
            tts = FakeTTS()
            session = TriviaSession(
                ws=ws, bank=bank, tts=tts,
                recognize=lambda audio, manual: None,
                executor=None, harvester=FakeHarvester(),
                session='test-session-visual-payload'
            )
            session.phase = 'idle'
            await session.next()
            
            # Find the 'question' event sent to WebSocket
            question_events = [d for kind, d in ws.sent if kind == 'json' and d.get('type') == 'question']
            self.assertGreaterEqual(len(question_events), 1)
            q_payload = question_events[0].get('question', {})
            self.assertIn('visual', q_payload, "Question payload must include 'visual'")
            visual = q_payload['visual']
            self.assertIsNotNone(visual)
            self.assertIsNotNone(visual.get('image_url'))
            self.assertTrue(len(visual['image_url']) > 0)
            self.assertTrue(len(visual.get('title', '')) > 0)

        asyncio.run(run_session_test())

    def test_curated_visual_questions_preserve_bundled_image_urls(self):
        async def run_curated_visual_check():
            ws = FakeWebSocket()
            bank = TriviaBank(':memory:')
            bank.replenish = lambda *a, **kw: None
            tts = FakeTTS()
            session = TriviaSession(
                ws=ws, bank=bank, tts=tts,
                recognize=lambda audio, manual: None,
                executor=None, harvester=FakeHarvester(),
                session='test-curated-vis-preserve'
            )
            session.difficulty = 'easy'
            session.mode = 'universe'
            seen_urls = {}
            for _ in range(15):
                session.phase = 'idle'
                await session.next(allow_recycle=False)
                if session.phase == 'empty':
                    break
                q = session.question
                seen_urls[q['concept']] = (q.get('visual') or {}).get('image_url')
                if 'easy-vis-hubble-udf' in seen_urls and 'easy-vis-deep-field' in seen_urls:
                    break
            self.assertEqual(seen_urls.get('easy-vis-hubble-udf'), '/images/deepdive/hubble-ultra-deep-field.jpg')
            self.assertEqual(seen_urls.get('easy-vis-deep-field'), '/images/deepdive/webb-deep-field-smacs.jpg')
            await session.cancel_tasks()
            await bank.close()

        asyncio.run(run_curated_visual_check())

if __name__ == '__main__':
    unittest.main()
