#!/usr/bin/env bash
# Install the patched launcher APK with a long timeout (50-70s on the device).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/adb_common.sh
source "$ROOT/scripts/adb_common.sh"
APK="${1:-$ROOT/work/ca_launcher-patched.apk}"

if [ ! -f "$APK" ]; then
  echo "error: APK not found: $APK (build with scripts/build-patched-apk.sh)" >&2
  exit 1
fi
echo "==> installing $APK on $SERIAL (timeout ${ADB_TIMEOUT}s)"
moxi_adb install -r "$APK"
echo "==> package path"
moxi_adb shell pm path com.cy.chineseonline || true
