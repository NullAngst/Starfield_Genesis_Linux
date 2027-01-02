"""Lists the drives in the system with lsblk, and works out which one a folder is on."""

import json
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from genesis_linux.core.run_command import output_of

_COLUMNS = "NAME,PATH,TYPE,ROTA,TRAN,RM,HOTPLUG,MODEL,FSTYPE,LABEL,MOUNTPOINTS"
_COLUMNS_OLD = _COLUMNS.replace("MOUNTPOINTS", "MOUNTPOINT")   # util-linux before 2.37


@dataclass(frozen=True)
class Drive:
    """One mounted filesystem, and the physical drive under it."""
    device: str
    mounts: tuple
    fstype: str
    label: str
    model: str
    solid_state: bool
    nvme: bool
    external: bool

    @property
    def mount(self):
        return self.mounts[0]

    @property
    def name(self):
        kind = "NVMe SSD" if self.nvme else "SSD" if self.solid_state else "hard drive"
        where = "external" if self.external else "internal"
        return f"{self.label or self.model or self.device} ({where} {kind}, {self.fstype})"


def _true(value):
    return value in (True, 1, "1", "true")


def _mounts(node):
    listed = node.get("mountpoints")
    if listed is None:
        listed = [node.get("mountpoint")]
    return [m for m in listed if m and m.startswith("/")]


def mounted_types(text=None):
    """{mount: filesystem} from the kernel, for systems where lsblk cannot read the filesystem."""
    if text is None:
        text = Path("/proc/self/mounts").read_text(encoding="utf-8", errors="replace")
    fields = (line.split() for line in text.splitlines())
    return {f[1].replace("\\040", " "): f[2] for f in fields if len(f) >= 3}


def parse_lsblk(text, types=None):
    """Turns lsblk's JSON into one Drive per mounted filesystem."""
    found = {}

    def walk(node, disk):
        if node.get("type") in ("disk", "loop") or disk is None:
            disk = node
        mounts = _mounts(node)
        if mounts:
            device = node.get("path") or f"/dev/{node.get('name')}"
            entry = found.setdefault(device, {"node": node, "disks": {}, "mounts": []})
            entry["disks"][disk.get("name")] = disk
            for mount in mounts:
                if mount not in entry["mounts"]:
                    entry["mounts"].append(mount)
        for child in node.get("children") or []:
            walk(child, disk)

    for top in json.loads(text).get("blockdevices", []):
        walk(top, None)

    drives = []
    for device, entry in found.items():
        disks = list(entry["disks"].values())   # several for RAID and LVM
        fstype = entry["node"].get("fstype") or (types or {}).get(entry["mounts"][0]) or ""
        transports = {(d.get("tran") or "").lower() for d in disks}
        drives.append(Drive(
            device=device,
            mounts=tuple(sorted(entry["mounts"], key=lambda m: (len(m), m))),
            fstype=fstype.lower(),
            label=entry["node"].get("label") or "",
            model=(disks[0].get("model") or "").strip(),
            solid_state=not any(_true(d.get("rota")) for d in disks),
            nvme=transports == {"nvme"},
            external="usb" in transports or any(_true(d.get("rm")) or _true(d.get("hotplug")) for d in disks),
        ))
    return sorted(drives, key=lambda d: d.mount)


def list_drives():
    for columns in (_COLUMNS, _COLUMNS_OLD):
        text = output_of(["lsblk", "--json", "-o", columns])
        if text:
            try:
                return parse_lsblk(text, mounted_types())
            except ValueError:
                continue
    return []


def existing_parent(path):
    """The folder itself, or the nearest one above it that exists already."""
    path = Path(path)
    while not path.exists() and path != path.parent:
        path = path.parent
    return path


def mount_of(path):
    """The folder the filesystem under this path is mounted on."""
    path = existing_parent(path).resolve()
    while not os.path.ismount(path) and path != path.parent:
        path = path.parent
    return str(path)


def drive_of(path, drives=None):
    """The Drive a folder is on, or None if lsblk does not know (network mounts, ZFS)."""
    drives = list_drives() if drives is None else drives
    mount = mount_of(path)
    return next((d for d in drives if mount in d.mounts), None)


def same_drive(first, second, drives=None):
    drives = list_drives() if drives is None else drives
    a, b = drive_of(first, drives), drive_of(second, drives)
    if a and b:
        return a.device == b.device
    return mount_of(first) == mount_of(second)


def free_bytes(path):
    return shutil.disk_usage(existing_parent(path)).free
