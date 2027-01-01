"""Step 7: does what GENESIS_DOCUMENTS.bat does on Windows."""

from PyQt6.QtWidgets import QButtonGroup, QRadioButton

from genesis_linux import session as sessions
from genesis_linux.core import choices, documents_copy, installed_genesis, prefs_apply
from genesis_linux.core.check import FAIL, INFO, OK, WARN, Check
from genesis_linux.jobs import set_up_documents
from genesis_linux.ui.page import Page

_PRESETS = (
    ("medium", "Medium, which is what Genesis starts with"),
    ("max", "Maximum, with a longer view distance"),
)


class DocumentsPage(Page):
    step = "Documents"
    title = "Documents and settings"
    lead = ("On Windows a batch file copies Genesis's INI files into your documents and sets the graphics options. It "
            "does not work on Linux, so this page does the same. Without it the game starts as plain Starfield, or "
            "people have no bodies. Do this after every Genesis update too.")

    def build(self):
        self.heading("Graphics")
        self.group = QButtonGroup(self)
        for number, (_, text) in enumerate(_PRESETS):
            option = QRadioButton(text)
            self.group.addButton(option, number)
            self.body.addWidget(option)
        self.apply_button = self.button("Copy the files and apply the settings", self._apply, primary=True)
        self.button_row(self.apply_button, self.button("Check again", self.shown))
        self.checks = self.check_list()

    def shown(self):
        names = [name for name, _ in _PRESETS]
        chosen = self.session.choices.preset
        self.group.button(names.index(chosen) if chosen in names else 0).setChecked(True)
        self._look()

    def _look(self, keep_log=""):
        session = self.session
        if not session.game:
            return

        def work(worker):
            sessions.refresh_install(session)
            return self._inspect(session)

        self.start(work, self._draw)
        if keep_log:
            self._add_log(keep_log)

    @staticmethod
    def _inspect(session):
        if not session.updating:
            return [Check("Genesis", FAIL, "The install is not finished, so the files are not there yet.")]
        shortcut = session.shortcut
        if not shortcut:
            return [Check("Genesis", FAIL, "Genesis is not in your Steam library yet. Jackify adds it at the end.")]
        source = installed_genesis.documents_folder(session.genesis_dir)
        state = documents_copy.state(source, shortcut.documents)
        files = {
            documents_copy.SAME: Check("Documents files", OK, f"In place, in {shortcut.documents}."),
            documents_copy.CHANGED: Check("Documents files", INFO, "In place. StarfieldCustom.ini was edited since, or "
                                                                   "Genesis was updated. Apply again after an update."),
            documents_copy.MISSING: Check("Documents files", WARN, "Not copied yet."),
        }[state]
        checks = [files]
        if state != documents_copy.MISSING:
            table = prefs_apply.targets_for(source, session.choices.preset)
            changed = prefs_apply.differences(shortcut.documents / prefs_apply.c.PREFS_INI, table)
            checks.append(Check("Settings", INFO if changed else OK,
                                f"{len(changed)} are not Genesis's defaults: {', '.join(changed[:6])}. That is fine if "
                                "you changed them yourself." if changed else "All at Genesis's defaults."))
        if installed_genesis.profile_overrides_documents(session.genesis_dir):
            checks.append(Check("Mod Organizer 2 profile", WARN,
                                "It uses profile-specific game INI files, so the game ignores the documents. In Mod "
                                "Organizer 2, open Tools, Profiles and turn that off."))
        return checks

    def _draw(self, checks):
        self.checks.show_checks(checks)
        ready = checks[0].status != FAIL
        self.apply_button.setEnabled(ready)
        statuses = [check.status for check in checks]
        self.status_changed.emit("" if not ready else WARN if WARN in statuses else OK)
        self.session_changed.emit()

    def _apply(self):
        session = self.session
        session.choices.preset = _PRESETS[self.group.checkedId()][0]

        def work(worker):
            choices.save(session.choices)
            set_up_documents.run(session.game, session.shortcut, session.genesis_dir, session.choices.preset,
                                 worker.log.emit)

        self.start(work, lambda _: self._look(self.log.toPlainText()))
