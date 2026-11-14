"""Synthetic fixtures test parsing only, never warning accuracy."""
from datetime import datetime, timezone
import unittest
import alerts
from unittest.mock import patch
from urllib.error import HTTPError

CAP = b'''<alert xmlns="urn:oasis:names:tc:emergency:cap:1.2"><identifier>fixture</identifier><sender>Test agency</sender><sent>2026-11-13T01:00:00Z</sent><status>Actual</status><scope>Public</scope><msgType>Alert</msgType><info><language>en-IN</language><event>Rain</event><severity>Moderate</severity><effective>2026-11-13T01:00:00Z</effective><expires>2026-11-14T01:00:00Z</expires><headline>Fixture only</headline><instruction>Fixture instruction</instruction><area><areaDesc>Fixture district</areaDesc></area></info></alert>'''
NOW = datetime(2026, 11, 13, 20, tzinfo=timezone.utc)


class AlertTests(unittest.TestCase):
    def test_conditional_get_preserves_content_and_timestamp_on_304(self):
        alerts._XML_CACHE.clear()
        class Response:
            url = alerts.FEED
            headers = {'ETag': '"fixture-v1"'}
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, count): return b'<rss><channel/></rss>'
        with patch.object(alerts, 'urlopen', return_value=Response()):
            first = alerts.fetch_xml(alerts.FEED)
        timestamp = alerts._XML_CACHE[alerts.FEED]['content_retrieved_at']
        with patch.object(alerts, 'urlopen', side_effect=HTTPError(alerts.FEED, 304, 'Not Modified', {}, None)) as request:
            second = alerts.fetch_xml(alerts.FEED)
        self.assertEqual(first, second)
        self.assertEqual(alerts._XML_CACHE[alerts.FEED]['content_retrieved_at'], timestamp)
        self.assertEqual(request.call_args.args[0].get_header('If-none-match'), '"fixture-v1"')

    def test_preserves_metadata_and_validity(self):
        row = alerts.parse_cap(CAP, 'https://sachet.ndma.gov.in/', NOW)[0]
        self.assertEqual(row['agency'], 'Test agency')
        self.assertEqual(row['areas'], ['Fixture district'])
        self.assertEqual(row['severity'], 'Moderate')
        self.assertEqual(row['validity'], 'within-validity-period')
        self.assertEqual(row['instruction'], 'Fixture instruction')

    def test_expired_cancelled_and_unknown_are_distinct(self):
        late = datetime(2026, 11, 15, tzinfo=timezone.utc)
        self.assertEqual(alerts.parse_cap(CAP, '', late)[0]['validity'], 'expired')
        cancelled = CAP.replace(b'<msgType>Alert', b'<msgType>Cancel')
        self.assertEqual(alerts.parse_cap(cancelled, '', NOW)[0]['validity'], 'cancelled')
        unknown = CAP.replace(b'2026-11-14T01:00:00Z', b'unknown')
        self.assertEqual(alerts.parse_cap(unknown, '', NOW)[0]['validity'], 'validity-unknown')

    def test_test_or_private_messages_are_not_displayed(self):
        self.assertEqual(alerts.parse_cap(CAP.replace(b'>Actual<', b'>Test<'), '', NOW), [])
        self.assertEqual(alerts.parse_cap(CAP.replace(b'>Public<', b'>Private<'), '', NOW), [])

    def test_entities_and_invalid_xml_fail_safely(self):
        for raw in [b'<!DOCTYPE foo><rss/>', b'invalid']:
            result = alerts.official_alerts(lambda _: raw)
            self.assertFalse(result['available'])
            self.assertEqual(result['alerts'], [])

    def test_feed_allowlist_and_partial_failure(self):
        rss = b'<rss><channel><item><link>https://evil.example/cap</link></item><item><link>https://sachet.ndma.gov.in/cap_public_website/FetchXMLFile?identifier=123</link></item></channel></rss>'
        calls = []
        def fetch(url):
            calls.append(url)
            if url == alerts.FEED:
                return rss
            raise OSError('fixture failure')
        result = alerts.official_alerts(fetch)
        self.assertTrue(result['available'])
        self.assertEqual(result['failed_items'], 1)
        self.assertEqual(result['sampled_items'], 1)
        self.assertFalse(any('evil.example' in url for url in calls))
