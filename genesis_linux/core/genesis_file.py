"""Downloads the Genesis .wabbajack file and reads what it needs from it.

The file lists every download, every installed file and the Starfield version it was built for.
Reading those from the file keeps the numbers right after each Genesis update.
"""

import json
import zipfile
from dataclasses import dataclass
from pathlib import Path

from genesis_linux.constants import GENESIS_FILE_NAME, GENESIS_FILE_URL, GENESIS_NAME
from genesis_linux.core.app_folders import data_dir
from genesis_linux.core.https_fetch import download


class NotGenesis(Exception):
    """The file is damaged, or belongs to another modlist."""


@dataclass(frozen=True)
class GenesisFile:
    path: Path
    version: str
    starfield_version: str
    game_files: tuple          # (path inside the Starfield folder, size) of files it reads
    download_bytes: int
    download_count: int
    install_bytes: int
    work_bytes: int            # loose files that get packed into archives, then deleted
    longest_path: int


def saved_path():
    return data_dir() / GENESIS_FILE_NAME


def fetch(progress=None, cancelled=None):
    return read(download(GENESIS_FILE_URL, saved_path(), progress, cancelled))


def read_saved():
    """What the last download holds, or None if there is no usable one."""
    try:
        return read(saved_path())
    except (NotGenesis, OSError):
        return None


def read(path):
    path = Path(path)
    try:
        with zipfile.ZipFile(path) as archive, archive.open("modlist") as handle:
            modlist = json.load(handle)
    except (zipfile.BadZipFile, KeyError, ValueError) as error:
        raise NotGenesis(f"{path.name} is not a working .wabbajack file") from error
    if modlist.get("Name") != GENESIS_NAME or modlist.get("GameType") != "Starfield":
        raise NotGenesis(f"{path.name} is for {modlist.get('Name') or 'another modlist'}, not {GENESIS_NAME}")

    downloads, game_files, game_version = [], [], ""
    for archive in modlist.get("Archives", []):
        state = archive.get("State", {})
        if "GameFileSource" in state.get("$type", ""):
            game_files.append((state.get("GameFile", "").replace("\\", "/"), archive.get("Size", 0)))
            game_version = state.get("GameVersion") or game_version
        else:
            downloads.append(archive.get("Size", 0))
    directives = modlist.get("Directives", [])
    return GenesisFile(
        path=path,
        version=str(modlist.get("Version", "")),
        starfield_version=game_version,
        game_files=tuple(game_files),
        download_bytes=sum(downloads),
        download_count=len(downloads),
        install_bytes=sum(d.get("Size", 0) for d in directives),
        work_bytes=sum(d.get("Size", 0) for d in directives if d.get("To", "").startswith("TEMP_BSA_FILES")),
        longest_path=max((len(d.get("To", "")) for d in directives), default=0),
    )
