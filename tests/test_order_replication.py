"""Integration test for running Lab 2 Docker Compose services.
Run from repository root. Consumes two copies of book 1 on success.
Do not run alongside other clients or benchmarks.
"""
import json
import subprocess
import time
import unittest
import urllib.request
import urllib.error


def call(port, path, method='GET'):
    req = urllib.request.Request(f'http://localhost:{port}{path}', method=method)
    try:
        with urllib.request.urlopen(req, timeout=45) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as response:
        return response.code, json.load(response)


def compose(*args):
    return subprocess.check_output(['docker', 'compose', *args], text=True).strip()


def snapshot(service):
    code = "import sqlite3,json; c=sqlite3.connect('/data/orders.db'); print(json.dumps([c.execute('SELECT * FROM orders ORDER BY id').fetchall(),c.execute('SELECT * FROM purchase_transactions ORDER BY transaction_id').fetchall(),c.execute('SELECT * FROM sqlite_sequence ORDER BY name').fetchall()]))"
    return json.loads(compose('exec', '-T', service, 'python', '-c', code))


class OrderReplicationTest(unittest.TestCase):
    def test_replication_and_backup_outage(self):
        for port, role in [(5002, 'primary'), (5003, 'backup')]:
            status, body = call(port, '/health')
            self.assertEqual(status, 200)
            self.assertEqual(body['role'], role)
            self.assertTrue(body['replication_enabled'])
        status, book = call(5001, '/info/1')
        self.assertEqual(status, 200)
        stock = book['quantity']
        self.assertGreaterEqual(stock, 2, 'Need two copies of book 1')
        baseline = snapshot('order-1')
        self.assertEqual(baseline, snapshot('order-2'), 'Replicas must initially agree')
        for i, port in enumerate((5002, 5003), 1):
            status, body = call(port, '/purchase/1', 'POST')
            self.assertEqual(status, 200, body)
            self.assertEqual(body['remaining_quantity'], stock-i)
            current = snapshot('order-1')
            self.assertEqual(current, snapshot('order-2'))
            self.assertEqual(len(current[0]), len(baseline[0])+i)
            self.assertEqual(call(5001, '/info/1')[1]['quantity'], stock-i)
            print(f'PASS: purchase through port {port}; replicas match')
        before_failure = snapshot('order-1')
        try:
            compose('stop', 'order-2')
            status, body = call(5002, '/purchase/1', 'POST')
            self.assertEqual(status, 503)
            self.assertEqual(body['error'], 'Order backup unavailable; purchase not started')
            self.assertEqual(call(5001, '/info/1')[1]['quantity'], stock-2)
            self.assertEqual(snapshot('order-1'), before_failure)
            print('PASS: backup outage blocks purchase without changes')
        finally:
            compose('start', 'order-2')
        for _ in range(30):
            try:
                if call(5003, '/health')[0] == 200:
                    break
            except (OSError, urllib.error.URLError):
                pass
            time.sleep(1)
        else:
            self.fail('Backup did not recover')
        self.assertEqual(snapshot('order-2'), before_failure)
        print('PASS: backup restarted with matching data')


if __name__ == '__main__':
    unittest.main(verbosity=2)
