"""What every page has in common: a title, room for its own parts, a log and one job at a time."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from genesis_linux.jobs import fixes
from genesis_linux.jobs.worker import Worker
from genesis_linux.ui.check_list import CheckList, text_label


class Page(QWidget):
    status_changed = pyqtSignal(str)     # one of the check results, or "" for not known yet
    busy_changed = pyqtSignal(bool)
    link_wanted = pyqtSignal(str)
    session_changed = pyqtSignal()

    step = ""
    title = ""
    lead = ""

    def __init__(self, session):
        super().__init__()
        self.setObjectName("page")
        self.session = session
        self._worker = None
        self._buttons = []

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        inner = QWidget()
        inner.setObjectName("scrolled")
        scroll.setWidget(inner)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self.body = QVBoxLayout(inner)
        self.body.setContentsMargins(32, 28, 32, 20)
        self.body.setSpacing(12)
        self.body.addWidget(text_label(self.title, "title", selectable=False))
        self.lead_label = text_label(self.lead, "lead")
        self.body.addWidget(self.lead_label)
        self.build()

        self.problem = text_label("", "problem")
        self.problem.hide()
        self.body.addWidget(self.problem)
        self.bar = QProgressBar()
        self.bar.hide()
        self.body.addWidget(self.bar)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setMinimumHeight(150)
        self.log.setAccessibleName("Log")
        self.log.hide()
        self.body.addWidget(self.log)
        self.body.addStretch(1)

    # ---- for each page to fill in ----

    def build(self):
        """Adds the page's own parts to self.body."""

    def shown(self):
        """The page came on screen."""

    # ---- parts ----

    def button(self, text, action, primary=False):
        button = QPushButton(text)
        if primary:
            button.setObjectName("primary")
        button.clicked.connect(lambda _=False: action())
        self._buttons.append(button)
        return button

    def button_row(self, *buttons):
        row = QHBoxLayout()
        for button in buttons:
            row.addWidget(button)
        row.addStretch(1)
        self.body.addLayout(row)

    def check_list(self):
        checks = CheckList()
        checks.fix_wanted.connect(self.run_fix)
        checks.link_wanted.connect(self.link_wanted)
        self.body.addWidget(checks)
        return checks

    def heading(self, text):
        label = QLabel(text)
        label.setObjectName("heading")
        self.body.addWidget(label)
        return label

    def note(self, text):
        label = text_label(text, "muted")
        self.body.addWidget(label)
        return label

    # ---- jobs ----

    @property
    def busy(self):
        return self._worker is not None

    def start(self, work, done=None, failed=None, quiet=False):
        """Runs work(worker) off the UI thread. quiet leaves the buttons and the log alone."""
        if self.busy:
            return False
        worker = Worker(work, self)
        self._worker = worker
        if not quiet:
            self.problem.hide()
            self.log.clear()
            self._set_busy(True)
        worker.log.connect(self._add_log)
        worker.progress.connect(self._show_progress)
        worker.succeeded.connect(lambda result: self._ended(worker, quiet, done, result))
        worker.failed.connect(lambda text: self._ended(worker, quiet, failed or self.show_problem, text))
        worker.finished.connect(worker.deleteLater)
        worker.start()
        return True

    def stop_job(self, wait=False):
        if self._worker:
            self._worker.requestInterruption()
            if wait:
                self._worker.wait()

    def _ended(self, worker, quiet, callback, value):
        if self._worker is worker:
            self._worker = None
        if not quiet:
            self._set_busy(False)
        if callback:
            callback(value)

    def _set_busy(self, busy):
        for button in self._buttons:
            button.setEnabled(not busy)
        self.bar.setRange(0, 0)
        self.bar.setVisible(busy)
        self.busy_changed.emit(busy)

    def _show_progress(self, done, total):
        if total:
            self.bar.setRange(0, 1000)
            self.bar.setValue(int(done * 1000 / total))
            self.bar.setFormat(f"{done / 1000**2:.0f} of {total / 1000**2:.0f} MB")

    def _add_log(self, line):
        self.log.show()
        self.log.appendPlainText(line)

    def show_problem(self, text):
        self.problem.setText(f"That did not work: {text}")
        self.problem.show()

    def run_fix(self, name):
        session = self.session
        self.start(lambda worker: fixes.run(name, session, worker.log.emit), lambda _: self.shown())
