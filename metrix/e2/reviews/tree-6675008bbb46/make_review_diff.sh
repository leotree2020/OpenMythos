#!/usr/bin/env bash
# The review input: every file SUBMISSION_NOTE.md lists as 改写 (rewritten), git diff --no-index against its v1b source
# (the working-tree copy of metrix/e1-v1b, equal to commit b76a77d). Run from the repository root; prints to stdout.
set -u
echo "# E2 staged files vs their v1b sources at b76a77d (the rows of metrix/e2/SUBMISSION_NOTE.md marked 改写; git diff --no-index; staged content = working tree)"
grep '| 改写 |' metrix/e2/SUBMISSION_NOTE.md | while IFS='|' read -r _ dst _ src _; do
  dst=$(echo "$dst" | tr -d ' `'); src=$(echo "$src" | tr -d ' `')
  git diff --no-index -- "$src" "metrix/e2/$dst"
done
exit 0
