import importlib
import unittest
from typing import get_type_hints


class DeepDiveStartupTests(unittest.TestCase):
    def test_catalog_import_and_annotations_resolve(self):
        catalog = importlib.import_module('services.deepdive_data')
        self.assertIn('return', get_type_hints(catalog.get_deep_dive_topic))
        self.assertEqual(catalog.get_deep_dive_topic('black-holes')['id'], 'black-holes')
        self.assertIsNone(catalog.get_deep_dive_topic('not-a-topic'))
