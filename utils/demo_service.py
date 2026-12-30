"""Ephemeral collections for offline form rehearsal; stores no face data."""
from threading import RLock


class DemoCollections:
    def __init__(self):
        self._collections = {"demo-collection"}
        self._lock = RLock()

    def list(self):
        with self._lock:
            names = sorted(self._collections)
            return len(names), names

    def create(self, name):
        with self._lock:
            if name in self._collections:
                return f"Collection {name} already exists (offline)."
            if len(self._collections) >= 100:
                raise ValueError("Offline demo is limited to 100 collections.")
            self._collections.add(name)
            return f"Collection {name} created (offline)."

    def delete(self, name):
        with self._lock:
            if name not in self._collections:
                return f"Collection {name} was not found (offline)."
            self._collections.remove(name)
            return f"Collection {name} deleted (offline)."

    def require(self, name):
        with self._lock:
            if name not in self._collections:
                raise ValueError("The selected offline collection no longer exists.")
