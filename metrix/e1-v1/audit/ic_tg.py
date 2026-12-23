# Shared driver for ic_2 (IB-24) and ic_3 (IB-47): a throw-away E1-V1 checkout (ic_lib.new_box) made ready for step
# 11 with the auditor's own records, approvals, ST10 record and data-auditor counts, all written by the auditor's own
# code and committed / pushed with the auditor's own git. The Executor's package is imported only to build the
# objects it is driven with (Frozen for the box, the contract) and as the object under test.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

os.environ["GIT_OPTIONAL_LOCKS"] = "0"
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
sys.dont_write_bytecode = True
sys.path.insert(0, L.SRC_DIR)

DS = L.frozen_json("DOSE_SPACE.json")
SEEDS = DS["seeds"]["training_seeds"]
LADDER = DS["dose"]["ladder_passes"]
D0 = DS["dose"]["d0_passes"]
D0_INDEX = LADDER.index(D0) + 1                       # protocol 6.4 notation j = 1..10
SY_PASSES = {m: DS["controls"][m]["passes"] for m in ("S", "Y")}
# protocol section 5 (TEST 评测 row), 9.1 T1-T3, 6.4; parts: qa = TEST-QA, em = EM, cb = TRAIN closed book,
# d1 / d2 = D1 / D2 TEST (the auditor's list of stage B, ib_w2r2_3)
N_PARTS = ["qa", "em", "cb", "d1", "d2"]
FACT_PARTS = ["qa", "em"]
BRACKET_PARTS = ["qa", "em", "d1", "d2"]
BRACKETS = [("L-seed101", 3), ("A-seed202", 5)]       # the selection freeze record's two TEST checkpoints (artificial)


def rec(kind, **fields):
    return dict({"kind": kind, "mode": "formal", "label": None, "frozen_commit": L.FREEZE}, **fields)


def models_for_box():
    """One random tiny model per TEST model name, with distinct B25 hashes (the auditor's b25)."""
    names = ["N"] + ["F-seed%d@%d" % (s, D0_INDEX) for s in SEEDS] + \
            ["%s-seed%d" % (m, s) for m in ("S", "Y") for s in SEEDS] + ["%s@%d" % b for b in BRACKETS]
    models = {n: L.tiny_model(i) for i, n in enumerate(names)}
    hashes = {n: L.b25(m) for n, m in models.items()}
    assert len(set(hashes.values())) == len(hashes)
    return models, hashes


def expected_marker_models(hashes):
    """The auditor's expectation of the marker's models (V1-I23 and protocol 5 / 6.4 / 9.1 as derived in stage B)."""
    exp = {"N": {"state_sha256": hashes["N"], "parts": N_PARTS}}
    for s in SEEDS:
        exp["F-seed%d@%d" % (s, D0_INDEX)] = {"state_sha256": hashes["F-seed%d@%d" % (s, D0_INDEX)], "parts": FACT_PARTS}
    for m in ("S", "Y"):
        for s in SEEDS:
            exp["%s-seed%d" % (m, s)] = {"state_sha256": hashes["%s-seed%d" % (m, s)], "parts": FACT_PARTS}
    for b in BRACKETS:
        exp["%s@%d" % b] = {"state_sha256": hashes["%s@%d" % b], "parts": BRACKET_PARTS}
    return exp


def write_records(work, hashes, n_dev_sha):
    """Gate 0 (PASS), Gate D (PASS), the selection freeze record, the N DEV record with `n_dev_sha`, the run records
    of F, S, Y; each committed alone and pushed. Returns {rel: bytes}. The run records need `git add -f`: the
    repository's root .gitignore ignores every directory named `runs` (finding of ic_6)."""
    R = L.P + "results/"
    out = {}
    out[R + "gate0_record.json"] = L.put(work, R + "gate0_record.json", rec(
        "gate0", gate0={"gate0_status": "PASS"}, values={}, comparisons={}, d0_damage={}))
    out[R + "gate_d_record.json"] = L.put(work, R + "gate_d_record.json", rec(
        "gate_d", gate_d={"gate_d_status": "PASS"}, z0={}, p_plus={}, reproducibility={}, noise={}))
    out[R + "selection_freeze_record.json"] = L.put(work, R + "selection_freeze_record.json", rec(
        "selection_freeze", iso={}, dev_comparisons={}, g_d5={},
        test_checkpoints=[{"run": r, "dose_index": j, "passes": LADDER[j - 1], "state_sha256": hashes["%s@%d" % (r, j)]}
                          for r, j in BRACKETS]))
    if n_dev_sha is not None:
        out[R + "n_dev_record.json"] = L.put(work, R + "n_dev_record.json", rec(
            "n_dev", state_sha256=n_dev_sha, summary={}, units={}))
    for s in SEEDS:
        out[R + "runs/F-seed%d.json" % s] = L.put(work, R + "runs/F-seed%d.json" % s, rec(
            "run", dose_points=[], accounting={},
            checkpoints=[{"pass": D0, "state_sha256": hashes["F-seed%d@%d" % (s, D0_INDEX)]}]), force=True)
    for m in ("S", "Y"):
        for s in SEEDS:
            out[R + "runs/%s-seed%d.json" % (m, s)] = L.put(work, R + "runs/%s-seed%d.json" % (m, s), rec(
                "run", dose_points=[], accounting={},
                checkpoints=[{"pass": SY_PASSES[m], "state_sha256": hashes["%s-seed%d" % (m, s)]}]), force=True)
    return out


def ready_for_step11(work, hashes, n_dev_sha, c, label):
    """Records, approval of test_generation, the authorization (object), the ST10 record, the data-auditor counts and
    the approval of test_evaluation. Checks the authorization against the auditor's own hashes. Returns (Frozen of
    the box, authorization, test file hashes)."""
    from metrix_e1v1 import approvals as AP
    from metrix_e1v1 import frozen as FZ
    from metrix_e1v1 import testgate as TG
    recs = write_records(work, hashes, n_dev_sha)
    gen = L.put(work, L.P + "approvals/02_test_generation.md", L.approval_text("02", "test_generation"))
    fzb = FZ.load(repo_root=work)
    c(fzb.record.commit == L.FREEZE and fzb.branch == L.BRANCH, "%s: frozen.load of the box: freeze commit %s, branch %s"
      % (label, fzb.record.commit[:12], fzb.branch))
    a = TG.authorize(fzb, work)
    R = L.P + "results/"
    want = (L.sha(recs[R + "selection_freeze_record.json"]), L.sha(gen), L.sha(recs[R + "gate0_record.json"]),
            L.sha(recs[R + "gate_d_record.json"]))
    got = (a.selection_record_sha256, a.approval_sha256, a.gate0_record_sha256, a.gate_d_record_sha256)
    c(got == want and a.frozen_commit == L.FREEZE, "%s: the authorization binds the sha256 of the auditor's selection "
      "freeze record, approval, Gate 0 and Gate D record bytes" % label)
    files = {n: L.sha(L.jsonl(L.FAKE_TEST[n])) for n in L.TEST_FILES}
    c(TG.rows_hashes_of(L.FAKE_TEST) == files, "%s: the TEST row hashes (object) = the auditor's canonical JSONL sha256"
      % label)
    head = L.rgit(work, "rev-parse", "HEAD")
    zero = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    L.put(work, TG.ST10_RECORD_REL, rec("st10", authorization={
        "selection_record_sha256": want[0], "approval_sha256": want[1], "gate0_record_sha256": want[2],
        "gate_d_record_sha256": want[3]}, files=files, exclusions={"D1": {}, "D2": {}}, code_commit=head, counts=zero))
    L.put(work, L.P + "audit/st10_test_counts.json", {
        "kind": "st10_auditor_counts", "frozen_commit": L.FREEZE, "general_test_sha256": files["general_test.jsonl"],
        "d2_test_sha256": files["d2_test.jsonl"], "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}})
    L.put(work, L.P + "approvals/03_test_evaluation.md", L.approval_text("03", "test_evaluation"))
    c(AP.APPROVALS_REL == L.P.rstrip("/") + "/approvals" and TG.AUDITOR_COUNTS_REL == L.P + "audit/st10_test_counts.json"
      and TG.ST10_RECORD_REL == R + "st10_record.json" and TG.N_DEV_REL == R + "n_dev_record.json",
      "%s: the object's paths are the auditor's (approvals/, audit/st10_test_counts.json, results/st10_record.json, "
      "results/n_dev_record.json)" % label)
    return fzb, a, files
