"""Reads the swap that is there, and works out where a swap file for Genesis can go."""

from dataclasses import dataclass
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core import drives as d
from genesis_linux.core.check import OK, WARN, Check

HELPER = "swap_helper.sh"
GIB = 1024**3
# Drives under these are mounted by the desktop after login, so swap cannot start at boot
_DESKTOP_MOUNTS = ("/run/media/", "/media/")


@dataclass(frozen=True)
class SwapSpot:
    """A drive the swap file could go on, and why not if it cannot."""
    drive: d.Drive
    mount: str
    free: int
    problem: str = ""
    keeps: bool = True      # False if the drive is only mounted after login

    @property
    def file(self):
        return Path(self.mount) / c.SWAP_FOLDER / c.SWAP_FILE


def _unescape(field):
    return field.replace("\\040", " ").replace("\\011", "\t").replace("\\134", "\\")


def active(text=None):
    """{path: bytes} of swap on a drive. zram lives in memory, so it does not count."""
    if text is None:
        text = Path("/proc/swaps").read_text(encoding="utf-8")
    found = {}
    for line in text.splitlines()[1:]:
        fields = line.split()
        if len(fields) >= 3 and "zram" not in fields[0]:
            found[_unescape(fields[0])] = int(fields[2]) * 1024
    return found


def suggested_gib(text=None):
    """What is missing to reach the size Genesis asks for."""
    have = sum(active(text).values())
    return max(0, -((have - c.SWAP_TARGET_GIB * GIB) // GIB))


def check(text=None):
    total = sum(active(text).values())
    shown = f"{total / GIB:.0f} GiB of swap is on."
    if suggested_gib(text) == 0:
        return Check("Swap", OK, shown)
    return Check("Swap", WARN, f"{shown} Genesis asks for an {c.SWAP_TARGET_GIB} GB page file, and swap is "
                               "what Linux has for that.")


def _fstab_mounts(text):
    lines = (line.split() for line in text.splitlines() if not line.lstrip().startswith("#"))
    return {_unescape(fields[1]) for fields in lines if len(fields) >= 2}


def _best_mount(drive):
    """One filesystem can be mounted in several places, like btrfs subvolumes.

    On btrfs the root folder is often a snapshot that gets replaced on a rollback, and a swap
    file in it would go missing, so /home and /var come first there.
    """
    if drive.fstype == "btrfs":
        for mount in ("/home", "/var"):
            if mount in drive.mounts:
                return mount
    return drive.mount


def _problem(drive, mount):
    if drive.fstype not in c.SWAP_FILESYSTEMS:
        return f"{drive.fstype or 'unknown filesystem'}, and a swap file needs ext4, XFS or btrfs"
    if drive.external:
        return "external drive"
    if not drive.solid_state:
        return "hard drive, which is far too slow for this"
    if d.free_bytes(mount) < 2 * GIB:
        return "full"
    return ""


def spots(drives=None, fstab=None):
    """Every drive worth showing, the usable ones first."""
    drives = d.list_drives() if drives is None else drives
    if fstab is None:
        try:
            fstab = Path("/etc/fstab").read_text(encoding="utf-8", errors="replace")
        except OSError:
            fstab = ""
    listed = _fstab_mounts(fstab)
    found = []
    for drive in drives:
        if all(m.startswith(("/boot", "/efi", "/snap/", "/nix/store")) for m in drive.mounts):
            continue
        if drive.fstype in ("squashfs", "iso9660", "erofs"):
            continue
        mount = _best_mount(drive)
        found.append(SwapSpot(
            drive=drive, mount=mount, free=d.free_bytes(mount), problem=_problem(drive, mount),
            keeps=mount in listed or not mount.startswith(_DESKTOP_MOUNTS),
        ))
    return sorted(found, key=lambda spot: bool(spot.problem))


def our_file(text=None):
    """The mount that holds a swap file made by this app, or None."""
    ending = f"/{c.SWAP_FOLDER}/{c.SWAP_FILE}"
    for path in active(text):
        if path.endswith(ending):
            return path[:-len(ending)] or "/"
    return None


def create_args(spot, gib):
    return ["create", spot.mount, str(gib * 1024), "keep" if spot.keeps else "once"]


def remove_args(mount):
    return ["remove", mount]
