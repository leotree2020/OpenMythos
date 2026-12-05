"""Inputs of the three termination-check drills (Implementation Task Order V1.0 (E1-V1B), part 2, item 3): three
throw-away smoke repositories, each with its local bare remote, written by the implementation's own code on the CPU
with the smoke model and the designed check values (no model weights, no TEST data). This script only makes the
inputs; the drills themselves are the data-auditor's, with its own script, on fresh clones of the three remotes.

  normal    run_v1b.py smoke (subprocess): segment T, segments 1-7, the experiment record of steps 1-9, the TEST
            commands as refusals, the synthetic TEST stage, the experiment record of steps 10-12 (v1b 14: PASS).
  declined  segments 1-7 as the command formal runs them (pipeline.segments_1_to_7, then the experiment record of
            steps 1-9 as pipeline.run_formal writes it), then the Owner's decision not to approve TEST written as
            approvals/02_test_declined.md and pushed (v1b 14 case (b): PASS_EARLY_STOP, steps 10-12 NOT_PRODUCED).
  st21      as declined, but the designed a_q of the main experiment's F is capped at 79/100, so every F seed is
            NOT_REACHED (NEVER) at t = 0.80: seed 101 ends the method (202 and 303 NOT_RUN), F is not comparable at
            0.80 after segment 4 -> ST21; step 9 still runs; the run ends with ST21 (v1b 13, 14 case (a)/(c):
            PASS_EARLY_STOP).

The run setup of declined and st21 is that of the command smoke (pipeline.run_smoke: init_smoke_repo, the GPU trial
on the CPU, the designed check values) followed by the formal run's stop handling (pipeline.run_formal); the formal
command itself cannot run in smoke mode (it needs the pushed gpu_rental approval of the real repository).

  python metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py --inputs DIR --out DIR     (prints one line per drill)
"""
import argparse
import json
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

V1B = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(V1B / "src"))

from metrix_e1v1b import frozen as FZ  # noqa: E402
from metrix_e1v1b import mode as M  # noqa: E402
from metrix_e1v1b import pipeline as P  # noqa: E402
from metrix_e1v1b import synthetic as SY  # noqa: E402
from metrix_e1v1b import termination as TM  # noqa: E402
from metrix_e1v1b import testgate as TG  # noqa: E402
from metrix_e1v1b.errors import ProtocolStop  # noqa: E402

F_CAP = Fraction(79, 100)
DECLINED = "\n".join([
    "# 02_test_declined", "", "| 项 | 值 |", "|---|---|", "| 序号 | 02 |",
    "| 事件 | test_declined(演练输入:Owner 不批准 TEST 生成与评测) |",
    "| 收到时间(UTC) | 2026-12-05 01:02:03 UTC |", "| 收到时间(JST) | 2026-12-05 10:02:03 JST |", "| 条件 | 无 |", "",
    "=====", "", "(演练输入,不是 Owner 的消息)Owner:不批准 TEST 生成与 TEST 评测。", "", "=====", ""])


def capped(spec, q):
    a = SY.smoke_acquisition(spec, q)
    return min(a, F_CAP) if spec.code == "F" else a


def formal_like(inputs, work, acq):
    """segments 1-7 in smoke mode with run_formal's stop handling; returns (the Run, the stop dict or None)."""
    r = P.Run(M.smoke_mode(1, 1), inputs, work, "cpu")
    P.init_smoke_repo(r)
    r.code_commit = TG._git(r.root, "rev-parse", "HEAD").stdout.strip()
    r.device_info = r.device_check()
    P.run_gpu_trial(r)
    r.smoke_acq = acq
    stop, status, nxt = None, "NOT_TESTED", "drill input: the Owner decides on TEST"
    try:
        P.segments_1_to_7(r)
    except ProtocolStop as e:
        status, stop = e.status or "NOT_TESTED", dict(P.stop_dict(e), step=r.current_step)
        nxt = "drill input: termination check (stop %s)" % e.stop
        r.log("STOP: %s" % e)
    P.final_record(r, "steps1-9", status, P.actual_of(r), nxt, stop)
    return r, stop


def push_declined(r):
    rel = FZ.V1B_REL + "/approvals/02_test_declined.md"
    (r.out_root / rel).parent.mkdir(parents=True, exist_ok=True)
    (r.out_root / rel).write_text(DECLINED, encoding="utf-8")
    for args in (["add", "--", rel], ["commit", "-q", "-m", "SMOKE (not a result): drill input, the Owner's decision "
                                                           "test_declined"], ["push", "-q", "origin", "HEAD"]):
        subprocess.run(["git", "-C", str(r.out_root), *P.SMOKE_GIT, *args], check=True, capture_output=True)


def summary(name, repo, fz):
    """The drill's repository, remote and heads, and the Executor's self-check on it (termination.check; for the
    record only: the drill is the data-auditor's own check)."""
    remote = repo.parent / P.SMOKE_REMOTE_DIR / "leotree2020" / "OpenMythos.git"
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    remote_head = subprocess.run(["git", "-C", str(remote), "rev-parse", fz.branch], capture_output=True,
                                 text=True).stdout.strip()
    self_check = TM.check(fz, repo)
    return {"drill": name, "repository": str(repo), "remote": str(remote), "head": head, "remote_head": remote_head,
            "executor_self_check": self_check["result"],
            "not_produced": len(self_check.get("not_produced", [])), "not_run": len(self_check.get("not_run", []))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    cmd = [sys.executable, str(V1B / "run_v1b.py"), "smoke", "--steps-per-pass", "1", "--eval-units", "1",
           "--inputs", a.inputs, "--work", str(out / "normal")]
    rc = subprocess.run(cmd, cwd=str(V1B.parents[1]), capture_output=True, text=True)
    (out / "normal_smoke_stdout.txt").write_text(rc.stdout + rc.stderr, encoding="utf-8")
    print("normal: run_v1b.py smoke exit %d; last line %r" % (rc.returncode, rc.stdout.rstrip().splitlines()[-1]))
    fz = FZ.load()
    rows.append(summary("normal", out / "normal" / P.SMOKE_REPO_DIR, fz))
    r, stop = formal_like(a.inputs, out / "declined", SY.smoke_acquisition)
    if stop is not None:
        raise SystemExit("declined: unexpected stop %r" % stop)
    push_declined(r)
    rows.append(summary("declined", r.out_root, r.fz))
    r, stop = formal_like(a.inputs, out / "st21", capped)
    if stop is None or stop.get("code") != "ST21":
        raise SystemExit("st21: expected ST21, got %r" % stop)
    rows.append(summary("st21", r.out_root, r.fz))
    for x in rows:
        print(json.dumps(x, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
