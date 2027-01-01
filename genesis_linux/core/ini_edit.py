"""Changes values in a Bethesda INI file and leaves every other line as it was.

Python's configparser would drop comments and refuse the repeated keys these files have.
"""


def _section_of(line):
    line = line.strip().lstrip("\ufeff")
    return line[1:-1].strip() if line.startswith("[") and line.endswith("]") else None


def _key_of(line):
    line = line.strip()
    if "=" not in line or line.startswith((";", "#")):
        return None
    return line.split("=", 1)[0].strip()


def apply(text, targets):
    """Returns text with targets ({section: {key: value}}) set."""
    newline = "\r\n" if "\r\n" in text else "\n"
    left = {section.lower(): dict(keys) for section, keys in targets.items()}
    names = {section.lower(): section for section in targets}
    out, current = [], ""

    def finish(section):
        """Adds the keys a section did not have yet, above the blank lines that end it."""
        missing = left.pop(section, {})
        blanks = 0
        while out and not out[-1].strip():
            out.pop()
            blanks += 1
        out.extend(f"{key}={value}" for key, value in missing.items())
        out.extend([""] * blanks)

    for line in text.splitlines():
        section = _section_of(line)
        if section is not None:
            finish(current)
            current = section.lower()
            out.append(line)
            continue
        key = _key_of(line)
        wanted = {k.lower(): k for k in targets.get(names.get(current, ""), {})}
        if key is not None and key.lower() in wanted:
            name = wanted[key.lower()]
            out.append(f"{key}={targets[names[current]][name]}")
            left.get(current, {}).pop(name, None)
        else:
            out.append(line)
    finish(current)
    for section, keys in left.items():
        if keys:
            if out and out[-1].strip():
                out.append("")
            out.append(f"[{names[section]}]")
            out.extend(f"{key}={value}" for key, value in keys.items())
    return newline.join(out).rstrip("\r\n") + newline


def read(text):
    """{section: {key: value}}, all names in lower case. The last of a repeated key wins."""
    found, current = {}, ""
    for line in text.splitlines():
        section = _section_of(line)
        if section is not None:
            current = section.lower()
            continue
        key = _key_of(line)
        if key is not None:
            found.setdefault(current, {})[key.lower()] = line.split("=", 1)[1].strip()
    return found


def unmatched(text, targets):
    """The targets that are not in the file, as "section/key"."""
    have = read(text)
    return [
        f"{section}/{key}" for section, keys in targets.items() for key, value in keys.items()
        if have.get(section.lower(), {}).get(key.lower()) != value
    ]
