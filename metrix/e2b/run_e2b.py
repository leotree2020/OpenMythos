"""The single entry point of METRIX E2B (the Owner's implementation task, part C2; E2B protocol section 12: segment T and
segments 1-8, TEST steps 10-13). The steps are in metrix_e2b.pipeline; RUNBOOK_A100_E2B.md gives the command sequence
on the A100.

  python run_e2b.py gpu-trial --inputs DIR --work DIR
        Segment T on the A100 that will run the formal run, after the Owner's approval of the rental and H
        (gpu_rental) is pushed: the GPU trial (protocol 12 segment T); gpu_trial/trial_record.json and
        gpu_trial/gpu_clock.json committed and pushed; ST20. Not part of the formal run; its GPU time is not counted
        in H (cap 0.5 h). One trial per machine; a redo on another machine needs one pushed approval of
        gpu_trial_redo per redo.
  python run_e2b.py gpu-trial --smoke --eval-units N --inputs DIR --work DIR [--skip-input d2_test_source]
        The same on the CPU with the random small model, into a throw-away smoke repository under <work>.
  python run_e2b.py formal --inputs DIR --work DIR
        On the A100, after a passing GPU trial on this machine: segments 1-8 (steps 1-9; every run's record committed
        and pushed after the run, every segment's records at its end), then the experiment record of steps 1-9;
        stops for the Owner's TEST approvals, or with ST23-ST27 after segment 8 (the selection freeze record with an
        empty TEST list). The program never waits between segments. There is no reduction option (mode.RunMode
        refuses any reduction in formal mode).
  python run_e2b.py smoke --eval-units N --inputs DIR --work DIR [--skip-input d2_test_source]
        CPU smoke test: segment T and segments 1-8 with a random small model of the protocol's class (designed check
        values, E2-I1), steps 10-11 only as refusals, the synthetic TEST stage (with excluded D1 TEST windows), the
        second experiment record and the termination self-check; records in the throw-away repository
        <work>/smoke_repo (pushed to the local bare repository <work>/smoke_remote/leotree2020/OpenMythos.git). Every
        output: SMOKE — NOT A RESULT. --skip-input (smoke only, E2-I13): an input key not checked (the MMLU test
        parquet is neither downloaded nor read on the CPU host).
  python run_e2b.py test-generate --inputs DIR --work DIR
        Step 10, after the Owner's approval of TEST generation is pushed: the TEST generator (python -m
        metrix_e2b.test_data) with --out <work>/test; the D1 TEST exclusions per domain are printed and recorded in
        the ST10 record.
  python run_e2b.py test-evaluate --inputs DIR --work DIR
        Step 11, after the data-auditor's TEST counts and the Owner's approval of TEST evaluation are pushed: TEST
        evaluated once; then the experiment record of steps 10-12.
  python run_e2b.py termination-check [--root DIR] [--include-auditor]
        Step 13, the Executor's self-check (every reported_values file and field present; PASS_EARLY_STOP for the
        early ends of protocol 14); the data-auditor's check in a fresh clone follows.

--inputs is the directory written by `python -m metrix_e2b.data fetch` and `python -m metrix_e2b.models fetch-config`
(smoke) or `fetch-model` (A100); --work is a directory outside the repository. Each command prints RESULT: PASS or
RESULT: FAIL; exit 0 only on PASS (an exception or a stop prints RESULT: FAIL and exits non-zero).

Copied from metrix/e1-v1b/run_v1b.py (commit b76a77d; SUBMISSION_NOTE.md) and rewritten for E2: segments 1-8, smoke
takes --eval-units only (no passes), --skip-input (E2-I13). E2B: copied from metrix/e2/run_e2.py (commit 45a0c52);
changed only the names (run_e2b.py, metrix_e2b, METRIX E2B, RUNBOOK_A100_E2B.md).
"""
import argparse
import sys
from pathlib import Path

E2 = Path(__file__).resolve().parent
SRC = E2 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metrix_e2b import mode as M           # noqa: E402
from metrix_e2b import pipeline as P       # noqa: E402
from metrix_e2b._cli import run_guarded    # noqa: E402

COMMANDS = ("gpu-trial", "formal", "smoke", "test-generate", "test-evaluate", "termination-check")


def parser():
    ap = argparse.ArgumentParser(prog="run_e2b.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in COMMANDS[:5]:
        x = sub.add_parser(name)
        if name == "gpu-trial":
            x.add_argument("--smoke", action="store_true", help="on the CPU with the smoke model (smoke repository)")
        if name in ("smoke", "gpu-trial"):
            x.add_argument("--eval-units", type=int, default=None, help="smoke only: units per evaluation part")
            x.add_argument("--skip-input", action="append", default=[],
                           help="smoke only (E2-I13): an input key left unchecked (d2_test_source)")
        x.add_argument("--inputs", required=True)
        x.add_argument("--work", required=True)
    t = sub.add_parser("termination-check")
    t.add_argument("--root", default=None)
    t.add_argument("--include-auditor", action="store_true")
    return ap


def build_mode(args):
    """smoke and gpu-trial --smoke: the smoke reduction (required); every other command: the formal mode (it has no
    reduction option)."""
    smoke = args.cmd == "smoke" or (args.cmd == "gpu-trial" and args.smoke)
    units = getattr(args, "eval_units", None)
    skip = tuple(getattr(args, "skip_input", ()) or ())
    if smoke:
        if units is None:
            sys.exit("smoke needs --eval-units")
        return M.smoke_mode(units), skip
    if units is not None or skip:
        sys.exit("--eval-units and --skip-input are smoke options only")
    return M.FORMAL_MODE, ()


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "termination-check":
        from metrix_e2b import termination as TM
        TM.main(["check"] + (["--root", a.root] if a.root else []) + (["--include-auditor"] if a.include_auditor else []))
        return
    mode, skip = build_mode(a)
    r = P.Run(mode, a.inputs, a.work, "cpu" if mode.smoke else "cuda", skip=skip)
    if a.cmd == "gpu-trial":
        ok, status = P.run_gpu_trial_command(r)
        print("gpu-trial%s: %s" % (" (smoke)" if mode.smoke else "", status))
    elif a.cmd == "smoke":
        from metrix_e2b import synthetic as SY
        ok, status = P.run_smoke(r, SY)
        print("smoke %s: %s" % ("completed" if ok else "stopped", status))
    elif a.cmd == "formal":
        ok, status = P.run_formal(r)
        print("formal %s: %s" % ("completed (segments 1-8)" if ok else "stopped", status))
    elif a.cmd == "test-generate":
        ok = P.run_test_generate(r) == 0
    else:
        ok, status = P.run_test_evaluate(r)
        print("test-evaluate %s: %s" % ("completed" if ok else "stopped or refused", status))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    run_guarded(main)
