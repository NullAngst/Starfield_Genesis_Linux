"""Runs one of the scripts in genesis_linux/data as root, after the system's password prompt.

The script goes in through stdin. Root cannot read files inside a running AppImage, and a copy
on disk could be changed between the prompt and the start.
"""

import shlex
import shutil
from importlib import resources

from genesis_linux.core.app_folders import data_dir
from genesis_linux.core.run_command import CommandError, have, run_logged


def _script(name):
    return resources.files("genesis_linux").joinpath("data", name).read_text(encoding="utf-8")


def available():
    return have("pkexec") and have("bash")


def run(name, args, log):
    if not available():
        raise CommandError("pkexec is missing, so this has to be run by hand in a terminal")
    command = ["pkexec", shutil.which("bash"), "-s", "--", *args]
    try:
        run_logged(command, log, stdin_text=_script(name))
    except CommandError as error:
        if "dismissed" in str(error).lower() or "not authorized" in str(error).lower():
            raise CommandError("the password prompt was closed, so nothing was changed") from error
        raise


def save_for_terminal(name):
    """Puts the script where sudo can read it, for people who would rather use a terminal."""
    path = data_dir() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_script(name), encoding="utf-8")


def command_line(name, args):
    """The command that runs the saved script."""
    return "sudo bash " + shlex.join([str(data_dir() / name), *args])
