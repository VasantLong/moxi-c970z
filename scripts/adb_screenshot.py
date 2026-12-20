#!/usr/bin/env python3
"""Capture a screenshot via screencap-to-file + adb pull.

On this device `adb exec-out screencap -p` fails ("error: closed"), and EPD
partial refresh can show a stale frame. Wait --settle seconds first, write a
PNG to /mnt/sdcard on the device, pull it, and retry on failure.
"""
import argparse
import os
import subprocess
import sys
import time

DEFAULT_SERIAL = os.environ.get("MOXI_SERIAL", "192.168.3.83:5555")
DEFAULT_ADB = os.environ.get("MOXI_ADB", "adb")
REMOTE = "/mnt/sdcard/moxi-screen.png"


def capture(adb, serial, out_path, settle=0.8, timeout=180, retries=3):
    if settle > 0:
        time.sleep(settle)
    parent = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(parent, exist_ok=True)
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            subprocess.run(
                [adb, "-s", serial, "shell", f"screencap -p {REMOTE}"],
                check=True, timeout=timeout, stdout=subprocess.DEVNULL,
            )
            tmp = out_path + ".tmp"
            subprocess.run(
                [adb, "-s", serial, "pull", REMOTE, tmp],
                check=True, timeout=timeout, stdout=subprocess.DEVNULL,
            )
            with open(tmp, "rb") as f:
                magic = f.read(8)
                size = os.fstat(f.fileno()).st_size
            if magic != b"\x89PNG\r\n\x1a\n" or size < 100:
                raise ValueError(f"pulled file is not a PNG ({size} bytes)")
            os.replace(tmp, out_path)
            subprocess.run(
                [adb, "-s", serial, "shell", f"rm -f {REMOTE}"],
                timeout=timeout, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return os.path.getsize(out_path)
        except (subprocess.SubprocessError, OSError, ValueError) as exc:
            last_err = exc
            print(f"attempt {attempt}/{retries} failed: {exc}", file=sys.stderr)
            if attempt < retries:
                time.sleep(1.0)
    raise SystemExit(f"screenshot failed after {retries} attempts: {last_err}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output", nargs="?", default="work/screen.png")
    ap.add_argument("--serial", default=DEFAULT_SERIAL)
    ap.add_argument("--adb", default=DEFAULT_ADB)
    ap.add_argument("--settle", type=float, default=0.8)
    ap.add_argument("--timeout", type=int, default=int(os.environ.get("MOXI_ADB_TIMEOUT", "180")))
    ap.add_argument("--retries", type=int, default=3)
    args = ap.parse_args(argv)
    size = capture(args.adb, args.serial, args.output, args.settle, args.timeout, args.retries)
    print(f"screenshot: {args.output} ({size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
