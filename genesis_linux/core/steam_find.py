"""Finds Steam, its libraries and the Starfield install. Only reads files."""

from dataclasses import dataclass
from pathlib import Path

import vdf

from genesis_linux.constants import STARFIELD_APPID

NATIVE = "native"
FLATPAK = "flatpak"
SNAP = "snap"

_ROOTS = (
    (NATIVE, ".local/share/Steam"),
    (NATIVE, ".steam/steam"),
    (NATIVE, ".steam/root"),
    (NATIVE, ".steam/debian-installation"),
    (FLATPAK, ".var/app/com.valvesoftware.Steam/.local/share/Steam"),
    (FLATPAK, ".var/app/com.valvesoftware.Steam/data/Steam"),
    (SNAP, "snap/steam/common/.local/share/Steam"),
)


@dataclass(frozen=True)
class SteamRoot:
    kind: str
    path: Path


@dataclass(frozen=True)
class GameInstall:
    steam: SteamRoot
    library: Path
    folder: Path
    state_flags: int
    update_behavior: str
    language: str
    size_on_disk: int

    @property
    def prefix(self):
        """Starfield's own Proton prefix. It exists once the game has been started."""
        return self.library / "steamapps" / "compatdata" / STARFIELD_APPID


def find_roots(home=None):
    home = Path(home) if home else Path.home()
    found = {}
    for kind, relative in _ROOTS:
        path = home / relative
        if not (path / "steamapps").is_dir() and not (path / "config").is_dir():
            continue
        # ~/.steam/steam and friends are links to the same place
        found.setdefault(path.resolve(), SteamRoot(kind, path.resolve()))
    return list(found.values())


def _read_vdf(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return vdf.load(handle)
    except (OSError, SyntaxError, ValueError):
        return {}


def _get(mapping, key, default=""):
    """Steam changes the case of its keys now and then."""
    if not isinstance(mapping, dict):
        return default
    for name, value in mapping.items():
        if name.lower() == key.lower():
            return value
    return default


def _number(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def libraries(root):
    """Every library folder of this Steam, the main one first."""
    found = [root.path]
    for name in ("steamapps/libraryfolders.vdf", "config/libraryfolders.vdf"):
        folders = _get(_read_vdf(root.path / name), "libraryfolders", {})
        if not isinstance(folders, dict):
            continue
        for entry in folders.values():
            # very old Steam clients stored the path directly
            path = _get(entry, "path") if isinstance(entry, dict) else entry
            if isinstance(path, str) and path.startswith("/"):
                found.append(Path(path))
    unique = {}
    for path in found:
        if (path / "steamapps").is_dir():
            unique.setdefault(path.resolve(), path)
    return list(unique.values())


def _read_game(root, library):
    manifest = library / "steamapps" / f"appmanifest_{STARFIELD_APPID}.acf"
    state = _get(_read_vdf(manifest), "AppState", {})
    install_dir = _get(state, "installdir")
    if not install_dir:
        return None
    folder = library / "steamapps" / "common" / install_dir
    if not folder.is_dir():
        return None
    config = _get(state, "UserConfig", {}) or _get(state, "MountedConfig", {})
    return GameInstall(
        steam=root, library=library, folder=folder,
        state_flags=_number(_get(state, "StateFlags")),
        update_behavior=str(_get(state, "AutoUpdateBehavior")),
        language=str(_get(config, "language")),
        size_on_disk=_number(_get(state, "SizeOnDisk")),
    )


def find_games(home=None):
    """Every Starfield install, in any library of any Steam on this system."""
    games = {}
    for root in find_roots(home):
        for library in libraries(root):
            game = _read_game(root, library)
            if game:
                games.setdefault((root.kind, game.folder.resolve()), game)
    return list(games.values())
