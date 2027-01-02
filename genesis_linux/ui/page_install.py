"""Step 6: gets Jackify, hands over the values to fill in, and watches the install."""

from pathlib import Path

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QFileDialog

from genesis_linux import session as sessions
from genesis_linux.constants import GENESIS_NAME
from genesis_linux.core import choices, jackify_app
from genesis_linux.core.check import INFO, OK, WARN, Check
from genesis_linux.core.installed_genesis import COMPLETE, EMPTY
from genesis_linux.ui.copy_row import CopyRow
from genesis_linux.ui.page import Page

_NAME_WIDTH = 160
_WATCH_EVERY_MS = 5000


class InstallPage(Page):
    step = "Install"
    title = "Install with Jackify"
    lead = ("Jackify downloads and installs the mods, then adds Genesis to Steam. It has no command that installs a "
            "modlist file on its own, so you fill in its window with the values below.")

    def build(self):
        self.heading("1. Open Jackify")
        self.jackify_note = self.note("")
        self.open_button = self.button("Get and open Jackify", self._open, primary=True)
        self.button_row(self.open_button, self.button("Use one I already have", self._pick))

        self.heading("2. Fill in its window")
        self.note("Turn off any VPN first, since it can block downloads. Click Add a Modlist, then Install a New "
                  "Modlist, then the tab Use .wabbajack File. Replace whatever is in the fields with these:")
        self.rows = {name: CopyRow(name, name_width=_NAME_WIDTH)
                     for name in (".wabbajack File", "Modlist Name", "Install Directory", "Downloads Directory")}
        for row in self.rows.values():
            self.body.addWidget(row)
        self.note("At Nexus Login, click Authorise and log in in your browser. Without Nexus Premium you click through "
                  "each download by hand. Leave Resolution alone, since Jackify does not set it for Starfield and the "
                  "Documents page does. Leave Use Wabbajack Linux Beta off, and click Start Installation.")
        self.update_note = self.note("")
        self.heading("3. Wait")
        self.note("This takes hours. If it stops, start it again with the same values and it carries on. Let Jackify "
                  "restart Steam when it asks.")
        self.checks = self.check_list()

        self.timer = QTimer(self)
        self.timer.setInterval(_WATCH_EVERY_MS)
        self.timer.timeout.connect(self._watch)

    def showEvent(self, event):
        super().showEvent(event)
        self.timer.start()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.timer.stop()

    def shown(self):
        session = self.session
        genesis = session.genesis
        self.rows[".wabbajack File"].set_value(str(genesis.path) if genesis else "Get it on the first page")
        name = session.shortcut.name if session.shortcut and session.updating else GENESIS_NAME
        self.rows["Modlist Name"].set_value(name)
        self.rows["Install Directory"].set_value(session.choices.genesis_dir)
        self.rows["Downloads Directory"].set_value(session.choices.downloads_dir)
        self.update_note.setVisible(session.updating)
        self.update_note.setText(
            "Genesis is already in that folder, so Jackify asks what to do. Pick Use Existing Setup. If it wants to "
            "delete old mods, let it.")
        own = session.choices.jackify
        self.jackify_note.setText(f"Using {own}." if own else
                                  "The newest version comes from Jackify's GitHub page, about 270 MB, and is checked "
                                  "against its published SHA-256 sum.")
        self._watch()

    def _pick(self):
        picked, _ = QFileDialog.getOpenFileName(self, "Jackify AppImage", str(Path.home()), "AppImage (*.AppImage)")
        if not picked:
            return
        stored = self.session.choices

        def work(worker):
            if not jackify_app.usable(picked):
                raise ValueError(f"{picked} is not an AppImage")
            stored.jackify = picked
            choices.save(stored)

        self.start(work, lambda _: self.shown())

    def _open(self):
        own = self.session.choices.jackify

        def work(worker):
            if own and jackify_app.usable(own):
                path = own
            else:
                worker.log.emit("Checking for the newest Jackify")
                path = jackify_app.fetch(worker.progress.emit, worker.isInterruptionRequested)
            jackify_app.start(path)
            worker.log.emit(f"Opened {path}. Its window can take a few seconds to show up.")

        self.start(work)

    def _watch(self):
        session = self.session
        if session.game:
            self.start(lambda worker: sessions.refresh_install(session), lambda _: self._draw(), quiet=True,
                       failed=lambda text: None)

    def _draw(self):
        installed, shortcut, genesis = self.session.installed, self.session.shortcut, self.session.genesis
        if installed.state == EMPTY:
            files = Check("Genesis files", INFO, "Nothing installed yet.")
        elif installed.state != COMPLETE:
            files = Check("Genesis files", WARN, "Not finished. Still missing: " + ", ".join(installed.missing) + ".")
        elif genesis and installed.version and installed.version != genesis.version:
            files = Check("Genesis files", WARN, f"{installed.version} is installed and {genesis.version} is out.")
        else:
            files = Check("Genesis files", OK, f"Genesis {installed.version} is installed.".replace("  ", " "))
        if shortcut and (shortcut.prefix / "pfx").is_dir():
            steam = Check("Steam entry", OK, f"\"{shortcut.name}\" is in your Steam library and has its Proton prefix.")
        elif shortcut:
            steam = Check("Steam entry", WARN, f"\"{shortcut.name}\" is in Steam, but has no Proton prefix yet.")
        else:
            steam = Check("Steam entry", INFO, "Jackify adds it once the files are in place.")
        drawn = [files, steam]
        if drawn != getattr(self, "_drawn", None):   # redrawing every time would drop a text selection
            self._drawn = drawn
            self.checks.show_checks(drawn)
        finished = files.status == steam.status == OK
        self.status_changed.emit(OK if finished else WARN if WARN in (files.status, steam.status) else "")
        self.session_changed.emit()
