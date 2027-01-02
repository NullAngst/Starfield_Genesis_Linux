"""Keeps a copy of the Starfield folder, so a game update that breaks Genesis can be undone."""

from pathlib import Path

from genesis_linux.core import drives as d
from genesis_linux.core.run_command import run_logged

# These can share the copied data, so a copy on the same drive takes no space until a file changes
_SHARED_COPIES = ("btrfs", "xfs")


class NoRoom(Exception):
    """The copy would not fit."""


def target_for(game, version, parent=None):
    return Path(parent or game.library) / f"Starfield_{version or 'backup'}_backup"


def shares_data(game, target, drives=None):
    drive = d.drive_of(target, drives)
    return bool(drive) and drive.fstype in _SHARED_COPIES and d.same_drive(game.folder, target, drives)


def copy(game, target, log):
    target = Path(target)
    if target.exists():
        raise NoRoom(f"{target} already exists. Rename or delete it first.")
    free = d.free_bytes(target)
    if not shares_data(game, target) and free < game.size_on_disk:
        raise NoRoom(f"The copy needs {game.size_on_disk / 1000**3:.0f} GB and {d.mount_of(target)} has "
                     f"{free / 1000**3:.0f} GB free.")
    partial = target.with_name(target.name + ".part")
    log(f"Copying {game.folder} to {target}. This can take a while.")
    # cp and not shutil, since cp can share data between files on btrfs and XFS
    run_logged(["cp", "-a", "--reflink=auto", "--", str(game.folder), str(partial)], log)
    partial.rename(target)
    return target
