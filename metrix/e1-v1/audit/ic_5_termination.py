# ic_5 (item 5): termination.check (object under test) and the data-auditor's TEST counts file (V1-I24: "The
# termination check reads both files").
# The auditor builds its own complete results tree from the frozen DATA_MANIFEST.json reported_values (own parse: "A and
# B" two paths, fields comma separated; <run> = the 21 runs named <method>-seed<seed> from DOSE_SPACE: Z0 and P+ with
# their control seeds, F, S, Y, L, A with the training seeds; results/experiment_record_*.json two files; a directory
# path a non-empty directory; audit/termination_check.* left to the data-auditor), with an ST10 record naming the
# hashes of artificial TEST rows and the data-auditor counts file for the same two TEST files.
# Expectation (own reading of V1-I24): PASS for the complete tree; FAIL when the counts file is missing, is not the
# data-auditor's counts (kind), lacks an L6 / L8 count for D1 or D2 (or a count is not an integer), or names other
# general_test / d2_test hashes than the ST10 record; in each FAIL case the only problems are about the counts file.
# Edge cases outside the four are run and reported for the record (no expectation imposed).
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

os.environ["GIT_OPTIONAL_LOCKS"] = "0"
sys.dont_write_bytecode = True
sys.path.insert(0, L.SRC_DIR)
from metrix_e1v1 import frozen as FZ  # noqa: E402   (objects under test)
from metrix_e1v1 import termination as TM  # noqa: E402

c = L.Checker()
fz = FZ.load()
dm, ds = L.frozen_json("DATA_MANIFEST.json"), L.frozen_json("DOSE_SPACE.json")
seeds = ds["seeds"]["training_seeds"]
runs = ["%s-seed%d" % (m, s) for m in ("Z0", "P+") for s in ds["controls"][m]["seeds"]] + \
       ["%s-seed%d" % (m, s) for m in ("F", "S", "Y", "L", "A") for s in seeds]
c(len(runs) == ds["counts"]["total_training_runs"] == 21, "21 runs from DOSE_SPACE (counts.total_training_runs)")
ROOT = os.path.join(L.TMP, "ic5-tree")
AUD_REL = L.P + "audit/st10_test_counts.json"
ST10_REL = L.P + "results/st10_record.json"
files_h = {n: L.sha(L.jsonl(L.FAKE_TEST[n])) for n in L.TEST_FILES}
GOOD_AUD = {"kind": "st10_auditor_counts", "frozen_commit": L.FREEZE, "general_test_sha256": files_h["general_test.jsonl"],
            "d2_test_sha256": files_h["d2_test.jsonl"], "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
AUD_VALUE = None


def write(rel, obj):
    p = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False))


def build():
    shutil.rmtree(ROOT, ignore_errors=True)
    n_files = 0
    for e in dm["reported_values"]:
        fields = [x.strip() for x in e["field"].split(",")]
        for pat in [x.strip() for x in e["file"].split(" and ")]:
            if pat.startswith(L.P + "audit/termination_check."):
                continue                                          # the data-auditor's file, written after the check
            if pat.endswith("/"):
                write(pat + "N.json", {})
                n_files += 1
                continue
            targets = [pat.replace("<run>", r) for r in runs] if "<run>" in pat else \
                [pat.replace("*", str(i)) for i in (1, 2)] if "*" in pat else [pat]
            for t in targets:
                p = os.path.join(ROOT, t)
                obj = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}
                for f in fields:
                    obj.setdefault(f, {})
                if t == ST10_REL:
                    obj["files"] = dict(files_h)
                write(t, obj)
                n_files += 1
    write(AUD_REL, GOOD_AUD)
    return n_files


n = build()
L.out("auditor's results tree: %s (%d file writes, ST10 files %s)" % (ROOT, n, {k: v[:12] for k, v in files_h.items()}))
base = TM.check(fz, ROOT)
L.out("complete tree -> %s; problems %s; pending %s; checked %d files" % (
    base["result"], base["problems"], [p["files"] for p in base["pending"]], len(base["checked"])))
c(base["result"] == "PASS" and base["problems"] == [], "complete tree with a correct counts file: PASS, no problem")
c(len(base["pending"]) == 1 and base["pending"][0]["files"] == [L.P + "audit/termination_check.*"],
  "the only pending entry is the data-auditor's termination_check.*")
write(L.P + "audit/termination_check.txt", "RESULT: PASS\n")
inc = TM.check(fz, ROOT, include_auditor=True)
c(inc["result"] == "PASS", "with include_auditor and a termination_check file: PASS")
os.remove(os.path.join(ROOT, L.P + "audit/termination_check.txt"))


def case(label, mutate, expect):
    """mutate(): change the tree; expect: 'FAIL' (the four cases) or None (edge case, reported only)."""
    build()
    mutate()
    r = TM.check(fz, ROOT)
    probs = [p["problem"] for p in r["problems"]]
    only_counts = all(p["value"] == TM.AUDITOR_COUNTS_VALUE for p in r["problems"])
    L.out("  [%s] -> %s; problems %s" % (label, r["result"], probs))
    if expect == "FAIL":
        c(r["result"] == "FAIL" and probs and only_counts, "%s: FAIL, and only the counts check reports it" % label)
    return r


def aud(**kw):
    def m():
        a = dict(GOOD_AUD)
        for k, v in kw.items():
            if v is DEL:
                a.pop(k)
            else:
                a[k] = v
        write(AUD_REL, a)
    return m


DEL = object()
L.out("== the four cases (expected FAIL)")
case("1 counts file missing", lambda: os.remove(os.path.join(ROOT, AUD_REL)), "FAIL")
case("2 kind wrong", aud(kind="st10_counts"), "FAIL")
case("2 kind missing", aud(kind=DEL), "FAIL")
case("2 not a JSON object (list)", lambda: write(AUD_REL, [GOOD_AUD]), "FAIL")
case("2 not JSON", lambda: write(AUD_REL, "{not json"), "FAIL")
case("3 L8 without D2", aud(L8={"D1": 0}), "FAIL")
case("3 L6 missing", aud(L6=DEL), "FAIL")
case("3 L6 and L8 missing", aud(L6=DEL, L8=DEL), "FAIL")
case("3 L8 D2 a string", aud(L8={"D1": 0, "D2": "0"}), "FAIL")
case("3 L6 D1 a float", aud(L6={"D1": 0.0, "D2": 0}), "FAIL")
case("3 L6 D2 a bool", aud(L6={"D1": 0, "D2": True}), "FAIL")
case("3 L8 with an extra key", aud(L8={"D1": 0, "D2": 0, "D3": 0}), "FAIL")
case("3 L6 null", aud(L6=None), "FAIL")
case("4 general_test hash differs", aud(general_test_sha256="0" * 64), "FAIL")
case("4 d2_test hash differs", aud(d2_test_sha256=files_h["general_test.jsonl"]), "FAIL")
case("4 d2_test hash missing", aud(d2_test_sha256=DEL), "FAIL")


def st10_files(**kw):
    def m():
        p = os.path.join(ROOT, ST10_REL)
        r = json.load(open(p, encoding="utf-8"))
        r["files"] = dict(r["files"], **kw)
        write(ST10_REL, r)
    return m


case("4 the ST10 record names another general_test file", st10_files(**{"general_test.jsonl": "1" * 64}), "FAIL")
case("4 the ST10 record has no files", lambda: write(ST10_REL, dict(json.load(open(os.path.join(ROOT, ST10_REL))),
                                                                    files=None)), "FAIL")
L.out("== edge cases outside the four (reported, no expectation imposed)")
e1 = case("negative count L6 D1 = -1", aud(L6={"D1": -1, "D2": 0}), None)
e2 = case("frozen_commit of another freeze", aud(frozen_commit="0" * 40), None)
e3 = case("test_qa hash differs in the ST10 record only", st10_files(**{"test_qa.jsonl": "0" * 64}), None)
L.out("  edge results: negative count %s; other frozen_commit %s; test_qa hash %s" % (
    e1["result"], e2["result"], e3["result"]))
sys.exit(c.result())
