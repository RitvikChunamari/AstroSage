import unittest
from llm import is_astronomy_topic, AstroSageLLM
from visuals.library import resolve_space_visual
from visuals.relevance import REJECT_TERRESTRIAL
from trivia.seeds import questions
from trivia.bank import TriviaBank, parse_difficulty

class TestDomainAndVisualFixes(unittest.TestCase):
    def test_domain_guardrail_allows_astronomy(self):
        valid_queries = [
            "What did Vera Rubin discover about dark matter?",
            "How do black holes form in space?",
            "What is the James Webb Space Telescope observing?",
            "Tell me about the MAVEN mission at CU Boulder LASP",
            "Why is Mars red?",
            "How does stellar nucleosynthesis work in massive stars?",
            "What are cosmic voids and filaments?"
        ]
        for query in valid_queries:
            self.assertTrue(is_astronomy_topic(query), f"Should allow astronomy query: {query}")

    def test_domain_guardrail_rejects_out_of_context(self):
        off_topic_queries = [
            "How do I bake a chocolate chip cake?",
            "Who won the NFL football game yesterday?",
            "Write python code to reverse a linked list",
            "What is the best cryptocurrency to buy?",
            "Tell me about pop music stars in 2026",
            "How do I fix a leaking bathroom sink faucet?"
        ]
        for query in off_topic_queries:
            self.assertFalse(is_astronomy_topic(query), f"Should reject off-topic query: {query}")

    def test_vera_rubin_visual_rejects_coins_and_currency(self):
        visual = resolve_space_visual("Vera Rubin")
        self.assertIsNotNone(visual, "Should resolve a visual for Vera Rubin")
        title = (visual.get("title") or "").lower()
        caption = (visual.get("caption") or "").lower()
        image_url = (visual.get("image_url") or "").lower()

        # Must not be a quarter, coin, or currency
        self.assertNotIn("quarter", title, "Vera Rubin visual must not be a quarter coin")
        self.assertNotIn("coin", title, "Vera Rubin visual must not be a coin")
        self.assertNotIn("quarter", caption, "Vera Rubin caption must not be a quarter coin")
        self.assertNotIn("quarter", image_url, "Vera Rubin URL must not be a coin design")

    def test_reject_terrestrial_regex_includes_coins_and_currency(self):
        self.assertTrue(bool(REJECT_TERRESTRIAL.search("Design of U S quarter featuring Dr Vera C Rubin")))
        self.assertTrue(bool(REJECT_TERRESTRIAL.search("commemorative coin medal")))
        self.assertTrue(bool(REJECT_TERRESTRIAL.search("rubin-quarterscoin-verarubin")))
        self.assertTrue(bool(REJECT_TERRESTRIAL.search("us postage stamp")))

    def test_difficulty_tiers_include_expert_and_easy_visuals(self):
        qs = questions()
        difficulties = set(q.get("difficulty") for q in qs)
        self.assertIn("easy", difficulties)
        self.assertIn("medium", difficulties)
        self.assertIn("hard", difficulties)
        self.assertIn("expert", difficulties)

        # Easy questions should have image questions for kids (5+)
        easy_visual_qs = [q for q in qs if q.get("difficulty") == "easy" and q.get("visual_url")]
        self.assertGreaterEqual(len(easy_visual_qs), 5, "Easy mode must include visual image questions for kids")

if __name__ == '__main__':
    unittest.main()
