import json
import time
import unittest
from unittest.mock import patch
from visuals import library
from visuals.relevance import intent, score, image_kind
from visuals.mission_photos import reviewed_mission_visual

def candidate(title, keywords=(), description='Stars and galaxies in deep space'):
    return {'data': [{'title': title, 'keywords': list(keywords), 'description': description,
                      'media_type': 'image', 'nasa_id': title}],
            'links': [{'href': 'https://images-assets.nasa.gov/image/test/test~thumb.jpg',
                       'rel': 'preview', 'render': 'image'}]}

class RelevanceTests(unittest.TestCase):
    def setUp(self):
        library._CACHE.clear()

    def test_moons_are_not_parent_planets(self):
        for moon, parent in [('Europa', 'Jupiter'), ('Titan', 'Saturn'), ('Triton', 'Neptune')]:
            subjects = intent('Tell me about ' + moon)
            self.assertEqual(subjects[0][0], moon.lower())
            self.assertEqual(score(candidate(parent), subjects), 0)
            self.assertGreater(score(candidate(moon), subjects), 0)

    def test_specific_phenomena_and_instruments(self):
        self.assertEqual(intent('Show the solar eclipse')[0][0], 'solar eclipse')
        self.assertEqual({n for n, _ in intent('Hubble image of Saturn')}, {'saturn', 'hubble telescope'})
        self.assertEqual(intent('total solar eclipse')[0][0], 'total solar eclipse')
        self.assertEqual(score(candidate('Black hole'), intent('black hole M87')), 0)
        self.assertEqual(score(candidate('Sun'), intent('solar eclipse')), 0)
        self.assertEqual(score(candidate('Supernova'), intent('neutron star')), 0)

    def test_generic_astronomy_is_not_relevance(self):
        self.assertEqual(score(candidate('Hubble Spies a UFO'), intent('Why do stars shine?')), 0)
        self.assertGreater(score(candidate('Nuclear fusion'), intent('Why do stars shine?')), 0)
        self.assertEqual(score(candidate('A distant galaxy', description='Europa'), intent('Europa')), 0)

    def test_comparisons_need_both_subjects(self):
        subjects = intent('Compare Mars and Venus')
        self.assertEqual(score(candidate('Mars'), subjects), 0)
        self.assertGreater(score(candidate('Mars and Venus'), subjects), 0)

    def test_events_and_untrusted_links_rejected(self):
        self.assertEqual(score(candidate('Europa press conference'), intent('Europa')), 0)
        item = candidate('Europa'); item['links'][0]['href'] = 'https://example.com/europa.jpg'
        self.assertEqual(score(item, intent('Europa')), 0)
        self.assertEqual(score({'data': []}, intent('Europa')), 0)

    def test_ranking_and_cache(self):
        items = [candidate('Europa briefing'), candidate('Jupiter', ['Europa']), candidate('Europa')]
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, *args): return json.dumps({'collection': {'items': items}}).encode()
        with patch.object(library.urllib.request, 'urlopen', return_value=Response()) as request:
            result = library.resolve_space_visual('Show me Europa')
            self.assertEqual(result['title'], 'Europa')
            result['title'] = 'mutated'
            self.assertEqual(library.resolve_space_visual('Tell me about Europa')['title'], 'Europa')
            self.assertEqual(request.call_count, 1)
            self.assertEqual(request.call_args.kwargs['timeout'], 3)

    def test_failure_is_cached_and_not_unrelated_fallback(self):
        with patch.object(library.urllib.request, 'urlopen', side_effect=TimeoutError) as request:
            for _ in range(2):
                self.assertIsNone(library.resolve_space_visual('Europa')['image_url'])
            self.assertEqual(request.call_count, 1)
        self.assertIsNone(library.resolve_space_visual('hello'))

    def test_chandrayaan_defaults_to_reviewed_hardware_photo(self):
        with patch.object(library.urllib.request, 'urlopen', side_effect=AssertionError('No search needed')):
            for query in ['Chandrayaan', 'Tell me about Chandrayaan tech', 'Show Chandrayaan-3']:
                result = library.resolve_space_visual(query)
                self.assertEqual(result['id'], 'isro_ch3_integrated_photo')
                self.assertEqual(result['image_fit'], 'contain')
                self.assertIn('isro.gov.in', result['image_url'])

    def test_mission_versions_and_requested_views_are_not_substituted(self):
        for query in ['Chandrayaan-1', 'Chandrayaan 2', 'Chandrayaan 3 rover', 'Chandrayaan landing site', 'Chandrayaan propulsion diagram']:
            self.assertIsNone(reviewed_mission_visual(query), query)
        self.assertEqual(reviewed_mission_visual('Chandrayaan 3 diagram')['id'], 'isro_ch3_lander_diagram')
        self.assertIsNone(reviewed_mission_visual('Chandrayaan graph'))

    def test_sparse_metadata_known_chart_is_rejected(self):
        item = candidate('Cassini and Chandrayaan-1 Agree')
        item['data'][0]['nasa_id'] = 'PIA12227'
        self.assertEqual(score(item, intent('Chandrayaan')), 0)
        self.assertGreater(score(item, intent('Chandrayaan'), 'graph'), 0)

    def test_generic_photo_vs_graph_intent(self):
        item = candidate('Europa', description='This graph shows measurements of Europa.')
        self.assertEqual(score(item, intent('Europa')), 0)
        self.assertGreater(score(item, intent('Europa'), 'graph'), 0)
        self.assertEqual(image_kind('Show Chandrayaan, not a diagram'), 'photo')
        self.assertEqual(image_kind('Show a diagram of Chandrayaan'), 'diagram')

    def test_photo_and_graph_cache_are_separate(self):
        items = [candidate('Europa'), candidate('Europa graph')]
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, *args): return json.dumps({'collection': {'items': items}}).encode()
        with patch.object(library.urllib.request, 'urlopen', return_value=Response()) as request:
            self.assertEqual(library.resolve_space_visual('Europa')['title'], 'Europa')
            self.assertEqual(library.resolve_space_visual('Europa graph')['title'], 'Europa graph')
            self.assertEqual(request.call_count, 2)

    def test_verification_cost(self):
        items = [candidate('Europa', ['Europa']) for _ in range(40)]
        start = time.perf_counter()
        for item in items: score(item, intent('Europa'))
        self.assertLess(time.perf_counter() - start, .1)

if __name__ == '__main__': unittest.main()
