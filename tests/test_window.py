"""Walks through the window without a screen, on the made-up home folder."""

import pytest

pytest.importorskip("PyQt6.QtWidgets")

from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

from genesis_linux.core import (  # noqa: E402
    drives,
    host_needs,
    jackify_app,
    protontricks,
    root_helper,
    steam_links,
    swap,
)
from genesis_linux.core.check import FAIL, OK, Check  # noqa: E402
from genesis_linux.ui.window import Window  # noqa: E402


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


def settle(window, seconds=10):
    """Waits until no page has a job running."""
    pages = [*window.pages, window.backups]
    loop = QEventLoop()
    timer = QTimer()
    timer.setInterval(10)
    timer.timeout.connect(lambda: None if any(page.busy for page in pages) else loop.quit())
    timer.start()
    QTimer.singleShot(seconds * 1000, loop.quit)
    loop.exec()
    assert not any(page.busy for page in pages), "a job never ended"


@pytest.fixture
def window(app, setup, monkeypatch):
    ssd = drives.Drive("/dev/nvme1n1p1", ("/",), "ext4", "Games", "", True, True, False)
    monkeypatch.setattr(drives, "list_drives", lambda: [ssd])
    monkeypatch.setattr("genesis_linux.jobs.system_report.list_drives", lambda: [ssd])
    monkeypatch.setattr(drives, "mount_of", lambda path: "/")
    monkeypatch.setattr(drives, "free_bytes", lambda path: 900 * 1000**3)
    monkeypatch.setattr(protontricks, "check", lambda: Check("Protontricks", OK, "Version 1.13.0."))
    monkeypatch.setattr(host_needs, "has_library", lambda name: True)
    monkeypatch.setattr(swap, "active", lambda text=None: {"/swap.img": 8 * swap.GIB})
    window = Window()
    window.show()
    settle(window)
    yield window
    window.close()


def page(window, name):
    index = next(i for i, p in enumerate(window.pages) if p.step == name)
    window.go_to(index)
    settle(window)
    return window.pages[index]


def test_the_whole_way_through(window, setup, monkeypatch):
    assert window.statuses[0] == OK
    assert "8.8.5.1" in window.pages[0].summary.text()
    for _ in range(len(window.pages) - 1):
        window.next.click()
        settle(window)
    assert window.stack.currentWidget().step == "Play"
    assert not window.next.isVisible()


def test_swap_page_offers_what_is_missing(window, monkeypatch):
    calls = []
    monkeypatch.setattr(root_helper, "run", lambda name, args, log: (calls.append(args), log("Done")))
    swap_page = page(window, "Swap")
    assert swap_page.size.value() == 72
    swap_page.make_button.click()
    settle(window)
    assert calls == [["create", "/", str(72 * 1024), "keep"]]
    assert "Done" in swap_page.log.toPlainText(), "the log survives the check afterwards"


def test_install_page_shows_what_to_fill_in(window, setup):
    install = page(window, "Install")
    values = {name: row.value() for name, row in install.rows.items()}
    assert values["Modlist Name"] == "Star Wars Genesis"
    assert values["Install Directory"] == str(setup.genesis)
    assert values["Downloads Directory"] == str(setup.genesis.parent / "Downloads")
    assert values[".wabbajack File"].endswith("Star.Wars.Genesis.wabbajack")
    assert window.statuses[window.pages.index(install)] == OK


def test_opening_jackify(window, setup, monkeypatch):
    started = []
    monkeypatch.setattr(jackify_app, "fetch", lambda *_: setup.home / "Jackify.AppImage")
    monkeypatch.setattr(jackify_app, "start", started.append)
    page(window, "Install").open_button.click()
    settle(window)
    assert started == [setup.home / "Jackify.AppImage"]


def test_documents_page_applies_and_shows_it(window, setup):
    documents = page(window, "Documents")
    documents.apply_button.click()
    settle(window)
    assert (setup.documents / "DeityVengy was here.ico").is_file()
    assert window.statuses[window.pages.index(documents)] == OK


def test_play_starts_the_shortcut_and_not_starfield(window, monkeypatch):
    opened = []
    monkeypatch.setattr(steam_links, "open_in_steam", lambda kind, url: opened.append((kind, url)))
    play = page(window, "Play")
    play.play_button.click()
    settle(window)
    assert opened[0][0] == "native" and opened[0][1] != steam_links.START_STARFIELD


def test_a_failed_job_says_why(window, monkeypatch):
    def refuse(*_):
        raise root_helper.CommandError("the password prompt was closed, so nothing was changed")
    monkeypatch.setattr(root_helper, "run", refuse)
    swap_page = page(window, "Swap")
    swap_page.make_button.click()
    settle(window)
    assert "password prompt was closed" in swap_page.problem.text()
    assert swap_page.make_button.isEnabled()


def test_without_starfield_nothing_else_opens(app, setup, monkeypatch):
    setup.library.rename(setup.home / "gone")
    window = Window()
    window.show()
    settle(window)
    assert window.statuses[0] == FAIL
    assert not window.next.isEnabled() and not window.buttons[1].isEnabled()
    window.close()
