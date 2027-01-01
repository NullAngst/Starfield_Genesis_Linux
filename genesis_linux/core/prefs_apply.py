"""Writes Genesis's default settings into the StarfieldPrefs.ini the game reads."""

import shutil
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core import ini_edit, prefs_script

# Jackify leaves a file with only "[Display]" in it, so Mod Organizer 2 does not complain
_STUB_KEYS = 5


class SettingsNotWritten(Exception):
    """The file does not hold the settings it was just given."""


def _read(path):
    # newline="" keeps Windows line endings as they are
    with open(path, encoding="utf-8", errors="surrogateescape", newline="") as handle:
        return handle.read()


def _write(path, text):
    partial = path.with_name(path.name + ".part")
    with open(partial, "w", encoding="utf-8", errors="surrogateescape", newline="") as handle:
        handle.write(text)
    partial.replace(path)


def is_stub(path):
    """True if there is no real settings file yet, one the game wrote itself."""
    try:
        return sum(len(keys) for keys in ini_edit.read(_read(path)).values()) < _STUB_KEYS
    except OSError:
        return True


def starfield_prefs(game):
    """The settings file from Starfield's own prefix, with this system's resolution in it."""
    user = game.prefix.joinpath(*c.PREFIX_USER)
    for documents in (c.MY_GAMES, ("My Documents", *c.MY_GAMES[1:])):
        path = user.joinpath(*documents) / c.PREFS_INI
        if path.is_file():
            return path
    return None


def start_from(own_prefs, target):
    """Uses the settings Starfield made on its first start, if the target has none. True if it did."""
    target = Path(target)
    if own_prefs is None or not is_stub(target) or is_stub(own_prefs):
        return False
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(own_prefs, target)
    return True


def targets_for(documents, preset):
    """The settings table of a preset, from the script Genesis installed."""
    return prefs_script.parse(_read(Path(documents) / c.PREFS_SCRIPTS[preset]))


def write(target, *tables):
    """Applies each table in turn, like Genesis's own batch file does."""
    target = Path(target)
    text = _read(target) if target.is_file() else ""
    for table in tables:
        text = ini_edit.apply(text, table)
    _write(target, text)
    wrong = ini_edit.unmatched(_read(target), tables[-1])
    if wrong:
        raise SettingsNotWritten(", ".join(wrong))


def differences(target, table):
    """Settings in the file that are not Genesis's defaults."""
    try:
        return ini_edit.unmatched(_read(target), table)
    except OSError:
        return [f"{section}/{key}" for section, keys in table.items() for key in keys]
