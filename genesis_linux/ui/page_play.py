"""Step 8: starts Genesis and says what to expect the first time."""

from genesis_linux import session as sessions
from genesis_linux.constants import HELP
from genesis_linux.core import steam_links
from genesis_linux.ui.check_list import link_label, text_label
from genesis_linux.ui.page import Page

_FIRST_TIME = (
    "Mod Organizer 2 opens. If it asks about nxm links, click Yes.",
    "In the list at the top right, pick Star Wars Genesis and click Run. An Unlock button shows up. DO NOT CLICK IT, "
    "since that breaks the install.",
    "The first start takes several minutes. If it crashes once or twice while shaders are built, start it again.",
    "Start a new game and let it load. If you wake up in the mine from plain Starfield, quit and try once more. If it "
    "happens again, go back to the Documents page.",
    "After you make your character, save by hand, restart the game and load that save.",
    "Leave V-Sync, Dynamic Resolution, Dialogue Camera, upscaling and frame generation as they are. They cause crashes "
    "and endless loading.",
)
_LINKS = (
    ("Self help", "self_help"), ("Existing save issues", "saves"), ("Recommended settings", "settings"),
    ("Controller support", "controller"), ("Ultrawide support", "ultrawide"), ("HD Overhaul", "hd"),
    ("Linux support", "linux"),
)


class PlayPage(Page):
    step = "Play"
    title = "Play"
    lead = ("Always start Genesis from its own entry in Steam, here or in your library. The normal Starfield entry "
            "starts the game without mods, and lets Steam update it.")

    def build(self):
        self.play_button = self.button("Start Genesis", self._play, primary=True)
        self.button_row(self.play_button)
        self.missing = self.note("Genesis is not in your Steam library yet.")
        self.heading("The first time")
        for number, text in enumerate(_FIRST_TIME, 1):
            self.body.addWidget(text_label(f"{number}. {text}"))
        self.heading("After an update")
        self.note("Load the save you made on the moon. If people look wrong, press F2 in the town you are in. Which "
                  "towns need it is on the Existing save issues page.")
        self.heading("Official pages")
        for text, name in _LINKS:
            link = link_label(text, HELP[name])
            link.linkActivated.connect(self.link_wanted)
            self.body.addWidget(link)

    def shown(self):
        session = self.session
        self.start(lambda worker: sessions.refresh_install(session), lambda _: self._draw())

    def _draw(self):
        ready = self.session.shortcut is not None and self.session.updating
        self.play_button.setEnabled(ready)
        self.missing.setVisible(not ready)

    def _play(self):
        game, shortcut = self.session.game, self.session.shortcut
        self.start(lambda worker: steam_links.open_in_steam(game.steam.kind, shortcut.run_url))
