"""data-auditor, METRIX-E2 implementation-ruling patch, work commit round 1: sensitivity of my new checks.

The checks new in this round -- the E2-I7 (a) st10 record of the st10_d1 drill (da_ruling_r1_a_drills.py: presence and
st10_stop_check) and the selection freeze record content of item B (da_ruling_r1_b_freeze.py) -- are run on scratch
copies of the st10_d1 clone into which one known defect is planted at a time (outside the repository; the clones of
items A and B are not touched). A control copy without a defect must give no mismatch; every planted defect must be
flagged (B: the planted defects are uncommitted, so B7's "working tree clean" is set aside); the B variant "an arm not comparable, its DEV comparison NOT_REACHED with its DEV values" (the case none of
the two drills has) must pass and be counted, and the same without the DEV values must be flagged.

My own code only (my scripts da_ruling_r1_a_drills.py, da_ruling_r1_b_freeze.py, da_ruling_r1_lib.py are imported);
nothing of the Executor. Standard library, CPU only, no weights, no TEST data.
Run (after da_ruling_r1_a_drills.py, whose st10_d1 clone it copies):
  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_a_sensitivity.py
"""
import json
import os
import shutil
import socket
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_ruling_r1_lib as L  # noqa: E402
import da_ruling_r1_a_drills as A  # noqa: E402
import da_ruling_r1_b_freeze as B  # noqa: E402

BASE = L.WORK + "/sens_base_st10_d1"
SENS = L.WORK + "/sens"
E2 = "metrix/e2/"


def fresh(tag):
    dst = os.path.join(SENS, tag)
    if os.path.exists(dst):
        shutil.rmtree(dst)
    shutil.copytree(BASE, dst, symlinks=True)
    return dst


def jpath(repo, rel):
    return os.path.join(repo, E2 + rel)


def edit(repo, rel, fn):
    p = jpath(repo, rel)
    with open(p, encoding="utf-8") as f:
        o = json.load(f)
    fn(o)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def er10(repo):
    return [x for x in os.listdir(jpath(repo, "results")) if x.startswith("experiment_record_steps10-12_")][0]


def run_a(tag, mutate):
    repo = fresh(tag)
    if mutate:
        mutate(repo)
    d = A.Drill("st10_d1")
    d.repo, d.root = repo, os.path.join(repo, "metrix", "e2")
    d.head = L.git(repo, "rev-parse", "HEAD").decode().strip()
    d.arm = d.rec("ARM_SPACE.json")
    sm = d.rec("SPLIT_MANIFEST.json")["batches"]
    d.b1, d.b2 = sm["batch1"], sm["batch2"]
    d.batch = {1: d.b1, 2: d.b2}
    print("\n---- A %s" % tag)
    d.presence()
    if d.st10_stop:
        d.st10_stop_check()
    return len(d.C.mismatches), len(d.C.missing), d.st10_stop


def run_b(tag, mutate):
    repo = fresh(tag)
    if mutate:
        mutate(repo)
    r = B.drill("st10_d1", repo=repo)
    # the planted JSON defects are left uncommitted in the copy, so B7's "working tree clean" fires on every planted
    # copy by construction: it is set aside here (printed) and the remaining items are counted
    labels = [x for x in r["mismatch_labels"] if x != "working tree clean"]
    if len(labels) != len(r["mismatch_labels"]):
        print("    set aside (planted defect uncommitted by construction): working tree clean")
    return len(labels), r["test_not_reached"], labels


# ------------------------------------------------------------------------------------------ planted defects: A
def a_files(repo):
    edit(repo, "results/st10_record.json", lambda o: o.update({"files": {"general_test.jsonl": "ab" * 32}}))


def a_values(repo):
    def f(o):
        c = o["d1_test"]["domains"]["c4"]
        c.update({"kept": 60, "excluded": 15, "excluded_positions": list(range(125, 140))})
        c["excluded_reasons"].pop("140")
    edit(repo, "results/st10_record.json", f)


def a_reason_text(repo):
    edit(repo, "results/st10_record.json",
         lambda o: o["stop"].update({"reason": o["stop"]["reason"] + "; first window: The quick brown fox"}))


def a_er_values(repo):
    edit(repo, "results/" + er10(repo), lambda o: o["template"]["Actual"]["d1_test"]["domains"]["c4"].update({"kept": 58}))


def a_no_stop(repo):
    edit(repo, "results/st10_record.json", lambda o: o.pop("stop"))


def a_extra_key(repo):
    edit(repo, "results/st10_record.json",
         lambda o: o["d1_test"]["domains"]["c4"].update({"windows": ["made-up window words"]}))


def a_one_commit(repo):
    g = ["git", "-C", repo, "-c", "user.name=da", "-c", "user.email=da@invalid", "-c", "commit.gpgsign=false"]
    subprocess.run(g + ["reset", "-q", "--soft", "HEAD~2"], check=True)
    subprocess.run(g + ["commit", "-q", "-m", "planted: st10 record and steps 10-12 record in one commit"], check=True)


# ------------------------------------------------------------------------------------------ planted defects: B
def b_sha(repo):
    edit(repo, "results/selection_freeze_record.json",
         lambda o: o["test_checkpoints"][0].update({"state_sha256": "0" * 64}))


def b_not_reached(with_dev_values):
    def m(repo):
        edit(repo, "results/runs/F-rep4-101.json", lambda o: o["stop"].update({"status": "NOT_REACHED"}))

        def f(o):
            o["statuses"]["F-rep4"]["comparable"] = False
            o["test_checkpoints"] = [x for x in o["test_checkpoints"] if x["arm"] != "F-rep4"]
            c = [x for x in o["dev_values"]["comparisons"] if x["X"] == "F-rep4"][0]
            for k in list(c):
                if k not in ("X", "Y", "batch", "metric", "units"):
                    c.pop(k)
            c.update({"status": "NOT_REACHED", "word": None})
            if with_dev_values:
                c["dev_values"] = {"F-rep4": {"202": "1/2", "303": "1/2"}, "F-seq": {"101": "1/2", "202": "1/2",
                                                                                     "303": "1/2"}}
        edit(repo, "results/selection_freeze_record.json", f)
    return m


def b_draws(repo):
    edit(repo, "results/selection_freeze_record.json", lambda o: o["draws"]["101"].pop(sorted(o["draws"]["101"])[0]))


def b_cost(repo):
    edit(repo, "results/selection_freeze_record.json", lambda o: o["cost"]["F-seq"]["seeds"]["202"].pop("stage3_sentences"))


def b_bytes(repo):
    def f(o):
        o["checkpoints"][0].pop("bytes")
    edit(repo, "results/runs/F-seq-101.json", f)


def main():
    print("data-auditor ruling patch r1: sensitivity of the new checks (planted defects on scratch copies); host",
          socket.gethostname())
    if os.path.exists(BASE):
        shutil.rmtree(BASE)
    subprocess.run(["git", "clone", "-q", "--branch", "metrix-e2", A.BUNDLES + "/st10_d1.bundle", BASE], check=True)
    os.makedirs(SENS, exist_ok=True)
    rows = []
    for tag, m, flag in (("A0 control (no defect)", None, False),
                         ("A1 st10 record holds files with a sha256", a_files, True),
                         ("A2 st10 record c4 kept 60 / excluded 15", a_values, True),
                         ("A3 TEST-like text in the reason", a_reason_text, True),
                         ("A4 experiment record Actual c4 kept 58", a_er_values, True),
                         ("A5 st10 record without stop", a_no_stop, True),
                         ("A6 extra per-domain key with text", a_extra_key, True),
                         ("A7 st10 record committed with the steps 10-12 record", a_one_commit, True)):
        mm, miss, st = run_a(tag.split()[0], m)
        ok = (mm + miss > 0) == flag
        rows.append((tag, "flagged" if mm + miss else "clean", mm, miss, "as expected" if ok else "NOT AS EXPECTED"))
    for tag, m, flag, nr in (("B0 control (no defect)", None, False, 0),
                             ("B1 TEST list state_sha256 altered", b_sha, True, 0),
                             ("B2 F-rep4 not comparable, DEV comparison NOT_REACHED with dev_values", b_not_reached(True),
                              False, 1),
                             ("B3 the same without dev_values", b_not_reached(False), True, 1),
                             ("B4 draws.101 lacks a batch-1 fact", b_draws, True, 0),
                             ("B5 cost.F-seq.seeds.202 lacks stage3_sentences", b_cost, True, 0),
                             ("B6 run record checkpoint without bytes", b_bytes, True, 0)):
        mm, n_nr, labels = run_b(tag.split()[0], m)
        ok = (mm > 0) == flag and n_nr == nr
        rows.append((tag, "flagged" if mm else "clean", mm, "NOT_REACHED-on-TEST %d" % n_nr,
                     "as expected" if ok else "NOT AS EXPECTED"))
        if mm:
            print("    flagged items:", labels)
    print("\n" + "=" * 100)
    for r in rows:
        print("%-75s %-8s mismatches %-3s %-22s %s" % r)
    bad = [r for r in rows if r[-1] != "as expected"]
    print("SENSITIVITY RESULT:", "every planted defect flagged, controls and the B2 variant clean" if not bad
          else "NOT AS EXPECTED: %s" % [r[0] for r in bad])


if __name__ == "__main__":
    main()
