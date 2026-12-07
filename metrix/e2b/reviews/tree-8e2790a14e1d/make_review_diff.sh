#!/usr/bin/env bash
# The review input of E2B work commit 1: every staged implementation file of metrix/e2b/ (src, tests, run_e2b.py,
# .gitignore, the drill-input script) against its METRIX-E2 counterpart at 45a0c52 (git cat-file; the name map
# metrix_e2b -> metrix_e2, run_e2b.py -> run_e2.py, metrix/e2b -> metrix/e2), or against /dev/null when E2 has none;
# git diff --no-index on the staged content (= working tree). Run from the repository root; prints to stdout.
set -u
SRC=45a0c52976aaa5ebb85e4253b555c6af866fc104
TMP=$(mktemp -d)
echo "# METRIX-E2 implementation at $SRC (left, e2@45a0c52:) vs the staged METRIX-E2B implementation (right); git diff --no-index"
for f in $(git diff --cached --name-only --diff-filter=A HEAD -- metrix/e2b/.gitignore metrix/e2b/run_e2b.py metrix/e2b/src metrix/e2b/tests metrix/e2b/reports/impl/drills/make_drill_inputs.py | sort); do
  o=$(printf '%s' "$f" | sed -e 's#metrix/e2b/#metrix/e2/#' -e 's#metrix_e2b#metrix_e2#g' -e 's#run_e2b\.py#run_e2.py#')
  if git cat-file -e "$SRC:$o" 2>/dev/null; then
    mkdir -p "$TMP/$(dirname "$o")"
    git cat-file blob "$SRC:$o" > "$TMP/$o"
    git diff --no-index -- "$TMP/$o" "$f" | sed -e "s#a$TMP/#a/e2@45a0c52:#g" -e "s#$TMP/#e2@45a0c52:#g"
  else
    echo "# new in E2B (no METRIX-E2 counterpart $o)"
    git diff --no-index -- /dev/null "$f"
  fi
done
rm -rf "$TMP"
exit 0
