import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from catalog import app as catalog


class CatalogReplicationTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        settings = {
            "DB_PATH": str(Path(self.temp.name) / "books.db"),
            "REPLICATION_ENABLED": True,
            "INVALIDATION_ENABLED": True,
            "REPLICA_ROLE": "primary",
            "PENDING_INVALIDATIONS": set()
        }

        for key, value in settings.items():
            p = patch.object(catalog, key, value)
            p.start()
            self.addCleanup(p.stop)

        catalog.init_db()
        self.client = catalog.app.test_client()

    def stock(self):
        return self.client.get("/info/1").json["quantity"]

    def test_successful_replication(self):
        events = []

        def notify(token, phase):
            events.append((phase, self.stock()))
            return True

        def sync():
            events.append(("sync", self.stock()))
            return True

        with patch.object(catalog, "notify_cache", side_effect=notify):
            with patch.object(catalog, "sync_catalog_peer", side_effect=sync):
                response = self.client.put(
                    "/update/1", json={"quantity": 7}
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(events, [
            ("begin", 10),
            ("sync", 10),
            ("sync", 7),
            ("end", 7)
        ])

    def test_backup_rejects_writes(self):
        with patch.object(catalog, "REPLICA_ROLE", "backup"):
            response = self.client.put(
                "/update/1", json={"quantity": 2}
            )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.stock(), 10)

    def test_backup_unavailable(self):
        with patch.object(catalog, "notify_cache", return_value=True):
            with patch.object(catalog, "sync_catalog_peer", return_value=False):
                response = self.client.put(
                    "/update/1", json={"quantity": 2}
                )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.stock(), 10)

    def test_failure_recovery(self):
        with patch.object(catalog, "notify_cache", return_value=True) as notify:
            with patch.object(
                catalog, "sync_catalog_peer",
                side_effect=[True, False, True, True, True]
            ):
                first = self.client.put(
                    "/update/1", json={"quantity": 7}
                )

                self.assertEqual(first.status_code, 503)
                self.assertEqual(self.stock(), 7)
                self.assertEqual(len(catalog.PENDING_INVALIDATIONS), 1)

                token = next(iter(catalog.PENDING_INVALIDATIONS))

                second = self.client.put(
                    "/update/1", json={"quantity": 6}
                )

                self.assertEqual(second.status_code, 200)
                self.assertEqual(self.stock(), 6)
                self.assertFalse(catalog.PENDING_INVALIDATIONS)

                notify.assert_any_call(token, "end")


if __name__ == "__main__":
    unittest.main(verbosity=2)
