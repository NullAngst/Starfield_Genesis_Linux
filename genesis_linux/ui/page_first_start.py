"""Step 5: Starfield has to have run once, so it writes its settings."""

from genesis_linux.core import prefs_apply, steam_links
from genesis_linux.core.check import OK, WARN, Check
from genesis_linux.ui.page import Page


class FirstStartPage(Page):
    step = "First start"
    title = "Start Starfield once"
    lead = ("On its first start the game detects your screen and graphics card and writes that down. Genesis builds on "
            "those settings later. Wait for the main menu, then quit. Do not start a game.")

    def build(self):
        self.checks = self.check_list()
        self.button_row(
            self.button("Start Starfield", self._start_game, primary=True),
            self.button("Check again", self.shown),
        )
        self.note("If Steam says the game does not run on Linux, open its Properties, go to Compatibility and force "
                  "Proton Experimental.")

    def shown(self):
        game = self.session.game
        if game:
            self.start(lambda worker: prefs_apply.starfield_prefs(game), self._draw)

    def _start_game(self):
        kind = self.session.game.steam.kind
        self.start(lambda worker: steam_links.open_in_steam(kind, steam_links.START_STARFIELD))

    def _draw(self, prefs):
        if prefs:
            check = Check("First start", OK, "Done. Starfield wrote its settings.")
        else:
            check = Check("First start", WARN, "Starfield has not written any settings yet.")
        self.checks.show_checks([check])
        self.status_changed.emit(check.status)
