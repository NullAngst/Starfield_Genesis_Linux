"""The main window: the steps on the left, one page on the right."""

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from genesis_linux.constants import APP_NAME
from genesis_linux.core.check import FAIL
from genesis_linux.session import Session
from genesis_linux.ui import theme
from genesis_linux.ui.page_backups import BackupsPage
from genesis_linux.ui.page_documents import DocumentsPage
from genesis_linux.ui.page_first_start import FirstStartPage
from genesis_linux.ui.page_folders import FoldersPage
from genesis_linux.ui.page_game import GamePage
from genesis_linux.ui.page_install import InstallPage
from genesis_linux.ui.page_play import PlayPage
from genesis_linux.ui.page_swap import SwapPage
from genesis_linux.ui.page_system import SystemPage
from genesis_linux.version import __version__

_STEPS = (GamePage, SystemPage, FoldersPage, SwapPage, FirstStartPage, InstallPage, DocumentsPage, PlayPage)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1040, 760)
        self.setMinimumSize(820, 560)
        self.session = Session()
        self.stack = QStackedWidget()
        self.buttons = []
        self.statuses = {}

        side = QWidget()
        side.setObjectName("side")
        side.setFixedWidth(220)
        self.side_layout = QVBoxLayout(side)
        self.side_layout.setContentsMargins(12, 20, 12, 16)
        self.side_layout.setSpacing(2)
        name = QLabel(APP_NAME)
        name.setObjectName("appname")
        name.setContentsMargins(10, 0, 0, 14)
        self.side_layout.addWidget(name)
        self.pages = [page(self.session) for page in _STEPS]
        for page in self.pages:
            self._add_page(page, numbered=True)
        self.side_layout.addSpacing(14)
        self.backups = BackupsPage(self.session)
        self._add_page(self.backups, numbered=False)
        self.side_layout.addStretch(1)
        version = QLabel(f"Version {__version__.removeprefix('v')}")
        version.setObjectName("muted")
        version.setContentsMargins(10, 0, 0, 0)
        self.side_layout.addWidget(version)

        self.back = QPushButton("Back")
        self.next = QPushButton("Next")
        self.next.setObjectName("primary")
        self.back.clicked.connect(lambda: self.go_to(self.stack.currentIndex() - 1))
        self.next.clicked.connect(lambda: self.go_to(self.stack.currentIndex() + 1))
        footer = QHBoxLayout()
        footer.setContentsMargins(32, 12, 32, 16)
        footer.addWidget(self.back)
        footer.addStretch(1)
        footer.addWidget(self.next)

        right = QWidget()
        right.setObjectName("page")
        column = QVBoxLayout(right)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        column.addWidget(self.stack, 1)
        column.addLayout(footer)
        whole = QWidget()
        row = QHBoxLayout(whole)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(side)
        row.addWidget(right, 1)
        self.setCentralWidget(whole)
        self.go_to(0)

    def _add_page(self, page, numbered):
        index = self.stack.addWidget(page)
        button = QPushButton()
        button.setObjectName("step")
        button.setCheckable(True)
        button.setProperty("label", f"{index + 1}. {page.step}" if numbered else page.step)
        button.clicked.connect(lambda _=False: self.go_to(index))
        self.side_layout.addWidget(button)
        self.buttons.append(button)
        page.status_changed.connect(lambda status: self._show_status(index, status))
        page.busy_changed.connect(lambda _: self._update_footer())
        page.session_changed.connect(self._update_footer)
        page.link_wanted.connect(lambda url: QDesktopServices.openUrl(QUrl(url)))
        self._show_status(index, "")

    def _show_status(self, index, status):
        self.statuses[index] = status
        button = self.buttons[index]
        label = button.property("label")
        button.setText(f"{label}   {theme.STATUS_MARK[status]}" if status else label)
        button.setStyleSheet(f"color: {theme.STATUS_COLOR[status]};" if status else "")
        button.setAccessibleName(f"{label}, {theme.STATUS_WORD[status]}" if status else label)
        if hasattr(self, "next"):
            self._update_footer()

    def go_to(self, index):
        if not 0 <= index < self.stack.count():
            return
        self.stack.setCurrentIndex(index)
        for number, button in enumerate(self.buttons):
            button.setChecked(number == index)
        page = self.stack.currentWidget()
        if not page.busy:
            page.shown()
        self._update_footer()

    def _update_footer(self):
        index = self.stack.currentIndex()
        last_step = len(self.pages) - 1
        self.back.setVisible(0 < index <= last_step)
        self.next.setVisible(index < last_step)
        # nothing works without a game, but a check that is wrong should not lock anyone out
        self.next.setEnabled(self.session.game is not None)
        self.next.setText("Next anyway" if self.statuses.get(index) == FAIL else "Next")
        for number, button in enumerate(self.buttons):
            button.setEnabled(number == 0 or self.session.game is not None)

    def closeEvent(self, event):
        busy = [page for page in (*self.pages, self.backups) if page.busy]
        if any(page.bar.isVisibleTo(page) for page in busy):
            answer = QMessageBox.question(self, APP_NAME, "Something is still running. Stop it and close?")
            if answer != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
        for page in busy:
            page.stop_job(wait=True)
        event.accept()
