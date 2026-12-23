#!/bin/bash
# data-auditor, stage C patch (staged tree fa25b15c), round 2: runs every check and writes the complete stdout of each
# into metrix/e1-v1/audit/stdout/impl_c2/ic2r2_*.txt (the round-1 files there are not overwritten). CPU only; only the
# random small smoke model's checkpoints are read (no real model weights); no TEST read, generated or counted.
# Order: (1) the checks that read --work (data, checkpoints), the smoke's bare repository, the repository's results/
# and the committed bundles of the earlier smokes, BEFORE the clone; (2) git clone of the new bare repository into
# metrix/e1-v1/audit/tmp_drill_clone_c2r2; (3) the drill and every other check, which read only the clone (and the
# review repository's code / reports / frozen files, the auditor's round-1 stdout and the pre-clone values in the
# scratch directory) -- nothing else under --work, nothing under results/, nothing of an earlier smoke directory.
# Scripts reused unchanged from round 1 / stage C: ic2_4_ckpt_hashes.py, ic2_4b_verify_driver.py, ic_w2_2_synthetic.py,
# ic_w2r2_4_data.py.
# Usage: bash metrix/e1-v1/audit/ic2r2_run_all.sh <python> <work dir> <scratch dir> <inputs dir>
PY="$1"; WORK="$2"; SCR="$3"; INPUTS="$4"
export PYTHONDONTWRITEBYTECODE=1
REPO=/home/user/OpenMythos
A=$REPO/metrix/e1-v1/audit
O=$A/stdout/impl_c2
CLONE=$A/tmp_drill_clone_c2r2
EARLY=$A/tmp_early_c2r2
BARE=$WORK/smoke_remote/leotree2020/OpenMythos.git
PRE=$SCR/ic2r2_precheck.json
LOG=$O/ic2r2_run_log.txt
mkdir -p "$O" "$SCR"
if [ -e "$LOG" ]; then echo "$LOG exists already: stop"; exit 1; fi
{
  echo "# data-auditor run log (stage C patch, round 2), $(date -u '+%Y-%m-%d %H:%M:%S UTC'); host $(hostname) (Claude Code cloud container, CPU only)"
  echo "# python: $PY ($($PY -c 'import sys; print(sys.version.split()[0])')); PYTHONDONTWRITEBYTECODE=1, -B with -I"
  echo "# review repository: HEAD $(git -C $REPO rev-parse HEAD), git write-tree $(git -C $REPO write-tree)"
  echo "# --work $WORK; scratch $SCR; inputs $INPUTS"
  echo "# sha256 of the scripts run:"
  (cd "$A" && sha256sum ic2r2_0_object.py ic2r2_1_precheck.py ic2r2_1b_vs_round1.py ic2r2_2_compare.py ic2r2_3_testiso.py ic2r2_5_earlystop.py \
     ic2r2_7_mutation.py termination_check_c2r2.py ic2_4_ckpt_hashes.py ic2_4b_verify_driver.py ic_w2_2_synthetic.py \
     ic_w2r2_4_data.py termination_check.py ic2r2_run_all.sh | sed 's/^/#   /')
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
echo "## phase 1 (before the clone): --work names, data files and checkpoints, the bare repository's run records, results/, the committed bundles of the round-1 and stage C smokes" >> "$LOG"
run ic2r2_1_precheck "$PY" -I -B "$A/ic2r2_1_precheck.py" "$REPO" "$WORK" "$SCR" "$PRE"
run ic2r2_4_ckpt_hashes "$PY" -I -B "$A/ic2_4_ckpt_hashes.py" "$SCR/ic2r2_run_checkpoints.json" "$WORK" "$SCR/ic2r2_ckpt_mine.json"
run ic2r2_4b_verify_driver env METRIX_INPUTS_DIR="$INPUTS" "$PY" -I -B "$A/ic2_4b_verify_driver.py" "$REPO" "$SCR/ic2r2_run_checkpoints.json" "$SCR/ic2r2_ckpt_mine.json" "$INPUTS" "$SCR"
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
run ic2r2_0_object "$PY" -I -B "$A/ic2r2_0_object.py" "$REPO" "$CLONE" "$BARE"
run ic2r2_termination_check "$PY" -I -B "$A/termination_check_c2r2.py" "$CLONE"
"$PY" -I -B "$A/termination_check_c2r2.py" "$CLONE" > "$SCR/ic2r2_termination_check_repeat.txt" 2>&1
if sed -n '2,$p' "$O/ic2r2_termination_check.txt" | head -n -1 | cmp -s - "$SCR/ic2r2_termination_check_repeat.txt"; then same=yes; else same=no; fi
echo "ic2r2_termination_check repeat run (second process, same clone): stdout identical to the first: $same" >> "$LOG"
run ic2r2_1b_vs_round1 "$PY" -I -B "$A/ic2r2_1b_vs_round1.py" "$O/termination_check_c2.txt" "$O/ic2r2_termination_check.txt" "$SCR/ic2r2_round1_bundle_clone" "$CLONE"
run ic2r2_2_synthetic "$PY" -I -B "$A/ic_w2_2_synthetic.py" "$CLONE"
run ic2r2_2_compare "$PY" -I -B "$A/ic2r2_2_compare.py" "$CLONE" "$SCR/ic2r2_round1_synthetic_gate_m.json" "$SCR/ic2r2_stageC_synthetic_gate_m.json" "$O/ic2_2_synthetic.txt" "$O/ic2r2_2_synthetic.txt"
run ic2r2_3_testiso "$PY" -I -B "$A/ic2r2_3_testiso.py" "$REPO" "$CLONE"
if [ -e "$EARLY" ]; then echo "early-stop directory exists already: stop" >> "$LOG"; exit 1; fi
run ic2r2_5_earlystop "$PY" -I -B "$A/ic2r2_5_earlystop.py" "$REPO" "$CLONE" "$EARLY" "$PY"
run ic2r2_6_data "$PY" -I -B "$A/ic_w2r2_4_data.py" "$REPO" "$CLONE" "$PRE"
run ic2r2_7_mutation "$PY" -I -B "$A/ic2r2_7_mutation.py" "$CLONE" "$SCR/ic2r2_mutation"
{
  echo "# git write-tree after the run: $(git -C $REPO write-tree)"
  echo "# drill clone after the run: HEAD $(git -C "$CLONE" rev-parse HEAD), status '$(git -C "$CLONE" status --porcelain)'"
  echo "# git status --short after the run:"
  git -C "$REPO" status --short
} >> "$LOG"
