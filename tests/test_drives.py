import json

import pytest

from genesis_linux.core import drives, install_location, swap
from genesis_linux.core.check import FAIL, OK, WARN

LSBLK = json.dumps({"blockdevices": [
    {"name": "nvme0n1", "path": "/dev/nvme0n1", "type": "disk", "rota": False, "tran": "nvme", "rm": False,
     "hotplug": False, "model": "Main SSD", "fstype": None, "label": None, "mountpoints": [None], "children": [
         {"name": "nvme0n1p1", "path": "/dev/nvme0n1p1", "type": "part", "fstype": "vfat",
          "mountpoints": ["/boot/efi"]},
         {"name": "nvme0n1p2", "path": "/dev/nvme0n1p2", "type": "part", "fstype": "crypto_LUKS", "mountpoints": [None],
          "children": [{"name": "root", "path": "/dev/mapper/root", "type": "crypt", "fstype": "btrfs",
                        "mountpoints": ["/var", "/home", "/"]}]}]},
    {"name": "nvme1n1", "path": "/dev/nvme1n1", "type": "disk", "rota": False, "tran": "nvme", "rm": False,
     "hotplug": False, "model": "Second SSD", "mountpoints": [None], "children": [
         {"name": "nvme1n1p1", "path": "/dev/nvme1n1p1", "type": "part", "fstype": "ext4", "label": "Games",
          "mountpoints": ["/mnt/Game SSD"]}]},
    {"name": "sda", "path": "/dev/sda", "type": "disk", "rota": True, "tran": "sata", "rm": False, "hotplug": False,
     "model": "Spinning", "mountpoints": [None], "children": [
         {"name": "sda1", "path": "/dev/sda1", "type": "part", "fstype": "ext4", "mountpoints": ["/mnt/hdd"]}]},
    {"name": "sdb", "path": "/dev/sdb", "type": "disk", "rota": False, "tran": "usb", "rm": False, "hotplug": True,
     "model": "Portable", "fstype": "ext4", "mountpoints": ["/run/media/me/usb"]},
    {"name": "sdc", "path": "/dev/sdc", "type": "disk", "rota": False, "tran": "sata", "rm": False, "hotplug": False,
     "model": "Windows", "fstype": "ntfs", "mountpoints": ["/mnt/windows"]},
    {"name": "sdd", "path": "/dev/sdd", "type": "disk", "rota": False, "tran": "sata", "rm": False, "hotplug": False,
     "model": "Loose", "fstype": "xfs", "mountpoints": ["/run/media/me/loose"]},
]})


@pytest.fixture
def listed(monkeypatch):
    monkeypatch.setattr(drives, "free_bytes", lambda path: 500 * 1000**3)
    monkeypatch.setattr(drives, "mount_of", lambda path: max(
        (m for d in drives.parse_lsblk(LSBLK) for m in d.mounts if str(path).startswith(m)), key=len))
    return {d.mount: d for d in drives.parse_lsblk(LSBLK)}


def test_kinds_of_drives(listed):
    assert listed["/"].nvme and listed["/"].fstype == "btrfs" and not listed["/"].external
    assert listed["/mnt/Game SSD"].name == "Games (internal NVMe SSD, ext4)"
    assert not listed["/mnt/hdd"].solid_state
    assert listed["/run/media/me/usb"].external


def test_older_lsblk_and_no_udev():
    text = json.dumps({"blockdevices": [{"name": "vda", "path": "/dev/vda", "type": "disk", "rota": "0", "rm": "0",
                                         "hotplug": "0", "tran": None, "fstype": None, "mountpoint": "/"}]})
    drive = drives.parse_lsblk(text, {"/": "ext4"})[0]
    assert (drive.mount, drive.fstype, drive.solid_state, drive.external) == ("/", "ext4", True, False)


def test_mount_types_with_spaces():
    assert drives.mounted_types("/dev/a /mnt/Game\\040SSD ext4 rw 0 0\n") == {"/mnt/Game SSD": "ext4"}


@pytest.mark.parametrize("mount, status", [
    ("/", OK), ("/mnt/Game SSD", OK), ("/mnt/hdd", FAIL), ("/run/media/me/usb", FAIL), ("/mnt/windows", FAIL),
    ("/run/media/me/loose", WARN),
])
def test_where_starfield_may_be(listed, mount, status):
    assert install_location.check_drive("Drive", mount, list(listed.values())).status == status


def test_swap_spots(listed):
    fstab = "/dev/x / btrfs defaults 0 0\nLABEL=Games /mnt/Game\\040SSD ext4 defaults 0 2\n"
    spots = {s.drive.device: s for s in swap.spots(list(listed.values()), fstab)}
    usable = {s.mount for s in spots.values() if not s.problem}
    # btrfs: not in the root folder, which a rollback replaces
    assert usable == {"/home", "/mnt/Game SSD", "/run/media/me/loose"}
    assert spots["/dev/nvme1n1p1"].keeps
    assert not spots["/dev/sdd"].keeps, "a drive mounted after login cannot have swap at boot"
    assert str(spots["/dev/nvme1n1p1"].file) == "/mnt/Game SSD/genesis_swap/swapfile"
    assert swap.create_args(spots["/dev/nvme1n1p1"], 80) == ["create", "/mnt/Game SSD", "81920", "keep"]
    assert swap.create_args(spots["/dev/sdd"], 80)[-1] == "once"
    assert "/boot/efi" not in {s.mount for s in spots.values()}


def test_swap_that_is_already_there_counts():
    header = "Filename\tType\tSize\tUsed\tPriority\n"
    assert swap.suggested_gib(header) == 80
    swaps = header + "/dev/zram0 partition 33554428 0 100\n/swap.img file 8388604 0 -2\n"
    assert swap.active(swaps) == {"/swap.img": 8388604 * 1024}
    assert swap.suggested_gib(swaps) == 73
    assert swap.check(swaps).status == WARN
    ours = header + "/mnt/Game\\040SSD/genesis_swap/swapfile file 83886076 0 -2\n"
    assert swap.our_file(ours) == "/mnt/Game SSD"
    assert swap.our_file(header + "/genesis_swap/swapfile file 83886076 0 -2\n") == "/"
