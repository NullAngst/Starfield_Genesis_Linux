"""Remembers what was picked in the window, so an install can continue another day."""

import json
from dataclasses import asdict, dataclass

from genesis_linux.core.app_folders import config_dir


@dataclass
class Choices:
    library: str = ""          # Steam library that holds Starfield
    genesis_dir: str = ""      # the folder Jackify installs into
    downloads_dir: str = ""
    jackify: str = ""          # a Jackify the user already had
    preset: str = "medium"


def _file():
    return config_dir() / "choices.json"


def load():
    try:
        stored = json.loads(_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return Choices()
    if not isinstance(stored, dict):
        return Choices()
    known = {k: v for k, v in stored.items() if k in Choices.__dataclass_fields__ and isinstance(v, str)}
    return Choices(**known)


def save(choices):
    path = _file()
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".part")
    partial.write_text(json.dumps(asdict(choices), indent=2), encoding="utf-8")
    partial.replace(path)
