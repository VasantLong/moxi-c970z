#!/usr/bin/env bash
# Build work/ca_launcher-patched.apk from a device-pulled ca_launcher.apk.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${MOXI_WORK:-$ROOT/work}"
TOOLS="${MOXI_TOOLS:-$ROOT/tools}"
BASE="${1:-$WORK/ca_launcher.apk}"
OUT="${2:-$WORK/ca_launcher-patched.apk}"
BUILD="$WORK/build"
LIBS="$TOOLS/libs"

die() { echo "error: $*" >&2; exit 1; }

JAVA="${MOXI_JAVA:-}"
if [ -z "$JAVA" ]; then
  if [ -x "$TOOLS/jre/bin/java" ]; then JAVA="$TOOLS/jre/bin/java"
  elif command -v java >/dev/null 2>&1; then JAVA="$(command -v java)"
  fi
fi
[ -n "$JAVA" ] && [ -x "$JAVA" ] || die "java not found; run scripts/fetch-tools.sh or set MOXI_JAVA"
[ -f "$BASE" ] || die "base APK not found: $BASE (pull /system/app/ca_launcher.apk from your C970Z; see README)"
[ -s "$LIBS/smali-2.5.2.jar" ] || die "smali jars missing in $LIBS; run scripts/fetch-tools.sh"

mkdir -p "$WORK" "$(dirname "$OUT")" "$BUILD"
find "$BUILD" -mindepth 1 -delete
SMALI_ORIG="$BUILD/smali-orig"
SMALI="$BUILD/smali"
PATCHED_DEX="$BUILD/patched-classes.dex"
PATCHED_XML="$BUILD/bottom_menu_patched.xml"

echo "==> baksmali disassemble $BASE"
"$JAVA" -cp "$LIBS/*" org.jf.baksmali.Main disassemble "$BASE" -o "$SMALI_ORIG"
cp -a "$SMALI_ORIG" "$SMALI"

echo "==> apply patches/smali.patch"
patch -p1 -d "$SMALI" < "$ROOT/patches/smali.patch"

echo "==> patch res/layout/bottom_menu.xml"
python3 "$ROOT/scripts/patch_bottom_menu.py" "$BASE" "$PATCHED_XML"

echo "==> assemble patched classes.dex"
"$JAVA" -cp "$LIBS/*" org.jf.smali.Main assemble "$SMALI" -o "$PATCHED_DEX"

echo "==> build Master Key APK"
python3 "$ROOT/scripts/build_patched_apk.py" "$BASE" "$PATCHED_DEX" "$PATCHED_XML" "$OUT"

echo "built: $OUT"
