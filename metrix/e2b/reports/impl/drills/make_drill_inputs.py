"""Inputs of the two termination-check drills of the E2B implementation (the Owner's three-in-one message, part C5:
"data-auditor 演练两次（正常结束；COARSE_JUMP 触发的 ST23）"): two throw-away smoke repositories, each with its local
bare remote, written by the implementation's own code on the CPU with the smoke model and the designed check values
(synthetic.Designed, E2B-I1; no model weights, no TEST data). This script only makes the inputs; the drills themselves
are the data-auditor's, with its own script, on fresh clones of the two remotes.

  normal             run_e2b.py smoke (subprocess): segment T, segments 1-8, the experiment record of steps 1-9, the
                     TEST commands as refusals, the synthetic TEST stage (D1 TEST: books position 131 excluded by L8,
                     c4 position 160 excluded by L6; synthetic.SYNTHETIC_EXCLUSIONS), the experiment record of steps
                     10-12 (E2B 14: PASS).
  st23_coarse_jump   segments 1-8 as the command formal runs them (pipeline.segments_1_to_8, then the experiment record
                     of steps 1-9 as pipeline.run_formal writes it) with one designed trajectory changed: F stage 1 of
                     seed 202 has Acq1 64/240 before step 6 and 200/240 from step 6, so its first coarse check (step 6)
                     reads a >= 4/5: COARSE_JUMP (E2B 6.3 item 3: saved and fully evaluated, NOT_REACHED), and ST23
                     stops the run in segment 2 (E2B 11.2); every later run NOT_RUN with the trigger F-stage1-202 and
                     the reason COARSE_JUMP; the selection freeze record with an empty TEST list; final status
                     NOT_REACHED (E2B 14 case (a): PASS_EARLY_STOP, steps 10-12 NOT_PRODUCED). The same designed values
                     as tests/test_scenarios.py scenario 10.

The run setup of st23_coarse_jump is that of the command smoke (pipeline.run_smoke: init_smoke_repo, the GPU trial on
the CPU, the designed check values) followed by the formal run's stop handling (pipeline.run_formal); the formal command
itself cannot run in smoke mode (it needs the pushed gpu_rental approval of the real repository).

  python metrix/e2b/reports/impl/drills/make_drill_inputs.py --inputs DIR --out DIR [--drills normal,st23_coarse_jump]
      (prints one line per drill; default: both)

Copied from metrix/e2/reports/impl/drills/make_drill_inputs.py (commit 45a0c52) and changed for E2B: the package
metrix_e2b and run_e2b.py; the drills normal (unchanged) and st23_coarse_jump (new; E2's declined, no_forgetting and
st10_d1 are not part of the E2B task).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

E2 = Path(__file__).resolve().parents[3]          # metrix/e2b
sys.path.insert(0, str(E2 / "src"))

from metrix_e2b import frozen_e2 as FE  # noqa: E402
from metrix_e2b import mode as M  # noqa: E402
from metrix_e2b import pipeline as P  # noqa: E402
from metrix_e2b import synthetic as SY  # noqa: E402
from metrix_e2b import termination as TM  # noqa: E402
from metrix_e2b import testgate as TG  # noqa: E402
from metrix_e2b.errors import ProtocolStop  # noqa: E402

EVAL_UNITS = 2
SKIP = ("d2_test_source",)            # E2-I13 (applies to E2B): the MMLU test parquet is neither downloaded nor read on the CPU host
ST23_COARSE_JUMP = {("F-stage1", 202): lambda q: (64 if q < 6 else 200, 40)}   # tests/test_scenarios.py scenario 10
DRILLS = ("normal", "st23_coarse_jump")


def new_run(inputs, work, overrides=None):
    r = P.Run(M.smoke_mode(EVAL_UNITS), inputs, work, "cpu", skip=SKIP)
    r.designed = SY.Designed(overrides)
    return r


def formal_like(inputs, work, overrides=None):
    """Segments 1-8 in smoke mode with run_formal's stop handling; returns (the Run, the stop dict or None)."""
    r = new_run(inputs, work, overrides)
    P.init_smoke_repo(r)
    r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
    r.device_info = r.device_check()
    P.run_gpu_trial(r)
    stop, status, nxt = None, "NOT_TESTED", "drill input: the Owner decides on TEST"
    try:
        P.segments_1_to_8(r)
    except ProtocolStop as e:
        status, stop = e.status or "NOT_TESTED", dict(P.stop_dict(e), step=getattr(e, "stop_step", r.current_step))
        nxt = "drill input: termination check (stop %s)" % e.stop
        r.log("STOP: %s" % e)
    P.final_record(r, "steps1-9", status, P.actual_of(r), nxt, stop)
    return r, stop


def summary(name, repo, fz):
    """The drill's repository, remote and heads, and the Executor's self-check on it (termination.check; for the
    record only: the drill is the data-auditor's own check)."""
    remote = repo.parent / P.SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    remote_head = subprocess.run(["git", "-C", str(remote), "rev-parse", fz.branch], capture_output=True,
                                 text=True).stdout.strip()
    self_check = TM.check(fz, repo)
    return {"drill": name, "repository": str(repo), "remote": str(remote), "head": head, "remote_head": remote_head,
            "executor_self_check": self_check["result"], "problems": len(self_check.get("problems", [])),
            "not_produced": len(self_check.get("not_produced", [])), "not_run": len(self_check.get("not_run", []))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--drills", default="normal,st23_coarse_jump")
    a = ap.parse_args(argv)
    drills = a.drills.split(",")
    if not drills or any(d not in DRILLS for d in drills):
        raise SystemExit("--drills: a comma-separated list of %s" % ", ".join(DRILLS))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    fz = FE.load()
    rows = []
    if "normal" in drills:
        cmd = [sys.executable, str(E2 / "run_e2b.py"), "smoke", "--eval-units", str(EVAL_UNITS), "--inputs", a.inputs,
               "--work", str(out / "normal")] + [x for s in SKIP for x in ("--skip-input", s)]
        rc = subprocess.run(cmd, cwd=str(E2.parents[1]), capture_output=True, text=True)
        (out / "normal_smoke_stdout.txt").write_text(rc.stdout + rc.stderr, encoding="utf-8")
        print("normal: run_e2b.py smoke exit %d; last line %r" % (rc.returncode, rc.stdout.rstrip().splitlines()[-1]))
        if rc.returncode != 0:
            raise SystemExit("normal: the smoke run failed")
        rows.append(summary("normal", out / "normal" / P.SMOKE_REPO_DIR, fz))
    if "st23_coarse_jump" in drills:
        r, stop = formal_like(a.inputs, out / "st23_coarse_jump", ST23_COARSE_JUMP)
        if stop is None or stop.get("code", stop.get("stop")) != "ST23":
            raise SystemExit("st23_coarse_jump: expected the stop ST23, got %r" % (stop,))
        e = r.runs["F-stage1-202"]
        if e["outcome"] != "COARSE_JUMP" or e["steps"] != 6:
            raise SystemExit("st23_coarse_jump: F-stage1-202 %r at %r, expected COARSE_JUMP at 6" % (e["outcome"], e["steps"]))
        rows.append(summary("st23_coarse_jump", r.out_root, r.fz))
    for x in rows:
        print(json.dumps(x, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
