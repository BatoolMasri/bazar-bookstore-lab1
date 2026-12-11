"""Isolated tests of the order replication coordinator; no live purchases."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from flask import jsonify


class ReplicationFailureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, {
            'ORDER_DB_PATH': str(Path(self.tmp.name) / 'orders.db'),
            'REPLICATION_ENABLED': 'true', 'REPLICA_ROLE': 'primary',
            'ORDER_PEER_URL': 'http://unused.invalid',
        })
        env.start()
        self.addCleanup(env.stop)
        path = Path(__file__).resolve().parents[1] / 'order' / 'app.py'
        spec = importlib.util.spec_from_file_location('isolated_order', path)
        self.order = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.order)
        self.client = self.order.app.test_client()

    def test_pre_write_failure(self):
        with patch.object(self.order, 'sync_peer', return_value=False), patch.object(self.order, 'execute_purchase') as execute:
            response = self.client.post('/purchase/1')
            self.assertEqual(response.status_code, 503)
            self.assertIn('purchase not started', response.get_json()['error'])
            execute.assert_not_called()

    def test_post_write_failure(self):
        def simulated_purchase(item_id):
            return jsonify(transaction_id='test-transaction', title='Test book'), 200
        with patch.object(self.order, 'sync_peer', side_effect=[True, False]) as sync, patch.object(self.order, 'execute_purchase', side_effect=simulated_purchase) as execute:
            response = self.client.post('/purchase/1')
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.get_json()['status'], 'needs_review')
            self.assertEqual(response.get_json()['transaction_id'], 'test-transaction')
            execute.assert_called_once_with(1)
            self.assertEqual(sync.call_count, 2)

    def test_repair_before_next_purchase(self):
        events = []
        def sync():
            events.append('sync')
            return True
        def purchase(item_id):
            events.append('purchase')
            return jsonify(transaction_id='next-transaction', title='Test book'), 200
        with patch.object(self.order, 'sync_peer', side_effect=sync), patch.object(self.order, 'execute_purchase', side_effect=purchase):
            response = self.client.post('/purchase/1')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(events, ['sync', 'purchase', 'sync'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
