"""Looks at a Genesis folder and says how far along it is. Changes nothing."""

import json
from dataclasses import dataclass
from pathlib import Path

from genesis_linux import constants as c

EMPTY = "empty"
PARTIAL = "partial"
COMPLETE = "complete"


@dataclass(frozen=True)
class InstalledGenesis:
    state: str
    version: str = ""
    missing: tuple = ()


def documents_folder(genesis_dir):
    return Path(genesis_dir).joinpath(*c.DOCUMENTS_SOURCE)


def read_version(genesis_dir):
    try:
        text = (Path(genesis_dir) / c.GENESIS_SETTINGS_FILE).read_text(encoding="utf-8-sig")
        return str(json.loads(text).get("Version") or "")
    except (OSError, ValueError, AttributeError):
        return ""


def inspect(genesis_dir):
    root = Path(genesis_dir)
    wanted = {
        c.MO2_EXE: root / c.MO2_EXE,
        c.MO2_INI: root / c.MO2_INI,
        "the script extender": root.joinpath(*c.SCRIPT_EXTENDER),
        "the documents files": documents_folder(root) / c.DOCUMENTS_MARKER,
    }
    missing = tuple(name for name, path in wanted.items() if not path.is_file())
    version = read_version(root)
    if len(missing) == len(wanted) and not version:
        return InstalledGenesis(EMPTY)
    return InstalledGenesis(PARTIAL if missing else COMPLETE, version, missing)


def profile_overrides_documents(genesis_dir):
    """True if Mod Organizer 2 uses INI files from its profile in place of the ones in Documents.

    Genesis ships with that off. If someone turns it on, the game no longer reads the documents.
    """
    for settings in Path(genesis_dir).glob("profiles/*/settings.ini"):
        try:
            text = settings.read_text(encoding="utf-8", errors="replace").lower()
        except OSError:
            continue
        if "localsettings=true" in text.replace(" ", ""):
            return True
    return False
