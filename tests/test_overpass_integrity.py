"""Upstream execution failures must not become successful empty searches."""
import unittest
from unittest.mock import patch
import server


class OverpassIntegrity(unittest.TestCase):
    def setUp(self):
        server.CACHE.clear()

    def test_partial_result_is_unavailable_for_both_journeys(self):
        with patch('server.fetch_json', return_value={'remark':'runtime timeout','elements':[]}):
            self.assertFalse(server.disposal(28,77)['available'])
            self.assertFalse(server.source_exploration(28,77)['available'])

    def test_missing_elements_is_not_an_empty_success(self):
        with patch('server.fetch_json', return_value={}):
            self.assertFalse(server.disposal(28,77)['available'])

    def test_genuine_empty_completed_query_remains_distinct(self):
        with patch('server.fetch_json', return_value={'elements':[]}):
            result=server.disposal(28,77)
        self.assertTrue(result['available'])
        self.assertEqual(result['points'],[])
