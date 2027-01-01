"""Step 3: where Genesis and its downloads go."""

from PyQt6.QtWidgets import QFileDialog, QHBoxLayout, QLineEdit

from genesis_linux import session as sessions
from genesis_linux.core import install_location
from genesis_linux.jobs import system_report
from genesis_linux.ui.page import Page
from genesis_linux.ui.page_game import worst


class FoldersPage(Page):
    step = "Folders"
    title = "Folders"
    lead = ("Genesis goes on the same drive as Starfield, whether that is your main SSD or a second one. The downloads "
            "can go on any drive, and you can delete them afterwards.")

    def build(self):
        self.heading("Genesis")
        self.genesis = self._folder_row("Genesis folder")
        self.heading("Downloads")
        self.downloads = self._folder_row("Downloads folder")
        self.button_row(
            self.button("Use these folders", self._use, primary=True),
            self.button("Back to the suggestion", self._suggest),
        )
        self.checks = self.check_list()

    def _folder_row(self, name):
        field = QLineEdit()
        field.setAccessibleName(name)
        field.returnPressed.connect(self._use)
        row = QHBoxLayout()
        row.addWidget(field, 1)
        row.addWidget(self.button("Browse", lambda: self._browse(field, name)))
        self.body.addLayout(row)
        return field

    def _browse(self, field, name):
        picked = QFileDialog.getExistingDirectory(self, name, field.text())
        if picked:
            field.setText(picked)
            self._use()

    def shown(self):
        self.genesis.setText(self.session.choices.genesis_dir)
        self.downloads.setText(self.session.choices.downloads_dir)
        if self.session.game:
            self._use()

    def _suggest(self):
        session = self.session

        def work(worker):
            folder = session.existing_dir or install_location.suggest(session.game)
            return str(folder), str(install_location.suggest_downloads(folder))

        def done(folders):
            self.genesis.setText(folders[0])
            self.downloads.setText(folders[1])
            self._use()

        self.start(work, done)

    def _use(self):
        session = self.session
        genesis_dir, downloads_dir = self.genesis.text().strip(), self.downloads.text().strip()
        if not genesis_dir.startswith("/") or not downloads_dir.startswith("/"):
            self.show_problem("both folders have to be full paths, starting with /")
            return

        def work(worker):
            sessions.use_folders(session, genesis_dir, downloads_dir)
            return system_report.place_checks(session.game, session.genesis, genesis_dir, downloads_dir)

        self.start(work, self._draw)

    def _draw(self, checks):
        self.checks.show_checks(checks)
        self.status_changed.emit(worst(checks))
        self.session_changed.emit()
