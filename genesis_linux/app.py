"""Starts the window, or one of the modes that need none."""

import argparse
import os
import sys

from genesis_linux.constants import APP_ID, APP_NAME
from genesis_linux.version import __version__


def _self_test():
    """Opens every page once without a screen. The build runs this on the finished AppImage."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    from genesis_linux.core import root_helper
    from genesis_linux.ui import theme
    from genesis_linux.ui.window import Window

    app = QApplication([APP_NAME])
    theme.apply(app)
    window = Window()
    window.show()
    for index in range(window.stack.count()):
        window.stack.setCurrentIndex(index)
        app.processEvents()
    # the files that go into the AppImage next to the code
    for name in ("swap_helper.sh", "map_count_helper.sh"):
        root_helper.save_for_terminal(name)
    if _icon().isNull():
        raise SystemExit("the icon is missing")
    window.close()
    print("self-test passed")
    return 0


def _icon():
    from importlib import resources

    from PyQt6.QtGui import QIcon, QPixmap

    picture = QPixmap()
    picture.loadFromData(resources.files("genesis_linux").joinpath("data", "icon.png").read_bytes())
    return QIcon(picture)


def _window():
    from PyQt6.QtWidgets import QApplication

    from genesis_linux.ui import theme
    from genesis_linux.ui.window import Window

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setDesktopFileName(APP_ID)
    theme.apply(app)
    app.setWindowIcon(_icon())
    window = Window()
    window.show()
    return app.exec()


def main():
    parser = argparse.ArgumentParser(prog=APP_ID, description="Sets up the Star Wars Genesis modlist for Starfield.")
    parser.add_argument("--version", action="version", version=f"{APP_NAME} {__version__}")
    parser.add_argument("--report", action="store_true", help="print every check as text, without a window")
    parser.add_argument("--self-test", action="store_true", help="open every page once without a screen, then quit")
    options = parser.parse_args()
    if options.report:
        from genesis_linux.jobs import system_report
        print(system_report.as_text())
        return 0
    if options.self_test:
        return _self_test()
    return _window()
