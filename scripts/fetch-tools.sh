#!/usr/bin/env bash
# Download smali/baksmali 2.5.2 jars and (if needed) a portable JRE 8 into tools/.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TOOLS="${MOXI_TOOLS:-$ROOT/tools}"
LIBS="$TOOLS/libs"
JRE="$TOOLS/jre"
MAVEN="${MAVEN_REPO:-https://repo1.maven.org/maven2}"
JARS=(
  org/antlr/antlr/3.5.2/antlr-3.5.2.jar
  org/antlr/antlr-runtime/3.5.2/antlr-runtime-3.5.2.jar
  org/antlr/stringtemplate/3.2.1/stringtemplate-3.2.1.jar
  com/beust/jcommander/1.64/jcommander-1.64.jar
  com/google/guava/guava/27.1-android/guava-27.1-android.jar
  com/google/code/findbugs/jsr305/3.0.2/jsr305-3.0.2.jar
  org/smali/dexlib2/2.5.2/dexlib2-2.5.2.jar
  org/smali/util/2.5.2/util-2.5.2.jar
  org/smali/smali/2.5.2/smali-2.5.2.jar
  org/smali/baksmali/2.5.2/baksmali-2.5.2.jar
)

mkdir -p "$LIBS"
for rel in "${JARS[@]}"; do
  name="${rel##*/}"
  if [ -s "$LIBS/$name" ]; then
    echo "ok   $name"
    continue
  fi
  echo "fetch $name"
  curl -fsSL --retry 3 --connect-timeout 20 -o "$LIBS/$name.part" "$MAVEN/$rel"
  mv "$LIBS/$name.part" "$LIBS/$name"
done

has_java=0
if [ -x "$JRE/bin/java" ]; then
  has_java=1
elif command -v java >/dev/null 2>&1; then
  has_java=1
  echo "using system java: $(command -v java)"
fi

if [ "$has_java" -eq 0 ]; then
  echo "no java found; downloading Adoptium Temurin 8 JRE"
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/moxi-jre.XXXXXX")"
  trap 'find "$tmp" -mindepth 1 -delete 2>/dev/null || true; rmdir "$tmp" 2>/dev/null || true' EXIT
  url="https://api.adoptium.net/v3/binary/latest/8/ga/linux/x64/jre/hotspot/normal/eclipse"
  curl -fsSL --retry 3 --connect-timeout 20 -o "$tmp/jre.tar.gz" "$url"
  mkdir -p "$JRE"
  tar -xzf "$tmp/jre.tar.gz" --strip-components=1 -C "$JRE"
  if [ ! -x "$JRE/bin/java" ]; then
    echo "error: JRE extraction failed (bin/java missing)" >&2
    exit 1
  fi
fi

JAVA_BIN="${MOXI_JAVA:-}"
if [ -z "$JAVA_BIN" ]; then
  if [ -x "$JRE/bin/java" ]; then JAVA_BIN="$JRE/bin/java"; else JAVA_BIN="$(command -v java)"; fi
fi
"$JAVA_BIN" -version
echo "tools ready in $TOOLS"
