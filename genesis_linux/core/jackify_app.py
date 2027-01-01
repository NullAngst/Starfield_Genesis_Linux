"""Gets Jackify from its GitHub releases, checks its SHA-256 sum and opens it."""

import hashlib
import os
import subprocess
from pathlib import Path

from genesis_linux import constants as c
from genesis_linux.core.app_folders import data_dir
from genesis_linux.core.child_env import clean_env
from genesis_linux.core.https_fetch import FetchError, download, read_text
from genesis_linux.core.run_command import have

_MAGIC_ELF = b"\x7fELF"


def managed_path():
    """The copy this app downloads. Jackify updates itself in place, so it stays writable."""
    return data_dir() / c.JACKIFY_FILE


def usable(path):
    try:
        with open(path, "rb") as handle:
            return handle.read(4) == _MAGIC_ELF
    except OSError:
        return False


def sum_from(text):
    """The SHA-256 of the AppImage from a SHA256SUMS file."""
    for line in text.splitlines():
        fields = line.split()
        if len(fields) == 2 and fields[1].lstrip("*") == c.JACKIFY_FILE and len(fields[0]) == 64:
            return fields[0].lower()
    raise FetchError(f"Jackify's {c.JACKIFY_SUMS} file has no line for {c.JACKIFY_FILE}")


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def latest_sum():
    return sum_from(read_text(c.JACKIFY_LATEST + c.JACKIFY_SUMS))


def fetch(progress=None, cancelled=None):
    """Downloads the newest Jackify, unless the copy that is here already is the newest."""
    wanted = latest_sum()
    target = managed_path()
    if usable(target) and sha256(target) == wanted:
        return target
    fresh = target.with_name(target.name + ".new")
    try:
        download(c.JACKIFY_LATEST + c.JACKIFY_FILE, fresh, progress, cancelled)
        if sha256(fresh) != wanted:
            raise FetchError("the Jackify download does not match its published SHA-256 sum, so it was deleted")
        fresh.chmod(0o755)
        fresh.replace(target)
    finally:
        fresh.unlink(missing_ok=True)
    return target


def fuse_ready():
    """Jackify's AppImage brings its own FUSE library, and only needs this small program."""
    return have("fusermount3") or have("fusermount")


def start(path):
    """Opens Jackify's window and leaves it running after this app closes."""
    path = Path(path)
    if not os.access(path, os.X_OK):
        path.chmod(path.stat().st_mode | 0o111)
    extra = {} if fuse_ready() else {"APPIMAGE_EXTRACT_AND_RUN": "1"}
    return subprocess.Popen(
        [str(path)], env=clean_env(**extra), start_new_session=True, cwd=Path.home(),
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
