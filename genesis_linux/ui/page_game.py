"""Step 1: finds Starfield, gets the Genesis file and compares the two."""

from PyQt6.QtWidgets import QComboBox

from genesis_linux import session as sessions
from genesis_linux.core import genesis_file
from genesis_linux.core.check import FAIL, OK, WARN, blocked
from genesis_linux.core.game_check import version_key
from genesis_linux.core.install_location import gb
from genesis_linux.jobs import system_report
from genesis_linux.ui.page import Page


def worst(checks):
    found = {check.status for check in checks}
    return next((status for status in (FAIL, WARN) if status in found), OK)


class GamePage(Page):
    step = "Starfield"
    title = "Starfield"
    lead = "Genesis is strict about the game it goes on, so this comes first."

    def build(self):
        self.games = QComboBox()
        self.games.setAccessibleName("Starfield install")
        self.games.activated.connect(self._pick)
        self.body.addWidget(self.games)
        self.summary = self.note("Looking for Starfield in your Steam libraries.")
        self.fetch_button = self.button("Get the newest Genesis file", self._fetch, primary=True)
        self.again_button = self.button("Check again", self.shown)
        self.button_row(self.fetch_button, self.again_button)
        self.checks = self.check_list()

    def shown(self):
        session = self.session

        def work(worker):
            sessions.load(session)
            if not session.game:
                return []
            return system_report.game_checks(session.game, session.genesis, session.genesis_dir)

        self.start(work, self._draw)

    def _pick(self, index):
        session, game = self.session, self.session.games[index]

        def work(worker):
            sessions.use_game(session, game)
            return system_report.game_checks(game, session.genesis, session.genesis_dir)

        self.start(work, self._draw)

    def _fetch(self):
        session = self.session

        def work(worker):
            session.genesis = genesis_file.fetch(worker.progress.emit, worker.isInterruptionRequested)
            return system_report.game_checks(session.game, session.genesis, session.genesis_dir) if session.game else []

        self.start(work, self._draw)

    def _draw(self, checks):
        session = self.session
        self.games.clear()
        for game in session.games:
            self.games.addItem(f"{game.folder}  ({game.steam.kind} Steam)")
        if session.game:
            self.games.setCurrentIndex(session.games.index(session.game))
        self.games.setVisible(len(session.games) > 0)
        self.summary.setText(self._summary())
        self.fetch_button.setVisible(session.game is not None)
        self.checks.show_checks(checks)
        if not session.game:
            self.status_changed.emit(FAIL)
        elif not session.genesis and not blocked(checks):
            self.status_changed.emit("")
        else:
            self.status_changed.emit(worst(checks))
        self.session_changed.emit()

    def _summary(self):
        session, genesis = self.session, self.session.genesis
        if not session.game:
            return ("Starfield was not found in any Steam library. Install it in Steam on an internal SSD, then check "
                    "again. If it is on a second drive, make sure that drive is mounted.")
        if not genesis:
            return ("Get the Genesis file next. It is about 7 MB and says which Starfield version this Genesis needs "
                    "and how much space it takes.")
        size = (f"Genesis {genesis.version}: {genesis.download_count} mods, {gb(genesis.download_bytes)} to download, "
                f"up to {gb(genesis.install_bytes)} installed.")
        have = session.installed_version
        if not have:
            return size
        if version_key(have) >= version_key(genesis.version):
            return f"{size} You have {have} in {session.genesis_dir}, which is the same version."
        return (f"{size} You have {have} in {session.genesis_dir}, so this is an update. Before you go on, load your "
                "save, fly to an empty moon, get out of the ship and save there. A save made in a city or a ship can "
                "break.")
