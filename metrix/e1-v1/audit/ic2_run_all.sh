#!/bin/bash
# data-auditor, stage C patch (staged tree 536eec00), round 1: runs every check and writes the complete stdout of each
# into metrix/e1-v1/audit/stdout/impl_c2/. CPU only; only the random small smoke model's checkpoints are read (no real
# model weights); no TEST read, generated or counted.
# Order: (1) the checks that read --work (data, checkpoints), the smoke's bare repository, the repository's results/
# and the stage C bundle, BEFORE the clone; (2) git clone of the new bare repository into
# metrix/e1-v1/audit/tmp_drill_clone_c2; (3) the drill and every other check, which read only the clone (and the review
# repository's code / reports / frozen files, the auditor's stage C stdout and the pre-clone values in the scratch
# directory) -- nothing else under --work, nothing under results/, nothing of an earlier smoke directory.
# Usage: bash metrix/e1-v1/audit/ic2_run_all.sh <python> <work dir> <scratch dir> <inputs dir>
PY="$1"; WORK="$2"; SCR="$3"; INPUTS="$4"
REPO=/home/user/OpenMythos
A=$REPO/metrix/e1-v1/audit
O=$A/stdout/impl_c2
CLONE=$A/tmp_drill_clone_c2
EARLY=$A/tmp_early_c2
BARE=$WORK/smoke_remote/leotree2020/OpenMythos.git
PRE=$SCR/ic2_precheck.json
LOG=$O/ic2_run_log.txt
mkdir -p "$O" "$SCR"
{
  echo "# data-auditor run log (stage C patch, round 1), $(date -u '+%Y-%m-%d %H:%M:%S UTC'); host $(hostname) (Claude Code cloud container, CPU only)"
  echo "# python: $PY ($($PY -c 'import sys; print(sys.version.split()[0])'))"
  echo "# review repository: HEAD $(git -C $REPO rev-parse HEAD), git write-tree $(git -C $REPO write-tree)"
  echo "# --work $WORK; scratch $SCR; inputs $INPUTS"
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
echo "## phase 1 (before the clone): --work names, data files and checkpoints, the bare repository's run records, results/, stage C bundle" >> "$LOG"
run ic2_1_precheck "$PY" -I "$A/ic2_1_precheck.py" "$REPO" "$WORK" "$SCR" "$PRE"
run ic2_4_ckpt_hashes "$PY" -I "$A/ic2_4_ckpt_hashes.py" "$SCR/ic2_run_checkpoints.json" "$WORK" "$SCR/ic2_ckpt_mine.json"
run ic2_4b_verify_driver env METRIX_INPUTS_DIR="$INPUTS" "$PY" -I "$A/ic2_4b_verify_driver.py" "$REPO" "$SCR/ic2_run_checkpoints.json" "$SCR/ic2_ckpt_mine.json" "$INPUTS" "$SCR"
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
run ic2_0_object "$PY" -I "$A/ic2_0_object.py" "$REPO" "$CLONE" "$BARE"
run termination_check_c2 "$PY" -I "$A/termination_check_c2.py" "$CLONE"
"$PY" -I "$A/termination_check_c2.py" "$CLONE" > "$SCR/termination_check_c2_repeat.txt" 2>&1
if sed -n '2,$p' "$O/termination_check_c2.txt" | head -n -1 | cmp -s - "$SCR/termination_check_c2_repeat.txt"; then same=yes; else same=no; fi
echo "termination_check_c2 repeat run (second process, same clone): stdout identical to the first: $same" >> "$LOG"
run ic2_2_synthetic "$PY" -I "$A/ic_w2_2_synthetic.py" "$CLONE"
run ic2_2_compare "$PY" -I "$A/ic2_2_compare.py" "$CLONE" "$SCR/ic2_stageC_synthetic_gate_m.json" "$A/stdout/impl_c/ic_w2r2_2_synthetic.txt" "$O/ic2_2_synthetic.txt"
run ic2_3_testiso "$PY" -I "$A/ic2_3_testiso.py" "$REPO" "$CLONE"
if [ -e "$EARLY" ]; then echo "early-stop directory exists already: stop" >> "$LOG"; exit 1; fi
run ic2_5_earlystop "$PY" -I "$A/ic2_5_earlystop.py" "$REPO" "$CLONE" "$EARLY" "$PY"
run ic2_6_data "$PY" -I "$A/ic_w2r2_4_data.py" "$REPO" "$CLONE" "$PRE"
run ic2_7_mutation "$PY" -I "$A/ic2_7_mutation.py" "$CLONE" "$SCR/ic2_mutation"
{
  echo "# git write-tree after the run: $(git -C $REPO write-tree)"
  echo "# drill clone after the run: HEAD $(git -C "$CLONE" rev-parse HEAD), status '$(git -C "$CLONE" status --porcelain)'"
  echo "# git status --short after the run:"
  git -C "$REPO" status --short
} >> "$LOG"
