"""The single entry point of METRIX E1-V1 (Implementation Task Order V1.0, sections 4, 7 and 8; protocol v1 section 10,
steps 1-13). The steps are in metrix_e1v1.pipeline; RUNBOOK_A100_V1.md gives the command sequence on the A100.

  python run_v1.py formal --inputs DIR --work DIR
        On the A100: steps 1-9 (every record committed and pushed), then the experiment record of steps 1-9; stops for
        the Owner's TEST approvals. There is no reduction option: the contract's steps and evaluation sets are the
        only ones (mode.RunMode refuses any reduction in formal mode).
  python run_v1.py smoke --steps-per-pass N --eval-units N --inputs DIR --work DIR
        CPU smoke test (Task Order section 7): steps 1-9 with a random small model of the protocol's class, N optimizer
        steps per pass and N units per evaluation part; steps 10-11 only as refusals; the synthetic TEST stage and the
        designed run of 6.4-6.8 and 9.3-9.4; records in the throw-away repository <work>/smoke_repo (pushed to the
        local bare repository <work>/smoke_remote/leotree2020/OpenMythos.git). Every output: SMOKE — NOT A RESULT.
  python run_v1.py test-generate --inputs DIR --work DIR
        Step 10, after the Owner's approval of TEST generation is pushed: the TEST generator (python -m
        metrix_e1v1.test_data) with --out <work>/test.
  python run_v1.py test-evaluate --inputs DIR --work DIR
        Step 11, after the data-auditor's TEST counts and the Owner's approval of TEST evaluation are pushed: TEST
        evaluated once; then the experiment record of steps 10-12.
  python run_v1.py termination-check [--root DIR] [--include-auditor]
        Step 13, the Executor's self-check (every reported_values file and field present); the data-auditor's check
        in a fresh clone follows.

--inputs is the directory written by `python -m metrix_e1v1.data fetch` and `python -m metrix_e1v1.models
fetch-config` (smoke) or `fetch-model` (A100); --work is a directory outside the repository. Each command prints
RESULT: PASS or RESULT: FAIL; exit 0 only on PASS (an exception or a stop prints RESULT: FAIL and exits non-zero).
"""
import argparse
import sys
from pathlib import Path

V1 = Path(__file__).resolve().parent
SRC = V1 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metrix_e1v1 import mode as M           # noqa: E402
from metrix_e1v1 import pipeline as P       # noqa: E402
from metrix_e1v1._cli import run_guarded    # noqa: E402

COMMANDS = ("formal", "smoke", "test-generate", "test-evaluate", "termination-check")


def parser():
    ap = argparse.ArgumentParser(prog="run_v1.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in COMMANDS[:4]:
        x = sub.add_parser(name)
        if name == "smoke":
            x.add_argument("--steps-per-pass", type=int, required=True, help="smoke only: optimizer steps per pass")
            x.add_argument("--eval-units", type=int, required=True, help="smoke only: units per evaluation part")
        x.add_argument("--inputs", required=True)
        x.add_argument("--work", required=True)
    t = sub.add_parser("termination-check")
    t.add_argument("--root", default=None)
    t.add_argument("--include-auditor", action="store_true")
    return ap


def build_mode(args):
    """smoke: the smoke reductions; every other command: the formal mode (it has no reduction option)."""
    return M.smoke_mode(args.steps_per_pass, args.eval_units) if args.cmd == "smoke" else M.FORMAL_MODE


def main(argv=None):
    a = parser().parse_args(argv)
    if a.cmd == "termination-check":
        from metrix_e1v1 import termination as TM
        TM.main(["check"] + (["--root", a.root] if a.root else []) + (["--include-auditor"] if a.include_auditor else []))
        return
    mode = build_mode(a)
    r = P.Run(mode, a.inputs, a.work, "cpu" if mode.smoke else "cuda")
    if a.cmd == "smoke":
        from metrix_e1v1 import synthetic as SY
        ok, status = P.run_smoke(r, SY)
        print("smoke %s: %s" % ("completed" if ok else "stopped", status))
    elif a.cmd == "formal":
        ok, status = P.run_formal(r)
        print("formal %s: %s" % ("completed (steps 1-9)" if ok else "stopped", status))
    elif a.cmd == "test-generate":
        ok = P.run_test_generate(r) == 0
    else:
        ok, status = P.run_test_evaluate(r)
        print("test-evaluate %s: %s" % ("completed" if ok else "stopped or refused", status))
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    run_guarded(main)
