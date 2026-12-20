#!/usr/bin/env bash
# Patch /system/bin/run-as page cache on the device, then run a command as root.
# Usage: scripts/root-exec.sh 'id'
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/adb_common.sh
source "$ROOT/scripts/adb_common.sh"
OUT="${MOXI_EXPLOIT_OUT:-$ROOT/work/exploit}"
cmd="${1:-id}"

if [ ! -x "$OUT/ptracepatch" ] || [ ! -x "$OUT/payload" ]; then
  echo "error: exploit binaries missing in $OUT; run scripts/build-exploit.sh first" >&2
  exit 1
fi

moxi_adb push "$OUT/ptracepatch" /data/local/tmp/ptracepatch >/dev/null
moxi_adb push "$OUT/payload" /data/local/tmp/payload >/dev/null
moxi_adb shell chmod 755 /data/local/tmp/ptracepatch /data/local/tmp/payload

echo "==> patching /system/bin/run-as page cache"
moxi_adb shell /data/local/tmp/ptracepatch

echo "==> running as root: $cmd"
escaped="$(printf '%s' "$cmd" | sed "s/'/'\\\\''/g")"
moxi_adb shell "/data/local/tmp/payload '$escaped'"
