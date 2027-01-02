"""Finds the Steam shortcut Jackify made for Genesis, and the Proton prefix behind it.

Mod Organizer 2 and the game run inside the shortcut's prefix. Starfield's own prefix is a
different one, and the game never looks there when it is started through the shortcut.
"""

from dataclasses import dataclass
from pathlib import Path

import vdf

from genesis_linux import constants as c
from genesis_linux.core.steam_find import libraries


@dataclass(frozen=True)
class Shortcut:
    name: str
    appid: int
    start_dir: Path
    prefix: Path

    @property
    def run_url(self):
        """Steam starts non-Steam games by this longer number."""
        return f"steam://rungameid/{(self.appid << 32) | 0x02000000}"

    @property
    def user_dir(self):
        return self.prefix.joinpath(*c.PREFIX_USER)

    @property
    def documents(self):
        return self.user_dir.joinpath(*c.MY_GAMES)

    @property
    def appdata(self):
        return self.user_dir.joinpath(*c.LOCAL_APPDATA)


def _get(mapping, key, default=""):
    return next((value for name, value in mapping.items() if name.lower() == key), default)


def _entries(path):
    try:
        with open(path, "rb") as handle:
            stored = vdf.binary_load(handle)
    except (OSError, SyntaxError, ValueError, KeyError):
        return []
    shortcuts = _get(stored, "shortcuts", {})
    return [s for s in shortcuts.values() if isinstance(s, dict)] if isinstance(shortcuts, dict) else []


def _prefix(root, appid):
    """Jackify makes the prefix in the main Steam folder, whichever drive the game is on."""
    candidates = [lib / "steamapps" / "compatdata" / str(appid) for lib in libraries(root)]
    return next((p for p in candidates if (p / "pfx").is_dir()), candidates[0])


def all_mo2_shortcuts(root):
    """Every shortcut in this Steam that starts a Mod Organizer 2."""
    found = []
    for path in sorted((root.path / "userdata").glob("*/config/shortcuts.vdf")):
        for entry in _entries(path):
            exe = str(_get(entry, "exe")).strip('"')
            if not exe.lower().endswith(c.MO2_EXE.lower()):
                continue
            appid = int(_get(entry, "appid", 0)) & 0xFFFFFFFF
            if not appid:
                continue
            start = str(_get(entry, "startdir")).strip('"')
            found.append(Shortcut(
                name=str(_get(entry, "appname")), appid=appid,
                start_dir=Path(start) if start else Path(exe).parent, prefix=_prefix(root, appid),
            ))
    return found


def find(root, genesis_dir):
    """The shortcut that starts the Genesis in this folder. The newest one, if there are several."""
    wanted = Path(genesis_dir).resolve()
    matches = [s for s in all_mo2_shortcuts(root) if s.start_dir.resolve() == wanted]
    return matches[-1] if matches else None


def find_existing_install(root):
    """A Genesis that is already in Steam, from this app or set up by hand."""
    for shortcut in reversed(all_mo2_shortcuts(root)):
        if (shortcut.start_dir / c.GENESIS_SETTINGS_FILE).is_file():
            return shortcut.start_dir
    return None
