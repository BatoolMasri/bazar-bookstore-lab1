import sys
from pathlib import Path
import unittest
from unittest.mock import patch, Mock
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import frontend.app as service
from frontend.cache import ReadCache

class ReadProtectionTests(unittest.TestCase):
    def setUp(self):
        self.cache = ReadCache()
        self.patch = patch.object(service, 'read_cache', self.cache)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.client = service.app.test_client()

    def test_pending_blocks_reads_even_without_cache(self):
        for enabled in (True, False):
            with patch.object(service, 'CACHE_ENABLED', enabled), patch.object(service.requests, 'get') as get:
                self.cache.begin_update('tx')
                for path in ('/info/1', '/search/test'):
                    self.assertEqual(self.client.get(path).status_code, 503)
                get.assert_not_called()
                self.cache.end_update('tx')

    def test_inflight_response_rejected(self):
        for enabled in (True, False):
            for path in ('/info/1', '/search/test'):
                def stale(*args, **kwargs):
                    self.cache.begin_update('tx')
                    self.cache.end_update('tx')
                    return Mock(status_code=200, **{'json.return_value': {'quantity': 5}})
                with patch.object(service, 'CACHE_ENABLED', enabled), patch.object(service.requests, 'get', side_effect=stale):
                    self.assertEqual(self.client.get(path).status_code, 503)
        self.assertIsNone(self.cache.get(('info', 1)))

    def test_reads_resume_after_all_updates(self):
        self.cache.begin_update('a')
        self.cache.begin_update('b')
        self.cache.end_update('a')
        self.assertEqual(self.client.get('/info/1').status_code, 503)
        self.cache.end_update('b')
        with patch.object(service, 'CACHE_ENABLED', True), patch.object(service.requests, 'get', return_value=Mock(status_code=200, **{'json.return_value': {'quantity': 4}})) as get:
            self.assertEqual(self.client.get('/info/1').json['quantity'], 4)
            self.assertEqual(self.client.get('/info/1').json['quantity'], 4)
            self.assertEqual(get.call_count, 1)

if __name__ == '__main__':
    unittest.main(verbosity=2)
