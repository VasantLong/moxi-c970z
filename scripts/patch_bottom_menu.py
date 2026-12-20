#!/usr/bin/env python3
"""Flip hidden bottom-menu items in res/layout/bottom_menu.xml to VISIBLE.

Binary XML keeps every chunk and offset unchanged: only the 4-byte typed
attribute data word changes from 2 (visibility=gone) to 0 (visible).
"""
import argparse
import struct
import sys
import zipfile

LAYOUT = "res/layout/bottom_menu.xml"
EXPECTED_PATCHES = 8


def parse_strings(b, off):
    """Parse a ResStringPool chunk at byte offset off (UTF-8 or UTF-16)."""
    typ, hs, sz = struct.unpack_from("<HHI", b, off)
    if typ != 0x0001:
        raise ValueError(f"expected string pool at {off}, got chunk type {typ:#x}")
    count, style_count, flags, str_start, style_start = struct.unpack_from("<IIIII", b, off + 8)
    offs = struct.unpack_from(f"<{count}I", b, off + 28)
    out = []
    for o in offs:
        p = off + str_start + o
        if flags & 0x100:  # UTF-8: utf16 length then utf8 byte length
            ln = b[p]
            p += 1
            if ln & 0x80:
                ln = ((ln & 0x7F) << 8) | b[p]
                p += 1
            bln = b[p]
            p += 1
            if bln & 0x80:
                bln = ((bln & 0x7F) << 8) | b[p]
                p += 1
            s = b[p : p + bln].decode("utf-8", "replace")
        else:
            ln = struct.unpack_from("<H", b, p)[0]
            p += 2
            if ln & 0x8000:
                ln = ((ln & 0x7FFF) << 16) | struct.unpack_from("<H", b, p)[0]
                p += 2
            s = b[p : p + ln * 2].decode("utf-16le", "replace")
        out.append(s)
    return out


def patch_axml(b):
    """Return (patched_bytes, patched_count, strings) for binary XML bytes."""
    b = bytearray(b)
    typ, hs, sz = struct.unpack_from("<HHI", b, 0)
    if typ != 0x0003:
        raise ValueError(f"not binary XML: root type {typ:#x}")
    pos = hs
    strings = None
    patched = 0
    while pos + 8 <= len(b):
        ctyp, chs, csz = struct.unpack_from("<HHI", b, pos)
        if csz < 8:
            raise ValueError(f"invalid chunk size {csz} at {pos}")
        if ctyp == 0x0001:
            strings = parse_strings(b, pos)
        elif ctyp == 0x0102:
            if strings is None:
                raise ValueError("element chunk encountered before string pool")
            ns_idx, name_idx = struct.unpack_from("<II", b, pos + 16)
            attr_start, attr_size, attr_count = struct.unpack_from("<HHH", b, pos + 24)
            attr_off = pos + 16 + attr_start
            for i in range(attr_count):
                a = attr_off + i * attr_size
                ans, aname, raw = struct.unpack_from("<III", b, a)
                vsize, res0, dtype, data = struct.unpack_from("<HBBI", b, a + 12)
                if aname < len(strings) and strings[aname] == "visibility":
                    if data == 2 and dtype == 0x10:
                        struct.pack_into("<I", b, a + 16, 0)
                        patched += 1
        pos += csz
    return bytes(b), patched, strings


def patch_apk_layout(base_apk, layout=LAYOUT):
    with zipfile.ZipFile(base_apk) as z:
        try:
            orig = z.read(layout)
        except KeyError as exc:
            raise SystemExit(f"error: {layout} missing from {base_apk}") from exc
    patched, n, strings = patch_axml(orig)
    if n != EXPECTED_PATCHES:
        raise ValueError(f"expected {EXPECTED_PATCHES} gone visibility attributes, patched {n}")
    if len(patched) != len(orig):
        raise ValueError("patched layout length changed")
    return orig, patched, n, strings


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base_apk")
    ap.add_argument("output_xml")
    ap.add_argument("--layout", default=LAYOUT)
    args = ap.parse_args(argv)
    orig, patched, n, strings = patch_apk_layout(args.base_apk, args.layout)
    with open(args.output_xml, "wb") as f:
        f.write(patched)
    print(f"patched {n} visibility attributes in {args.layout} ({len(orig)} bytes unchanged)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
