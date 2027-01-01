"""One line of a report: what was checked, how it went, and what to do about it."""

from dataclasses import dataclass

OK = "ok"
WARN = "warn"     # works, or may work, but should be looked at
FAIL = "fail"     # the install will not work until this is fixed
INFO = "info"


@dataclass
class Check:
    title: str
    status: str
    detail: str
    fix: str = ""        # name of a fix the window knows how to run
    fix_label: str = ""
    command: str = ""    # what to run by hand instead
    link: str = ""


def blocked(checks):
    return any(c.status == FAIL for c in checks)
