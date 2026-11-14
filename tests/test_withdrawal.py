"""Withdrawal exercises real HTTP parsing with in-memory request/response streams."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import server
import test_api


class WithdrawalTest(unittest.TestCase):
    call = test_api.APITest.call

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.original_db = server.DB_PATH
        server.DB_PATH = Path(self.temp.name) / 'withdrawal.sqlite3'
        server.init_db()
        server.RATE.clear()
        self.client, self.other = {}, {}
        self.rid = self.call('/api/reports', {'title':'Sensitive original title','description':'Sensitive original description','category':'dumping','lat':25,'lon':84})[1]['report']['id']
        self.route = '/api/reports/' + self.rid
        self.call(self.route+'/follow', {}, self.other)
        self.call(self.route+'/vote', {}, self.other)
        self.call(self.route+'/evidence', {'description':'Sensitive evidence content'}, self.other)
        with server.connect() as db:
            self.ledger = [tuple(r) for r in db.execute('SELECT * FROM reward_events ORDER BY rowid')]
            db.execute("INSERT INTO notifications VALUES('old',?,?,?, ?,0,'update')", (self.other['cookie'].split('=',1)[1], self.rid,'Sensitive original title: old update',server.now()))

    def tearDown(self):
        server.DB_PATH = self.original_db
        self.temp.cleanup()

    def withdraw(self):
        return self.call(self.route+'/withdraw', {'confirmation':'WITHDRAW THIS REPORT'})

    def test_confirmation_ownership_and_idempotence(self):
        for confirmation in [None, True, 'yes', ' WITHDRAW THIS REPORT']:
            self.assertEqual(self.call(self.route+'/withdraw', {'confirmation':confirmation})[0],400)
        self.assertEqual(self.call(self.route+'/withdraw', {'confirmation':'WITHDRAW THIS REPORT'}, self.other)[0],404)
        self.assertEqual(self.call('/api/reports')[1]['reports'][0]['id'],self.rid)
        code, first = self.withdraw()
        self.assertEqual(code,200)
        self.assertTrue(first['report']['withdrawn'])
        self.assertIsNotNone(first['report']['withdrawn_at'])
        self.assertEqual(self.withdraw()[1],first)
        with server.connect() as db:
            self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM reward_events ORDER BY rowid')],self.ledger)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM notifications WHERE kind='withdrawal'").fetchone()[0],1)
            for row in db.execute('SELECT message FROM notifications WHERE report_id=?',(self.rid,)):
                self.assertNotIn('Sensitive', row[0])
            self.assertEqual(db.execute('SELECT COUNT(*) FROM votes').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM evidence').fetchone()[0],1)

    def test_private_retention_public_hiding_and_blocked_mutations(self):
        self.withdraw()
        notifications = self.call('/api/notifications',client=self.other)[1]['notifications']
        self.assertTrue(any(n['kind'] == 'withdrawal' for n in notifications))
        self.assertTrue(all('Sensitive' not in n['message'] for n in notifications))
        self.assertEqual(self.call('/api/reports')[1]['reports'],[])
        own=self.call('/api/my-reports')[1]['reports']
        self.assertEqual(own[0]['title'],'Sensitive original title')
        self.assertEqual(set(own[0]),{'id','title','category','created_at','status','withdrawn_at','mine','withdrawn','category_label'})
        self.assertEqual(self.call('/api/privacy/export')[1]['reports'][0]['description'],'Sensitive original description')
        self.assertEqual(self.call('/api/my-reports',client=self.other)[1]['reports'],[])
        self.assertTrue(self.call('/api/privacy/export')[1]['reports'][0]['withdrawn_at'])
        self.assertEqual(self.call('/api/privacy/export',client=self.other)[1]['reports'],[])
        for client in [self.client,self.other]:
            for action in ['vote','follow','evidence']:
                self.assertIn(self.call(self.route+'/'+action,{'description':'More private evidence'},client)[0],[404,409])
        self.assertEqual(self.call(self.route+'/status',{'status':'resolved','note':'Reviewed report details'})[0],403)
        with patch.dict(os.environ,{'GREENSHIFT_ADMIN_TOKEN':'moderator-test'}):
            headers={'Authorization':'Bearer moderator-test'}
            self.assertEqual(self.call('/api/moderation')[0],403)
            queue=self.call('/api/moderation',client=self.other,headers=headers)[1]['reports']
            self.assertTrue(queue[0]['withdrawn'])
            self.assertEqual(queue[0]['title'],'Sensitive original title')
            self.assertEqual(queue[0]['evidence'][0]['description'],'Sensitive evidence content')
            self.assertEqual(self.call(self.route+'/status',{'status':'resolved','note':'Reviewed report details'},self.other,headers)[0],409)
        with server.connect() as db:
            self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM reward_events ORDER BY rowid')],self.ledger)
            with self.assertRaises(server.APIError):
                server.report_json(db,self.rid,self.other['cookie'].split('=',1)[1])

    def test_existing_database_migration_retains_records(self):
        # Recreate the pre-withdrawal report schema without touching other tables.
        with server.connect() as db:
            db.execute('ALTER TABLE reports DROP COLUMN withdrawn_at')
        server.init_db()
        server.init_db()
        report=self.call('/api/my-reports')[1]['reports'][0]
        self.assertFalse(report['withdrawn'])
        self.assertIsNone(report['withdrawn_at'])
        self.assertEqual(report['id'],self.rid)
        with server.connect() as db:
            self.assertEqual([tuple(r) for r in db.execute('SELECT * FROM reward_events ORDER BY rowid')],self.ledger)


if __name__ == '__main__':
    unittest.main()
