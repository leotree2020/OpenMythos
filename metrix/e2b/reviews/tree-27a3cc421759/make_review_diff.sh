#!/usr/bin/env bash
# The review input: the five METRIX-E2 frozen files at the E2 freeze commit 5d9cd85 (git cat-file) against the staged
# E2B files (staged content = working tree); git diff --no-index. Run from the repository root; prints to stdout.
set -u
SRC=5d9cd85cc5c48da42571060f4b583b65f3584b1f
TMP=$(mktemp -d)
echo "# METRIX-E2 frozen files at $SRC (left) vs the staged METRIX-E2B files (right); git diff --no-index"
for pair in METRIX_E2_PROTOCOL.md:METRIX_E2B_PROTOCOL.md ARM_SPACE.json:ARM_SPACE.json DATA_MANIFEST.json:DATA_MANIFEST.json SPLIT_MANIFEST.json:SPLIT_MANIFEST.json DAMAGE_MANIFEST.json:DAMAGE_MANIFEST.json; do
  src=${pair%%:*}; dst=${pair##*:}
  git cat-file blob "$SRC:metrix/e2/$src" > "$TMP/$src"
  git diff --no-index -- "$TMP/$src" "metrix/e2b/$dst" | sed -e "s#a$TMP/#a/e2@5d9cd85:metrix/e2/#g" -e "s#$TMP/#e2@5d9cd85:metrix/e2/#g"
done
rm -rf "$TMP"
exit 0
