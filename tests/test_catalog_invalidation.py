import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from catalog import app as catalog

class CatalogInvalidationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        for key, value in [('DB_PATH', str(Path(self.temp.name)/'books.db')), ('INVALIDATION_ENABLED', True)]:
            p = patch.object(catalog, key, value)
            p.start()
            self.addCleanup(p.stop)
        pending = patch.object(catalog, 'PENDING_INVALIDATIONS', set())
        pending.start()
        self.addCleanup(pending.stop)

        catalog.init_db()
        self.client = catalog.app.test_client()

    def stock(self):
        return self.client.get('/info/1').json['quantity']

    def test_all_mutations(self):
        events = []
        def notify(token, phase):
            events.append((token, phase, self.stock()))
            return True
        with patch.object(catalog, 'notify_cache', side_effect=notify):
            self.assertEqual(self.client.put('/update/1', json={'quantity': 7}).status_code, 200)
            self.assertEqual(self.client.post('/decrement/1', json={'transaction_id':'test'}).status_code, 200)
            self.assertEqual(self.client.post('/restore/1', json={'transaction_id':'test'}).status_code, 200)
        self.assertEqual([(p,q) for _,p,q in events], [('begin',10),('end',7),('begin',7),('end',6),('begin',6),('end',7)])
        self.assertEqual(len({t for t,_,_ in events}), 3)
        for i in (0,2,4):
            self.assertEqual(events[i][0], events[i+1][0])

    def test_begin_failure(self):
        with patch.object(catalog, 'notify_cache', return_value=False) as notify:
            self.assertEqual(self.client.put('/update/1', json={'quantity': 2}).status_code, 503)
            self.assertEqual(self.stock(), 10)
            self.assertEqual(notify.call_count, 1)

    def test_end_failure(self):
        with patch.object(catalog, 'notify_cache', side_effect=[True,False]):
            response = self.client.put('/update/1', json={'quantity': 2})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json['status'], 'outcome_unknown')
        self.assertEqual(self.stock(), 2)

    def test_rejected_write_releases_gate(self):
        with patch.object(catalog, 'notify_cache', return_value=True) as notify:
            self.assertEqual(self.client.put('/update/1', json={'quantity': -1}).status_code, 400)
        self.assertEqual([c.args[1] for c in notify.call_args_list], ['begin','end'])
        self.assertEqual(self.stock(), 10)

if __name__ == '__main__':
    unittest.main(verbosity=2)
