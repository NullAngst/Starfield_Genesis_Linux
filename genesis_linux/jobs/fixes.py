"""What each fix button does. The checks name a fix, and this file runs it."""

from genesis_linux import constants as c
from genesis_linux.core import game_check, host_needs, protontricks, root_helper, steam_links
from genesis_linux.core.run_command import CommandError, run_logged


def _install_package(packages, log):
    command = host_needs.install_command(packages)
    if not command:
        raise CommandError("this app does not know your package manager, so install it yourself")
    run_logged(["pkexec", *command], log)


def _protontricks(session, log):
    protontricks.install(log)
    folders = [session.game.library] if session.game.library != session.game.steam.path else []
    protontricks.allow_steam(session.game.steam.kind, folders, log)


def _open(url):
    return lambda session, log: steam_links.open_in_steam(session.game.steam.kind, url)


_FIXES = {
    "steam_properties": _open(steam_links.STARFIELD_PROPERTIES),
    "install_proton": _open(steam_links.INSTALL_PROTON),
    "install_protontricks": _protontricks,
    "install_cursor_library": lambda session, log: _install_package(c.XCB_CURSOR_PACKAGES, log),
    "install_fuse": lambda session, log: _install_package(c.FUSE_PACKAGES, log),
    "raise_map_count": lambda session, log: root_helper.run(
        host_needs.MAP_COUNT_HELPER, [str(c.MAX_MAP_COUNT)], log),
    "delete_old_runtime": lambda session, log: game_check.delete_old_runtime(session.game),
}


def run(name, session, log):
    _FIXES[name](session, log)
