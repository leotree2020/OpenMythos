#!/bin/bash
# data-auditor, stage D patch (staged tree fcd54380), round 1: runs every check and writes the complete stdout of each
# into metrix/e1-v1/audit/stdout/impl_d/id_*.txt. CPU only; the auditor's random small model only (no real model
# weights); no TEST read, generated or counted (the "TEST" rows of id_3 are in-memory copies of DEV rows).
# Order: (1) the checks that read --work (names, data files) and the repository's aborted/ (git objects), and the checks
# that run on the scratch copy of the DEV data, BEFORE the clone; (2) git clone of the new bare repository into
# metrix/e1-v1/audit/tmp_drill_clone_d; (3) the drill and the other checks, which read only the clone (and the review
# repository's code / reports / frozen files and the pre-clone values in the scratch directory) -- nothing else under
# --work, nothing under results/ or aborted/, nothing of an earlier smoke directory.
# Script reused unchanged from stage C: ic_w2r2_4_data.py.
# Usage: bash metrix/e1-v1/audit/id_run_all.sh <python> <work dir> <scratch dir> <inputs dir>
PY="$1"; WORK="$2"; SCR="$3"; INPUTS="$4"
export PYTHONDONTWRITEBYTECODE=1
REPO=/home/user/OpenMythos
A=$REPO/metrix/e1-v1/audit
O=$A/stdout/impl_d
CLONE=$A/tmp_drill_clone_d
BARE=$WORK/smoke_remote/leotree2020/OpenMythos.git
PRE=$SCR/id_precheck.json
LOG=$O/id_run_log.txt
mkdir -p "$O" "$SCR"
if [ -e "$LOG" ]; then echo "$LOG exists already: stop"; exit 1; fi
{
  echo "# data-auditor run log (stage D patch, round 1), $(date -u '+%Y-%m-%d %H:%M:%S UTC'); host $(hostname) (Claude Code cloud container, CPU only)"
  echo "# python: $PY ($($PY -c 'import sys, torch, transformers; print(sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__, "cuda available", torch.cuda.is_available())')); PYTHONDONTWRITEBYTECODE=1, -B with -I"
  echo "# review repository: HEAD $(git -C $REPO rev-parse HEAD), git write-tree $(git -C $REPO write-tree)"
  echo "# --work $WORK; scratch $SCR; inputs $INPUTS"
  echo "# sha256 of the scripts run:"
  (cd "$A" && sha256sum id_lib.py id_0_object.py id_1_precheck.py id_2_d2_bitwise.py id_3_testload.py id_4_memory.py \
     id_4b_preflight_record.py id_5_aborted.py id_7_testiso.py id_8_mutation.py termination_check_d.py ic_w2r2_4_data.py \
     termination_check_c2r2.py id_run_all.sh | sed 's/^/#   /')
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
echo "## phase 1 (before the clone): --work names and data files (item 6, item 7 (a)), the repository's results/ and aborted/ (item 5), and the checks on the scratch copy of the DEV data (items 2, 3, 4 (a)(c))" >> "$LOG"
run id_1_precheck "$PY" -I -B "$A/id_1_precheck.py" "$REPO" "$WORK" "$SCR" "$PRE"
run id_5_aborted "$PY" -I -B "$A/id_5_aborted.py" "$REPO"
run id_2_d2_bitwise "$PY" -I -B "$A/id_2_d2_bitwise.py" "$SCR/id_data" "$INPUTS" "$SCR"
run id_3_testload "$PY" -I -B "$A/id_3_testload.py" "$SCR/id_data" "$INPUTS"
run id_4_memory "$PY" -I -B "$A/id_4_memory.py" "$SCR/id_data" "$INPUTS" "$SCR"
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
run id_0_object "$PY" -I -B "$A/id_0_object.py" "$REPO" "$CLONE" "$BARE"
run id_termination_check "$PY" -I -B "$A/termination_check_d.py" "$CLONE"
"$PY" -I -B "$A/termination_check_d.py" "$CLONE" > "$SCR/id_termination_check_repeat.txt" 2>&1
if sed -n '2,$p' "$O/id_termination_check.txt" | head -n -1 | cmp -s - "$SCR/id_termination_check_repeat.txt"; then same=yes; else same=no; fi
echo "id_termination_check repeat run (second process, same clone): stdout identical to the first: $same" >> "$LOG"
run id_4b_preflight_record "$PY" -I -B "$A/id_4b_preflight_record.py" "$CLONE" "$REPO"
run id_6_data "$PY" -I -B "$A/ic_w2r2_4_data.py" "$REPO" "$CLONE" "$PRE"
run id_7_testiso "$PY" -I -B "$A/id_7_testiso.py" "$REPO" "$CLONE"
run id_8_mutation "$PY" -I -B "$A/id_8_mutation.py" "$CLONE" "$SCR/id_mutation"
{
  echo "# git write-tree after the run: $(git -C $REPO write-tree)"
  echo "# drill clone after the run: HEAD $(git -C "$CLONE" rev-parse HEAD), status '$(git -C "$CLONE" status --porcelain)'"
  echo "# git status --short after the run:"
  git -C "$REPO" status --short
} >> "$LOG"
