"""Shared opt-in execution budget for modules, threads and CPU workers."""
from __future__ import annotations

import multiprocessing
from threading import RLock


class StepBudget:
    def __init__(self, limit: int | None, shared=None):
        self.limit = limit
        self._lock = RLock()
        self._used = 0
        self._shared = shared
        self._manager = None

    def consume(self) -> bool:
        if self.limit is None:
            return True
        with self._lock:
            if self._shared is None:
                if self._used >= self.limit:
                    return False
                self._used += 1
                return True
            counter, lock = self._shared
            with lock:
                used = counter.get()
                if used >= self.limit:
                    return False
                counter.set(used + 1)
                return True

    def process_state(self):
        if self.limit is None:
            return None
        with self._lock:
            if self._shared is None:
                manager = multiprocessing.get_context("spawn").Manager()
                try:
                    self._shared = (manager.Value("q", self._used), manager.RLock())
                except BaseException:
                    manager.shutdown()
                    raise
                self._manager = manager
            return self._shared

    def close(self) -> None:
        # Only the owner closes the manager, after all tasks have joined.
        with self._lock:
            if self._manager is not None:
                self._manager.shutdown()
                self._manager = None
                self._shared = None
