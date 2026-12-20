#!/usr/bin/env bash
# Wait until the given package is the foreground activity (host-side filter).
# Usage: scripts/wait-foreground.sh <package> [timeout_seconds]
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck source=scripts/adb_common.sh
source "$ROOT/scripts/adb_common.sh"
PKG="${1:?usage: wait-foreground.sh <package> [timeout_seconds]}"
WAIT="${2:-60}"

deadline=$(($(date +%s) + WAIT))
while [ "$(date +%s)" -le "$deadline" ]; do
  dump="$(moxi_adb shell dumpsys activity activities 2>/dev/null || true)"
  if printf '%s\n' "$dump" | grep -E "mFocusedActivity|mResumedActivity|ResumedActivity" | grep -q "$PKG"; then
    echo "foreground: $PKG"
    exit 0
  fi
  sleep 1
done
echo "error: $PKG not in foreground within ${WAIT}s" >&2
exit 1
