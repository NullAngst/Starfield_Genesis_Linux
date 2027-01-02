"""Where this app keeps its own files, following the XDG folders."""

import os
from pathlib import Path

from genesis_linux.constants import APP_ID


def _xdg(variable, fallback):
    value = os.environ.get(variable, "")
    base = Path(value) if os.path.isabs(value) else Path.home() / fallback
    return base / APP_ID


def data_dir():
    """Jackify and the Genesis file go here, since both are kept between runs."""
    return _xdg("XDG_DATA_HOME", ".local/share")


def config_dir():
    return _xdg("XDG_CONFIG_HOME", ".config")
