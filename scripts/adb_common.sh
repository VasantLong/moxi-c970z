# shellcheck shell=bash
# Shared adb defaults for moxi-c970z scripts.
ADB_BIN="${MOXI_ADB:-adb}"
SERIAL="${MOXI_SERIAL:-192.168.3.83:5555}"
ADB_TIMEOUT="${MOXI_ADB_TIMEOUT:-180}"

moxi_adb() {
  timeout "$ADB_TIMEOUT" "$ADB_BIN" -s "$SERIAL" "$@"
}
