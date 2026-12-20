import importlib.util
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pbm = load_script("patch_bottom_menu", "patch_bottom_menu.py")


def make_string_pool(strings):
    offsets = []
    data = bytearray()
    for s in strings:
        offsets.append(len(data))
        enc = s.encode("utf-16le")
        data += struct.pack("<H", len(s)) + enc + b"\x00\x00"
    while len(data) % 4:
        data += b"\x00"
    header_size = 28
    string_start = header_size + 4 * len(strings)
    size = string_start + len(data)
    header = struct.pack("<HHI", 0x0001, header_size, size)
    header += struct.pack("<IIIII", len(strings), 0, 0, string_start, 0)
    offsets_raw = b"".join(struct.pack("<I", o) for o in offsets)
    return header + offsets_raw + bytes(data)


def make_element_chunk(attrs):
    # attrs: list of (name_idx, data, dtype)
    attr_size = 20
    attr_count = len(attrs)
    size = 16 + 20 + attr_count * attr_size
    node = struct.pack("<HHI", 0x0102, 16, size)
    node += struct.pack("<II", 0, 0xFFFFFFFF)
    ext = struct.pack("<II", 0xFFFFFFFF, 1)  # ns, name
    ext += struct.pack("<HHHHHH", 20, attr_size, attr_count, 0, 0, 0)
    body = b""
    for name_idx, data, dtype in attrs:
        body += struct.pack("<III", 0xFFFFFFFF, name_idx, 0xFFFFFFFF)
        body += struct.pack("<HBBI", 8, 0, dtype, data)
    return node + ext + body


def make_axml(attrs):
    pool = make_string_pool(["visibility", "button"])
    elem = make_element_chunk(attrs)
    total = 8 + len(pool) + len(elem)
    root = struct.pack("<HHI", 0x0003, 8, total)
    return root + pool + elem, len(root) + len(pool)


class PatchBottomMenuTest(unittest.TestCase):
    def test_flips_only_gone_visibility(self):
        attrs = [
            (0, 2, 0x10),  # visibility gone -> visible
            (1, 2, 0x10),  # other attribute -> untouched
            (0, 1, 0x10),  # visibility invisible -> untouched
            (0, 2, 0x03),  # non-int visibility -> untouched
        ]
        axml, elem_off = make_axml(attrs)
        patched, count, strings = pbm.patch_axml(axml)
        self.assertEqual(strings, ["visibility", "button"])
        self.assertEqual(count, 1)
        self.assertEqual(len(patched), len(axml))
        expected = bytearray(axml)
        struct.pack_into("<I", expected, elem_off + 16 + 20 + 0 * 20 + 16, 0)
        self.assertEqual(patched, bytes(expected))

    def test_patches_multiple_items(self):
        attrs = [(0, 2, 0x10), (0, 2, 0x10), (0, 0, 0x10)]
        axml, _ = make_axml(attrs)
        patched, count, _ = pbm.patch_axml(axml)
        self.assertEqual(count, 2)
        self.assertNotEqual(patched, axml)


if __name__ == "__main__":
    unittest.main()
