"""Draws a list of checks, each with its result, its fix button and the command to run by hand."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from genesis_linux.ui import theme
from genesis_linux.ui.copy_row import CopyRow


def text_label(text, name="", selectable=True):
    label = QLabel(text)
    label.setObjectName(name)
    label.setWordWrap(True)
    if selectable:
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label


def link_label(text, url):
    label = QLabel(f'<a style="color:{theme.ACCENT}" href="{url}">{text}</a>')
    label.setOpenExternalLinks(False)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse |
                                  Qt.TextInteractionFlag.LinksAccessibleByKeyboard)
    return label


class CheckList(QWidget):
    fix_wanted = pyqtSignal(str)
    link_wanted = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(8)

    def show_checks(self, checks):
        while self._layout.count():
            widget = self._layout.takeAt(0).widget()
            if widget:
                widget.hide()
                widget.deleteLater()
        for check in checks:
            self._layout.addWidget(self._card(check))

    def _card(self, check):
        card = QFrame()
        card.setObjectName("card")
        row = QHBoxLayout(card)
        row.setContentsMargins(14, 11, 14, 11)
        row.setSpacing(12)
        mark = QLabel(theme.STATUS_MARK[check.status])
        mark.setStyleSheet(f"color: {theme.STATUS_COLOR[check.status]}; font-weight: 700; font-size: 16px;")
        mark.setFixedWidth(16)
        mark.setAccessibleName(theme.STATUS_WORD[check.status])
        mark.setToolTip(theme.STATUS_WORD[check.status])
        row.addWidget(mark, alignment=Qt.AlignmentFlag.AlignTop)
        words = QVBoxLayout()
        words.setSpacing(3)
        words.addWidget(text_label(check.title, "heading"))
        words.addWidget(text_label(check.detail, "muted"))
        if check.command:
            words.addWidget(CopyRow("", check.command))
        if check.link:
            link = link_label("Official instructions", check.link)
            link.linkActivated.connect(self.link_wanted)
            words.addWidget(link)
        row.addLayout(words, 1)
        if check.fix:
            button = QPushButton(check.fix_label)
            button.clicked.connect(lambda _=False, name=check.fix: self.fix_wanted.emit(name))
            row.addWidget(button, alignment=Qt.AlignmentFlag.AlignTop)
        return card
