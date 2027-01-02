"""Copies of the saves and of the game folder."""

from PyQt6.QtWidgets import QFileDialog

from genesis_linux.constants import STARFIELD_EXE
from genesis_linux.core import game_backup, saves_backup
from genesis_linux.core.game_check import exe_version, find_file, short_version
from genesis_linux.core.install_location import gb
from genesis_linux.ui.page import Page


class BackupsPage(Page):
    step = "Backups"
    title = "Backups"
    lead = "Neither of these is made for you, and both are hard to get back once they are gone."

    def build(self):
        self.heading("Saves")
        self.note("Genesis saves only exist inside the Proton prefix of its Steam entry. In Jackify, \"Remove from "
                  "List\" deletes that prefix unless you untick the box, and the saves go with it.")
        self.saves_note = self.note("")
        self.saves_button = self.button("Copy the saves", self._copy_saves, primary=True)
        self.button_row(self.saves_button)
        self.heading("Starfield")
        self.note("When a Starfield update breaks Genesis, this copy is the way back. To use it, empty the live "
                  "Starfield folder and copy the backup's contents into it.")
        self.game_note = self.note("")
        self.game_button = self.button("Copy the game folder", self._copy_game)
        self.button_row(self.game_button)

    def shown(self):
        session = self.session

        def work(worker):
            saves = saves_backup.count(session.shortcut.documents) if session.shortcut else 0
            game = session.game
            shares = bool(game) and game_backup.shares_data(game, game_backup.target_for(game, ""))
            return saves, shares

        self.start(work, self._draw)

    def _draw(self, found):
        saves, shares = found
        self.saves_button.setEnabled(saves > 0)
        self.saves_note.setText(f"{saves} saves found. They are copied to a new folder in "
                                f"{saves_backup.default_folder()}." if saves else "No Genesis saves yet.")
        game = self.session.game
        self.game_button.setEnabled(game is not None)
        if game and shares:
            self.game_note.setText(f"The game is {gb(game.size_on_disk)}. On this drive a copy next to it takes almost "
                                   "no space until Starfield gets updated.")
        elif game:
            self.game_note.setText(f"The copy takes {gb(game.size_on_disk)}.")

    def _copy_saves(self):
        documents = self.session.shortcut.documents
        self.start(lambda worker: worker.log.emit(f"Copied to {saves_backup.copy(documents)}"))

    def _copy_game(self):
        game = self.session.game
        parent = QFileDialog.getExistingDirectory(self, "Put the copy in", str(game.library))
        if not parent:
            return

        def work(worker):
            version = short_version(exe_version(find_file(game.folder, STARFIELD_EXE) or ""))
            target = game_backup.copy(game, game_backup.target_for(game, version, parent), worker.log.emit)
            worker.log.emit(f"Done. The copy is {target}")

        self.start(work)
