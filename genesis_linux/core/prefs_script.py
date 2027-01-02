"""Reads Genesis's default settings out of the PowerShell script it ships.

On Windows that script writes the settings into StarfieldPrefs.ini. Reading its table does the
same without PowerShell, and picks up any setting Genesis changes in an update.
"""

import re

_SECTION = re.compile(r'^\s*"([^"]+)"\s*=\s*@\{\s*$')
_VALUE = re.compile(r'^\s*"([^"]+)"\s*=\s*"([^"]*)"\s*;?\s*$')


class ScriptChanged(Exception):
    """The script no longer has the table this app knows how to read."""


def parse(text):
    """The $targets table as {section: {key: value}}."""
    start = re.search(r"^\s*\$targets\s*=\s*@\{\s*$", text, re.MULTILINE)
    if not start:
        raise ScriptChanged("there is no $targets table in it")
    targets, section = {}, None
    for line in text[start.end():].splitlines():
        line = line.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        opening, value = _SECTION.match(line), _VALUE.match(line)
        if section is None and opening:
            section = opening.group(1)
            targets[section] = {}
        elif section is not None and value:
            targets[section][value.group(1)] = value.group(2)
        elif line.strip() in ("}", "};"):
            if section is None:
                break
            section = None
        else:
            raise ScriptChanged(f"this line is not a plain setting: {line.strip()}")
    if not any(targets.values()):
        raise ScriptChanged("its $targets table is empty")
    return targets
