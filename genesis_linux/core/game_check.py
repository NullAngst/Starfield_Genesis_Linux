"""Checks the Starfield install against what Genesis needs. Changes nothing."""

from pathlib import Path

import pefile

from genesis_linux import constants as c
from genesis_linux.core.check import FAIL, INFO, OK, WARN, Check


def exe_version(exe):
    """The file version of a Windows program, like 1.16.244.0, or an empty string."""
    try:
        program = pefile.PE(str(exe), fast_load=True)
    except (OSError, pefile.PEFormatError):
        return ""
    try:
        program.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]])
        info = getattr(program, "VS_FIXEDFILEINFO", None)
        if not info:
            return ""
        high, low = info[0].FileVersionMS, info[0].FileVersionLS
        return f"{high >> 16}.{high & 0xFFFF}.{low >> 16}.{low & 0xFFFF}"
    finally:
        program.close()


def short_version(version):
    """1.16.244.0 is called 1.16.244 everywhere a person would read it."""
    return version[:-2] if version.count(".") == 3 and version.endswith(".0") else version


def version_key(version):
    return tuple(int(part) if part.isdigit() else 0 for part in version.split("."))


def _listing(folder):
    """Names in a folder by their lower case form, since Windows games do not care about case."""
    try:
        return {entry.name.lower(): entry for entry in Path(folder).iterdir()}
    except OSError:
        return {}


def find_file(folder, relative):
    """Finds a file the way Windows would, ignoring case. None if it is not there."""
    current = Path(folder)
    for part in relative.split("/"):
        current = _listing(current).get(part.lower())
        if current is None:
            return None
    return current


def extra_plugins(game_folder):
    """Plugins in Data that did not come with the game."""
    data = find_file(game_folder, "Data")
    if not data:
        return []
    official = {name.lower() for name in c.OFFICIAL_PLUGINS}
    shipped = find_file(game_folder, "Starfield.ccc")
    if shipped:
        lines = shipped.read_text(encoding="utf-8", errors="replace").splitlines()
        official |= {line.strip().lower() for line in lines if line.strip()}
    extras = []
    for lower, entry in _listing(data).items():
        if not lower.endswith((".esm", ".esp", ".esl")):
            continue
        main = lower.removeprefix(c.SHIP_PLUGIN_PREFIX.lower())
        if lower not in official and main not in official:
            extras.append(entry.name)
    return sorted(extras)


def mod_manager_traces(game_folder):
    traces = []
    for folder in (game_folder, find_file(game_folder, "Data")):
        for lower, entry in _listing(folder).items() if folder else ():
            if "vortex" in lower:
                traces.append(entry.name)
    return sorted(traces)


def check_version(game, genesis):
    found = exe_version(find_file(game.folder, c.STARFIELD_EXE) or "")
    if not found:
        return Check("Starfield version", WARN, f"Could not read the version of {c.STARFIELD_EXE} in {game.folder}.")
    shown = short_version(found)
    if not genesis or not genesis.starfield_version:
        return Check("Starfield version", INFO, f"{shown}. Get the Genesis file to compare it.")
    needed = short_version(genesis.starfield_version)
    if version_key(found) == version_key(genesis.starfield_version):
        return Check("Starfield version", OK, f"{shown}, which is what Genesis {genesis.version} was built for.")
    if version_key(found) < version_key(genesis.starfield_version):
        return Check("Starfield version", FAIL,
                     f"{shown} is installed and Genesis {genesis.version} needs {needed}. Update Starfield in Steam.")
    return Check("Starfield version", FAIL,
                 f"{shown} is installed and Genesis {genesis.version} still needs {needed}. Wait for Genesis to "
                 "catch up, or put back a backup of the older game folder.", link=c.HELP["updating"])


def check_game_files(game, genesis):
    """Wabbajack stops if these differ, and it only finds out after hours of downloading."""
    if not genesis or not genesis.game_files:
        return None
    wrong = []
    for relative, size in genesis.game_files:
        path = find_file(game.folder, relative)
        if path is None or path.stat().st_size != size:
            wrong.append(relative)
    if wrong:
        return Check("Game files Genesis reads", FAIL,
                     "These are missing or a different size than expected: " + ", ".join(wrong) + ". In Steam, open "
                     "Starfield's Properties, go to Installed Files and verify them.")
    return Check("Game files Genesis reads", OK, f"All {len(genesis.game_files)} are there and the right size.")


def check_expansion(game):
    if find_file(game.folder, f"Data/{c.SHATTERED_SPACE_PLUGIN}"):
        return Check("Shattered Space", OK, "Installed.")
    return Check("Shattered Space", FAIL, "Not installed. Genesis needs this paid expansion.")


def check_steam_state(game):
    if game.state_flags & c.STATE_UPDATE_REQUIRED or not game.state_flags & c.STATE_INSTALLED:
        return Check("Steam download", WARN,
                     "Steam has an update or repair waiting for Starfield. Jackify skips a game that Steam does not "
                     "list as fully installed.")
    return Check("Steam download", OK, "Fully installed, nothing waiting.")


def check_auto_update(game):
    if game.update_behavior == c.UPDATE_ON_LAUNCH:
        return Check("Automatic updates", OK, "Steam waits until you start Starfield itself. Genesis never does.")
    return Check("Automatic updates", WARN,
                 "Steam updates Starfield on its own, which breaks Genesis until it catches up. In Properties, set "
                 "Automatic Updates to \"Wait until I launch the game\".",
                 fix="steam_properties", fix_label="Open Properties", link=c.HELP["updates"])


def check_language(game):
    if not game.language or game.language == "english":
        return Check("Language", OK, "English.")
    return Check("Language", WARN,
                 f"Starfield is set to {game.language}. Genesis voice lines only work in English.",
                 fix="steam_properties", fix_label="Open Properties")


def check_leftover_mods(game, genesis_installed):
    found = extra_plugins(game.folder) + mod_manager_traces(game.folder)
    # Mod Organizer puts the script extender next to the game while Genesis runs
    if not genesis_installed and find_file(game.folder, "sfse_loader.exe"):
        found.append("sfse_loader.exe")
    if not found:
        return Check("Old mods", OK, "No Creations, Vortex files or script extender in the game folder.")
    shown = ", ".join(found[:6]) + (f" and {len(found) - 6} more" if len(found) > 6 else "")
    return Check("Old mods", WARN,
                 f"Found {shown}. Creations and older mods crash Genesis or corrupt saves, so follow the official "
                 "cleanup first.", link=c.HELP["cleanup"])


def check_old_runtime(game, installed_version):
    """Genesis 8.7.0 and older left a file here that newer versions trip over."""
    if not installed_version or version_key(installed_version) > version_key(c.OLD_RUNTIME_LAST_VERSION):
        return None
    leftover = find_file(game.folder, c.OLD_RUNTIME_DLL)
    if not leftover:
        return None
    return Check("Old runtime file", FAIL,
                 f"{leftover} came with Genesis {installed_version} and has to go before you update.",
                 fix="delete_old_runtime", fix_label="Delete it")


def delete_old_runtime(game):
    leftover = find_file(game.folder, c.OLD_RUNTIME_DLL)
    if leftover:
        leftover.unlink()


def all_checks(game, genesis, installed_version=""):
    checks = [
        check_version(game, genesis),
        check_game_files(game, genesis),
        check_expansion(game),
        check_steam_state(game),
        check_auto_update(game),
        check_language(game),
        check_leftover_mods(game, bool(installed_version)),
        check_old_runtime(game, installed_version),
    ]
    return [check for check in checks if check]
