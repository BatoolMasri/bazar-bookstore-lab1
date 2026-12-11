from threading import Lock


class ReadCache:
    def __init__(self):
        self._data = {}
        self._lock = Lock()
        self._version = 0
        self._pending = set()

    def get(self, key):
        with self._lock:
            if self._pending:
                return None
            return self._data.get(key)

    def version(self):
        with self._lock:
            return self._version

    def set(self, key, value, version=None):
        with self._lock:
            if self._pending:
                return
            if version is not None and version != self._version:
                return
            self._data[key] = value

    def invalidate(self, key):
        with self._lock:
            self._version += 1
            self._data.pop(key, None)

    def clear(self):
        with self._lock:
            self._version += 1
            self._data.clear()

    def begin_update(self, transaction_id):
        with self._lock:
            self._pending.add(transaction_id)
            self._version += 1
            self._data.clear()

    def end_update(self, transaction_id):
        with self._lock:
            self._pending.discard(transaction_id)
            self._version += 1
            self._data.clear()

    def read_allowed(self, version):
        with self._lock:
            return not self._pending and version == self._version
