"""Picks and checks the folders Genesis and its downloads go in."""

import os
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core import drives as d
from genesis_linux.core.check import FAIL, INFO, OK, WARN, Check

# Windows programs that do not ask for long paths stop at this many characters
_WINDOWS_PATH_LIMIT = 259
_DRIVE_LETTER = 2   # "Z:" in front of every Linux path


def gb(size):
    return f"{size / 1000**3:.0f} GB"


def suggest(game, drives=None):
    """A folder on Starfield's own drive, outside any Proton prefix.

    A prefix gets deleted to fix broken games, and the modlist would go with it.
    """
    in_home = Path.home() / "Games" / c.GENESIS_FOLDER / "Game"
    if game.library.resolve() == game.steam.path and d.same_drive(in_home, game.library, drives):
        return in_home
    return game.library / c.GENESIS_FOLDER / "Game"


def suggest_downloads(genesis_dir):
    """Next to Game and not inside it, because Jackify only continues an interrupted
    install without a warning when the install folder holds nothing but the modlist."""
    return Path(genesis_dir).parent / "Downloads"


def _writable(folder):
    return os.access(d.existing_parent(folder), os.W_OK | os.X_OK)


def check_drive(title, path, drives):
    drive = d.drive_of(path, drives)
    if not drive:
        return Check(title, WARN, f"Could not tell what kind of drive {path} is on. It has to be an internal SSD.")
    if drive.fstype in c.BAD_GAME_FILESYSTEMS:
        return Check(title, FAIL, f"{drive.name} at {drive.mount}. Proton does not work properly on {drive.fstype}. "
                                  "Use a drive formatted as ext4, btrfs or XFS.")
    if not drive.solid_state or drive.external:
        return Check(title, FAIL, f"{drive.name} at {drive.mount}. Genesis does not run from hard drives or "
                                  "external drives.")
    if not drive.nvme:
        return Check(title, WARN, f"{drive.name} at {drive.mount}. Genesis asks for an NVMe SSD, so loading may "
                                  "be slow.")
    return Check(title, OK, f"{drive.name} at {drive.mount}.")


def check_folder(genesis_dir, game, genesis, drives=None):
    path = Path(genesis_dir)
    if not path.is_absolute():
        return Check("Genesis folder", FAIL, "Pick a full path, starting with /.")
    if not _writable(path):
        return Check("Genesis folder", FAIL, f"You are not allowed to write in {d.existing_parent(path)}.")
    if "compatdata" in path.resolve().parts:
        return Check("Genesis folder", WARN,
                     f"{path} is inside a Proton prefix. Resetting that prefix or uninstalling Starfield deletes "
                     "Genesis too.")
    if not d.same_drive(path, game.folder, drives):
        return Check("Genesis folder", WARN, f"{path} is not on Starfield's drive. Genesis asks for both on the "
                                             "same one.")
    if genesis and len(str(path)) + _DRIVE_LETTER + 1 + genesis.longest_path > _WINDOWS_PATH_LIMIT:
        return Check("Genesis folder", WARN,
                     f"{path} is so long that some mod files go past the {_WINDOWS_PATH_LIMIT} characters Windows "
                     "programs allow. Use a shorter path.")
    return Check("Genesis folder", OK, f"{path}, on the same drive as Starfield.")


def check_space(genesis_dir, downloads_dir, genesis, swap_bytes_on=None, drives=None):
    """swap_bytes_on is (folder, bytes) for a swap file that is still to be made."""
    if not genesis:
        return Check("Free space", INFO, "Get the Genesis file to see how much it needs.")
    least, comfortable = {}, {}

    def add(path, low, high):
        mount = d.mount_of(path)
        least[mount] = least.get(mount, 0) + low
        comfortable[mount] = comfortable.get(mount, 0) + high

    have_downloads = _size_of_downloads(downloads_dir)
    downloads = max(0, genesis.download_bytes - have_downloads)
    add(downloads_dir, downloads, downloads)
    add(genesis_dir, genesis.install_bytes,
        genesis.install_bytes + genesis.work_bytes + c.INSTALL_MARGIN_BYTES)
    if swap_bytes_on:
        add(swap_bytes_on[0], swap_bytes_on[1], swap_bytes_on[1])
    status, lines = OK, []
    for mount, need in comfortable.items():
        free = d.free_bytes(mount)
        lines.append(f"{mount} has {gb(free)} free and needs about {gb(need)}")
        if free < least[mount]:
            status = FAIL
        elif free < need and status == OK:
            status = WARN
    return Check("Free space", status, ". ".join(lines) + ".")


def _size_of_downloads(folder):
    try:
        return sum(entry.stat().st_size for entry in Path(folder).iterdir() if entry.is_file())
    except OSError:
        return 0
