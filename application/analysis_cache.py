"""Bounded, result-scoped analysis cache on the Qt thread."""

from collections import OrderedDict

from PySide6.QtCore import QObject, Signal

from application.workers import TaskRunner


def array_bytes(value):
    if isinstance(value, dict):
        return sum(map(array_bytes, value.values()))
    if isinstance(value, (tuple, list)):
        return sum(map(array_bytes, value))
    return getattr(value, "nbytes", 0)


class AnalysisCache(QObject):
    ready = Signal(object, object, str)

    def __init__(self, parent=None, limit=64 * 1024**2):
        super().__init__(parent)
        self.runner = TaskRunner(self)
        self.runner.finished.connect(self._finished)
        self.entries = OrderedDict()
        self.pending = OrderedDict()
        self.active = None
        self.limit = limit

    def __contains__(self, key):
        return key in self.entries

    @property
    def busy(self):
        return self.runner.busy

    def get(self, key):
        if key not in self:
            return None
        self.entries.move_to_end(key)
        return self.entries[key]

    def request(self, key, work):
        if key in self or key == self.active:
            return
        self.pending[key] = work
        self.pending.move_to_end(key)
        self._next()

    def _next(self):
        if self.active is None and self.pending:
            self.active, work = self.pending.popitem()
            self.runner.start(work)

    def _finished(self, value, error):
        key, self.active = self.active, None
        if key is not None and not error and array_bytes(value) <= self.limit:
            self.entries[key] = value
            while len(self.entries) > 1 and sum(map(array_bytes, self.entries.values())) > self.limit:
                self.entries.popitem(last=False)
        if key is not None:
            self.ready.emit(key, value, error)
        self._next()

    def cancel(self):
        self.pending.clear()
        self.active = None
        self.runner.cancel()

    def clear(self):
        self.cancel()
        self.entries.clear()
