import unittest
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.cu_knowledge import CUAstrophysicsKnowledgeStore, CU_ASTROPHYSICS_FACTS
from trivia.bank import TriviaBank
from trivia.seeds import questions

class CUKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.store = CUAstrophysicsKnowledgeStore()
        self.bank = TriviaBank(':memory:')

    def tearDown(self):
        self.bank.db.close()

    def test_cu_knowledge_contains_fiske_and_lasp(self):
        self.assertGreaterEqual(len(CU_ASTROPHYSICS_FACTS), 15)
        fiske_matches = self.store.search('fiske planetarium dome', limit=3)
        self.assertTrue(any('65-foot' in m['content'] or 'Fiske' in m['category'] for m in fiske_matches))

        lasp_matches = self.store.search('LASP planetary missions MAVEN', limit=3)
        self.assertTrue(any('LASP' in m['category'] or 'MAVEN' in m['content'] for m in lasp_matches))

    def test_cu_alumni_and_jila(self):
        jila_matches = self.store.search('Bose-Einstein Condensate Jun Ye atomic clock', limit=3)
        self.assertTrue(any('JILA' in m['category'] or 'Nobel' in m['content'] for m in jila_matches))

        alumni_matches = self.store.search('Kalpana Chawla astronaut', limit=3)
        self.assertTrue(any('Kalpana' in m['content'] for m in alumni_matches))

    def test_cu_questions_in_seed_bank(self):
        cu_qs = [q for q in questions() if q.get('category') == 'CU Astrophysics']
        self.assertGreaterEqual(len(cu_qs), 15, "Expected at least 15 CU astrophysics seed questions")

        # Verify CU questions cover easy, medium, and hard
        diffs = {q.get('difficulty') for q in cu_qs}
        self.assertIn('easy', diffs)
        self.assertIn('medium', diffs)
        self.assertIn('hard', diffs)

    def test_cu_take_guarantees_cu_question(self):
        session = 'test-cu-session'
        q = self.bank.take_cu(session, difficulty='all')
        self.assertIsNotNone(q)
        self.assertEqual(q.get('category'), 'CU Astrophysics')

if __name__ == '__main__':
    unittest.main()
