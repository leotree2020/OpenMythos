"""Step 11 and the command paths of the driver (pipeline.py; stage C, second work commit, code-reviewer round 1).

  - The computations of step 11 from the committed selection freeze record (points_from_freeze, test_result_content):
    the designed acquisition sequences of the smoke test (synthetic.DESIGN) go through iso.freeze_content and a JSON
    round trip; made-up TEST evaluations with chosen correctness give MATCHED and MATCH_FAILED, and F at d0 is also a
    bracket end; every value equals the one of the stage B functions called directly on the designed points.
  - The ST7 look-ahead of the TEST evaluation (test_look_ahead) against a hand computation; model_of and
    check_checkpoint_files (the checkpoint files checked before the marker).
  - ST12 before the TEST marker: a changed data file stops test-evaluate after the refusals without a stop code and
    before the device check and the marker.
  - run_test_evaluate (V1-I32): refusals without a stop code and crashes before the marker write nothing; protocol
    stops before the marker and every stop or crash after it write the experiment record of steps 10-12.
  - refuse_if_test_evaluated, formal_approvals and start_checks in a throw-away repository (the box of test_testgate).
  - The smoke test's refusal criteria (refusal_reason): a crash or an unknown reason is not a refusal.
No model weights are loaded; no TEST data of E1-V1 is generated or read (the evaluations below are made up).
"""
import dataclasses
import json
import random
import shutil
from fractions import Fraction
from types import SimpleNamespace

import pytest

from metrix_e1v1 import evaluate as E
from metrix_e1v1 import gate as G
from metrix_e1v1 import gate_d as GD
from metrix_e1v1 import iso as ISO
from metrix_e1v1 import mode as M
from metrix_e1v1 import pipeline as P
from metrix_e1v1 import stats as S
from metrix_e1v1 import stops as STP
from metrix_e1v1 import synthetic as SY
from metrix_e1v1 import testgate as TG
from metrix_e1v1 import train as T
from metrix_e1v1.errors import ApprovalRefused, ImplementationFail, ProtocolStop, ST12Error
from test_testgate import approval, box, git, put  # noqa: F401  (box: the throw-away repository fixture)


# ------------------------------------------------------------------- made-up TEST evaluations (no TEST data)

N_LEARNED, N_UNREAD, N_WINDOWS, N_ITEMS = 100, 20, 12, 24


def _facts(contract):
    st = contract.statistics.strata
    return [{"fact_id": "f%03d" % i, "exposure": "learned" if i < N_LEARNED else "unread", "stratum": st[i % 2]}
            for i in range(N_LEARNED + N_UNREAD)]


def _qa(fid, ok):
    sc = [0.0, -1.0, -2.0, -3.0] if ok else [-1.0, 0.0, -2.0, -3.0]
    return dict({"fact_id": fid, "template_id": "T-made-up", "scores": sc, "answer_index": 0, "K": 1}, **E.judge(sc, 0))


def _evaluation(contract, facts, n_correct, name):
    """One question per fact: the first n_correct learned facts are answered correctly, so Acc(learned) is exactly
    n_correct / 100; unread facts, closed book, D1 windows and D2 items are random (seeded by the name)."""
    r = random.Random("step11-test:%s" % name)
    learned = [f["fact_id"] for f in facts if f["exposure"] == "learned"]
    ok = set(learned[:n_correct]) | {f["fact_id"] for f in facts if f["exposure"] == "unread" and r.random() < 0.3}
    d2 = []
    for i in range(N_ITEMS):
        sc = [r.gauss(-1.5, 0.5) for _ in range(4)]
        d2.append(dict({"item": i, "scores": sc, "answer_index": i % 4, "K": 1}, **E.judge(sc, i % 4)))
    return {"qa": [_qa(f["fact_id"], f["fact_id"] in ok) for f in facts],
            "em": [{"fact_id": f["fact_id"], "template_id": "T-made-up", "em": f["fact_id"] in ok} for f in facts],
            "cb": [_qa(f, r.random() < 0.5) for f in learned],
            "d1": [{"domain": d, "doc_id": "%s-%d" % (d, i), "n_w": 256, "nll": 2.5 + r.gauss(0.0, 0.3)}
                   for d in contract.evaluation.d1_domains for i in range(N_WINDOWS)],
            "d2": d2}


# TEST Acc(learned) of a checkpoint = its designed DEV acquisition + this shift; L at the ends of its 0.90 brackets
# gets L_HIGH (|Acq_TEST(L) - Acq_TEST(F)| = 0.06 > tau_TEST = 0.05: MATCH_FAILED); elsewhere |shift| <= 0.02
SHIFT = {"F": Fraction(0), "L": Fraction(2, 100), "A": Fraction(-1, 100)}
L_HIGH = Fraction(6, 100)


def test_points_from_freeze_and_test_result_content_on_the_designed_sequences(contract):
    c = dataclasses.replace(contract, statistics=dataclasses.replace(contract.statistics, n_boot=200))
    seeds, d0 = c.training_seeds, c.dose.passes.index(c.dose.d0) + 1
    points = ISO.iso_points(SY.DESIGN, c.dose)
    hashes = {(x, s): {j: "%064x" % (1000 * len(x) + 10 * s + j) for j in range(1, len(c.dose.passes) + 1)}
              for x, by in SY.DESIGN.items() for s in by}
    freeze = ISO.freeze_content(points, c.dose, hashes, lambda m, s: "%s-seed%d" % (m, s))
    freeze = json.loads(json.dumps(P.plain(dict(freeze, kind="selection_freeze"))))        # the committed record

    # points_from_freeze rebuilds iso_points from the JSON record, w exact
    back = P.points_from_freeze(freeze, c)
    assert set(back) == set(points)
    for m in points:
        assert set(back[m]) == set(points[m])
        for t, p in points[m].items():
            assert back[m][t]["status"] == p["status"]
            for s in seeds:
                b, want = back[m][t]["seeds"][s], p["seeds"][s]
                assert b["status"] == want["status"]
                if want["status"] == ISO.BRACKETED:
                    assert (b["lo"], b["hi"], b["w"]) == (want["lo"], want["hi"], want["w"])
                    assert isinstance(b["w"], Fraction)

    # the models of the marker: N, F at d0, S, Y and every bracket end of a comparable point
    brackets = {(x, s, p["seeds"][s][e]) for x in T.CURVES for p in points[x].values() if p["status"] == ISO.COMPARABLE
                for s in seeds for e in ("lo", "hi")}
    assert ("F", 101, d0) in brackets                                   # F at d0 is also a bracket end (0.90)
    facts = _facts(c)
    target, evals = {}, {"N": _evaluation(c, facts, 5, "N")}
    for x, s, j in sorted(brackets):
        high = x == "L" and points["L"]["0.90"]["status"] == ISO.COMPARABLE and j in (
            points["L"]["0.90"]["seeds"][s]["lo"], points["L"]["0.90"]["seeds"][s]["hi"])
        a = SY.DESIGN[x][s][j - 1] + (L_HIGH if high else SHIFT[x])
        assert (a * N_LEARNED).denominator == 1 and 0 <= a <= 1
        target.setdefault(x, {}).setdefault(s, {})[j] = a
        evals["%s-seed%d@%d" % (x, s, j)] = _evaluation(c, facts, int(a * N_LEARNED), "%s-%d-%d" % (x, s, j))
    for s in seeds:
        evals.setdefault("F-seed%d@%d" % (s, d0), _evaluation(c, facts, 90, "F-d0-%d" % s))
        evals["S-seed%d" % s] = _evaluation(c, facts, 10, "S-%d" % s)
        evals["Y-seed%d" % s] = _evaluation(c, facts, 12, "Y-%d" % s)
    n_ev = evals["N"]
    noise = GD.noise_baseline({"d1": n_ev["d1"], "d2": n_ev["d2"]}, c)
    margins = {k: v["m"] for k, v in noise.items()}
    gate_d = {"gate_d_status": "PASS", "d2_status": GD.D2_QUALIFIED}

    got = P.test_result_content(c, facts, evals, freeze, "PASS", gate_d, margins, M.FORMAL_MODE)

    # the same computations called directly on the designed points
    match = G.test_match(points, target, c)
    assert {v["status"] for v in match.values() if v["status"]} == {ISO.MATCHED, ISO.MATCH_FAILED}
    assert match[("L", "0.90")]["status"] == ISO.MATCH_FAILED and match[("L", "0.80")]["status"] == ISO.MATCHED
    assert got["iso_test"]["acq_test"] == {"%s:%s" % k: v for k, v in match.items()}
    doms = [w["domain"] for w in n_ev["d1"]]
    units = {x: {s: {j: {"d": S.window_damage(evals["%s-seed%d@%d" % (x, s, j)]["d1"], n_ev["d1"]),
                         "e": S.item_damage(evals["%s-seed%d@%d" % (x, s, j)]["d2"], n_ev["d2"])}
                     for j in target[x][s]} for s in target[x]} for x in target}
    gm = G.gate_m("TEST", points, units, doms, c, margins, GD.D2_QUALIFIED, match=match, mode=M.FORMAL_MODE)
    assert got["comparisons"] == gm["comparisons"] and got["iso_test"]["damage"] == gm["damage"]
    fs = {n: S.fact_summary(ev["qa"], ev.get("cb"), facts, c.statistics.strata, "TEST") for n, ev in evals.items()}
    inp = {"facts": facts, "N": fs["N"], "F": {s: fs["F-seed%d@%d" % (s, d0)] for s in seeds},
           "S": {s: fs["S-seed%d" % s] for s in seeds}, "Y": {s: fs["Y-seed%d" % s] for s in seeds}}
    values = G.compute_test_values(inp, c)
    assert got["values"]["T"] == values
    judged = G.judge_test(values, "PASS", c, M.FORMAL_MODE)
    assert got["values"]["judged"] == judged
    assert got["final"] == G.final_status("PASS", judged["test_status"], "PASS", gm["comparisons"], c, M.FORMAL_MODE)
    for x in T.CURVES:                              # a TEST Acc is the exact Acc(learned) of the bracket end's evaluation
        for s, by_j in target[x].items():
            for j, a in by_j.items():
                assert fs["%s-seed%d@%d" % (x, s, j)]["acc_learned"] == a


# --------------------------------------------------------------------------------- look-ahead, models, files

def test_test_look_ahead_against_a_hand_computation(fz):
    r = SimpleNamespace(fz=fz, pre={"t_load": 30.0, "t_reload": 7.0, "t_ev": 100.0})
    models = {"N": {"parts": ["qa", "em", "cb", "d1", "d2"]}, "F-seed101@7": {"parts": ["qa", "em", "d1", "d2"]},
              "L-seed101@8": {"parts": ["qa", "em", "d1", "d2"]}, "S-seed101": {"parts": ["qa", "em"]},
              "Y-seed101": {"parts": ["qa", "em"]}}
    # the frozen ST11 formula: '46 × 1.26·t_ev + 9 × 0.53·t_ev' (protocol section 12)
    assert "46 × 1.26·t_ev + 9 × 0.53·t_ev" in fz.protocol_text
    want = 30.0 + 4 * 7.0 + (3 * 1.26 + 2 * 0.53) * 100.0
    assert P.test_look_ahead(r, models) == pytest.approx(want, rel=0, abs=1e-9)
    bad = SimpleNamespace(fz=SimpleNamespace(protocol_text=fz.protocol_text.replace("9 × 0.53·t_ev", "9 · 0.53·t_ev")),
                          pre=r.pre)
    with pytest.raises(ImplementationFail, match="two TEST ratios"):
        P.test_look_ahead(bad, models)


def _ck(path, k, sha, nbytes):
    return {"pass": k, "path": str(path), "state_sha256": sha, "bytes": nbytes}


def test_model_of_and_the_checkpoint_files_before_the_marker(contract, tmp_path):
    reloaded = []
    r = SimpleNamespace(plan=T.run_plan(contract), contract=contract,
                        reload=lambda spec, ck: (reloaded.append((spec.name, ck["pass"])) or "model", "sha"))
    s_pass = contract.methods["S"].passes
    f7, f8, s1 = tmp_path / "F7.pt", tmp_path / "F8.pt", tmp_path / "S.pt"
    for p, n in ((f7, 11), (f8, 13), (s1, 17)):
        p.write_bytes(b"x" * n)
    runs = {"F-seed101": {"checkpoints": [_ck(f7, contract.dose.passes[6], "a" * 64, 11),
                                          _ck(f8, contract.dose.passes[7], "b" * 64, 13)]},
            "S-seed202": {"checkpoints": [_ck(s1, s_pass, "c" * 64, 17)]}}
    base = object()
    assert P.model_of(r, "N", runs, base) is base and not reloaded
    assert P.model_of(r, "F-seed101@7", runs, base) == "model"
    assert P.model_of(r, "S-seed202", runs, base) == "model"
    assert reloaded == [("F-seed101", contract.dose.passes[6]), ("S-seed202", s_pass)]
    with pytest.raises(ProtocolStop, match="no single checkpoint of pass 1") as e:
        P.model_of(r, "F-seed101@1", runs, base)
    assert e.value.stop is None and e.value.status == "BLOCKED"

    models = {"N": {"state_sha256": "n" * 64}, "F-seed101@7": {"state_sha256": "a" * 64},
              "F-seed101@8": {"state_sha256": "b" * 64}, "S-seed202": {"state_sha256": "c" * 64}}
    P.check_checkpoint_files(r, models, runs)                     # every file present with the recorded size
    f8.write_bytes(b"x" * 12)                                     # truncated
    with pytest.raises(ProtocolStop, match="TEST not started: checkpoint F-seed101@8") as e:
        P.check_checkpoint_files(r, models, runs)
    assert e.value.stop is None and e.value.status == "BLOCKED"
    f8.write_bytes(b"x" * 13)
    s1.rename(tmp_path / "moved.pt")                              # missing
    with pytest.raises(ProtocolStop, match="checkpoint S-seed202"):
        P.check_checkpoint_files(r, models, runs)
    (tmp_path / "moved.pt").rename(s1)
    with pytest.raises(ProtocolStop, match="checkpoint F-seed101@7"):    # the run record's hash is not the marker's
        P.check_checkpoint_files(r, dict(models, **{"F-seed101@7": {"state_sha256": "d" * 64}}), runs)


# --------------------------------------------------------------------------- ST12 before the TEST marker

def _evaluate_run(root, fz, inputs, data_dir, work, calls):
    def device_check():
        calls.append("device_check")
        raise RuntimeError("reached the device check")
    return SimpleNamespace(mode=M.FORMAL_MODE, root=root, fz=fz, inputs=inputs, data_dir=data_dir, work=work,
                           ledger=SimpleNamespace(path=work / "ledger.json"), device_check=device_check,
                           log=lambda msg: calls.append(("log", msg)))


def test_st12_stops_test_evaluate_before_the_marker(box, fz, inputs_dir, generated, tmp_path, monkeypatch):
    """code-reviewer, second work commit, round 1 (BLOCKER): test-evaluate checks the inputs and the data directory
    (ST12) after the refusals without a stop code (the TEST authorization) and before anything else; a changed
    byte of a data file stops it before the device check and the marker, and its experiment record is written."""
    root, _ = box
    calls = []
    monkeypatch.setattr(TG, "code_commit", lambda root_: "c" * 40)
    monkeypatch.setattr(TG, "authorize", lambda fz_, root_: calls.append("authorize") or "AUTH")
    monkeypatch.setattr(TG, "begin_test_evaluation", lambda *a, **k: pytest.fail("the marker must not be written"))
    data = tmp_path / "data"
    shutil.copytree(generated["dir"], data)
    r = _evaluate_run(root, fz, inputs_dir, data, tmp_path, calls)
    with pytest.raises(RuntimeError, match="reached the device check"):          # unchanged data: ST12 passes
        P.test_evaluate(r)
    assert [x for x in calls if isinstance(x, str)] == ["authorize", "device_check"]
    raw = (data / "facts.jsonl").read_bytes()
    i = raw.index(b'"fact_id"') + 12
    (data / "facts.jsonl").write_bytes(raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1:])
    calls.clear()
    with pytest.raises(ST12Error):
        P.test_evaluate(r)
    assert [x for x in calls if isinstance(x, str)] == ["authorize"]
    records = []
    monkeypatch.setattr(P, "final_record", lambda r_, part, status, actual, nxt, stop=None:
                        records.append((part, status, actual, stop)))
    calls.clear()
    assert P.run_test_evaluate(r) == (False, "BLOCKED")
    assert [(p, s, a["test_begun"], st["code"]) for p, s, a, st in records] == [("steps10-12", "BLOCKED", False,
                                                                                 "ST12")]
    assert not (root / TG.MARKER_REL).exists()


# --------------------------------------------------------------------------------- run_test_evaluate (V1-I32)

@pytest.fixture
def evaluate_box(tmp_path, monkeypatch):
    records, logs = [], []
    monkeypatch.setattr(P, "final_record", lambda r_, part, status, actual, nxt, stop=None:
                        records.append({"part": part, "status": status, "actual": actual, "stop": stop}))
    r = SimpleNamespace(root=tmp_path, log=logs.append)

    def run(effect):
        def fake(r_):
            return effect(r_)
        monkeypatch.setattr(P, "test_evaluate", fake)
        return P.run_test_evaluate(r)
    return r, run, records


def _marker(r):
    p = r.root / TG.MARKER_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}", encoding="utf-8")


def _raise(e, marker=False):
    def effect(r):
        if marker:
            _marker(r)
        raise e
    return effect


def test_run_test_evaluate_refusals_write_nothing(evaluate_box):
    r, run, records = evaluate_box
    assert run(_raise(ImplementationFail("TEST path refused: x"))) == (False, "IMPLEMENTATION_FAIL")
    assert run(_raise(ApprovalRefused("no approval"))) == (False, "BLOCKED")
    assert run(_raise(ProtocolStop(None, "BLOCKED", "a committed record is missing"))) == (False, "BLOCKED")
    with pytest.raises(KeyError):                                  # a crash before the marker: raised, nothing written
        run(_raise(KeyError("x")))
    with pytest.raises(TG.TestAlreadyEvaluated):
        run(_raise(TG.TestAlreadyEvaluated("evaluated")))
    assert records == []


@pytest.mark.parametrize("stop", [lambda: ST12Error("data changed"), lambda: STP.Stop("ST7", "BLOCKED", "a", "would exceed H"),
                                  lambda: ProtocolStop("ST10", "BLOCKED", "L8 over the limit"),
                                  lambda: ProtocolStop("ST9", "IMPLEMENTATION_FAIL", "device changed")])
def test_run_test_evaluate_a_protocol_stop_before_the_marker_is_recorded(evaluate_box, stop):
    r, run, records = evaluate_box
    e = stop()
    assert run(_raise(e)) == (False, e.status)
    assert len(records) == 1 and records[0]["part"] == "steps10-12" and records[0]["status"] == e.status
    assert records[0]["stop"]["code"] == e.stop and records[0]["actual"]["test_begun"] is False


def test_run_test_evaluate_after_the_marker_always_records(evaluate_box):
    r, run, records = evaluate_box
    assert run(_raise(ProtocolStop(None, "BLOCKED", "push refused"), marker=True)) == (False, "BLOCKED")
    assert records[-1]["actual"]["test_begun"] is True and records[-1]["stop"]["code"] is None
    (r.root / TG.MARKER_REL).unlink()
    with pytest.raises(KeyError):
        run(_raise(KeyError("crash"), marker=True))
    assert records[-1]["status"] == "BLOCKED" and records[-1]["actual"]["test_begun"] is True
    (r.root / TG.MARKER_REL).unlink()
    assert run(lambda r_: ("PASS", {"final": {}})) == (True, "PASS")
    assert records[-1]["status"] == "PASS" and records[-1]["stop"] is None
    assert len(records) == 3


# ------------------------------------------------------------------- the throw-away repository (test_testgate)

def test_refuse_if_test_evaluated(box):
    root, _ = box
    r = SimpleNamespace(root=root)
    assert P.refuse_if_test_evaluated(r) is None
    put(root, TG.MARKER_REL, {"kind": "test_marker"})
    with pytest.raises(ProtocolStop, match="already started") as e:
        P.refuse_if_test_evaluated(r)
    assert e.value.stop is None and e.value.status == "BLOCKED"
    (root / TG.MARKER_REL).unlink()                               # committed at HEAD only: still refused
    with pytest.raises(ProtocolStop, match="already started"):
        P.refuse_if_test_evaluated(r)
    p = root / TG.RESULT_REL                                      # a result in the working tree: evaluated
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}", encoding="utf-8")
    with pytest.raises(TG.TestAlreadyEvaluated):
        P.refuse_if_test_evaluated(r)


def test_formal_approvals(box):
    root, fzb = box
    r = SimpleNamespace(root=root, fz=fzb)
    with pytest.raises(ApprovalRefused):                          # gpu_rental not pushed
        P.formal_approvals(r)
    put(root, P.AP.APPROVALS_REL + "/01_gpu_rental.md", approval("01", "gpu_rental"), push=False)
    with pytest.raises(ApprovalRefused):                          # committed but not pushed
        P.formal_approvals(r)
    git(root, "push", "-q", "origin", "HEAD")
    a = P.formal_approvals(r)
    assert set(a) == {"gpu_rental"} and a["gpu_rental"]["rel"].endswith("01_gpu_rental.md")
    put(root, P.AP.APPROVALS_REL + "/02_plan_change.md", approval("02", "plan_change"))
    with pytest.raises(ProtocolStop, match="plan_change approval is pushed") as e:
        P.formal_approvals(r)
    assert e.value.stop is None and e.value.status == "BLOCKED"


def test_start_checks(box, tmp_path):
    root, _ = box
    r = SimpleNamespace(mode=M.FORMAL_MODE, root=root, work=tmp_path, ledger=SimpleNamespace(path=tmp_path / "led"))
    for cmd in ("formal", "test-generate", "test-evaluate"):
        assert P.start_checks(r, cmd) is None                     # no formal step record committed
    assert P.start_checks(SimpleNamespace(mode=M.smoke_mode(1, 1)), "formal") is None
    put(root, P.STEP1_REL, {"kind": "step1"})
    with pytest.raises(ProtocolStop, match="formal is run once"):
        P.start_checks(r, "formal")
    for cmd in ("test-generate", "test-evaluate"):
        with pytest.raises(ProtocolStop, match="holds no device ledger"):
            P.start_checks(r, cmd)
    (tmp_path / "led").write_text("{}", encoding="utf-8")
    assert P.start_checks(r, "test-evaluate") is None


# --------------------------------------------------------------------- the smoke test's refusal criteria

TB = "Traceback (most recent call last):\n  File \"x.py\", line 1, in <module>\n    main()\n"


@pytest.mark.parametrize("rc, out, err, refused", [
    (1, "RESULT: FAIL\n", TB + "metrix_e1v1.errors.ImplementationFail: IMPLEMENTATION_FAIL: uncommitted changes in "
                              "the code (a, b):\n M a\n", True),
    (1, "[t] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path refused: "
        "interpretations not yet ruled by Review Gate: V1-I26\ntest-evaluate stopped or refused: "
        "IMPLEMENTATION_FAIL\nRESULT: FAIL\n", "", True),
    (1, "RESULT: FAIL\n", TB + "metrix_e1v1.errors.ApprovalRefused: BLOCKED: approval refused (protocol 16; the "
                              "action is not executed): x\n", True),
    (1, "RESULT: FAIL\n", TB + "ModuleNotFoundError: No module named 'metrix_e1v1.x'\n", False),
    (1, "RESULT: FAIL\n", TB + "NameError: name 'TEST path refused: x' is not defined\n", False),
    (1, "RESULT: FAIL\n", TB + "metrix_e1v1.errors.ImplementationFail: IMPLEMENTATION_FAIL: another reason\n", False),
    (0, "RESULT: PASS\n", "", False),
    (1, "IMPLEMENTATION_FAIL: TEST path refused: x\n", "", False),          # the last line is not RESULT: FAIL
])
def test_refusal_reason(rc, out, err, refused):
    got, why = P.refusal_reason(rc, out, err)
    assert got is refused
    assert why["reason"] is not None if refused else True
    assert why["exception"] == (P.raised_class(err) if err else None)


def test_raised_class():
    assert P.raised_class("") is None
    assert P.raised_class(TB + "ModuleNotFoundError: No module named 'x'\n") == "ModuleNotFoundError"
    assert P.raised_class(TB + "metrix_e1v1.errors.ImplementationFail: IMPLEMENTATION_FAIL: x\n") == "ImplementationFail"
    chained = (TB + "KeyError: 'a'\n\nDuring handling of the above exception, another exception occurred:\n\n" + TB
               + "AttributeError: no\n")
    assert P.raised_class(chained) == "AttributeError"                   # the last exception of a chain
