import importlib.util
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bpa = load_script("build_patched_apk", "build_patched_apk.py")


def make_base_zip(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("AndroidManifest.xml", b"<manifest/>")
        z.writestr("classes.dex", b"dex-original")
        z.writestr("res/layout/bottom_menu.xml", b"xml-original")
        z.writestr("resources.arsc", b"ARSC", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/MANIFEST.MF", b"Manifest-Version: 1.0\n")


class BuildPatchedApkTest(unittest.TestCase):
    def _build(self, base, dex_bytes, xml_bytes, out):
        dex = base.parent / "patched-classes.dex"
        xml = base.parent / "bottom_menu_patched.xml"
        dex.write_bytes(dex_bytes)
        xml.write_bytes(xml_bytes)
        return bpa.build_patched_apk(base, dex, xml, out)

    def test_duplicate_entry_layout_and_alignment(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            base = td / "base.apk"
            out = td / "out.apk"
            make_base_zip(base)
            with zipfile.ZipFile(base) as z:
                base_count = len(z.infolist())
            stats = self._build(base, b"dex-patched", b"xml-patched!", out)
            self.assertEqual(stats["entries"], base_count + 2)
            with zipfile.ZipFile(out) as z, open(out, "rb") as raw:
                infos = z.infolist()
                names = [i.filename for i in infos]
                self.assertEqual(names[:2], ["classes.dex", "res/layout/bottom_menu.xml"])
                self.assertEqual(names.count("classes.dex"), 2)
                self.assertEqual(names.count("res/layout/bottom_menu.xml"), 2)
                self.assertEqual(z.open(infos[0]).read(), b"dex-patched")
                self.assertEqual(z.open(infos[1]).read(), b"xml-patched!")
                dex_entries = [i for i in infos if i.filename == "classes.dex"]
                xml_entries = [i for i in infos if i.filename == "res/layout/bottom_menu.xml"]
                self.assertEqual(z.open(dex_entries[-1]).read(), b"dex-original")
                self.assertEqual(z.open(xml_entries[-1]).read(), b"xml-original")
                self.assertEqual(z.read("AndroidManifest.xml"), b"<manifest/>")
                self.assertIn("META-INF/MANIFEST.MF", names)
                for info in infos:
                    if info.compress_type == zipfile.ZIP_STORED:
                        raw.seek(info.header_offset + 26)
                        ln, el = struct.unpack("<HH", raw.read(4))
                        off = info.header_offset + 30 + ln + el
                        self.assertEqual(off % 4, 0, info.filename)
                arsc = next(i for i in infos if i.filename == "resources.arsc")
                self.assertEqual(arsc.compress_type, zipfile.ZIP_STORED)
                self.assertEqual(z.open(arsc).read(), b"ARSC")

    def test_rejects_identical_dex(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            base = td / "base.apk"
            make_base_zip(base)
            with self.assertRaisesRegex(ValueError, "identical"):
                self._build(base, b"dex-original", b"xml-patched!", td / "out.apk")

    def test_rejects_identical_xml(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            base = td / "base.apk"
            make_base_zip(base)
            with self.assertRaisesRegex(ValueError, "identical"):
                self._build(base, b"dex-patched", b"xml-original", td / "out.apk")

    def test_rejects_changed_xml_length(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            base = td / "base.apk"
            make_base_zip(base)
            with self.assertRaisesRegex(ValueError, "length"):
                self._build(base, b"dex-patched", b"xml-different-length", td / "out.apk")

    def test_rejects_missing_entry(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            base = td / "base.apk"
            with zipfile.ZipFile(base, "w") as z:
                z.writestr("AndroidManifest.xml", b"<manifest/>")
            with self.assertRaisesRegex(ValueError, "missing classes.dex"):
                self._build(base, b"dex-patched", b"xml-patched!", td / "out.apk")


if __name__ == "__main__":
    unittest.main()
