"""Deletes Starfield's shader cache, so shaders get rebuilt with the new mods and settings."""

from pathlib import Path

from genesis_linux.constants import SHADER_CACHE


def clear(appdata):
    """True if there was one. The game makes a new one on its next start."""
    cache = Path(appdata) / SHADER_CACHE
    if not cache.is_file():
        return False
    cache.unlink()
    return True
