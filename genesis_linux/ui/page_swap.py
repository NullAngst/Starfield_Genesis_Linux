"""Step 4: makes the swap file on whichever internal SSD has room."""

from PyQt6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QRadioButton, QSpinBox, QVBoxLayout

from genesis_linux.constants import SWAP_TARGET_GIB
from genesis_linux.core import root_helper, swap
from genesis_linux.ui.check_list import text_label
from genesis_linux.ui.copy_row import CopyRow
from genesis_linux.ui.page import Page


class SwapPage(Page):
    step = "Swap"
    title = "Swap"
    lead = (f"Genesis asks for an {SWAP_TARGET_GIB} GB page file on Windows, and swap is the Linux version of that. "
            "Linux only touches it once memory runs out, so with 32 GB of RAM or more a smaller one may do. "
            "The full size is the safe choice.")

    def build(self):
        self.checks = self.check_list()
        self.heading("Put the swap file on")
        self.options = QVBoxLayout()
        self.options.setSpacing(0)
        self.body.addLayout(self.options)
        self.group = QButtonGroup(self)
        self.group.idToggled.connect(lambda *_: self._picked())
        self.spots = []

        row = QHBoxLayout()
        row.addWidget(QLabel("Size"))
        self.size = QSpinBox()
        self.size.setSuffix(" GiB")
        self.size.setRange(1, 512)
        self.size.setAccessibleName("Swap file size")
        self.size.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.size.valueChanged.connect(lambda _: self._picked())
        row.addWidget(self.size)
        row.addStretch(1)
        self.body.addLayout(row)
        self.keeps = self.note("")

        self.make_button = self.button("Make the swap file", self._make, primary=True)
        self.remove_button = self.button("Remove the one this app made", self._remove)
        self.button_row(self.make_button, self.remove_button, self.button("Check again", self.shown))
        self.note("This asks for your password. Swap you already have stays as it is, and a copy of /etc/fstab is kept "
                  "as /etc/fstab.before_genesis.")
        self.by_hand = CopyRow("In a terminal instead")
        self.body.addWidget(self.by_hand)

    def shown(self):
        def work(worker):
            # writes the script for the terminal command, so it is there before anyone copies it
            root_helper.save_for_terminal(swap.HELPER)
            return swap.check(), swap.spots(), swap.suggested_gib(), swap.our_file()

        self.start(work, self._draw)

    def _draw(self, found):
        check, self.spots, suggested, self.ours = found
        self.checks.show_checks([check])
        for button in self.group.buttons():
            self.group.removeButton(button)
        while self.options.count():
            self.options.takeAt(0).widget().deleteLater()
        for number, spot in enumerate(self.spots):
            option = QRadioButton(f"{spot.mount}, {spot.free / 1000**3:.0f} GB free")
            option.setEnabled(not spot.problem)
            about = text_label(f"{spot.drive.name}. Not usable: {spot.problem}." if spot.problem else spot.drive.name,
                               "muted")
            about.setContentsMargins(24, 0, 0, 6)
            option.setAccessibleDescription(about.text())
            self.group.addButton(option, number)
            self.options.addWidget(option)
            self.options.addWidget(about)
        self.size.setValue(suggested or SWAP_TARGET_GIB)
        self._preselect()
        self.remove_button.setVisible(self.ours is not None)
        self.status_changed.emit(check.status)
        self._picked()

    def _preselect(self):
        """The drive the swap file is on already, or else the one with the most room."""
        usable = [n for n, spot in enumerate(self.spots) if not spot.problem]
        if usable:
            best = next((n for n in usable if self.spots[n].mount == self.ours), None)
            if best is None:
                best = max(usable, key=lambda n: self.spots[n].free)
            self.group.button(best).setChecked(True)

    def _spot(self):
        number = self.group.checkedId()
        return self.spots[number] if 0 <= number < len(self.spots) else None

    def _picked(self):
        spot = self._spot()
        fits = bool(spot) and spot.free > (self.size.value() + 1) * swap.GIB
        self.make_button.setEnabled(fits and not self.busy)
        self.by_hand.setVisible(fits)
        if not spot:
            self.keeps.setText("No internal SSD here can hold a swap file. It has to be formatted as ext4, XFS or "
                               "btrfs.")
        elif not fits:
            self.keeps.setText(f"{spot.mount} does not have room for that much.")
        elif not spot.keeps:
            self.keeps.setText(f"{spot.mount} is only mounted after you log in, so this swap file goes off at the next "
                               "reboot. Add that drive to /etc/fstab first if you want it to stay.")
        else:
            self.keeps.setText("It turns itself on again after every reboot.")
        if fits:
            self.by_hand.set_value(root_helper.command_line(swap.HELPER, swap.create_args(spot, self.size.value())))

    def _make(self):
        arguments = swap.create_args(self._spot(), self.size.value())
        self._run_helper(arguments)

    def _remove(self):
        self._run_helper(swap.remove_args(self.ours))

    def _run_helper(self, arguments):
        # the log stays up while the page checks again
        self.start(lambda worker: root_helper.run(swap.HELPER, arguments, worker.log.emit), lambda _: self._recheck())

    def _recheck(self):
        lines = self.log.toPlainText()
        self.shown()
        self.log.setPlainText(lines)
