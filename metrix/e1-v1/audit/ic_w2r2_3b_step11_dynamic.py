#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2, item 3 (TEST isolation of the round-2 changes), dynamic part.

The Executor's pipeline.test_evaluate / run_test_evaluate / check_checkpoint_files are run AS THE OBJECTS UNDER TEST
(imported from metrix/e1-v1/src; nothing of the Executor's checks or tests is imported, called or copied). Every
collaborator they call is replaced by the auditor's own recorder, which logs the call and, in a chosen scenario,
raises a chosen stop or crash. The TEST files the step reads (FZ.read_jsonl of <work>/test/<TEST file>) are replaced by
rows that hold a unique sentinel string; no TEST data exists, none is generated or read.

Expected behaviour, derived independently from the request and the protocol, not from the Executor's code:
 E1 ST12 (data.verify) comes after the refusals without a stop code (code commit, continuity, result / marker,
    authorization) and before the device check, before any TEST file is read and before the marker.
 E2 check_checkpoint_files comes before the marker (begin_test_evaluation) and only looks at the file system entry
    (no open, no torch.load); a missing / truncated file or a state_sha256 other than the marker's stops TEST before it
    begins, without a stop code: no experiment record (V1-I32, round-2 text).
 E3 a protocol stop WITH a code before the marker (ST12, ST9, ST8, ST7, ST10) writes the record of steps 10-12 once,
    test_begun False, code = the stop's code, status = the stop's status; the record arguments hold no TEST content
    (the sentinel) and the Run object holds none either.
 E4 refusals without a code (ImplementationFail, ApprovalRefused, ProtocolStop(None)) and crashes before the marker
    write nothing; a crash is raised; TestAlreadyEvaluated is raised and writes nothing.
 E5 once the marker file exists (written by this process), any stop writes the record with test_begun True.
Usage: ic_w2r2_3b_step11_dynamic.py <repo root> <scratch dir>
"""
import builtins
import json
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = sys.argv[1]
SCR = sys.argv[2]
sys.path.insert(0, os.path.join(REPO, "metrix/e1-v1/src"))

import torch  # noqa: E402

from metrix_e1v1 import pipeline as P  # noqa: E402  (object under test)
from metrix_e1v1 import stops as STP  # noqa: E402  (exception classes of the object under test)
from metrix_e1v1 import testgate as TG  # noqa: E402
from metrix_e1v1.errors import ApprovalRefused, ImplementationFail, ProtocolStop, ST8Error, ST12Error  # noqa: E402
from metrix_e1v1.damage_data import ST10Error  # noqa: E402

SENTINEL = "AUDITOR-SENTINEL-TEST-ROW-7f3c"
TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


class Harness:
    """Replaces the collaborators of test_evaluate; restores them afterwards."""

    def __init__(self, root, work, raise_at=None, exc=None, marker_at_begin=False, ck_file=None):
        self.root, self.work = Path(root), Path(work)
        self.raise_at, self.exc, self.marker_at_begin = raise_at, exc, marker_at_begin
        self.calls, self.records, self.saved = [], [], []
        self.ck_file = ck_file
        self.opened = []

    def hit(self, name, *detail):
        self.calls.append(name if not detail else "%s(%s)" % (name, ",".join(str(d) for d in detail)))
        if self.raise_at == name:
            raise self.exc

    def patch(self, obj, attr, val):
        self.saved.append((obj, attr, getattr(obj, attr)))
        setattr(obj, attr, val)

    def __enter__(self):
        h = self

        def read_jsonl(path):
            name = Path(path).name
            h.hit("read_jsonl", name)
            return [{"text": SENTINEL, "name": name}] if name in TEST_NAMES else []

        def committed_json(root, rel):
            h.hit("committed_json")
            if rel.endswith("preflight_record.json"):
                return {"preflight": {"measured_seconds": {"t_load": 1.0, "t_reload": 1.0, "t_ev": 1.0}}}, "s"
            if "/runs/" in rel:
                return {"checkpoints": [{"pass": 7, "path": str(h.ck_file), "bytes": 11, "state_sha256": "a" * 64}]}, "s"
            return {"kind": rel}, "s"

        def begin(*a, **k):
            h.hit("begin_test_evaluation")
            if h.marker_at_begin:
                p = h.root / TG.MARKER_REL
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("{}", encoding="utf-8")
                raise ProtocolStop(None, "BLOCKED", "push refused after the marker was written (auditor harness)")
            raise ProtocolStop(None, "BLOCKED", "auditor harness: stop at begin_test_evaluation (no marker)")

        def final_record(r, part, status, actual, nxt, stop=None):
            h.calls.append("final_record")
            h.records.append({"part": part, "status": status, "actual": actual, "next": nxt, "stop": stop})

        orig_cc = P.check_checkpoint_files

        def check_ck(r, models, runs):
            h.hit("check_checkpoint_files")
            real_open = builtins.open
            real_path_open = Path.open

            def spy_open(f, *a, **k):
                h.opened.append(str(f))
                return real_open(f, *a, **k)

            def spy_path_open(self_, *a, **k):
                h.opened.append(str(self_))
                return real_path_open(self_, *a, **k)
            builtins.open, Path.open = spy_open, spy_path_open
            try:
                return orig_cc(r, models, runs)          # the real function of the object under test
            finally:
                builtins.open, Path.open = real_open, real_path_open

        def torch_load(*a, **k):
            h.calls.append("torch.load")
            raise AssertionError("torch.load called")

        self.patch(P.TG, "code_commit", lambda root: h.hit("code_commit") or "c" * 40)
        self.patch(P, "start_checks", lambda r, cmd: h.hit("start_checks"))
        self.patch(P, "refuse_if_test_evaluated", lambda r: h.hit("refuse_if_test_evaluated"))
        self.patch(P.TG, "authorize", lambda fz, root: h.hit("authorize") or "AUTH")
        self.patch(P.D, "verify", lambda fz, inputs, data_dir: h.hit("data.verify"))
        self.patch(P.FZ, "read_jsonl", read_jsonl)
        self.patch(P.R, "committed_json", committed_json)
        self.patch(P.T, "state_sha256", lambda m: h.hit("state_sha256") or "n" * 64)
        self.patch(P.TG, "check_checkout", lambda fz, root: h.hit("check_checkout") or "tip")
        self.patch(P.TG, "test_models", lambda *a: h.hit("test_models") or {
            "N": {"state_sha256": "n" * 64, "parts": ["qa"]}, "F-seed101@7": {"state_sha256": "a" * 64, "parts": ["qa"]}})
        self.patch(P, "check_checkpoint_files", check_ck)
        self.patch(P, "test_look_ahead", lambda r, models: h.hit("test_look_ahead") or 123.0)
        self.patch(P.TG, "begin_test_evaluation", begin)
        self.patch(P, "final_record", final_record)
        self.patch(P.E, "evaluate_model", lambda *a, **k: h.hit("evaluate_model"))
        self.patch(torch, "load", torch_load)
        return self

    def __exit__(self, *a):
        for obj, attr, val in reversed(self.saved):
            setattr(obj, attr, val)
        return False

    def run(self):
        h = self

        def before_run(next_seconds=0.0):
            h.hit("before_run" if not next_seconds else "before_run[look-ahead]")

        def load_data():
            h.hit("load_data")
            r.rows = {"facts.jsonl": [{"fact_id": "f1"}]}
        r = SimpleNamespace(
            mode=SimpleNamespace(formal=True, smoke=False, name="formal"), root=self.root, work=self.work, fz="FZ",
            inputs="INPUTS", data_dir="DATA", contract=SimpleNamespace(
                dose=SimpleNamespace(passes=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]), methods={"F": SimpleNamespace(passes=10)}),
            plan=[SimpleNamespace(name="F-seed101", method="F")], log=lambda m: h.calls.append("log"),
            device_check=lambda: h.hit("device_check") or {"name": "dev"}, load_data=load_data, before_run=before_run,
            base_model=lambda: h.hit("base_model") or "BASE", close_clock=lambda: h.calls.append("close_clock"),
            reload=lambda spec, ck: h.hit("reload") or ("M", "x"))
        try:
            ret = ("returned", P.run_test_evaluate(r))
        except BaseException as e:      # noqa: BLE001
            ret = ("raised", type(e).__name__)
        return r, ret


def fresh(base, name):
    d = Path(base) / name
    shutil.rmtree(d, ignore_errors=True)
    (d / "root").mkdir(parents=True)
    (d / "work").mkdir()
    ck = d / "work" / "F7.pt"
    ck.write_bytes(b"x" * 11)
    return d, ck


def main():
    base = Path(SCR) / "w2r2_step11_harness"
    order_ref = None
    bad = []
    scen = [
        # name, raise_at, exception, expectation: (record?, code, test_begun, returned/raised)
        ("S0 no stop until begin (ProtocolStop(None) at begin, no marker)", None, None, dict(rec=0, ret="returned")),
        ("S1 ST12 at data.verify", "data.verify", ST12Error("data file changed (auditor harness)"),
         dict(rec=1, code="ST12", begun=False, ret="returned", test_read=False)),
        ("S2 ST9 at the device check", "device_check", STP.Stop("ST9", "IMPLEMENTATION_FAIL", "act", "device changed"),
         dict(rec=1, code="ST9", begun=False, ret="returned", test_read=False)),
        ("S3 ST8 at load_data", "load_data", ST8Error("library version differs (auditor harness)"),
         dict(rec=1, code="ST8", begun=False, ret="returned", test_read=False)),
        ("S5 ST7 at the look-ahead", "before_run[look-ahead]", STP.Stop("ST7", "BLOCKED", "act", "would exceed H"),
         dict(rec=1, code="ST7", begun=False, ret="returned", test_read=True)),
        ("S6 ST10 at begin_test_evaluation (no marker)", "begin_test_evaluation", ST10Error("L8 TEST over the limit"),
         dict(rec=1, code="ST10", begun=False, ret="returned", test_read=True)),
        ("S9 TestAlreadyEvaluated", "refuse_if_test_evaluated", TG.TestAlreadyEvaluated("evaluated"),
         dict(rec=0, ret="raised", test_read=False)),
        ("S10 ApprovalRefused at authorize", "authorize", ApprovalRefused("no test_generation approval"),
         dict(rec=0, ret="returned", test_read=False)),
        ("S11 ImplementationFail at code_commit", "code_commit", ImplementationFail("uncommitted changes in the code (x)"),
         dict(rec=0, ret="returned", test_read=False)),
        ("S12 ProtocolStop(None) at refuse_if_test_evaluated (marker without result)", "refuse_if_test_evaluated",
         ProtocolStop(None, "BLOCKED", "marker exists"), dict(rec=0, ret="returned", test_read=False)),
        ("S13 crash (KeyError naming a TEST row) at test_models", "test_models", KeyError(SENTINEL),
         dict(rec=0, ret="raised", test_read=True)),
        ("S14 crash (ImportError) at data.verify", "data.verify", ImportError("no module"),
         dict(rec=0, ret="raised", test_read=False)),
    ]
    for name, at, exc, want in scen:
        d, ck = fresh(base, name.split()[0])
        with Harness(d / "root", d / "work", at, exc, ck_file=ck) as h:
            r, ret = h.run()
        test_read = any(c.startswith("read_jsonl(") and any(n in c for n in TEST_NAMES) for c in h.calls)
        leaked_rec = SENTINEL in json.dumps(h.records, default=repr)
        leaked_r = SENTINEL in repr({k: v for k, v in vars(r).items() if k not in ("log",)})
        print("\n%s" % name)
        print("  calls: %s" % " > ".join(h.calls))
        print("  result: %s; TEST file read: %s; records: %d %s" % (
            ret, test_read, len(h.records), [(x["part"], x["status"], x["stop"] and x["stop"]["code"],
                                              x["actual"].get("test_begun")) for x in h.records]))
        print("  sentinel in the record arguments: %s; sentinel held by the Run object: %s" % (leaked_rec, leaked_r))
        errs = []
        if len(h.records) != want["rec"]:
            errs.append("records %d, expected %d" % (len(h.records), want["rec"]))
        if want["rec"]:
            x = h.records[0]
            if x["part"] != "steps10-12" or x["stop"]["code"] != want["code"] or x["actual"]["test_begun"] is not want["begun"] \
                    or x["status"] != exc.status:
                errs.append("record %r" % ((x["part"], x["status"], x["stop"], x["actual"]),))
        if ret[0] != want["ret"]:
            errs.append("%s, expected %s" % (ret[0], want["ret"]))
        if "test_read" in want and test_read is not want["test_read"]:
            errs.append("TEST read %s, expected %s" % (test_read, want["test_read"]))
        if "begin_test_evaluation" in h.calls and at != "begin_test_evaluation" and name[:2] != "S0":
            errs.append("begin reached")
        if leaked_rec or leaked_r:
            errs.append("sentinel leaked")
        if "evaluate_model" in h.calls or "torch.load" in h.calls:
            errs.append("evaluation or torch.load reached")
        if name.startswith("S0"):
            order_ref = list(h.calls)
        print("  -> %s" % ("as expected" if not errs else "NOT AS EXPECTED: %s" % errs))
        bad += ["%s: %s" % (name, errs)] if errs else []

    # E1 / E2 on the full call order of S0
    print("\nE1 / E2: the call order of S0 (every check passes; begin_test_evaluation stops without writing the marker)")
    def pos(c):
        return next((i for i, x in enumerate(order_ref) if x == c or x.startswith(c + "(")), None)
    first_test_read = next(i for i, x in enumerate(order_ref) if x.startswith("read_jsonl(") and any(n in x for n in TEST_NAMES))
    checks = [("authorize < data.verify", pos("authorize") < pos("data.verify")),
              ("data.verify < device_check", pos("data.verify") < pos("device_check")),
              ("data.verify < the first TEST file read", pos("data.verify") < first_test_read),
              ("data.verify < begin_test_evaluation (marker)", pos("data.verify") < pos("begin_test_evaluation")),
              ("code_commit < start_checks < refuse_if_test_evaluated < authorize",
               pos("code_commit") < pos("start_checks") < pos("refuse_if_test_evaluated") < pos("authorize")),
              ("check_checkpoint_files < before_run[look-ahead] < begin_test_evaluation",
               pos("check_checkpoint_files") < pos("before_run[look-ahead]") < pos("begin_test_evaluation")),
              ("the TEST files are read after the authorization (unchanged from round 1)", pos("authorize") < first_test_read)]
    for label, ok in checks:
        print("  [%s] %s" % ("ok" if ok else "VIOLATED", label))
        bad += [] if ok else ["order: " + label]

    # E2: the real check_checkpoint_files on the file system entry
    print("\nE2: the real check_checkpoint_files (object under test) on a checkpoint file of the run record")
    cases = [("present, 11 bytes as recorded", None, None, True),
             ("missing", "remove", None, False),
             ("truncated to 10 bytes", "truncate", None, False),
             ("marker state_sha256 differs from the run record's", None, "d" * 64, False)]
    for label, how, msha, ok_want in cases:
        d, ck = fresh(base, "E2-" + label.split()[0])
        if how == "remove":
            ck.unlink()
        elif how == "truncate":
            ck.write_bytes(b"x" * 10)
        with Harness(d / "root", d / "work", None, None, ck_file=ck) as h:
            if msha:
                P.TG.test_models = lambda *a: h.hit("test_models") or {
                    "N": {"state_sha256": "n" * 64, "parts": ["qa"]}, "F-seed101@7": {"state_sha256": msha, "parts": ["qa"]}}
            r, ret = h.run()
        passed = "test_look_ahead" in h.calls
        print("  %-52s passed %s; reached begin %s; records %d; result %s; files opened by it: %s; torch.load: %s" % (
            label, passed, "begin_test_evaluation" in h.calls, len(h.records), ret, h.opened or "none",
            "torch.load" in h.calls))
        errs = []
        if passed is not ok_want:
            errs.append("passed %s, expected %s" % (passed, ok_want))
        if not ok_want and ("begin_test_evaluation" in h.calls or h.records or ret != ("returned", (False, "BLOCKED"))):
            errs.append("not a refusal without a record before the marker")
        if h.opened or "torch.load" in h.calls:
            errs.append("the checkpoint file was opened")
        bad += ["E2 %s: %s" % (label, errs)] if errs else []

    # E5: the marker written by this process, then a stop
    print("\nE5: begin_test_evaluation writes the marker file, then stops (push refused)")
    d, ck = fresh(base, "E5")
    with Harness(d / "root", d / "work", None, None, marker_at_begin=True, ck_file=ck) as h:
        r, ret = h.run()
    print("  result %s; records %s" % (ret, [(x["status"], x["stop"]["code"], x["actual"].get("test_begun")) for x in h.records]))
    if not (len(h.records) == 1 and h.records[0]["actual"]["test_begun"] is True):
        bad.append("E5")
    print("\nRESULT step 11 dynamic: %d scenarios + %d order checks + %d checkpoint-file cases + 1 marker case; %d not as "
          "expected %s" % (len(scen), len(checks), len(cases), len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
