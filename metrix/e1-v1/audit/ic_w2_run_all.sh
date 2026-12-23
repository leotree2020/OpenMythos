#!/bin/bash
# data-auditor, stage C second work commit (staged tree c4d8c691), round 1: runs every check and writes the complete
# stdout of each into metrix/e1-v1/audit/stdout/impl_c/. CPU only; no model weights; no TEST read.
# Usage (from the repository root): bash metrix/e1-v1/audit/ic_w2_run_all.sh <python> <work dir> <scratch dir>
PY="$1"; WORK="$2"; SCR="$3"
REPO=/home/user/OpenMythos
A=$REPO/metrix/e1-v1/audit
O=$A/stdout/impl_c
CLONE=$A/tmp_drill_clone
LOG=$O/ic_w2_run_log.txt
mkdir -p "$O"
{
  echo "# data-auditor run log, $(date -u '+%Y-%m-%d %H:%M:%S UTC'); host $(hostname) (Claude Code cloud container, CPU only)"
  echo "# python: $PY ($($PY -c 'import sys; print(sys.version.split()[0])'))"
  echo "# drill clone: $CLONE (git clone --branch metrix-e1-v1-protocol-v1 of the temporary bare repository; HEAD $(git -C "$CLONE" rev-parse HEAD))"
} > "$LOG"
run() {
  name="$1"; shift
  out="$O/$name.txt"
  {
    echo "\$ $*"
    "$@"
    echo "exit=$?"
  } > "$out" 2>&1
  echo "$name: $(tail -1 "$out") (sha256 $(sha256sum "$out" | cut -c1-16))" >> "$LOG"
}
run ic_w2_0_object "$PY" -I "$A/ic_w2_0_object.py"
run termination_check "$PY" -I "$A/termination_check.py" "$CLONE"
"$PY" -I "$A/termination_check.py" "$CLONE" > "$SCR/termination_check_repeat.txt" 2>&1
if sed -n '2,$p' "$O/termination_check.txt" | head -n -1 | cmp -s - "$SCR/termination_check_repeat.txt"; then same=yes; else same=no; fi
echo "termination_check repeat run (second process, same clone): stdout identical to the first: $same" >> "$LOG"
run ic_w2_2_synthetic "$PY" -I "$A/ic_w2_2_synthetic.py" "$CLONE"
run ic_w2_3_testiso "$PY" -I "$A/ic_w2_3_testiso.py" "$REPO" "$CLONE" "$WORK"
run ic_w2_4_data "$PY" -I "$A/ic_w2_4_data.py" "$REPO" "$CLONE"
run ic_w2_5_mutation "$PY" -I "$A/ic_w2_5_mutation.py" "$CLONE" "$SCR/audit_mutation"
{
  echo "# git status --short after the run:"
  git -C "$REPO" status --short
} >> "$LOG"
