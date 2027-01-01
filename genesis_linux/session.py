"""What the window currently knows: the game, the Genesis file, the folders and the shortcut."""

from dataclasses import dataclass, field
from pathlib import Path

from genesis_linux.core import choices as chosen
from genesis_linux.core import genesis_file, genesis_shortcut, install_location, installed_genesis, steam_find


@dataclass
class Session:
    games: list = field(default_factory=list)
    game: object = None
    genesis: object = None          # the .wabbajack file, once downloaded
    installed: object = None        # what is in the Genesis folder
    shortcut: object = None
    existing_dir: Path | None = None
    choices: chosen.Choices = field(default_factory=chosen.Choices)

    @property
    def genesis_dir(self):
        return Path(self.choices.genesis_dir) if self.choices.genesis_dir else None

    @property
    def downloads_dir(self):
        return Path(self.choices.downloads_dir) if self.choices.downloads_dir else None

    @property
    def installed_version(self):
        return self.installed.version if self.installed else ""

    @property
    def updating(self):
        return bool(self.installed and self.installed.state == installed_genesis.COMPLETE)


def load(session):
    """Finds everything again. Runs off the UI thread."""
    session.choices = chosen.load()
    session.games = steam_find.find_games()
    wanted = session.choices.library
    session.game = next((g for g in session.games if str(g.library) == wanted), None) or next(iter(session.games), None)
    session.genesis = genesis_file.read_saved()
    use_game(session, session.game)


def use_game(session, game):
    session.game = game
    if game is None:
        return
    changed = session.choices.library != str(game.library)
    session.choices.library = str(game.library)
    session.existing_dir = genesis_shortcut.find_existing_install(game.steam)
    if changed or not session.choices.genesis_dir:
        # a Genesis that is already there has to be updated in place
        folder = session.existing_dir or install_location.suggest(game)
        session.choices.genesis_dir = str(folder)
        session.choices.downloads_dir = str(install_location.suggest_downloads(folder))
    chosen.save(session.choices)
    refresh_install(session)


def use_folders(session, genesis_dir, downloads_dir):
    session.choices.genesis_dir = genesis_dir
    session.choices.downloads_dir = downloads_dir
    chosen.save(session.choices)
    refresh_install(session)


def refresh_install(session):
    """Looks at the Genesis folder and at Steam's shortcuts again."""
    if session.game and session.genesis_dir:
        session.installed = installed_genesis.inspect(session.genesis_dir)
        session.shortcut = genesis_shortcut.find(session.game.steam, session.genesis_dir)
