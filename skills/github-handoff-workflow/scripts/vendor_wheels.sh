#!/usr/bin/env bash
# Download exact-version wheels for the target machine (Linux x86_64, CPython 3.12) into a wheels/ folder,
# split files over GitHub's 100 MB limit into .partNN pieces, and write SHA256SUMS (hash of the joined wheel).
#
#   bash vendor_wheels.sh <requirements.txt> <wheels-dir> [--uv] [--py 3.12] [--platform manylinux_2_28_x86_64]
#
#   --uv        also put the uv wheel into <wheels-dir>/tools/ (setup.sh unpacks it when uv is missing)
#   --py        target Python version (default 3.12)
#   --platform  target platform tag (default manylinux_2_28_x86_64; older glibc: manylinux_2_17_x86_64)
#
# Every package (dependencies included) must be listed in requirements.txt with ==. Tip:
#   uv pip compile requirements.in --python-version 3.12 --python-platform x86_64-manylinux_2_28 -o requirements.txt
# Runs on any OS / Python: it only downloads (pip download --only-binary). Uses PIP_INDEX_URL if set.
set -euo pipefail
REQ="${1:?requirements.txt}"; OUT="${2:?wheels dir}"; shift 2
PYV=3.12; PLAT=manylinux_2_28_x86_64; WITH_UV=0
while [ $# -gt 0 ]; do
  case "$1" in
    --uv) WITH_UV=1 ;;
    --py) PYV="$2"; shift ;;
    --platform) PLAT="$2"; shift ;;
    *) echo "unknown option $1"; exit 2 ;;
  esac
  shift
done
ABI="cp${PYV/./}"
LIMIT=$(( ${VENDOR_SPLIT_MB:-95} * 1024 * 1024 ))   # stay under GitHub's 100 MB hard limit
mkdir -p "$OUT"

PIP=(python3 -m pip)
"${PIP[@]}" --version >/dev/null 2>&1 || { echo "need python3 -m pip"; exit 1; }
# Several manylinux tags so older-built wheels (manylinux2014 = 2_17) are accepted too.
PLATS=(--platform "$PLAT" --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 --platform any)

echo "==> wheels for CPython $PYV / $PLAT -> $OUT"
"${PIP[@]}" download --disable-pip-version-check --only-binary=:all: --no-deps \
  --python-version "$PYV" --implementation cp --abi "$ABI" --abi abi3 --abi none "${PLATS[@]}" \
  -r "$REQ" -d "$OUT"

if [ "$WITH_UV" = 1 ]; then
  echo "==> uv wheel -> $OUT/tools"
  mkdir -p "$OUT/tools"
  "${PIP[@]}" download --disable-pip-version-check --only-binary=:all: --no-deps \
    --python-version "$PYV" --implementation py --abi none "${PLATS[@]}" uv -d "$OUT/tools"
fi

echo "==> split > 95 MB, write SHA256SUMS"
cd "$OUT"
: > SHA256SUMS.new
while IFS= read -r whl; do
  whl="${whl#./}"
  sha256sum "$whl" >> SHA256SUMS.new
  if [ "$(stat -c %s "$whl")" -gt "$LIMIT" ]; then
    rm -f "$whl".part*
    split -b "$LIMIT" -d -a 2 "$whl" "$whl.part"
    rm "$whl"
    echo "split $whl -> $(ls "$whl".part* | wc -l) parts"
  fi
done < <(find . -name '*.whl' | sort)
# Wheels that were split earlier (only .part files left): keep their old hash lines.
if [ -f SHA256SUMS ]; then
  while IFS= read -r line; do
    f="${line#*  }"
    [ -f "$f" ] || { ls "$f".part00 >/dev/null 2>&1 && echo "$line" >> SHA256SUMS.new; }
  done < SHA256SUMS
fi
sort -k2 -u SHA256SUMS.new > SHA256SUMS && rm SHA256SUMS.new
echo "==> done: $(wc -l < SHA256SUMS) wheels listed in $OUT/SHA256SUMS"
echo "Add to .gitattributes:  *.whl binary   and   *.part* binary   (no git-lfs)"
echo "Check what is committed:  du -sh $OUT ; find $OUT -size +95M   (must print nothing)"
