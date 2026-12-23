#!/bin/sh
# Runs the data-auditor's ic_* scripts (E1-V1 implementation stage C, first work commit, round 1) and writes each
# script's complete stdout + stderr to audit/stdout/impl_c/<script>.txt and the commands, exit codes and environment
# to audit/stdout/impl_c/ic_run_log.txt. The throw-away repositories under $IC_TMP are rebuilt from scratch.
# Usage: sh metrix/e1-v1/audit/ic_run_all.sh PYTHON INPUTS_DIR
set -u
PY="$1"
export METRIX_INPUTS_DIR="$2"
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
OUT="$HERE/stdout/impl_c"
export IC_TMP="${IC_TMP:-/tmp/claude-0/-home-user-OpenMythos/b3551989-af9a-5082-b503-8ce41f0ead69/scratchpad/ic_audit}"
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0
mkdir -p "$OUT"
rm -rf "$IC_TMP"
mkdir -p "$IC_TMP"
LOG="$OUT/ic_run_log.txt"
{
  echo "date -u: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  echo "host: $(hostname) ($(uname -srm)); CPU only: $(nvidia-smi -L 2>&1 | head -1)"
  echo "python: $PY ($("$PY" -c 'import sys, torch, transformers; print(sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__, "cuda", torch.cuda.is_available())'))"
  echo "git: $(git --version); repository $REPO; HEAD $(git -C "$REPO" rev-parse HEAD); staged tree $(git -C "$REPO" write-tree)"
  echo "METRIX_INPUTS_DIR=$METRIX_INPUTS_DIR; IC_TMP=$IC_TMP"
} > "$LOG"
for s in ic_0_object ic_1_interp_gate_m ic_2_ib24 ic_3_ib47 ic_4_testpaths ic_5_termination ic_6_runs_ignored; do
  start=$(date -u '+%H:%M:%S')
  (cd "$REPO" && "$PY" "metrix/e1-v1/audit/$s.py") > "$OUT/$s.txt" 2>&1
  rc=$?
  echo "$start UTC  cd $REPO && $PY metrix/e1-v1/audit/$s.py > metrix/e1-v1/audit/stdout/impl_c/$s.txt 2>&1  -> exit $rc; $(tail -1 "$OUT/$s.txt")" >> "$LOG"
done
echo "end: $(date -u '+%Y-%m-%d %H:%M:%S UTC')" >> "$LOG"
cat "$LOG"
