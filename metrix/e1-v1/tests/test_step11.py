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


# ------------------------------------------------- Review Gate ruling on stage C (2026-11-29), items 2, 3 and 5

def test_d2_rows_of_the_test_details_carry_the_correct_option_index(contract):
    """Item 2 (V1-I30; IC-36, IC-49): every D2 row of results/test_details/<model>.json carries the index (0-3) of
    the correct option, so that its correctness is recomputed from the 4 letter scores and that index."""
    facts = _facts(contract)
    ev = _evaluation(contract, facts, 50, "d2-index")
    rows = P.test_details_rows(ev)["d2"]
    assert [r["answer_index"] for r in rows] == [i % 4 for i in range(N_ITEMS)]
    for r in rows:
        assert set(r) == set(P.D2_KEYS["test"]) and len(r["scores"]) == len(contract.evaluation.d2_letters)
        assert r["correct"] == E.judge(r["scores"], r["answer_index"])["correct"]
    assert P.D2_KEYS["test"] == P.D2_KEYS["dev"]
    syn = SY.synthetic_evaluation("N", ["d2"], [], {}, [], [], [{"item": 0, "answer_index": 2}], contract.evaluation)
    assert P.test_details_rows(syn)["d2"][0]["answer_index"] == 2                     # the smoke's synthetic records


# item 5 (IC-54): every checkpoint of the marker read on the CPU, its state_sha256 recomputed, before the marker

def _saved(contract, tmp_path):
    """Made-up checkpoints of the tiny model (no weights loaded): F-seed101 at the dose index 3 (full) and L-seed202 at
    the dose index 4 (adapter only, its base N = tiny_model()), with their run records and marker models."""
    from conftest import tiny_model
    import torch
    base = tiny_model()
    n_sha = T.state_sha256(base)
    f = tiny_model(seed=3)
    f_spec, f_k = T.RunSpec("F", 101), contract.dose.passes[2]
    f_ck = T.save_checkpoint(f, f_spec, f_k, tmp_path / "ck")
    lm = tiny_model()
    l_spec, l_k = T.RunSpec("L", 202), contract.dose.passes[3]
    T.prepare(lm, l_spec, contract, M.smoke_mode(1))
    with torch.no_grad():
        for n, t in lm.named_parameters():
            if n.endswith("lora_B"):
                t.add_(0.01)
    l_ck = T.save_checkpoint(lm, l_spec, l_k, tmp_path / "ck", base_state_sha256=n_sha)
    runs = {"F-seed101": {"checkpoints": [f_ck]}, "L-seed202": {"checkpoints": [l_ck]}}
    models = {"N": {"state_sha256": n_sha, "parts": list(TG.N_PARTS)},
              "F-seed101@3": {"state_sha256": f_ck["state_sha256"], "parts": list(TG.BRACKET_PARTS)},
              "L-seed202@4": {"state_sha256": l_ck["state_sha256"], "parts": list(TG.BRACKET_PARTS)}}
    assert len({n_sha, f_ck["state_sha256"], l_ck["state_sha256"]}) == 3
    return base, runs, models, {"F": f_ck, "L": l_ck}


def _flip(path, at=0.5):
    raw = bytearray(path.read_bytes())
    i = int(len(raw) * at)
    raw[i] ^= 0xFF
    path.write_bytes(bytes(raw))
    return i


def test_verify_checkpoint_hashes_on_the_cpu(contract, tmp_path):
    """A full checkpoint is loaded into a copy of N on the CPU and an L checkpoint rebuilt as V1-I11 states; the
    recomputed state_sha256 must equal the pushed run record's and the marker's. One flipped byte (same size), a
    truncated file or another recorded hash stops TEST before the marker: BLOCKED, no stop code."""
    base, runs, models, ck = _saved(contract, tmp_path)
    logs = []
    r = SimpleNamespace(plan=T.run_plan(contract), contract=contract, mode=M.smoke_mode(1), log=logs.append)
    got = P.verify_checkpoint_hashes(r, models, runs, base)
    assert got == {"F-seed101@3": ck["F"]["state_sha256"], "L-seed202@4": ck["L"]["state_sha256"]}
    assert T.state_sha256(base) == models["N"]["state_sha256"]                 # N itself is left unchanged
    for which, name in (("F", "F-seed101@3"), ("L", "L-seed202@4")):
        path = P.Path(ck[which]["path"])
        good = path.read_bytes()
        for at in (0.5, 0.9):
            _flip(path, at)
            assert path.stat().st_size == ck[which]["bytes"]
            with pytest.raises(ProtocolStop, match="TEST not started \\(no marker written\\): checkpoint %s" % name) as e:
                P.verify_checkpoint_hashes(r, models, runs, base)
            assert e.value.stop is None and e.value.status == "BLOCKED"
            path.write_bytes(good)
        path.write_bytes(good[:len(good) // 2])                                  # truncated: cannot be read
        with pytest.raises(ProtocolStop, match="cannot be read and rebuilt on the CPU") as e:
            P.verify_checkpoint_hashes(r, models, runs, base)
        assert e.value.status == "BLOCKED"
        path.write_bytes(good)
    other = dict(models, **{"F-seed101@3": {"state_sha256": "d" * 64}})               # the marker names another hash
    with pytest.raises(ProtocolStop, match="checkpoint F-seed101@3"):
        P.verify_checkpoint_hashes(r, other, runs, base)
    assert P.verify_checkpoint_hashes(r, models, runs, base) == got


def _marker_run(contract, fz, tmp_path, runs, calls, monkeypatch):
    """A formal test-evaluate up to the TEST marker on made-up records (no TEST data: the three TEST files hold
    made-up rows); everything before the checkpoint checks is replaced; the GPU clock (before_run), the device model
    and the marker (begin_test_evaluation) record that they were reached."""
    from conftest import tiny_model
    work = tmp_path / "work"
    (work / P.TEST_DIR).mkdir(parents=True)
    for n in TG.TEST_FILES:
        (work / P.TEST_DIR / n).write_text('{"made_up": 0}\n', encoding="utf-8")
    recs = {P.RES + "/preflight_record.json": {"preflight": {"measured_seconds": {
        "t_load": 1.0, "t_reload": 1.0, "t_ev": 1.0}}}}
    for s in T.run_plan(contract):
        recs["%s/runs/%s.json" % (P.RES, s.name)] = runs.get(s.name, {"checkpoints": []})
    monkeypatch.setattr(TG, "code_commit", lambda root_: "c" * 40)
    monkeypatch.setattr(TG, "authorize", lambda fz_, root_: "AUTH")
    monkeypatch.setattr(TG, "check_checkout", lambda fz_, root_: "t" * 40)
    monkeypatch.setattr(P.D, "verify", lambda *a: calls.append("ST12"))
    monkeypatch.setattr(P.R, "committed_json", lambda root_, rel: (recs.get(rel, {}), "0" * 64))
    monkeypatch.setattr(P, "cpu_base_model", lambda r_: calls.append("cpu_base") or tiny_model())
    monkeypatch.setattr(TG, "begin_test_evaluation", lambda *a, **k: calls.append("marker") or pytest.fail("marker"))
    monkeypatch.setattr(P, "test_load_precheck", lambda r_, data: calls.append("test_load") or {})

    def before_run(next_seconds=0.0):
        calls.append("gpu_clock")
        raise RuntimeError("reached the GPU clock")
    return SimpleNamespace(mode=M.FORMAL_MODE, root=tmp_path / "repo", fz=fz, contract=contract,
                           plan=T.run_plan(contract), inputs=tmp_path, data_dir=tmp_path / "data", work=work,
                           ledger=SimpleNamespace(path=work / "ledger.json"), device_check=lambda: {}, rows={},
                           load_data=lambda: None, log=lambda msg: calls.append(("log", msg)), before_run=before_run,
                           base_model=lambda: pytest.fail("the device model must not be loaded"),
                           close_clock=lambda: None, model_files=None, pre=None, code_commit=None)


def test_a_corrupted_checkpoint_stops_test_evaluate_before_the_marker(contract, fz, tmp_path, monkeypatch):
    """Item 5: test_evaluate reads every checkpoint of the marker on the CPU before the GPU clock opens; with one byte
    of a checkpoint changed it stops BLOCKED, the GPU clock is not opened, the marker is not written, no experiment
    record is written (TEST not begun, no stop code: V1-I32)."""
    base, runs, models, ck = _saved(contract, tmp_path)
    full = {k: v for k, v in models.items() if not k.startswith("L-")}      # formal mode rebuilds L for 28 layers only
    runs = {"F-seed101": runs["F-seed101"]}
    monkeypatch.setattr(TG, "test_models", lambda *a, **k: full)
    calls = []
    r = _marker_run(contract, fz, tmp_path, runs, calls, monkeypatch)
    (tmp_path / "repo").mkdir()
    with pytest.raises(RuntimeError, match="reached the GPU clock"):           # intact: verified, then the clock
        P.test_evaluate(r)
    assert [c for c in calls if isinstance(c, str)] == ["ST12", "test_load", "cpu_base", "gpu_clock"]
    assert any("F-seed101@3: state_sha256 recomputed on the CPU equals" in c[1] for c in calls if isinstance(c, tuple))
    _flip(P.Path(ck["F"]["path"]))
    calls.clear()
    with pytest.raises(ProtocolStop, match="TEST not started \\(no marker written\\)") as e:
        P.test_evaluate(r)
    assert e.value.stop is None and e.value.status == "BLOCKED"
    assert [c for c in calls if isinstance(c, str)] == ["ST12", "test_load", "cpu_base"]     # no GPU clock, no marker
    records = []
    monkeypatch.setattr(P, "final_record", lambda *a, **k: records.append(a))
    assert P.run_test_evaluate(r) == (False, "BLOCKED")
    assert records == [] and not (r.root / TG.MARKER_REL).exists()


# Review Gate ruling 2026-12-02, item 5 (V1-I35): the TEST memory pre-check before the marker

def test_test_load_precheck_prints_counts_and_stops_before_the_marker(tok, contract, data_rows):
    """test_load_precheck: within the bound it returns the counts and logs only counts; a TEST part above 1.5 x DEV
    stops BLOCKED without a stop code, naming the part and the two counts, and no TEST text is logged."""
    from test_evaluate import _made_up_test_rows
    small = dict(data_rows, **{"dev_qa.jsonl": data_rows["dev_qa.jsonl"][:9],
                               "general_dev.jsonl": data_rows["general_dev.jsonl"][:5],
                               "d2_dev.jsonl": data_rows["d2_dev.jsonl"][:6]})
    logs = []
    r = SimpleNamespace(tok=tok, contract=contract, log=logs.append)
    load = P.test_load_precheck(r, dict(small, **_made_up_test_rows(data_rows)))
    assert all(not x["over"] for x in load.values()) and len(logs) == 1
    assert "qa DEV %d, TEST %d" % (load["qa"]["dev"], load["qa"]["test"]) in logs[0]
    rows = _made_up_test_rows(data_rows, longer_d2=400)
    with pytest.raises(ProtocolStop, match="TEST not started \\(no marker written\\): the largest TEST batch of d2 ") as e:
        P.test_load_precheck(r, dict(small, **rows))
    assert e.value.stop is None and e.value.status == "BLOCKED"
    texts = [q["question"] for q in rows["test_qa.jsonl"]] + [it["prompt"][:40] for it in rows["d2_test.jsonl"]]
    assert not [t for t in texts for msg in logs + [str(e.value)] if t in msg]


def test_the_test_load_precheck_stops_test_evaluate_before_the_marker(contract, fz, tmp_path, monkeypatch):
    """Item 5 in test_evaluate: the pre-check runs after ST12 and before N is loaded on the CPU, the GPU clock and the
    marker; when it stops, nothing else runs, no marker and no experiment record are written (TEST not begun, no stop
    code: V1-I32) and run_test_evaluate returns (False, BLOCKED)."""
    calls = []
    r = _marker_run(contract, fz, tmp_path, {}, calls, monkeypatch)
    (tmp_path / "repo").mkdir()

    def over(r_, data):
        calls.append("test_load")
        raise ProtocolStop(None, "BLOCKED", "TEST not started (no marker written): the largest TEST batch of d2 ...")
    monkeypatch.setattr(P, "test_load_precheck", over)
    with pytest.raises(ProtocolStop, match="TEST not started"):
        P.test_evaluate(r)
    assert [c for c in calls if isinstance(c, str)] == ["ST12", "test_load"]
    records = []
    monkeypatch.setattr(P, "final_record", lambda *a, **k: records.append(a))
    assert P.run_test_evaluate(r) == (False, "BLOCKED")
    assert records == [] and not (r.root / TG.MARKER_REL).exists()


# item 3 (IC-50): a stop with a code of the TEST generator writes the experiment record of steps 10-12

def test_the_generator_writes_its_stop_with_a_code(fz, inputs_dir, generated, tmp_path, monkeypatch):
    """test_data.main --stop-record: ST12 of the data directory (the real generator path up to data.verify, the
    checks before it replaced) is written to the stop file and raised; a refusal without a code writes nothing; the
    stop file must lie outside the repository and must not exist yet."""
    from metrix_e1v1 import test_data as TD
    for name in ("code_commit", "check_commit_preconditions", "refuse_if_st10_record"):
        monkeypatch.setattr(TG, name, lambda *a, **k: "c" * 40)
    monkeypatch.setattr(TG, "authorize", lambda fz_, root_: "AUTH")
    data = tmp_path / "data"
    shutil.copytree(generated["dir"], data)
    raw = (data / "facts.jsonl").read_bytes()
    i = raw.index(b'"fact_id"') + 12
    (data / "facts.jsonl").write_bytes(raw[:i] + bytes([raw[i] ^ 1]) + raw[i + 1:])
    stop = tmp_path / "stop.json"
    args = ["--inputs", str(inputs_dir), "--data", str(data), "--out", str(tmp_path / "out")]
    with pytest.raises(ST12Error):
        TD.main(args + ["--stop-record", str(stop)])
    s = json.loads(stop.read_text(encoding="utf-8"))
    assert (s["kind"], s["code"], s["status"]) == ("test_generate_stop", "ST12", "BLOCKED")
    assert not (tmp_path / "out").exists()
    with pytest.raises(ImplementationFail, match="exists already"):                # one stop file per run
        TD.main(args + ["--stop-record", str(stop)])
    stop.unlink()
    monkeypatch.setattr(TG, "authorize", lambda fz_, root_: (_ for _ in ()).throw(ImplementationFail("TEST path refused: x")))
    with pytest.raises(ImplementationFail, match="TEST path refused"):
        TD.main(args + ["--stop-record", str(stop)])
    assert not stop.exists()                                                       # no code: the log only
    with pytest.raises(ImplementationFail, match="outside the repository"):
        TD.main(args + ["--stop-record", str(fz.repo_root / "stop.json")])


@pytest.mark.parametrize("stop_file", [{"kind": "test_generate_stop", "code": "ST10", "status": "BLOCKED",
                                        "message": "ST10 -> BLOCKED: D2 TEST: 799 items, the protocol needs 800"},
                                       None])
def test_run_test_generate_records_a_stop_with_a_code(tmp_path, monkeypatch, stop_file):
    """run_test_generate: when the generator wrote the stop file, the experiment record of steps 10-12 is written
    with the stop's status, the stop step 10 and TEST not begun; without it (a refusal without a code, or success)
    nothing is written. The generator command carries --stop-record under <work>."""
    records, cmds = [], []
    monkeypatch.setattr(TG, "code_commit", lambda root_: "c" * 40)
    monkeypatch.setattr(P, "start_checks", lambda r_, cmd: None)
    monkeypatch.setattr(P, "final_record", lambda r_, part, status, actual, nxt, stop=None:
                        records.append({"part": part, "status": status, "actual": actual, "stop": stop}))

    def run(cmd, **kw):
        cmds.append(cmd)
        if stop_file is not None:
            P.Path(cmd[cmd.index("--stop-record") + 1]).write_text(json.dumps(stop_file), encoding="utf-8")
        return SimpleNamespace(returncode=1 if stop_file else 0)
    monkeypatch.setattr(P.subprocess, "run", run)
    r = SimpleNamespace(mode=M.FORMAL_MODE, root=tmp_path / "repo", work=tmp_path / "work", inputs=tmp_path,
                        data_dir=tmp_path / "data", started="20261201T000000Z", log=lambda msg: None)
    (tmp_path / "work").mkdir()
    assert P.run_test_generate(r) == (1 if stop_file else 0)
    sf = cmds[0][cmds[0].index("--stop-record") + 1]
    assert sf == str(tmp_path / "work" / "test_generate_stop_20261201T000000Z.json") and r.code_commit == "c" * 40
    if stop_file is None:
        assert records == []
        return
    assert len(records) == 1 and records[0]["part"] == "steps10-12" and records[0]["status"] == "BLOCKED"
    assert records[0]["stop"] == {"code": "ST10", "status": "BLOCKED", "message": stop_file["message"], "step": 10}
    assert records[0]["actual"]["test_begun"] is False and records[0]["actual"]["records_written"] == []
