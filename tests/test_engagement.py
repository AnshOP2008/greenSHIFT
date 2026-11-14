"""Persisted rewards through the real HTTP handler and isolated SQLite."""
import os
import base64
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
import server
import test_api
import engagement

class EngagementTest(unittest.TestCase):
    call = test_api.APITest.call
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.original=server.DB_PATH
        server.DB_PATH=Path(self.temp.name)/'test.db'; server.init_db(); server.RATE.clear()
        self.client={}; self.other={}
    def tearDown(self):
        server.DB_PATH=self.original; self.temp.cleanup()
    def activity(self, kind='scan', title='Plastic bottle', **extra):
        return self.call('/api/activity',dict(type=kind,title=title,details='',**extra))
    def classify(self, suffix=b'', available=True):
        image='data:image/png;base64,'+base64.b64encode(b'\x89PNG\r\n\x1a\n'+suffix).decode()
        with patch('waste_model.classify', return_value={'available':available,'material':'plastic'}):
            return self.call('/api/classify',{'image':image})
    def report(self, client=None, title='Dumped waste'):
        code,data=self.call('/api/reports',{'title':title,'description':'Waste beside the road','category':'dumping','lat':28,'lon':77},client)
        self.assertEqual(code,200); return data['report']['id']
    def test_caps_duplicates_clear_and_isolation(self):
        self.assertEqual(self.call('/api/progress')[1]['total_points'],0)
        self.assertEqual(self.classify()[1]['reward']['points'],1)
        self.assertEqual(self.classify()[1]['reward']['points'],0)
        self.call('/api/privacy/clear-private',{'confirmation':'CLEAR MY PRIVATE HISTORY'})
        self.assertEqual(self.classify()[1]['reward']['points'],0)
        for i in range(5): self.classify(str(i).encode())
        for i in range(5): self.activity('disposal',str(i))
        data=self.call('/api/progress')[1]
        self.assertEqual(data['total_points'],18)
        self.assertEqual(data['daily']['counts']['scan'],3)
        self.assertEqual(data['daily']['counts']['disposal'],3)
        self.assertEqual(self.call('/api/progress',client=self.other)[1]['total_points'],0)
        server.init_db()
        self.assertEqual(self.call('/api/progress')[1]['total_points'],18)
    def test_scan_log_cannot_mint_points_and_failed_model_preserves_manual_disposal(self):
        self.assertEqual(self.activity()[1]['reward']['points'],0)
        self.assertNotIn('reward',self.classify(available=False)[1])
        self.assertEqual(self.call('/api/progress')[1]['total_points'],0)
        self.assertEqual(self.activity('disposal')[1]['reward']['points'],5)
        self.assertEqual(self.call('/api/progress')[1]['total_points'],5)
    def test_request_keys_and_validation(self):
        self.assertEqual(self.activity('disposal',event_key='request_123')[1]['reward']['points'],5)
        self.assertEqual(self.activity('disposal',title='Changed title',event_key='request_123')[1]['reward']['points'],0)
        for key in [True,4,'tiny','bad key spaces']:
            self.assertEqual(self.activity('disposal',event_key=key)[0],400)
    def test_reports_evidence_and_resolution_once(self):
        rid=self.report()
        for i in range(3): self.report(title='Distinct dumped waste '+str(i))
        own='/api/reports/'+rid
        self.call(own+'/evidence',{'description':'My own evidence description'})
        self.assertEqual(self.call('/api/progress')[1]['total_points'],10)
        for i in range(5):
            self.call(own+'/evidence',{'description':'Other evidence '+str(i)},self.other)
        self.assertEqual(self.call('/api/progress',client=self.other)[1]['total_points'],9)
        self.call(own+'/evidence',{'description':'Other evidence 0'},self.other)
        for action in ['vote','follow','vote','follow']:
            self.call(own+'/'+action,{},self.other)
        self.assertEqual(self.call('/api/progress',client=self.other)[1]['total_points'],9)
        self.assertEqual(self.call(own+'/status',{'status':'resolved','note':'Reviewed photo evidence'})[0],403)
        with patch.dict(os.environ,{'GREENSHIFT_ADMIN_TOKEN':'secret'}):
            for status in ['resolved','under-review','resolved']:
                self.assertEqual(self.call(own+'/status',{'status':status,'note':'Reviewed photo evidence'},headers={'Authorization':'Bearer secret'})[0],200)
        self.assertEqual(self.call('/api/progress')[1]['total_points'],20)
        report=next(r for r in self.call('/api/reports')[1]['reports'] if r['id']==rid)
        self.assertEqual(len(report['updates']),3)
        self.assertEqual(set(report['updates'][0]),{'previous_status','status','note','created_at'})
        exported=self.call('/api/privacy/export')[1]['recognition']
        self.assertTrue(all(set(r)=={'kind','points','created_at'} for r in exported))
    def test_utc_day_caps_reset_and_level_boundaries(self):
        with server.connect() as db:
            for day in ['2026-01-01','2026-01-02']:
                for i in range(4): engagement.award(db,'session','disposal',day+str(i),day+'T00:00:00+00:00')
            data=engagement.progress(db,'session','2026-01-02T12:00:00+00:00')
        self.assertEqual(data['total_points'],30)
        self.assertEqual(data['level']['number'],2)
        self.assertEqual(data['level']['points_to_next'],45)
        self.assertEqual(data['daily']['counts']['disposal'],3)

    def test_identical_report_has_no_extra_reward_and_distinct_reports_obey_cap(self):
        self.report()
        self.assertEqual(self.call('/api/progress')[1]['total_points'], 5)
        self.report()
        self.assertEqual(self.call('/api/progress')[1]['total_points'], 5)
        self.report(title='Another distinct local observation')
        self.assertEqual(self.call('/api/progress')[1]['total_points'], 10)
        self.report(title='Third distinct local observation')
        progress = self.call('/api/progress')[1]
        self.assertEqual(progress['total_points'], 10)
        self.assertEqual(progress['daily']['counts']['report'], 2)

    def test_concurrent_awards_enforce_cap_and_request_idempotency(self):
        timestamp = '2026-01-02T12:00:00+00:00'
        def run_batch(shared_request):
            barrier = Barrier(8)
            def submit(i):
                barrier.wait(timeout=5)
                with server.connect() as db:
                    return engagement.award_activity(db, 'concurrent', 'disposal',
                        'content:'+str(i), 'same-request' if shared_request else 'request:'+str(i), timestamp)
            with ThreadPoolExecutor(max_workers=8) as pool:
                return list(pool.map(submit, range(8)))
        results = run_batch(True)
        self.assertEqual(sum(r['points'] for r in results), 5)
        self.assertEqual(sum(r['reason'] == 'already-recorded' for r in results), 7)
        results = run_batch(False)
        self.assertEqual(sum(r['points'] for r in results), 10)
        with server.connect() as db:
            data = engagement.progress(db, 'concurrent', timestamp)
        self.assertEqual(data['total_points'], 15)
        self.assertEqual(data['daily']['counts']['disposal'], 3)

    def test_failed_transaction_rolls_back_reward_and_request_marker(self):
        timestamp = '2026-01-02T12:00:00+00:00'
        with self.assertRaisesRegex(RuntimeError, 'abort'):
            with server.connect() as db:
                engagement.award_activity(db, 'session', 'disposal', 'content', 'retry-key', timestamp)
                raise RuntimeError('abort')
        with server.connect() as db:
            result = engagement.award_activity(db, 'session', 'disposal', 'content', 'retry-key', timestamp)
            self.assertEqual(result['points'], 5)
            self.assertEqual(engagement.progress(db, 'session', timestamp)['counts']['disposal'], 1)

    def test_request_keys_are_session_scoped_and_export_hides_keys(self):
        for client in [self.client, self.other]:
            code, data = self.call('/api/activity', {'type':'disposal', 'title':'Private item detail',
                'details':'Private disposal notes', 'event_key':'shared-request'}, client)
            self.assertEqual(code, 200)
            self.assertEqual(data['reward']['points'], 5)
        recognition = self.call('/api/privacy/export')[1]['recognition']
        self.assertTrue(recognition)
        self.assertTrue(all(set(row) == {'kind','points','created_at'} for row in recognition))
        with server.connect() as db:
            ledger = [dict(row) for row in db.execute('SELECT * FROM reward_events')]
        self.assertNotIn('Private item detail', str(ledger))
        self.assertNotIn('Private disposal notes', str(ledger))

if __name__=='__main__': unittest.main()
