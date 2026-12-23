#!/usr/bin/env bash
# Every row of metrix/e1-v1b/SUBMISSION_NOTE.md in a tree against that tree's own files (code-reviewer, work commit 2,
# round 1, MAJOR 2: the regeneration record shows other write-trees than the reviewed one). For each row: the path, the
# sha256 the note gives in column "本文件 sha256", the sha256 of `git cat-file blob <tree>:metrix/e1-v1b/<path>`, and
# EQUAL / DIFFERENT; then the paths of the tree under metrix/e1-v1b/ that the note should list (its GLOBS; see the
# note's own text: not reports/ and not reviews/) but does not, and the rows whose file is not in the tree.
# Independent of make_submission_note.py (reads only git objects).  bash note_rows_check.sh <tree>
set -u
T="$1"
V=metrix/e1-v1b
rows="$(git cat-file blob "$T:$V/SUBMISSION_NOTE.md" | awk -F'|' 'NF >= 7 && $6 ~ /[0-9a-f]{64}/ {
  p = $2; gsub(/^ *`|` *$/, "", p); s = $6; gsub(/[ `]/, "", s); print p, s }')"
n=0; bad=0
while read -r p s; do
  n=$((n + 1))
  got="$(git cat-file blob "$T:$V/$p" 2>/dev/null | sha256sum | cut -d' ' -f1)"
  if git cat-file -e "$T:$V/$p" 2>/dev/null && [ "$got" = "$s" ]; then r=EQUAL; else r=DIFFERENT; bad=$((bad + 1)); fi
  printf '%s  note %s  tree %s  %s\n' "$r" "$s" "$got" "$p"
done <<< "$rows"
echo "rows: $n; DIFFERENT: $bad"
listed="$(printf '%s\n' "$rows" | cut -d' ' -f1 | sort)"
intree="$(git ls-tree -r --name-only "$T" -- "$V" | sed "s#^$V/##" | grep -E '^(\.gitignore|requirements\.lock|run_v1b\.py|RUNBOOK_A100_V1B\.md|scripts/[^/]+\.sh|src/.+\.py|tests/[^/]+\.py)$' | sort)"
echo "in the tree (note's file set) but not in the note:"; comm -13 <(printf '%s\n' "$listed") <(printf '%s\n' "$intree") | sed 's/^/  /'
echo "in the note but not in the tree:"; comm -23 <(printf '%s\n' "$listed") <(printf '%s\n' "$intree") | sed 's/^/  /'
[ "$bad" -eq 0 ]
