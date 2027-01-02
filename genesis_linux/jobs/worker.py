"""Runs one piece of work in its own thread and reports back to the window."""

import traceback

from PyQt6.QtCore import QThread, pyqtSignal

from genesis_linux.core.https_fetch import Cancelled


class Worker(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(object, object)     # objects, since byte counts go past 32 bits
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, work, parent=None):
        """work is called with this worker, and can use its log, progress and isInterruptionRequested."""
        super().__init__(parent)
        self._work = work

    def run(self):
        try:
            result = self._work(self)
        except Cancelled:
            self.failed.emit("Stopped.")
        except Exception as error:   # anything else would vanish with the thread
            traceback.print_exc()
            self.failed.emit(str(error) or type(error).__name__)
        else:
            self.succeeded.emit(result)
