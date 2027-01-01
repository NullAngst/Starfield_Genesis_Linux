"""Step 2: what Jackify and Proton need from the system."""

from genesis_linux.jobs import system_report
from genesis_linux.ui.page import Page
from genesis_linux.ui.page_game import worst


class SystemPage(Page):
    step = "This system"
    title = "This system"
    lead = "Jackify does the install, and these are the things it does not bring along itself."

    def build(self):
        self.checks = self.check_list()
        self.button_row(self.button("Check again", self.shown))

    def shown(self):
        game = self.session.game
        if game:
            self.start(lambda worker: system_report.system_checks(game), self._draw)

    def _draw(self, checks):
        self.checks.show_checks(checks)
        self.status_changed.emit(worst(checks))
