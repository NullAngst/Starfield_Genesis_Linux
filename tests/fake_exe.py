"""Builds the smallest Windows program that still has a version number in it."""

import struct


def _pad(data, to):
    return data + b"\0" * (-len(data) % to)


def build(version):
    a, b, c, d = (int(part) for part in version.split("."))
    fixed = struct.pack("<13I", 0xFEEF04BD, 0x10000, a << 16 | b, c << 16 | d, a << 16 | b, c << 16 | d,
                        0x3F, 0, 0x40004, 1, 0, 0, 0)
    key = _pad(struct.pack("<3H", 0, len(fixed), 0) + "VS_VERSION_INFO\0".encode("utf-16-le"), 4)
    info = bytearray(key + fixed)
    struct.pack_into("<H", info, 0, len(info))

    section_rva, section_file = 0x1000, 0x200
    # type 16 (version), id 1, language 1033, then the data itself
    tree = b""
    for name, offset in ((16, 0x80000018), (1, 0x80000030), (1033, 0x48)):
        tree += struct.pack("<IIHHHH", 0, 0, 0, 0, 0, 1) + struct.pack("<II", name, offset)
    tree += struct.pack("<IIII", section_rva + 0x58, len(info), 0, 0)
    section = _pad(tree + bytes(info), 0x200)

    header = struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, 0xF0, 0x22)
    optional = struct.pack("<HBBIIIIIQIIHHHHHHIIIIHHQQQQII", 0x20B, 0, 0, 0, len(section), 0, 0, 0x1000, 0x140000000,
                           0x1000, 0x200, 6, 0, 0, 0, 6, 0, 0, 0x2000, 0x200, 0, 2, 0, 0x100000, 0x1000, 0x100000,
                           0x1000, 0, 16)
    directories = [(0, 0)] * 16
    directories[2] = (section_rva, len(section))
    optional += b"".join(struct.pack("<II", *entry) for entry in directories)
    rsrc = struct.pack("<8sIIIIIIHHI", b".rsrc", len(section), section_rva, len(section), section_file, 0, 0, 0, 0,
                       0x40000040)
    dos = b"MZ" + b"\0" * 58 + struct.pack("<I", 0x40)
    return _pad(dos + b"PE\0\0" + header + optional + rsrc, 0x200) + section
