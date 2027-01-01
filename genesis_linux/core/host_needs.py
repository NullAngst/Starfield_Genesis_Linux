"""Checks what Jackify and Proton need from the system itself."""

import os
import shutil
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core.check import FAIL, INFO, OK, WARN, Check
from genesis_linux.core.jackify_app import fuse_ready
from genesis_linux.core.run_command import output_of
from genesis_linux.core.steam_find import SNAP, libraries

_INSTALL = {
    "apt-get": ["apt-get", "install", "-y"],
    "dnf": ["dnf", "install", "-y"],
    "zypper": ["zypper", "--non-interactive", "install"],
    "pacman": ["pacman", "-S", "--needed", "--noconfirm"],
    "emerge": ["emerge", "--noreplace"],
}
_LIBRARY_FOLDERS = ("/usr/lib64", "/usr/lib/x86_64-linux-gnu", "/lib64", "/usr/lib", "/run/current-system/sw/lib")
MAP_COUNT_HELPER = "map_count_helper.sh"


def package_manager():
    return next((name for name in _INSTALL if shutil.which(name)), "")


def _read_only_system():
    """Bazzite, Silverblue and the like, where packages are layered with rpm-ostree."""
    return Path("/run/ostree-booted").exists()


def install_command(packages):
    """The command that installs a package here, as a list, or an empty list if unknown."""
    manager = package_manager()
    if _read_only_system() or manager not in packages:
        return []
    return [*_INSTALL[manager], packages[manager]]


def _package_check(title, detail, packages, fix, status):
    command = install_command(packages)
    if command:
        return Check(title, status, detail, fix=fix, fix_label="Install it", command="sudo " + " ".join(command))
    if _read_only_system() and "dnf" in packages:
        return Check(title, status, detail, command=f"rpm-ostree install {packages['dnf']}")
    return Check(title, status, detail + " Install it with your package manager.")


def has_library(name):
    # ldconfig sits in sbin, which is often not in a user's PATH
    ldconfig = shutil.which("ldconfig", path=os.environ.get("PATH", "") + ":/usr/sbin:/sbin")
    if ldconfig and name in (output_of([ldconfig, "-p"]) or ""):
        return True
    return any(Path(folder, name).exists() for folder in _LIBRARY_FOLDERS)


def check_cursor_library():
    if has_library(c.XCB_CURSOR_LIB):
        return Check("Window library for Jackify", OK, f"{c.XCB_CURSOR_LIB} is installed.")
    return _package_check("Window library for Jackify",
                          f"{c.XCB_CURSOR_LIB} is missing, and Jackify's window does not open without it on X11.",
                          c.XCB_CURSOR_PACKAGES, "install_cursor_library", FAIL)


def check_fuse():
    if fuse_ready():
        return Check("FUSE", OK, "fusermount is installed, so AppImages can start normally.")
    return _package_check("FUSE",
                          "fusermount is missing. Jackify still starts, but unpacks itself to /tmp every time.",
                          c.FUSE_PACKAGES, "install_fuse", WARN)


def check_map_count(text=None):
    try:
        value = int(Path(c.MAX_MAP_COUNT_FILE).read_text(encoding="utf-8") if text is None else text)
    except (OSError, ValueError):
        return Check("Memory maps", INFO, "Could not read vm.max_map_count.")
    if value >= c.MAX_MAP_COUNT:
        return Check("Memory maps", OK, f"vm.max_map_count is {value}.")
    return Check("Memory maps", WARN,
                 f"vm.max_map_count is {value}. Some large games crash under Proton below {c.MAX_MAP_COUNT}, which is "
                 "what Ubuntu, Fedora and Arch set.", fix="raise_map_count", fix_label="Raise it")


def check_steam_package(root):
    if root.kind == SNAP:
        return Check("Steam package", FAIL,
                     "This is the Snap version of Steam, which Jackify does not support. Install Steam's .deb or the "
                     "Flatpak, move your library over, then remove the Snap.")
    return Check("Steam package", OK, "Flatpak." if root.kind == "flatpak" else "Native.")


def proton_builds(root):
    """Names of the Proton versions Steam can use here."""
    folders = [root.path / "compatibilitytools.d"]
    folders += [library / "steamapps" / "common" for library in libraries(root)]
    names = []
    for folder in folders:
        try:
            entries = sorted(folder.iterdir())
        except OSError:
            continue
        names += [entry.name for entry in entries if "proton" in entry.name.lower() and (entry / "proton").is_file()]
    return names


def check_proton(root):
    builds = proton_builds(root)
    if builds:
        return Check("Proton", OK, "Found " + ", ".join(builds) + ".")
    return Check("Proton", FAIL, "No Proton is installed yet. Starting Starfield once makes Steam download it, and "
                                 "so does installing Proton Experimental.",
                 fix="install_proton", fix_label="Install Proton Experimental")
