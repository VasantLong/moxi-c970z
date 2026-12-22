import json
import os
import re
import shlex
import stat
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
DEVICE = ROOT / "device"

JARS = [
    "antlr-3.5.2.jar",
    "antlr-runtime-3.5.2.jar",
    "stringtemplate-3.2.1.jar",
    "jcommander-1.64.jar",
    "guava-27.1-android.jar",
    "jsr305-3.0.2.jar",
    "dexlib2-2.5.2.jar",
    "util-2.5.2.jar",
    "smali-2.5.2.jar",
    "baksmali-2.5.2.jar",
]

ADB_STUB = """#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a", encoding="utf-8") as f:
    f.write(json.dumps(args) + "\\n")
if len(args) >= 3 and args[0] == "-s":
    args = args[2:]
if args and args[0] == "shell":
    cmd = " ".join(args[1:])
    if cmd == "getprop":
        print("[ro.product.model]: [C970Z]")
        print("[ro.build.version.release]: [4.0.4]")
        sys.exit(0)
    if "busybox echo busybox-ok" in cmd:
        if os.environ.get("STUB_BUSYBOX_OK", "1") == "1":
            print("busybox-ok")
            sys.exit(0)
        print("/system/bin/sh: /data/local/tmp/busybox: not found", file=sys.stderr)
        sys.exit(127)
    if "busybox sh -c" in cmd:
        print("BSH_OK")
    sys.exit(0)
sys.exit(0)
"""

TIMEOUT_STUB = """#!/usr/bin/env bash
printf '%s\\n' "$1" >> "$STUB_TIMEOUT_LOG"
shift
exec "$@"
"""


def arm32_elf_fixture():
    # ELF32 little-endian ARM header (enough for the fetch script validation).
    hdr = b"\x7fELF" + bytes([1, 1, 1]) + b"\x00" * 9
    hdr += struct.pack("<HH", 2, 40)
    return hdr + b"\x00" * 64


class DeviceToolsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="moxi-device-tools-")
        self.tmp = Path(self._tmp.name)
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        self.adb = bin_dir / "adb"
        self.adb.write_text(ADB_STUB, encoding="utf-8")
        self.adb.chmod(0o755)
        timeout_bin = bin_dir / "timeout"
        timeout_bin.write_text(TIMEOUT_STUB, encoding="utf-8")
        timeout_bin.chmod(0o755)
        self.stub_log = self.tmp / "adb.log"
        self.timeout_log = self.tmp / "timeout.log"
        self.base_env = os.environ.copy()
        for key in ("MOXI_SERIAL", "MOXI_ADB_TIMEOUT", "MOXI_ADB", "MOXI_TOOLS", "MOXI_BUSYBOX", "BUSYBOX_URL"):
            self.base_env.pop(key, None)
        self.base_env.update({
            "PATH": f"{bin_dir}:{self.base_env.get('PATH', '')}",
            "MOXI_ADB": str(self.adb),
            "STUB_LOG": str(self.stub_log),
            "STUB_TIMEOUT_LOG": str(self.timeout_log),
        })

    def tearDown(self):
        self._tmp.cleanup()

    def run_moxi_adb(self, *args, env=None):
        e = self.base_env.copy()
        if env:
            e.update(env)
        return subprocess.run(
            ["bash", str(SCRIPTS / "moxi-adb.sh"), *args],
            env=e, text=True, capture_output=True, timeout=30,
        )

    def adb_calls(self):
        if not self.stub_log.exists():
            return []
        return [json.loads(line) for line in self.stub_log.read_text(encoding="utf-8").splitlines() if line.strip()]

    def timeout_calls(self):
        if not self.timeout_log.exists():
            return []
        return [line for line in self.timeout_log.read_text(encoding="utf-8").splitlines() if line.strip()]

    def test_passthrough_uses_serial_and_timeout(self):
        r = self.run_moxi_adb("shell", "getprop", env={"MOXI_SERIAL": "10.0.0.9:5555", "MOXI_ADB_TIMEOUT": "7"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.adb_calls()[-1], ["-s", "10.0.0.9:5555", "shell", "getprop"])
        self.assertEqual(self.timeout_calls()[-1], "7")

        self.stub_log.unlink()
        self.timeout_log.unlink()
        r = self.run_moxi_adb("shell", "getprop")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.adb_calls()[-1], ["-s", "192.168.3.83:5555", "shell", "getprop"])
        self.assertEqual(self.timeout_calls()[-1], "180")

    def test_getprop_filters_on_host(self):
        r = self.run_moxi_adb("getprop", r"ro\.product\.model")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "[ro.product.model]: [C970Z]")
        call = self.adb_calls()[-1]
        self.assertEqual(call, ["-s", "192.168.3.83:5555", "shell", "getprop"])

    def test_bsh_uses_busybox_and_escapes_quotes(self):
        r = self.run_moxi_adb("bsh", "echo it's; okay")
        self.assertEqual(r.returncode, 0, r.stderr)
        call = self.adb_calls()[-1]
        self.assertEqual(call[:3], ["-s", "192.168.3.83:5555", "shell"])
        self.assertEqual(call[3], "/data/local/tmp/busybox sh -c 'echo it'\\''s; okay'")
        self.assertIn("BSH_OK", r.stdout)

    def test_install_busybox_sequence_and_verification(self):
        fake = self.tmp / "busybox-armv7l"
        fake.write_bytes(b"fake")
        r = self.run_moxi_adb("install-busybox", str(fake))
        self.assertEqual(r.returncode, 0, r.stderr)
        calls = self.adb_calls()
        self.assertEqual(calls[0], ["-s", "192.168.3.83:5555", "push", str(fake), "/data/local/tmp/busybox"])
        self.assertEqual(calls[1], ["-s", "192.168.3.83:5555", "shell", "chmod 755 /data/local/tmp/busybox"])
        self.assertEqual(calls[2], ["-s", "192.168.3.83:5555", "shell", "/data/local/tmp/busybox echo busybox-ok"])
        self.assertIn("busybox-ok", r.stdout)

        r = self.run_moxi_adb("install-busybox", str(fake), env={"STUB_BUSYBOX_OK": "0"})
        self.assertNotEqual(r.returncode, 0)

        missing = self.tmp / "missing-busybox"
        self.stub_log.unlink()
        r = self.run_moxi_adb("install-busybox", str(missing))
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(self.adb_calls(), [])

    def test_help_does_not_call_adb(self):
        r = self.run_moxi_adb("--help")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("install-busybox", r.stdout)
        self.assertIn("bsh", r.stdout)
        self.assertEqual(self.adb_calls(), [])

    def test_device_scripts_avoid_missing_applets(self):
        forbidden = {"grep", "head", "tail", "cp", "strings", "uiautomator"}
        for path in sorted(DEVICE.glob("*.sh")):
            for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                code = line.split("#", 1)[0].strip()
                if not code:
                    continue
                for segment in re.split(r"\|\||&&|[;|]|\$\(", code):
                    segment = segment.strip()
                    if not segment:
                        continue
                    try:
                        tokens = shlex.split(segment)
                    except ValueError:
                        tokens = segment.split()
                    for tok in tokens:
                        if tok in {"if", "then", "elif", "else", "while", "until", "do", "!", "exec", "command", "env"}:
                            continue
                        base = os.path.basename(tok)
                        self.assertNotIn(
                            base, forbidden,
                            f"{path.relative_to(ROOT)}:{lineno} uses unavailable applet {base!r}",
                        )
                        break

    def test_gitignore_covers_agent_artifact(self):
        lines = {line.strip() for line in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()}
        self.assertIn("androguard.log", lines)

    def _make_tools_fixture(self, base):
        tools = base / "tools"
        libs = tools / "libs"
        libs.mkdir(parents=True)
        for jar in JARS:
            (libs / jar).write_bytes(b"dummy")
        jre_bin = tools / "jre" / "bin"
        jre_bin.mkdir(parents=True)
        java = jre_bin / "java"
        java.write_text("#!/usr/bin/env bash\nexit 0\n", encoding="utf-8")
        java.chmod(0o755)
        return tools, java

    def run_fetch_tools(self, tools, java, busybox_url):
        env = self.base_env.copy()
        env.update({
            "MOXI_TOOLS": str(tools),
            "MOXI_JAVA": str(java),
            "BUSYBOX_URL": busybox_url,
        })
        return subprocess.run(
            ["bash", str(SCRIPTS / "fetch-tools.sh")],
            env=env, text=True, capture_output=True, timeout=60,
        )

    def test_fetch_tools_downloads_busybox_and_is_idempotent(self):
        base = self.tmp / "fetch-ok"
        tools, java = self._make_tools_fixture(base)
        fixture = self.tmp / "busybox-fixture"
        fixture.write_bytes(arm32_elf_fixture())
        r = self.run_fetch_tools(tools, java, f"file://{fixture}")
        self.assertEqual(r.returncode, 0, r.stderr)
        target = tools / "busybox-armv7l"
        self.assertTrue(target.is_file())
        self.assertEqual(target.read_bytes(), fixture.read_bytes())
        self.assertTrue(os.access(target, os.X_OK))
        self.assertIn("busybox", r.stdout)
        mtime = target.stat().st_mtime_ns

        # Existing tool is skipped without touching the URL.
        r = self.run_fetch_tools(tools, java, "file:///definitely/missing/busybox")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(target.stat().st_mtime_ns, mtime)

    def test_fetch_tools_rejects_non_arm_busybox(self):
        base = self.tmp / "fetch-bad"
        tools, java = self._make_tools_fixture(base)
        fixture = self.tmp / "not-elf"
        fixture.write_bytes(b"not an elf binary" * 4)
        r = self.run_fetch_tools(tools, java, f"file://{fixture}")
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((tools / "busybox-armv7l").exists())
        self.assertFalse((tools / "busybox-armv7l.part").exists())


if __name__ == "__main__":
    unittest.main()
