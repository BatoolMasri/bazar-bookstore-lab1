import unittest
from unittest.mock import patch
from frontend.app import app, read_cache


class CacheConsistencyTests(unittest.TestCase):

    def setUp(self):
        read_cache.clear()
        self.client = app.test_client()

    def notify(self, phase, transaction_id="test-1"):
        response = self.client.post("/cache/invalidate", json={
            "transaction_id": transaction_id,
            "phase": phase
        })
        self.assertEqual(response.status_code, 200)

    @patch("frontend.app.requests.get")
    def test_cache_hit_and_miss(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {"quantity": 5}

        self.client.get("/info/1")
        self.client.get("/info/1")

        self.assertEqual(mock_get.call_count, 1)

    @patch("frontend.app.requests.get")
    def test_stock_update(self, mock_get):
        mock_get.return_value.status_code = 200
        mock_get.return_value.json.return_value = {"quantity": 5}

        self.assertEqual(self.client.get("/info/1").json["quantity"], 5)

        self.notify("begin")
        mock_get.return_value.json.return_value = {"quantity": 4}
        self.notify("end")

        self.assertEqual(self.client.get("/info/1").json["quantity"], 4)
        self.assertEqual(mock_get.call_count, 2)

    def test_stale_response(self):
        key = ("info", 1)
        version = read_cache.version()

        self.notify("begin")
        self.notify("end")

        read_cache.set(key, {"quantity": 5}, version)
        self.assertIsNone(read_cache.get(key))

    def test_concurrent_updates(self):
        self.notify("begin", "tx-1")
        self.notify("begin", "tx-2")

        self.notify("end", "tx-1")
        read_cache.set(("info", 1), {"quantity": 5})
        self.assertIsNone(read_cache.get(("info", 1)))

        self.notify("end", "tx-2")
        read_cache.set(("info", 1), {"quantity": 3})
        self.assertEqual(read_cache.get(("info", 1)), {"quantity": 3})


if __name__ == "__main__":
    unittest.main()
