"""Privacy routes exercise real HTTP sessions against isolated temporary SQLite."""
from pathlib import Path
import json
import tempfile
import unittest
import server
import test_api


class PrivacyTest(unittest.TestCase):
    call = test_api.APITest.call

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_db = server.DB_PATH
        server.DB_PATH = Path(self.temp.name) / 'privacy.sqlite3'
        server.init_db()
        server.RATE.clear()
        self.client, self.other = {}, {}
        for client, title in [(self.client, 'My report'), (self.other, 'Other report')]:
            self.call('/api/activity', {'type':'scan','title':title,'details':title}, client)
            self.call('/api/preferences', {'radius_km':5,'lat':25,'lon':84}, client)
            code, data = self.call('/api/reports', {'title':title,'description':title+' description','category':'dumping','lat':25,'lon':84}, client)
            self.assertEqual(code,200)
            client['report'] = data['report']['id']
        # Cross-contribute: exporting my report must not pull others' evidence.
        for client, description in [(self.client,'My own evidence'), (self.other,'Other private marker evidence')]:
            self.call('/api/reports/'+self.client['report']+'/evidence', {'description':description}, client)
        for client in [self.client,self.other]:
            self.call('/api/reports/'+self.other['report']+'/vote',{},client)

    def tearDown(self):
        server.DB_PATH = self.original_db
        self.temp.cleanup()

    def test_export_is_owned_complete_and_has_no_session_secret(self):
        code, data = self.call('/api/privacy/export')
        self.assertEqual(code,200)
        self.assertEqual([x['id'] for x in data['reports']],[self.client['report']])
        self.assertEqual([x['description'] for x in data['evidence']],['My own evidence'])
        self.assertEqual([x['title'] for x in data['activity']],['My report'])
        self.assertEqual(data['votes'],[{'report_id':self.other['report']}])
        self.assertEqual(data['follows'],[{'report_id':self.client['report']}])
        serialized=json.dumps(data)
        self.assertNotIn(self.client['cookie'].split('=')[1],serialized)
        self.assertNotIn(self.other['cookie'].split('=')[1],serialized)
        self.assertNotIn('Other private marker',serialized)
        for key in ['reports','evidence','activity','notifications','votes','follows']:
            self.assertTrue(all('user_id' not in row for row in data[key]))

    def test_clear_requires_confirmation_and_preserves_ownership_and_public_data(self):
        _, before = self.call('/api/privacy/export')
        _, other_before = self.call('/api/privacy/export',client=self.other)
        cookie=self.client['cookie']
        for bad in [{},{'confirmation':True},{'confirmation':'yes'}]:
            self.assertEqual(self.call('/api/privacy/clear-private',bad)[0],400)
        self.assertEqual(self.call('/api/privacy/export')[1]['activity'],before['activity'])
        self.assertEqual(self.call('/api/privacy/clear-private',{'confirmation':'CLEAR MY PRIVATE HISTORY'})[0],200)
        _, after = self.call('/api/privacy/export')
        self.assertEqual(after['activity'],[])
        self.assertEqual(after['notifications'],[])
        self.assertFalse(after['preferences']['nearby_enabled'])
        for key in ['reports','evidence','votes','follows']:
            self.assertEqual(after[key],before[key])
        self.assertEqual(self.client['cookie'],cookie)
        other_after=self.call('/api/privacy/export',client=self.other)[1]
        other_after.pop('exported_at')
        other_before.pop('exported_at')
        self.assertEqual(other_after,other_before)
        with server.connect() as db:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM sessions').fetchone()[0],2)

if __name__ == '__main__':
    unittest.main()

