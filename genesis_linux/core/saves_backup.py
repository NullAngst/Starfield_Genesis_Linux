"""Copies the Genesis saves out of the Proton prefix.

They only exist inside the prefix of the Genesis shortcut. Removing Genesis from Jackify's list
deletes that prefix by default, and the saves with it.
"""

import shutil
from datetime import datetime
from pathlib import Path

SAVES = "Saves"


def count(documents):
    try:
        return sum(1 for entry in (Path(documents) / SAVES).iterdir() if entry.suffix.lower() == ".sfs")
    except OSError:
        return 0


def default_folder():
    return Path.home() / "Starfield_Genesis_Saves"


def copy(documents, folder=None, now=None):
    """Copies the saves into a new dated folder and returns it."""
    stamp = (now or datetime.now()).strftime("%Y.%m.%d_%H.%M.%S")
    target = Path(folder or default_folder()) / stamp
    shutil.copytree(Path(documents) / SAVES, target)
    return target
