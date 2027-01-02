"""Tells if Starfield or Mod Organizer 2 is open, since both write to the files this app changes."""

from pathlib import Path

_PROGRAMS = ("starfield.exe", "sfse_loader.exe", "modorganizer.exe")


def running(proc="/proc"):
    """The name of one that is open, or an empty string."""
    for entry in Path(proc).iterdir():
        if not entry.name.isdigit():
            continue
        try:
            arguments = (entry / "cmdline").read_bytes().split(b"\0")
        except OSError:
            continue   # it ended, or it belongs to someone else
        program = arguments[0].decode("utf-8", "replace").replace("\\", "/").rsplit("/", 1)[-1].lower()
        if program in _PROGRAMS:
            return program
    return ""
