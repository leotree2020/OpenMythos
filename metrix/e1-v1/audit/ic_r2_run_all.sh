#!/bin/sh
# Runs the data-auditor's round-2 scripts (E1-V1 implementation stage C, first work commit, review tree 45330bd7) and
# writes each script's complete stdout + stderr to audit/stdout/impl_c/<name>.txt and the commands, exit codes and
# environment to audit/stdout/impl_c/ic_r2_run_log.txt. The throw-away repositories under $IC_R2_TMP are rebuilt.
# Usage: sh metrix/e1-v1/audit/ic_r2_run_all.sh PYTHON INPUTS_DIR
set -u
PY="$1"
export METRIX_INPUTS_DIR="$2"
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../../.." && pwd)
OUT="$HERE/stdout/impl_c"
export IC_R2_TMP="${IC_R2_TMP:-/tmp/claude-0/-home-user-OpenMythos/b3551989-af9a-5082-b503-8ce41f0ead69/scratchpad/ic_r2_audit}"
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0
mkdir -p "$OUT"
rm -rf "$IC_R2_TMP"
mkdir -p "$IC_R2_TMP"
LOG="$OUT/ic_r2_run_log.txt"
{
  echo "date -u: $(date -u '+%Y-%m-%d %H:%M:%S UTC')"
  echo "host: $(hostname) ($(uname -srm)); CPU only: $(nvidia-smi -L 2>&1 | head -1)"
  echo "python: $PY ($("$PY" -c 'import sys, torch, transformers; print(sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__, "cuda", torch.cuda.is_available())'))"
  echo "git: $(git --version); repository $REPO; HEAD $(git -C "$REPO" rev-parse HEAD); staged tree $(git -C "$REPO" write-tree)"
  echo "METRIX_INPUTS_DIR=$METRIX_INPUTS_DIR; IC_R2_TMP=$IC_R2_TMP"
} > "$LOG"
run() {
  name="$1"; shift
  start=$(date -u '+%H:%M:%S')
  (cd "$REPO" && "$PY" "$@") > "$OUT/$name.txt" 2>&1
  rc=$?
  echo "$start UTC  cd $REPO && $PY $* > metrix/e1-v1/audit/stdout/impl_c/$name.txt 2>&1  -> exit $rc; $(tail -1 "$OUT/$name.txt")" >> "$LOG"
}
run ic_r2_0_object metrix/e1-v1/audit/ic_r2_0_object.py
run ic_r2_1_runs metrix/e1-v1/audit/ic_r2_1_runs.py
run ic_r2_2_paths metrix/e1-v1/audit/ic_r2_2_paths.py
run ic_r2_3_scope metrix/e1-v1/audit/ic_r2_3_scope.py
for s in ic_1_interp_gate_m ic_2_ib24 ic_3_ib47 ic_5_termination; do
  run "ic_r2_rerun_$s" metrix/e1-v1/audit/ic_r2_rerun.py "$s.py"
done
run ic_r2_5_testpaths metrix/e1-v1/audit/ic_r2_5_testpaths.py
echo "end: $(date -u '+%Y-%m-%d %H:%M:%S UTC')" >> "$LOG"
cat "$LOG"
