#!/usr/bin/env sh
set -eu

SCRIPT_DIR=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
SRC_DIR="${1:-../src}"

find_qt_tool() {
    tool="$1"
    for candidate in \
        "${tool}6" \
        "/usr/lib/qt6/bin/${tool}" \
        "/usr/lib64/qt6/bin/${tool}" \
        "/usr/libexec/qt6/${tool}" \
        "${tool}"; do
        if command -v "$candidate" >/dev/null 2>&1; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    echo "Error: Could not find Qt Linguist tool '${tool}'" >&2
    return 1
}

LUPDATE="${LUPDATE:-$(find_qt_tool lupdate)}"
LCONVERT="${LCONVERT:-$(find_qt_tool lconvert)}"

cd "$SCRIPT_DIR"

if [ ! -d "$SRC_DIR" ]; then
    echo "Error: Source directory '$SRC_DIR' not found." >&2
    echo "Usage: $0 [path/to/quassel/src]" >&2
    exit 1
fi

trap 'rm -f quassel.ts quassel.po quassel.pot.tmp quassel.pot.orig quassel.pot.rej' EXIT

"$LUPDATE" "$SRC_DIR" -ts quassel.ts
"$LCONVERT" -i quassel.ts -o quassel.po
msguniq -o quassel.pot quassel.po
patch -Np2 < quassel.pot.patch
awk '/^msgstr\[0\] ""/ { print; print "msgstr[1] \"\""; next } { print }' quassel.pot > quassel.pot.tmp
mv quassel.pot.tmp quassel.pot
