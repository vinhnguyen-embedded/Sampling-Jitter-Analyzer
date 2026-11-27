"""Qt worker bridge. Only the owning GUI thread handles results."""

from threading import Event

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot


class Cancelled(Exception):
    pass


class JobSignals(QObject):
    done = Signal(int, object, str)
    progress = Signal(int, int)


class Job(QRunnable):
    def __init__(self, generation, work):
        super().__init__()
        self.generation, self.work = generation, work
        self.cancelled = Event()
        self.signals = JobSignals()

    def check(self, progress=None):
        if self.cancelled.is_set():
            raise Cancelled
        if progress is not None:
            self.signals.progress.emit(self.generation, progress)

    @Slot()
    def run(self):
        try:
            value = self.work(self.check)
            self.check()
        except Cancelled:
            self.signals.done.emit(self.generation, None, "")
        except Exception as error:
            self.signals.done.emit(self.generation, None, str(error) or type(error).__name__)
        else:
            self.signals.done.emit(self.generation, value, "")


class TaskRunner(QObject):
    finished = Signal(object, str)
    progress = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(2)
        self.generation = 0
        self.jobs = {}

    def cancel(self):
        self.generation += 1
        for job in self.jobs.values():
            job.cancelled.set()

    @property
    def busy(self):
        return bool(self.pool.activeThreadCount())

    def start(self, work):
        self.cancel()
        job = Job(self.generation, work)
        self.jobs[self.generation] = job
        job.signals.done.connect(self._done)
        job.signals.progress.connect(self._progress)
        self.pool.start(job)

    @Slot(int, int)
    def _progress(self, generation, value):
        if generation == self.generation:
            self.progress.emit(value)

    @Slot(int, object, str)
    def _done(self, generation, result, error):
        self.jobs.pop(generation, None)
        if generation == self.generation:
            self.finished.emit(result, error)
