import unittest
import os
from services.deepdive_data import get_deep_dive_topics, get_deep_dive_topic

class TestDeepDiveCatalog(unittest.TestCase):
    def test_six_topics_exist(self):
        topics = get_deep_dive_topics()
        self.assertEqual(len(topics), 6, "Expected exactly 6 curated topics")
        expected_slugs = {
            "black-holes",
            "cosmos-origin",
            "other-life",
            "buff-astronomers",
            "space-travel",
            "dark-side-moon",
        }
        found_slugs = {t["id"] for t in topics}
        self.assertEqual(expected_slugs, found_slugs)

    def test_topic_structure(self):
        for topic in get_deep_dive_topics():
            self.assertTrue(topic["title"], "Topic missing title")
            self.assertTrue(topic["tagline"], "Topic missing tagline")
            self.assertTrue(topic["spokenIntro"], "Topic missing spoken intro")
            self.assertGreaterEqual(len(topic["images"]), 3, f"Topic {topic['id']} needs at least 3 images")
            self.assertGreaterEqual(len(topic["chapters"]), 3, f"Topic {topic['id']} needs at least 3 chapters")
            self.assertGreaterEqual(len(topic["suggestedQuestions"]), 3, f"Topic {topic['id']} needs questions")

            # Check that images referenced by chapters exist in topic's images
            image_ids = {img["id"] for img in topic["images"]}
            for ch in topic["chapters"]:
                self.assertIn(ch["imageId"], image_ids, f"Chapter image {ch['imageId']} not in images")
                self.assertTrue(ch["spokenText"], "Chapter missing spoken text")
                self.assertGreaterEqual(len(ch["dossier"]), 3, "Chapter needs at least 3 dossier points")

    def test_local_images_exist(self):
        public_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend/public"))
        for topic in get_deep_dive_topics():
            for img in topic["images"]:
                url = img["image_url"]
                if url.startswith("/"):
                    local_path = os.path.join(public_dir, url.lstrip("/"))
                    self.assertTrue(os.path.exists(local_path), f"Missing local image file: {local_path}")
                    self.assertGreater(os.path.getsize(local_path), 5000, f"Image file too small or empty: {local_path}")

if __name__ == "__main__":
    unittest.main()
