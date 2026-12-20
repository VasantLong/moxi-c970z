#!/usr/bin/env python3
"""Tap the screen through /dev/input/event1 (fts_ts).

Screen (sx, sy) maps to raw event coordinates rx=sy, ry=825-sx because the
panel reports rotated coordinates on this device.
"""
import argparse
import os
import subprocess
import sys
import time

DEFAULT_SERIAL = os.environ.get("MOXI_SERIAL", "192.168.3.83:5555")
DEFAULT_ADB = os.environ.get("MOXI_ADB", "adb")
TIMEOUT = int(os.environ.get("MOXI_ADB_TIMEOUT", "180"))


def down_commands(sx, sy, slot=0):
    rx, ry = sy, 825 - sx
    return [
        f"sendevent /dev/input/event1 3 47 {slot}",
        "sendevent /dev/input/event1 3 57 10",
        f"sendevent /dev/input/event1 3 53 {rx}",
        f"sendevent /dev/input/event1 3 54 {ry}",
        "sendevent /dev/input/event1 1 330 1",
        "sendevent /dev/input/event1 0 0 0",
    ]


def up_commands(slot=0):
    return [
        f"sendevent /dev/input/event1 3 47 {slot}",
        "sendevent /dev/input/event1 3 57 -1",
        "sendevent /dev/input/event1 1 330 0",
        "sendevent /dev/input/event1 0 0 0",
    ]


def shell(adb, serial, commands, timeout=TIMEOUT):
    subprocess.run([adb, "-s", serial, "shell", ";".join(commands)], check=True, timeout=timeout)


def tap(adb, serial, sx, sy, hold_ms=80):
    shell(adb, serial, down_commands(sx, sy))
    time.sleep(hold_ms / 1000.0)
    shell(adb, serial, up_commands())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("x", type=int, help="screen x (0..824)")
    ap.add_argument("y", type=int, help="screen y (0..1199)")
    ap.add_argument("--serial", default=DEFAULT_SERIAL)
    ap.add_argument("--adb", default=DEFAULT_ADB)
    ap.add_argument("--hold-ms", type=int, default=80)
    args = ap.parse_args(argv)
    if not (0 <= args.x < 825 and 0 <= args.y < 1200):
        ap.error("coordinates out of range: x 0..824, y 0..1199")
    tap(args.adb, args.serial, args.x, args.y, args.hold_ms)
    time.sleep(1.0)
    return 0


if __name__ == "__main__":
    sys.exit(main())
