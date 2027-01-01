"""Checks Protontricks, which Jackify uses to set up the Proton prefix, and installs it from Flathub."""

import re

from genesis_linux import constants as c
from genesis_linux.core.check import FAIL, OK, Check
from genesis_linux.core.run_command import have, output_of, run_logged
from genesis_linux.core.steam_find import FLATPAK


def parse_version(text):
    found = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?", text or "")
    return tuple(int(part or 0) for part in found.groups()) if found else ()


def _native_version():
    return parse_version(output_of(["protontricks", "--version"])) if have("protontricks") else ()


def _flatpak_version():
    if not have("flatpak"):
        return ()
    for line in (output_of(["flatpak", "info", c.PROTONTRICKS_ID]) or "").splitlines():
        if line.strip().lower().startswith("version:"):
            return parse_version(line)
    return ()


def check():
    """Jackify takes the distro's package over the Flatpak, so an old package has to go."""
    need = ".".join(map(str, c.PROTONTRICKS_MIN))
    native, flatpak = _native_version(), _flatpak_version()
    shown = ".".join(map(str, native or flatpak))
    if native and native < c.PROTONTRICKS_MIN:
        return Check("Protontricks", FAIL,
                     f"Your distro's package is {shown}, and Jackify needs {need} or newer. Jackify uses that package "
                     "even if the Flatpak is there too, so remove it with your package manager, then check again.")
    if native or flatpak >= c.PROTONTRICKS_MIN:
        return Check("Protontricks", OK, f"Version {shown}.")
    if not have("flatpak"):
        return Check("Protontricks", FAIL,
                     f"Not installed, and neither is Flatpak. Install Flatpak, or Protontricks {need} or newer, with "
                     "your package manager.")
    detail = f"The Flatpak is {shown}, and Jackify needs {need} or newer." if flatpak else "Not installed."
    return Check("Protontricks", FAIL, detail, fix="install_protontricks", fix_label="Install from Flathub",
                 command=f"flatpak install --user flathub {c.PROTONTRICKS_ID}")


def install(log):
    run_logged(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", c.FLATHUB_REPO], log)
    run_logged(["flatpak", "install", "--user", "--noninteractive", "--or-update", "flathub", c.PROTONTRICKS_ID], log)


def allow_steam(steam_kind, folders, log):
    """Lets the Flatpak see Steam's own folder and any library on another drive."""
    if not _flatpak_version():
        return
    allowed = [f"--filesystem={folder}" for folder in folders]
    if steam_kind == FLATPAK:
        allowed.append(f"--filesystem=~/.var/app/{c.STEAM_FLATPAK_ID}")
    if allowed:
        run_logged(["flatpak", "override", "--user", *allowed, c.PROTONTRICKS_ID], log)
