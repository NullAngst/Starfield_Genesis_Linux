"""Copies Genesis's documents files into the prefix the game runs in."""

import shutil
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core import ini_edit

MISSING = "missing"
CHANGED = "changed"
SAME = "same"


def copy(source, target):
    """Copies every file over, and keeps the first INI files it replaces as .before_genesis."""
    source, target = Path(source), Path(target)
    target.mkdir(parents=True, exist_ok=True)
    copied = []
    for path in sorted(source.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(source)
        place = target / relative
        place.parent.mkdir(parents=True, exist_ok=True)
        kept = place.with_name(place.name + ".before_genesis")
        if place.suffix.lower() == ".ini" and place.is_file() and not kept.exists():
            shutil.copy2(place, kept)
        shutil.copyfile(path, place)
        copied.append(str(relative))
    return copied


def state(source, target):
    """How the game's documents compare to what Genesis ships.

    "missing" means the game would start as plain Starfield. "changed" means someone edited the
    INI afterwards, which is fine.
    """
    source, target = Path(source), Path(target)
    try:
        wanted = _settings(source / c.CUSTOM_INI)
        have = _settings(target / c.CUSTOM_INI)
    except OSError:
        return MISSING
    if not (target / c.DOCUMENTS_MARKER).is_file() or len(wanted & have) * 2 < len(wanted):
        return MISSING
    return SAME if wanted <= have else CHANGED


def _settings(path):
    text = path.read_text(encoding="utf-8", errors="replace")
    return {(section, key, value) for section, keys in ini_edit.read(text).items() for key, value in keys.items()}
