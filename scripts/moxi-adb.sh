#!/usr/bin/env bash
# Unified adb wrapper for MOXI C970Z: serial/timeout defaults, host-side
# filtering, and optional static busybox helpers on the device.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/adb_common.sh
source "$ROOT/scripts/adb_common.sh"
BUSYBOX_LOCAL="${MOXI_BUSYBOX:-$ROOT/tools/busybox-armv7l}"
BUSYBOX_REMOTE="/data/local/tmp/busybox"

usage() {
  cat <<'EOF'
Usage:
  moxi-adb.sh <adb args...>           adb passthrough with -s "$SERIAL" and timeout
  moxi-adb.sh bsh '<command>'         run a command via /data/local/tmp/busybox sh -c
  moxi-adb.sh install-busybox [path]  push static busybox, chmod 755, verify it runs
  moxi-adb.sh getprop [regex]         read getprop on device, filter on the host
  moxi-adb.sh --help

Env: MOXI_SERIAL, MOXI_ADB, MOXI_ADB_TIMEOUT, MOXI_BUSYBOX
EOF
}

cmd="${1:-}"
case "$cmd" in
  "")
    usage >&2
    exit 1
    ;;
  -h|--help)
    usage
    exit 0
    ;;
  bsh)
    shift
    [ "$#" -gt 0 ] || { echo "error: bsh needs a command" >&2; exit 2; }
    command_str="$*"
    escaped="$(printf '%s' "$command_str" | sed "s/'/'\\\\''/g")"
    moxi_adb shell "$BUSYBOX_REMOTE sh -c '$escaped'"
    ;;
  install-busybox)
    shift
    local_bin="${1:-$BUSYBOX_LOCAL}"
    if [ ! -f "$local_bin" ]; then
      echo "error: busybox binary not found: $local_bin (run scripts/fetch-tools.sh)" >&2
      exit 1
    fi
    moxi_adb push "$local_bin" "$BUSYBOX_REMOTE" >/dev/null
    moxi_adb shell "chmod 755 $BUSYBOX_REMOTE"
    out="$(moxi_adb shell "$BUSYBOX_REMOTE echo busybox-ok" 2>&1 || true)"
    if [ "$out" != "busybox-ok" ]; then
      echo "error: busybox verification failed on device: $out" >&2
      exit 1
    fi
    echo "busybox ready: $BUSYBOX_REMOTE (verified: busybox-ok)"
    ;;
  getprop)
    shift
    pattern="${1:-}"
    props="$(moxi_adb shell getprop)"
    if [ -n "$pattern" ]; then
      printf '%s\n' "$props" | grep -E -- "$pattern"
    else
      printf '%s\n' "$props"
    fi
    ;;
  *)
    moxi_adb "$@"
    ;;
esac
