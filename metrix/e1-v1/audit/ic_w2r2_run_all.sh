#!/bin/bash
# data-auditor, stage C second work commit (staged tree 036691bc), round 2: runs every check and writes the complete
# stdout of each into metrix/e1-v1/audit/stdout/impl_c/. CPU only; no model weights; no TEST read, generated or counted.
# Order: (1) the checks that read --work, the repository's results/ and the round-1 bundle, BEFORE the clone;
# (2) git clone of the new bare repository into metrix/e1-v1/audit/tmp_drill_clone; (3) the drill and every other check,
# which read only the clone (and the review repository's code / reports / frozen files, the auditor's round-1 stdout and
# the pre-clone values in the scratch directory) -- nothing else under --work, nothing under results/, nothing of the
# round-1 smoke directory.
# Usage (from anywhere): bash metrix/e1-v1/audit/ic_w2r2_run_all.sh <python> <work dir> <scratch dir>
PY="$1"; WORK="$2"; SCR="$3"
REPO=/home/user/OpenMythos
A=$REPO/metrix/e1-v1/audit
O=$A/stdout/impl_c
CLONE=$A/tmp_drill_clone
BARE=$WORK/smoke_remote/leotree2020/OpenMythos.git
PRE=$SCR/w2r2_precheck.json
LOG=$O/ic_w2r2_run_log.txt
mkdir -p "$O"
{
  echo "# data-auditor run log (round 2), $(date -u '+%Y-%m-%d %H:%M:%S UTC'); host $(hostname) (Claude Code cloud container, CPU only)"
  echo "# python: $PY ($($PY -c 'import sys; print(sys.version.split()[0])'))"
  echo "# review repository: HEAD $(git -C $REPO rev-parse HEAD), git write-tree $(git -C $REPO write-tree)"
} > "$LOG"
run() {
  name="$1"; shift
  out="$O/$name.txt"
  {
    echo "\$ $*"
    "$@"
    echo "exit=$?"
  } > "$out" 2>&1
  echo "$name: $(tail -1 "$out") | $(grep -E '^RESULT|^TERMINATION CHECK' "$out" | tail -2 | tr '\n' ' ' | cut -c1-300) (sha256 $(sha256sum "$out" | cut -c1-16))" >> "$LOG"
}
# ---------------------------------------------------------------- (1) before the clone
echo "## phase 1 (before the clone): --work names and data files, results/, round-1 bundle" >> "$LOG"
run ic_w2r2_1_precheck "$PY" -I "$A/ic_w2r2_1_precheck.py" "$REPO" "$WORK" "$SCR" "$PRE"
# ---------------------------------------------------------------- (2) the clone
echo "## phase 2: the drill clone" >> "$LOG"
if [ -e "$CLONE" ]; then echo "clone directory exists already: stop" >> "$LOG"; exit 1; fi
{
  echo "\$ git clone --branch metrix-e1-v1-protocol-v1 $BARE $CLONE"
  git clone --branch metrix-e1-v1-protocol-v1 "$BARE" "$CLONE" 2>&1
  echo "exit=$?"
  echo "clone HEAD $(git -C "$CLONE" rev-parse HEAD); $(git -C "$CLONE" rev-list --count HEAD) commits"
} >> "$LOG"
# ---------------------------------------------------------------- (3) after the clone: only the clone
echo "## phase 3 (after the clone)" >> "$LOG"
run ic_w2r2_0_object "$PY" -I "$A/ic_w2r2_0_object.py" "$REPO" "$CLONE" "$BARE"
run termination_check_r2 "$PY" -I "$A/termination_check.py" "$CLONE"
"$PY" -I "$A/termination_check.py" "$CLONE" > "$SCR/termination_check_r2_repeat.txt" 2>&1
if sed -n '2,$p' "$O/termination_check_r2.txt" | head -n -1 | cmp -s - "$SCR/termination_check_r2_repeat.txt"; then same=yes; else same=no; fi
echo "termination_check repeat run (second process, same clone): stdout identical to the first: $same" >> "$LOG"
run ic_w2r2_2_synthetic "$PY" -I "$A/ic_w2_2_synthetic.py" "$CLONE"
run ic_w2r2_2_compare "$PY" -I "$A/ic_w2r2_2_compare.py" "$CLONE" "$SCR/w2r2_round1_synthetic_gate_m.json" "$O/ic_w2_2_synthetic.txt" "$O/ic_w2r2_2_synthetic.txt"
run ic_w2r2_3_testiso "$PY" -I "$A/ic_w2r2_3_testiso.py" "$REPO" "$CLONE"
run ic_w2r2_3b_step11_dynamic "$PY" -I "$A/ic_w2r2_3b_step11_dynamic.py" "$REPO" "$SCR"
run ic_w2r2_3c_refusal "$PY" -I "$A/ic_w2r2_3c_refusal.py" "$REPO"
run ic_w2r2_4_data "$PY" -I "$A/ic_w2r2_4_data.py" "$REPO" "$CLONE" "$PRE"
run ic_w2r2_5_mutation "$PY" -I "$A/ic_w2_5_mutation.py" "$CLONE" "$SCR/audit_mutation_r2"
{
  echo "# git write-tree after the run: $(git -C $REPO write-tree)"
  echo "# git status --short after the run:"
  git -C "$REPO" status --short
} >> "$LOG"
