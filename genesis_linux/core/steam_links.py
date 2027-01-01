"""Asks Steam to open something, through whichever Steam Starfield belongs to."""

import subprocess

from genesis_linux.constants import STARFIELD_APPID, STEAM_FLATPAK_ID
from genesis_linux.core.child_env import clean_env
from genesis_linux.core.run_command import CommandError, have
from genesis_linux.core.steam_find import FLATPAK

START_STARFIELD = f"steam://rungameid/{STARFIELD_APPID}"
STARFIELD_PROPERTIES = f"steam://gameproperties/{STARFIELD_APPID}"
INSTALL_PROTON = "steam://install/1493710"   # Proton Experimental


def command(kind, url):
    if kind == FLATPAK and have("flatpak"):
        return ["flatpak", "run", STEAM_FLATPAK_ID, url]
    if have("steam"):
        return ["steam", url]
    if have("xdg-open"):
        return ["xdg-open", url]
    raise CommandError("the steam command was not found, so open Steam yourself")


def open_in_steam(kind, url):
    subprocess.Popen(command(kind, url), env=clean_env(), start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
