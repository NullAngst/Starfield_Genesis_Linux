"""One value with a Copy button next to it."""

from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QWidget


class CopyRow(QWidget):
    def __init__(self, name, value="", name_width=0):
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 2, 0, 2)
        if name:
            label = QLabel(name)
            if name_width:
                label.setFixedWidth(name_width)
            row.addWidget(label)
        self._field = QLineEdit(value)
        self._field.setReadOnly(True)
        self._field.setAccessibleName(name or "Command")
        self._field.setCursorPosition(0)
        row.addWidget(self._field, 1)
        self._button = QPushButton("Copy")
        self._button.setAccessibleName(f"Copy {name or 'command'}")
        self._button.clicked.connect(self._copy)
        row.addWidget(self._button)

    def set_value(self, value):
        if value != self._field.text():
            self._field.setText(value)
            self._field.setCursorPosition(0)

    def value(self):
        return self._field.text()

    def _copy(self):
        QGuiApplication.clipboard().setText(self._field.text())
        self._button.setText("Copied")
        QTimer.singleShot(1500, self, lambda: self._button.setText("Copy"))
