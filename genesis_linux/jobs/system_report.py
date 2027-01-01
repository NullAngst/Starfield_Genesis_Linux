"""Owns the order of the checks, for the window and for --report."""

from genesis_linux.core import (
    game_check,
    genesis_file,
    genesis_shortcut,
    host_needs,
    install_location,
    installed_genesis,
    protontricks,
    steam_find,
    swap,
)
from genesis_linux.core.drives import list_drives


def game_checks(game, genesis, genesis_dir):
    installed = installed_genesis.read_version(genesis_dir) if genesis_dir else ""
    return game_check.all_checks(game, genesis, installed)


def system_checks(game):
    return [
        host_needs.check_steam_package(game.steam),
        host_needs.check_proton(game.steam),
        protontricks.check(),
        host_needs.check_cursor_library(),
        host_needs.check_fuse(),
        host_needs.check_map_count(),
    ]


def place_checks(game, genesis, genesis_dir, downloads_dir, swap_bytes_on=None):
    drives = list_drives()
    return [
        install_location.check_drive("Starfield's drive", game.folder, drives),
        install_location.check_folder(genesis_dir, game, genesis, drives),
        install_location.check_space(genesis_dir, downloads_dir, genesis, swap_bytes_on, drives),
    ]


def as_text():
    """Everything in plain text, to paste somewhere when asking for help."""
    games = steam_find.find_games()
    if not games:
        return "No Starfield install was found in any Steam library."
    genesis = genesis_file.read_saved()
    lines = [f"Genesis file: {genesis.version if genesis else 'not downloaded yet'}"]
    for game in games:
        existing = genesis_shortcut.find_existing_install(game.steam)
        folder = existing or install_location.suggest(game)
        lines += ["", f"Starfield: {game.folder} ({game.steam.kind} Steam)", f"Genesis folder: {folder}"]
        checks = [
            *system_checks(game), *game_checks(game, genesis, existing), swap.check(),
            *place_checks(game, genesis, folder, install_location.suggest_downloads(folder)),
        ]
        lines += [f"[{check.status:4}] {check.title}: {check.detail}" for check in checks]
    return "\n".join(lines)
