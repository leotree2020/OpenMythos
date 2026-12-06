"""data-auditor, METRIX-E2 implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md),
work commit round 1 (staged tree a542453d on HEAD 8d0c5d2b), item B: the selection freeze record of both drills holds
what the TEST evaluation reads after the TEST marker (Owner message part B item 1), and its TEST list follows
protocol 9.

For each of metrix/e2/reports/ruling/drills/<normal|st10_d1>.bundle, a fresh clone of the pushed branch metrix-e2
(outside the repository), then with my own code only:
  B1 the TEST list (test_checkpoints): every entry parses and names run, arm, seed, stage, step, state_sha256, uses
     (non-empty list of {key, seed, run}) and aliases (a list); the run record of that run has exactly one checkpoint
     at that step whose state_sha256 equals the list's, with a non-empty path and integer bytes >= 0; step = the run's
     s*, state_sha256 = the run's end; (supplementary, the drill's <work>: os.stat of the checkpoint file at that path
     has that size -- no weight is loaded);
  B2 the list follows protocol 9: F's three stage-1 checkpoints, the three end checkpoints of every comparable arm,
     A's three stage-1 checkpoints when A-seq is comparable, nothing else; the uses cover exactly {(key, seed)} of
     these, each once; comparability recomputed by me from the run records (a seed counts when every run of the
     arm's chain is REACHED; an arm is comparable when all three seeds count);
  B3 statuses: every stage-1 and arm key has a boolean "comparable", equal to my recomputation;
  B4 dev_values.comparisons: a list holding the four comparisons of the primary family (protocol 10.2) with X, Y,
     metric, batch, status; for every comparison that is NOT_REACHED on TEST (a side not comparable) exactly one DEV
     comparison NOT_REACHED with dev_values whose per-seed values parse as exact fractions (protocol 10.2: the TEST
     result then shows the DEV values) -- counted;
  B5 draws: for every F-rep1 seed of the TEST list a map {fact_id: times drawn} with integers >= 0 covering the 120
     batch-1 facts of SPLIT_MANIFEST (and nothing else), equal to the F-rep1 run record's draws;
  B6 cost: for every comparable arm, cost.<arm>.seeds holds the three seeds with the numeric fields steps,
     sentences, new_sentences, replay_sentences, stage3_sentences, gpu_seconds_train_and_checks,
     gpu_seconds_evaluation, gpu_seconds_save, gpu_seconds_reload (protocol 10.5), and mean = the three seeds' mean;
  B7 the freeze record and the run records are committed and pushed (the clone is the remote branch; HEAD =
     origin/metrix-e2; the freeze record blob at HEAD = at its last commit) and parse as JSON; normal drill only: the
     synthetic TEST stage evaluated exactly N, RAG and the TEST list's checkpoints with the list's state_sha256.

My own code only (da_ruling_r1_lib.py); nothing of the Executor is imported, called or copied. Standard library, CPU
only, no model weights, no TEST data.
Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_b_freeze.py
"""
import glob
import json
import math
import os
import platform
import shutil
import socket
import subprocess
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_ruling_r1_lib as L  # noqa: E402

CLONES = L.WORK + "/clones_b"
BUNDLES = L.REPO + "/metrix/e2/reports/ruling/drills"
DRILL_WORK = L.SCRATCH + "/drills_r1"
DRILLS = ["normal", "st10_d1"]
ARMS = ["F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"]
KEYS = ["F-stage1", "A-stage1"] + ARMS
CHAIN = {"F-stage1": ["F-stage1"], "A-stage1": ["A-stage1"], "F-seq": ["F-stage1", "F-seq"],
         "F-rep4": ["F-stage1", "F-rep4"], "F-rep1": ["F-stage1", "F-rep1"],
         "F-cons": ["F-stage1", "F-seq", "F-cons"], "A-seq": ["A-stage1", "A-seq"]}
STAGE = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq": "F-seq.stage2", "F-rep4": "F-rep4.stage2",
         "F-rep1": "F-rep1.stage2", "F-cons": "F-cons.stage3", "A-seq": "A-seq.stage2"}
FAMILY = [("F-rep4", "F-seq", "R", 1), ("F-rep1", "F-seq", "R", 1), ("A-seq", "F-seq", "R", 1),
          ("F-cons", "F-seq", "Acq2", 2)]
COST_FIELDS = ["steps", "sentences", "new_sentences", "replay_sentences", "stage3_sentences",
               "gpu_seconds_train_and_checks", "gpu_seconds_evaluation", "gpu_seconds_save", "gpu_seconds_reload"]
HEX64 = set("0123456789abcdef")
FAILS = []
COUNT = [0]


def eq(label, got, want):
    """got = my recomputed / expected value, want = what the record holds."""
    COUNT[0] += 1
    if isinstance(got, float) or isinstance(want, float):
        ok = isinstance(got, (int, float)) and isinstance(want, (int, float)) and abs(got - want) <= 1e-12
    else:
        ok = got == want
    if not ok:
        FAILS.append(label)
        print("    MISMATCH %s: expected %r, record %r" % (label, got, want))
    return ok


def is_hex64(x):
    return isinstance(x, str) and len(x) == 64 and set(x) <= HEX64


def drill(name, repo=None):
    """B1-B7 on a fresh clone of the drill's bundle (`repo` given: on that directory instead; my sensitivity check)."""
    print("\n" + "=" * 100 + "\nDRILL %s%s\n" % (name, "" if repo is None else " (on %s)" % repo) + "=" * 100)
    if repo is None:
        repo = os.path.join(CLONES, name)
        if os.path.exists(repo):
            shutil.rmtree(repo)
        subprocess.run(["git", "clone", "-q", "--branch", "metrix-e2", os.path.join(BUNDLES, name + ".bundle"), repo],
                       check=True)
    head = L.git(repo, "rev-parse", "HEAD").decode().strip()
    root = os.path.join(repo, "metrix", "e2")
    print("  fresh clone", repo, "HEAD", head)
    n0, f0 = COUNT[0], len(FAILS)
    sm = L.load(os.path.join(root, "SPLIT_MANIFEST.json"))["batches"]
    b1 = sm["batch1"]
    seeds = L.SEEDS
    runs = {}
    for f in sorted(glob.glob(os.path.join(root, "results", "runs", "*.json"))):
        r = L.load(f)
        runs[r["run"]] = r
    fz = L.load(os.path.join(root, "results", "selection_freeze_record.json"))
    print("  run records %d; freeze record keys %s" % (len(runs), sorted(fz)))

    # ---- B3 comparability (mine) and statuses
    print("\n  B3. statuses.comparable (recomputed from the run records)")
    reached = {n: r["stop"].get("status") == "REACHED" for n, r in runs.items() if r["stage"] != "Z"}
    comp = {}
    for k in KEYS:
        ok = True
        for s in seeds:
            names = ["%s-%d" % (a, s) for a in CHAIN[k]]
            ok = ok and all(reached.get(n, False) for n in names)
        comp[k] = ok
        v = (fz.get("statuses") or {}).get(k)
        eq("statuses.%s.comparable is a boolean" % k, True, isinstance(v, dict) and type(v.get("comparable")) is bool)
        eq("statuses.%s.comparable" % k, ok, (v or {}).get("comparable"))
    print("    recomputed comparable:", comp)

    # ---- B1 / B2 TEST list
    print("\n  B1. TEST list entries vs the run records' checkpoints")
    tl = fz.get("test_checkpoints")
    eq("test_checkpoints is a list", True, isinstance(tl, list))
    tl = tl if isinstance(tl, list) else []
    uses = []
    disk = []
    for i, x in enumerate(tl):
        lab = "test_checkpoints[%d] %s" % (i, x.get("run"))
        eq(lab + " keys", ["aliases", "arm", "run", "seed", "stage", "state_sha256", "step", "uses"], sorted(x))
        run = x.get("run")
        rr = runs.get(run)
        eq(lab + " run record exists", True, rr is not None)
        if rr is None:
            continue
        arm, seed = run.rsplit("-", 1)
        eq(lab + " arm", arm, x.get("arm"))
        eq(lab + " seed", int(seed), x.get("seed"))
        eq(lab + " stage", STAGE.get(arm), x.get("stage"))
        eq(lab + " step = the run's s*", rr["stop"]["s_star"], x.get("step"))
        eq(lab + " step is an integer", True, type(x.get("step")) is int)
        eq(lab + " state_sha256 is 64 hex", True, is_hex64(x.get("state_sha256")))
        eq(lab + " state_sha256 = the run's end", rr["end"]["state_sha256"], x.get("state_sha256"))
        eq(lab + " aliases is a list of run names", True,
           isinstance(x.get("aliases"), list) and all(isinstance(a, str) for a in x["aliases"]))
        us = x.get("uses")
        eq(lab + " uses non-empty list of {key, run, seed}", True,
           isinstance(us, list) and bool(us) and all(isinstance(u, dict) and sorted(u) == ["key", "run", "seed"]
                                                     and u["key"] in KEYS and u["seed"] in seeds for u in us))
        for u in us or []:
            uses.append((u.get("key"), u.get("seed")))
            eq(lab + " use %s/%s run = the entry's run" % (u.get("key"), u.get("seed")), run, u.get("run"))
        hits = [c for c in rr.get("checkpoints") or [] if c.get("step") == x.get("step")]
        eq(lab + " the run record has one checkpoint at that step", 1, len(hits))
        if len(hits) == 1:
            c = hits[0]
            eq(lab + " run-record checkpoint state_sha256 = the list's", x.get("state_sha256"), c.get("state_sha256"))
            eq(lab + " run-record checkpoint path non-empty", True, isinstance(c.get("path"), str) and bool(c["path"]))
            eq(lab + " run-record checkpoint bytes integer >= 0", True, type(c.get("bytes")) is int and c["bytes"] >= 0)
            eq(lab + " run-record end = that checkpoint (step, state_sha256, path, bytes)",
               (c.get("step"), c.get("state_sha256"), c.get("path"), c.get("bytes")),
               (rr["end"].get("step"), rr["end"].get("state_sha256"), rr["end"].get("path"), rr["end"].get("bytes")))
            p = c.get("path") or ""
            ok_disk = os.path.isfile(p) and os.stat(p).st_size == c.get("bytes")
            disk.append(ok_disk)
            eq(lab + " (supplementary, <work>) checkpoint file exists with that size", True, ok_disk)
    print("    entries %d; checkpoint files on disk with the recorded size %d/%d" % (len(tl), sum(disk), len(disk)))

    print("\n  B2. the TEST list follows protocol 9")
    want_runs = ["F-stage1-%d" % s for s in seeds]
    for a in ARMS:
        if comp[a]:
            want_runs += ["%s-%d" % (a, s) for s in seeds]
    if comp["A-seq"]:
        want_runs += ["A-stage1-%d" % s for s in seeds]
    eq("TEST list runs (F stage 1 x 3, comparable arms x 3, A stage 1 x 3 when A-seq comparable)",
       sorted(want_runs), sorted(x.get("run") for x in tl))
    want_uses = sorted((r.rsplit("-", 1)[0], int(r.rsplit("-", 1)[1])) for r in want_runs)
    eq("uses = {(key, seed)} of the list, each once", want_uses, sorted(uses))
    eq("no (key, seed) read from two checkpoints", len(uses), len(set(uses)))
    print("    expected %d checkpoints (+ N and RAG at evaluation); record %d" % (len(want_runs), len(tl)))

    # ---- B4 primary family DEV values for TEST NOT_REACHED comparisons
    print("\n  B4. dev_values.comparisons and the DEV values of comparisons NOT_REACHED on TEST")
    dv = fz.get("dev_values")
    fam = dv.get("comparisons") if isinstance(dv, dict) else None
    eq("dev_values.comparisons is a list", True, isinstance(fam, list))
    fam = fam if isinstance(fam, list) else []
    eq("the four family comparisons (X, Y, metric, batch)", sorted(FAMILY),
       sorted((c.get("X"), c.get("Y"), c.get("metric"), c.get("batch")) for c in fam))
    n_nr = 0
    for x, y, metric, batch in FAMILY:
        hits = [c for c in fam if (c.get("X"), c.get("Y"), c.get("metric")) == (x, y, metric)]
        eq("%s-%s %s: one DEV comparison" % (x, y, metric), 1, len(hits))
        h = hits[0] if hits else {}
        eq("%s-%s %s: status is COMPARED, MATCH_FAILED or NOT_REACHED" % (x, y, metric), True,
           h.get("status") in ("COMPARED", "MATCH_FAILED", "NOT_REACHED"))
        test_nr = not (comp[x] and comp[y])
        eq("%s-%s %s: DEV status NOT_REACHED iff a side is not comparable" % (x, y, metric), test_nr,
           h.get("status") == "NOT_REACHED")
        if test_nr:
            n_nr += 1
            dvv = h.get("dev_values")
            ok = isinstance(dvv, dict) and all(isinstance(v, dict) for v in dvv.values())
            try:
                for v in (dvv or {}).values():
                    for z in v.values():
                        Fraction(str(z))
            except (ValueError, ZeroDivisionError, TypeError):
                ok = False
            eq("%s-%s %s: NOT_REACHED on TEST -> DEV comparison holds dev_values (exact fractions)" % (x, y, metric),
               True, ok)
    print("    comparisons NOT_REACHED on TEST (their DEV values checked): %d" % n_nr)

    # ---- B5 draws
    print("\n  B5. F-rep1 draws over batch 1")
    dr = fz.get("draws")
    fr1 = [s for s in seeds if ("F-rep1", s) in uses]
    eq("draws is a map of seeds", True, isinstance(dr, dict) and all(str(k).isdigit() for k in dr))
    for s in fr1:
        d = (dr or {}).get(str(s))
        eq("draws.%d is {fact_id: int >= 0}" % s, True,
           isinstance(d, dict) and all(type(v) is int and v >= 0 for v in d.values()))
        eq("draws.%d keys = the 120 batch-1 facts (SPLIT_MANIFEST)" % s, sorted(b1), sorted(d or {}))
        rr = runs["F-rep1-%d" % s]
        eq("draws.%d = run record F-rep1-%d draws" % (s, s), rr.get("draws"), d)
        eq("draws.%d total = the run's steps (m = 1)" % s, rr["stop"]["steps_run"], sum((d or {}).values()))
    print("    F-rep1 seeds in the TEST list %s; drawn at least once per seed %s" % (
        fr1, {s: sum(1 for v in (dr or {}).get(str(s), {}).values() if v > 0) for s in fr1}))

    # ---- B6 cost
    print("\n  B6. cost of the comparable arms (protocol 10.5)")
    cost = fz.get("cost")
    eq("cost is a map of arms", True, isinstance(cost, dict))
    for a in ARMS:
        if not comp[a]:
            continue
        per = (cost or {}).get(a) or {}
        sv = per.get("seeds") if isinstance(per.get("seeds"), dict) else {}
        eq("cost.%s.seeds holds the three seeds" % a, sorted(str(s) for s in seeds), sorted(sv))
        for s in seeds:
            v = sv.get(str(s)) or {}
            eq("cost.%s.seeds.%d numeric fields" % (a, s), [],
               [k for k in COST_FIELDS if type(v.get(k)) not in (int, float)])
        mean = per.get("mean") or {}
        for k in COST_FIELDS:
            vals = [float((sv.get(str(s)) or {}).get(k, math.nan)) for s in seeds]
            eq("cost.%s.mean.%s = the three seeds' mean" % (a, k), sum(vals) / len(vals), mean.get(k))
        print("    %-7s mean steps %s sentences %s" % (a, mean.get("steps"), mean.get("sentences")))

    # ---- B7 committed, pushed, parses
    print("\n  B7. committed and pushed")
    eq("HEAD = refs/remotes/origin/metrix-e2", head,
       L.git(repo, "rev-parse", "refs/remotes/origin/metrix-e2").decode().strip())
    eq("working tree clean", "", L.git(repo, "status", "--porcelain").decode())
    rel = "metrix/e2/results/selection_freeze_record.json"
    last = L.git(repo, "log", "-1", "--format=%H", "--", rel).decode().strip()
    eq("freeze record blob at HEAD = at its last commit %s" % last[:12],
       L.git(repo, "rev-parse", "%s:%s" % (last, rel)).decode().strip(),
       L.git(repo, "rev-parse", "HEAD:%s" % rel).decode().strip())
    tracked = L.git(repo, "ls-files", "metrix/e2/results/runs").decode().split()
    eq("every run record is tracked", sorted("metrix/e2/results/runs/%s.json" % n for n in runs), sorted(tracked))
    if os.path.exists(os.path.join(root, "results", "test_evaluation_result.json")):
        te = L.load(os.path.join(root, "results", "test_evaluation_result.json"))
        want = {"N", "RAG"} | {"%s@%d" % (x["run"], x["step"]) for x in tl}
        eq("synthetic TEST stage models = N, RAG and the TEST list", sorted(want), sorted(te["models"]))
        for x in tl:
            m = "%s@%d" % (x["run"], x["step"])
            eq("%s state_sha256 in the TEST result = the list's" % m, x["state_sha256"],
               (te["models"].get(m) or {}).get("state_sha256"))
    else:
        print("    no TEST result in this drill (step 11 not executed)")
    n, f = COUNT[0] - n0, len(FAILS) - f0
    print("\n  DRILL %s: compared %d, mismatches %d, clone HEAD %s" % (name, n, f, head))
    return {"compared": n, "mismatches": f, "head": head, "test_not_reached": n_nr, "test_list": len(tl),
            "mismatch_labels": FAILS[f0:]}


def main():
    print("data-auditor ruling patch r1 item B (selection freeze record: what TEST reads after the marker); host",
          socket.gethostname(), "; python", platform.python_version(), "; CPU only; no weights; no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree", L.staged_tree(L.REPO))
    os.makedirs(CLONES, exist_ok=True)
    res = {n: drill(n) for n in DRILLS}
    print("\n" + "=" * 100)
    for n, r in res.items():
        print("DRILL %-8s compared %4d mismatches %d TEST list %d NOT_REACHED-on-TEST comparisons %d clone_head %s" % (
            n, r["compared"], r["mismatches"], r["test_list"], r["test_not_reached"], r["head"]))
    print("ITEM B RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES %d: %s" % (len(FAILS), FAILS))


if __name__ == "__main__":
    main()
