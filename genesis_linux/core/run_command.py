"""Runs a program on the system and hands back its output."""

import shutil
import subprocess

from genesis_linux.core.child_env import clean_env


class CommandError(Exception):
    """A program failed. The message is its own last words."""


def have(program):
    return shutil.which(program) is not None


def output_of(args, timeout=30):
    """The program's output, or None if it is missing or failed."""
    try:
        done = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout,
            env=clean_env(LC_ALL="C"), stdin=subprocess.DEVNULL, errors="replace",
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def run_logged(args, log, stdin_text=None):
    """Runs the program and passes each line it prints to log. Raises CommandError if it fails."""
    try:
        process = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
            stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL, env=clean_env(),
        )
    except OSError as error:
        raise CommandError(f"{args[0]} could not be started: {error.strerror}") from error
    if stdin_text is not None:
        try:
            process.stdin.write(stdin_text)
            process.stdin.close()
        except BrokenPipeError:
            pass  # it quit early, and its exit code below says why
    last = ""
    for line in process.stdout:
        line = line.rstrip()
        if line:
            last = line
            log(line)
    code = process.wait()
    if code != 0:
        raise CommandError(last or f"{args[0]} stopped with exit code {code}")
