"""Inputs of the three termination-check drills of the E2 implementation (the Owner's implementation task, part C5;
stop-point-1 ruling B4c: at least one drill has an excluded D1 TEST window): three throw-away smoke repositories, each
with its local bare remote, written by the implementation's own code on the CPU with the smoke model and the designed
check values (synthetic.Designed, E2-I1; no model weights, no TEST data). This script only makes the inputs; the drills
themselves are the data-auditor's, with its own script, on fresh clones of the three remotes.

  normal         run_e2.py smoke (subprocess): segment T, segments 1-8, the experiment record of steps 1-9, the TEST
                 commands as refusals, the synthetic TEST stage (D1 TEST: books position 131 excluded by L8, c4
                 position 160 excluded by L6; synthetic.SYNTHETIC_EXCLUSIONS), the experiment record of steps 10-12
                 (E2 14: PASS).
  declined       segments 1-8 as the command formal runs them (pipeline.segments_1_to_8, then the experiment record of
                 steps 1-9 as pipeline.run_formal writes it), then the Owner's decision not to approve TEST written as
                 approvals/02_test_declined.md and pushed (E2 14 keeping v1b 14 case (b): PASS_EARLY_STOP, steps
                 10-12 NOT_PRODUCED).
  no_forgetting  pipeline.run_smoke with one designed trajectory changed: F-seq stage 2 Acq1 = 196 - q (instead of
                 196 - 3q), so every F-seq seed stops at q = 21 (Acq2 208/240) with Acq1 175/240, the mean DEV
                 forgetting is (196 - 175)/240 = 7/80 < 1/10 and ST25 stops the run at the end of segment 3; segments
                 4-7 do not run (NOT_RUN), step 9 still runs with an empty TEST list; final status NO_FORGETTING
                 (E2 11.2 ST25; 14 case (a): PASS_EARLY_STOP).
  st10_d1        (implementation-ruling patch, Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md part C
                 item 4; E2-I7 (a)) segments 1-8 and the experiment record of steps 1-9 as in declined; then step 10
                 stopping with the ST10 of the D1 TEST exclusion: made-up D1 TEST rows (synthetic.synthetic_d1_test,
                 no TEST data) with 16 windows of c4 excluded by L6 (59 kept) go through damage_e2.d1_test_core, which
                 raises ST10; the generator's stop handling (test_data.record_stop: the stop file, and the st10 record
                 with only the stop and the per-domain values, committed and pushed) and the experiment record of
                 steps 10-12 as test-generate writes it (pipeline.record_test_generate_stop). E2 14 case (a): ST10 at
                 step 10, PASS_EARLY_STOP; steps 11-12 NOT_PRODUCED; the st10 record's other fields NOT_PRODUCED.

The run setup of declined is that of the command smoke (pipeline.run_smoke: init_smoke_repo, the GPU trial on the CPU,
the designed check values) followed by the formal run's stop handling (pipeline.run_formal); the formal command itself
cannot run in smoke mode (it needs the pushed gpu_rental approval of the real repository).

  python metrix/e2/reports/impl/drills/make_drill_inputs.py --inputs DIR --out DIR [--drills normal,st10_d1]
      (prints one line per drill; default: normal, declined, no_forgetting)

New file (modelled on metrix/e1-v1b/reports/impl/drills/make_drill_inputs.py, commit b76a77d: v1b's st21 drill is
replaced by no_forgetting; the eval-unit option and the skipped MMLU test parquet are E2's, E2-I13).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

E2 = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(E2 / "src"))

from metrix_e2 import approvals as AP  # noqa: E402
from metrix_e2 import contract_e2 as CE  # noqa: E402
from metrix_e2 import damage_data as DD  # noqa: E402
from metrix_e2 import frozen_e2 as FE  # noqa: E402
from metrix_e2 import mode as M  # noqa: E402
from metrix_e2 import pipeline as P  # noqa: E402
from metrix_e2 import synthetic as SY  # noqa: E402
from metrix_e2 import termination as TM  # noqa: E402
from metrix_e2 import test_data as TD  # noqa: E402
from metrix_e2 import testgate as TG  # noqa: E402
from metrix_e2.errors import ProtocolStop  # noqa: E402

EVAL_UNITS = 2
SKIP = ("d2_test_source",)            # E2-I13: the MMLU test parquet is neither downloaded nor read on the CPU host
NO_FORGETTING = {"F-seq.stage2": lambda q: (196 - q, 40 + 8 * q)}
ST10_D1_EXCLUSIONS = tuple((1, 125 + k, "L6") for k in range(16))     # c4: 16 windows excluded, 59 kept
DRILLS = ("normal", "declined", "no_forgetting", "st10_d1")
DECLINED = "\n".join([
    "# 02_test_declined", "", "| 项 | 值 |", "|---|---|", "| 序号 | 02 |",
    "| 事件 | test_declined(演练输入:Owner 不批准 TEST 生成与评测) |",
    "| 收到时间(UTC) | 2026-12-06 01:02:03 UTC |", "| 收到时间(JST) | 2026-12-06 10:02:03 JST |", "| 条件 | 无 |", "",
    "=====", "", "(演练输入,不是 Owner 的消息)Owner:不批准 TEST 生成与 TEST 评测。", "", "=====", ""])


def new_run(inputs, work, overrides=None):
    r = P.Run(M.smoke_mode(EVAL_UNITS), inputs, work, "cpu", skip=SKIP)
    r.designed = SY.Designed(overrides)
    return r


def formal_like(inputs, work):
    """Segments 1-8 in smoke mode with run_formal's stop handling; returns (the Run, the stop dict or None)."""
    r = new_run(inputs, work)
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


def push_declined(r):
    rel = AP.APPROVALS_REL + "/02_test_declined.md"
    AP.parse(rel, DECLINED.encode("utf-8"))            # the layout of approvals/TEMPLATE.md
    (r.out_root / rel).parent.mkdir(parents=True, exist_ok=True)
    (r.out_root / rel).write_text(DECLINED, encoding="utf-8")
    for args in (["add", "--", rel], ["commit", "-q", "-m", "SMOKE (not a result): drill input, the Owner's decision "
                                                           "test_declined"], ["push", "-q", "origin", "HEAD"]):
        subprocess.run(["git", "-C", str(r.out_root), *P.SMOKE_GIT, *args], check=True, capture_output=True)


def st10_d1(r):
    """The step-10 stop of the drill st10_d1 (module docstring) on the Run `r` after its steps 1-9."""
    try:
        SY.synthetic_d1_test(CE.load(r.fz), ST10_D1_EXCLUSIONS)
    except DD.ST10Error as e:
        stop_file = r.work / ("test_generate_stop_%s.json" % r.started)
        TD.record_stop(stop_file, e, r.fz, r.out_root)
        P.record_test_generate_stop(r, json.loads(stop_file.read_text(encoding="utf-8")))
        return
    raise SystemExit("st10_d1: the D1 TEST exclusion did not stop with ST10")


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
    ap.add_argument("--drills", default="normal,declined,no_forgetting")
    a = ap.parse_args(argv)
    drills = a.drills.split(",")
    if not drills or any(d not in DRILLS for d in drills):
        raise SystemExit("--drills: a comma-separated list of %s" % ", ".join(DRILLS))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=False)
    fz = FE.load()
    rows = []
    if "normal" in drills:
        cmd = [sys.executable, str(E2 / "run_e2.py"), "smoke", "--eval-units", str(EVAL_UNITS), "--inputs", a.inputs,
               "--work", str(out / "normal")] + [x for s in SKIP for x in ("--skip-input", s)]
        rc = subprocess.run(cmd, cwd=str(E2.parents[1]), capture_output=True, text=True)
        (out / "normal_smoke_stdout.txt").write_text(rc.stdout + rc.stderr, encoding="utf-8")
        print("normal: run_e2.py smoke exit %d; last line %r" % (rc.returncode, rc.stdout.rstrip().splitlines()[-1]))
        if rc.returncode != 0:
            raise SystemExit("normal: the smoke run failed")
        rows.append(summary("normal", out / "normal" / P.SMOKE_REPO_DIR, fz))
    if "declined" in drills:
        r, stop = formal_like(a.inputs, out / "declined")
        if stop is not None:
            raise SystemExit("declined: unexpected stop %r" % stop)
        push_declined(r)
        rows.append(summary("declined", r.out_root, r.fz))
    if "no_forgetting" in drills:
        r = new_run(a.inputs, out / "no_forgetting", NO_FORGETTING)
        ok, status = P.run_smoke(r, SY)
        rep = json.loads((r.out_root / FE.E2_REL / "smoke" / "smoke_report.json").read_text(encoding="utf-8"))
        if ok or status != "NO_FORGETTING" or (rep.get("stop") or {}).get("code") != "ST25":
            raise SystemExit("no_forgetting: expected ST25 / NO_FORGETTING, got %r %r" % (status, rep.get("stop")))
        rows.append(summary("no_forgetting", r.out_root, r.fz))
    if "st10_d1" in drills:
        r, stop = formal_like(a.inputs, out / "st10_d1")
        if stop is not None:
            raise SystemExit("st10_d1: unexpected stop %r" % stop)
        st10_d1(r)
        rows.append(summary("st10_d1", r.out_root, r.fz))
    for x in rows:
        print(json.dumps(x, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
