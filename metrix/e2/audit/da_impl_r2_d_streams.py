"""data-auditor, implementation work commit 1, round 2 (staged tree 6675008b on HEAD 98d254d0), item D: training streams.

Rules written from the texts (protocol 5.1-5.3; DATA_MANIFEST seeds.purposes; ARM_SPACE training_contract):
  stream for n rows, m rows per step: P_k = list(range(n)) shuffled by rng_rule(seed, purpose with <k> = k),
  k = 1, 2, ...; the permutations are concatenated; step s takes stream positions (s-1)m .. sm-1.
  rng_rule(SEED, purpose) = random.Random(int.from_bytes(sha256(f'{SEED}:{purpose}').digest()[:8], 'big')).
  purposes: e2:stage1:order:<k> (batch 1, 8 per step: F stage 1 and A stage 1), e2:stage2:order:<k> (batch 2: 8 for
  F-seq / A-seq / Z, 4 for F-rep4, 7 for F-rep1), e2:replay:batch1:<k> (batch 1: 4 for F-rep4, 1 for F-rep1),
  e2:stage3:order:<k> (batch 1, 8 per step: F-cons stage 3). Batch-2 part first, then the replay part.
  Row numbers 0..119 are the batch's rows of train_F.jsonl in file order (SPLIT_MANIFEST batches.training_rows).
  lr(s) = peak * s / 30 (s <= 30), peak afterwards; peak F 3e-5, A 1e-4, Z 0. A: step s uses anchor documents
  (4 s + i) mod 512, i = 0..3. Draws (F-rep1; also F-rep4 where recorded) = replay rows per batch-1 fact.
  Seeds: 101, 202, 303; the GPU trial (segment T) uses 909.
Checks
 D0. The protocol 5.3 self-check values recomputed from the stream rule (F-rep1 / F-rep4 draw counts at steps 60,
     120, 240, 360; 18 batch-1 facts drawn by all three seeds at step 60; F-rep1 steps with a repeated batch-2 row
     within 240 steps: 0, 0, 0, 1 for 101, 202, 303, 909).
 D1. Every run record results/runs/<run>.json of the three drills (fresh clones from item A): per-step rows,
     step numbers, lr, anchor documents / anchor tokens (A), number of steps = stop.steps_run (Z: 30), draws.
 D2. The GPU-trial runs of gpu_trial/trial_record.json (seed 909, 12 steps each).
 D3. selection_freeze_record draws = run records draws.
 D4. (round 2) Cost sentence counts from the logged rows (protocol 10.5: sentences = steps x 8; F-rep new / replay
     sentences): per run, the batch-2 rows of the log = cost.new_sentences, the batch-1 rows of an F-rep stage 2 =
     cost.replay_sentences, the batch-1 rows of F-cons stage 3 = cost.stage3_sentences (not replay), the batch-1
     rows of a stage 1 = cost.stage1_sentences, all rows = cost.sentences, log length = cost.steps.
What cannot be recomputed from records: that the training code fed exactly the logged rows into the forward pass
(the log is the only witness; the smoke model is a random tiny model), and the per-step fact_tokens / losses (they
depend on the training input format and the model).

My own code only; no Executor code imported, called or copied. Standard library; CPU only; no TEST data. Run:
  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_d_streams.py
"""
import hashlib
import json
import os
import platform
import random
import socket
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_impl_r2_lib as L  # noqa: E402  (data-auditor's own library)

DRILLS = ["normal", "declined", "no_forgetting"]
DW = "/tmp/claude-0/s/126974184287/scratchpad/drills_r2"
CLONES = L.WORK + "/clones"
PURPOSE = {"stage1": "e2:stage1:order:%d", "stage2": "e2:stage2:order:%d", "replay": "e2:replay:batch1:%d",
           "stage3": "e2:stage3:order:%d"}
BATCH_OF = {"stage1": "batch1", "stage2": "batch2", "replay": "batch1", "stage3": "batch1"}
PARTS = {"F-stage1": [("stage1", 8)], "A-stage1": [("stage1", 8)], "F-seq.stage2": [("stage2", 8)],
         "A-seq.stage2": [("stage2", 8)], "Z": [("stage2", 8)], "F-rep4.stage2": [("stage2", 4), ("replay", 4)],
         "F-rep1.stage2": [("stage2", 7), ("replay", 1)], "F-cons.stage3": [("stage3", 8)]}
PEAK = {"F": 3e-5, "A": 1e-4}
FAILS = []
N = [0]
COST_SEEN = []


def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def stream(seed, part, n, m, steps):
    need = m * steps
    out, k = [], 1
    while len(out) < need:
        p = list(range(n))
        rng_rule(seed, PURPOSE[part] % k).shuffle(p)
        out += p
        k += 1
    return [out[(s - 1) * m:s * m] for s in range(1, steps + 1)]


def expected_rows(seed, stage_key, steps):
    parts = [(p, m, stream(seed, p, 120, m, steps)) for p, m in PARTS[stage_key]]
    return [[[BATCH_OF[p], x] for p, m, st in parts for x in st[s]] for s in range(steps)]


def cmp(label, got, want, show=True, width=96):
    N[0] += 1
    ok = got == want
    if not ok:
        FAILS.append(label)
    if show or not ok:
        g = got if len(str(got)) < 90 else str(got)[:90] + "..."
        print(f"  {label:<{width}} {g}  {'== expected' if ok else 'MISMATCH; expected: ' + str(want)[:300]}")
    return ok


def stage_key(stage, run):
    if run.startswith("Z") or stage == "Z":
        return "Z"
    return stage


def check_log(tag, log, seed, key, method, steps_expected, b1):
    """Compare a per-step log with the recomputed stream; returns (#mismatching steps, draws per batch-1 fact)."""
    exp = expected_rows(seed, key, len(log))
    bad_rows = [i + 1 for i, (e, g) in enumerate(zip(exp, log)) if g["rows"] != e]
    bad_step = [i + 1 for i, g in enumerate(log) if g["step"] != i + 1]
    peak = 0.0 if key == "Z" else PEAK[method]
    bad_lr = [g["step"] for g in log if abs(g["lr"] - peak * min(g["step"], 30) / 30) > 1e-12]
    bad_anchor = []
    if method == "A":
        bad_anchor = [g["step"] for g in log if g.get("anchor_docs") != [(4 * g["step"] + i) % 512 for i in range(4)]
                      or g.get("anchor_tokens") != 512]
    else:
        bad_anchor = [g["step"] for g in log if "anchor_docs" in g]
    cmp("%s steps logged" % tag, len(log), steps_expected, show=False)
    cmp("%s steps whose rows differ from the stream" % tag, bad_rows, [], show=False)
    cmp("%s step numbering 1..n" % tag, bad_step, [], show=False)
    cmp("%s steps whose lr differs from peak*min(s,30)/30 (peak %g)" % (tag, peak), bad_lr, [], show=False)
    cmp("%s steps with wrong anchor docs (A: (4s+i) mod 512; F: none)" % tag, bad_anchor, [], show=False)
    sizes = Counter(len(g["rows"]) for g in log)
    cmp("%s rows per step = 8" % tag, set(sizes), {8}, show=False)
    draws = Counter()
    for g in log:
        for b, x in g["rows"]:
            if b == "batch1" and key in ("F-rep4.stage2", "F-rep1.stage2"):
                draws[b1[x]] += 1
    return len(bad_rows) + len(bad_lr) + len(bad_anchor) + len(bad_step), {f: draws.get(f, 0) for f in b1}


def main():
    print("data-auditor impl r2 item D (training streams); host", socket.gethostname(), "; python",
          platform.python_version(), "; standard library, CPU only; no model, no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree", L.staged_tree(L.REPO))
    sm = L.load(os.path.join(L.REPO, "metrix/e2/SPLIT_MANIFEST.json"))
    b1 = sm["batches"]["batch1"]

    # ------------------------------------------------------------------ D0
    print("\n== D0. protocol 5.3 self-check values from the stream rule")
    def drawcount(seed, m, steps):
        c = Counter(x for st in stream(seed, "replay", 120, m, steps) for x in st)
        return Counter(c.get(i, 0) for i in range(120))
    for seed in (101, 202, 303, 909):
        cmp("seed %d F-rep1 draws at step 60 {count: facts}" % seed, dict(drawcount(seed, 1, 60)), {1: 60, 0: 60})
        cmp("seed %d F-rep1 draws at step 120" % seed, dict(drawcount(seed, 1, 120)), {1: 120})
        cmp("seed %d F-rep1 draws at step 240" % seed, dict(drawcount(seed, 1, 240)), {2: 120})
        cmp("seed %d F-rep4 draws at steps 60/120/240/360" % seed,
            [dict(drawcount(seed, 4, s)) for s in (60, 120, 240, 360)], [{2: 120}, {4: 120}, {8: 120}, {12: 120}])
    sets = [set(x for st in stream(s, "replay", 120, 1, 60) for x in st) for s in (101, 202, 303)]
    cmp("batch-1 facts drawn by all three seeds at step 60 (F-rep1)", len(sets[0] & sets[1] & sets[2]), 18)
    rep = [sum(1 for st in stream(s, "stage2", 120, 7, 240) if len(set(st)) < 7) for s in (101, 202, 303, 909)]
    cmp("F-rep1 batch-2 part: steps with a repeated row within 240 steps (101, 202, 303, 909)", rep, [0, 0, 0, 1])

    # ------------------------------------------------------------------ D1 / D2 / D3
    total_steps = 0
    for name in DRILLS:
        e2 = os.path.join(CLONES, name, "metrix", "e2")
        print("\n== D1. %s: run records (clone %s)" % (name, L.git(os.path.join(CLONES, name), "rev-parse", "HEAD").decode().strip()))
        runs = sorted(os.listdir(os.path.join(e2, "results", "runs")))
        draws_of = {}
        for fn in runs:
            rr = L.load(os.path.join(e2, "results", "runs", fn))
            run = rr["run"]
            key = stage_key(rr["stage"], run)
            method = "F" if key == "Z" else rr["method"]
            steps_exp = 30 if key == "Z" else rr["stop"]["steps_run"]
            fails0 = len(FAILS)
            nbad, dr = check_log(run, rr["log"], rr["seed"], key, method, steps_exp, b1)
            cmp("%s parts" % run, [list(x) for x in rr["parts"]], [[p, m] for p, m in PARTS[key]], show=False)
            cmp("%s learning_rate (peak)" % run, rr["learning_rate"], 0.0 if key == "Z" else PEAK[method], show=False)
            if method == "A" and key != "Z":
                cmp("%s anchor_tokens = 512 x steps" % run, rr["anchor_tokens"], 512 * len(rr["log"]), show=False)
            if key == "F-rep1.stage2":
                cmp("%s draws = recomputed (replay rows per batch-1 fact)" % run, rr["draws"], dr, show=False)
                draws_of[str(rr["seed"])] = dr
            elif key == "F-rep4.stage2" and rr["draws"] is not None:
                cmp("%s draws (extra field) = recomputed" % run, rr["draws"], dr, show=False)
            else:
                cmp("%s draws null" % run, rr["draws"], None, show=False)
            # D4: cost sentence counts from the logged rows
            b1rows = sum(1 for g in rr["log"] for b, _ in g["rows"] if b == "batch1")
            b2rows = sum(1 for g in rr["log"] for b, _ in g["rows"] if b == "batch2")
            exp_cost = {"steps": len(rr["log"]), "sentences": b1rows + b2rows, "new_sentences": b2rows,
                        "replay_sentences": b1rows if key in ("F-rep4.stage2", "F-rep1.stage2") else 0,
                        "stage3_sentences": b1rows if key == "F-cons.stage3" else 0,
                        "stage1_sentences": b1rows if key in ("F-stage1", "A-stage1") else 0}
            if key == "Z":
                exp_cost["new_sentences"] = b2rows
            got_cost = {k: rr["cost"].get(k) for k in exp_cost}
            cmp("%s cost sentence counts from the log" % run, got_cost, exp_cost, show=False)
            COST_SEEN.append((run, got_cost))
            total_steps += len(rr["log"])
            print("  %-14s seed %d %-14s parts %-34s steps %3d  first step rows %s  -> %s" % (
                run, rr["seed"], key, PARTS[key], len(rr["log"]), rr["log"][0]["rows"] if rr["log"] else None,
                "all equal" if len(FAILS) == fails0 else "MISMATCH"))
        fz = L.load(os.path.join(e2, "results", "selection_freeze_record.json"))
        print("\n== D3. %s: selection_freeze_record draws" % name)
        cmp("%s freeze draws = F-rep1 run draws (seeds %s)" % (name, sorted(draws_of)), fz["draws"], draws_of)
        if draws_of:
            for s, d in sorted(draws_of.items()):
                c = Counter(d.values())
                print("  seed %s: F-rep1 draws distribution {count: facts} %s" % (s, dict(sorted(c.items()))))

        print("\n== D2. %s: GPU-trial runs (seed 909)" % name)
        tr = L.load(os.path.join(e2, "gpu_trial", "trial_record.json"))
        cmp("%s trial seed" % name, tr["seed"], 909)
        for run, v in sorted(tr["runs"].items()):
            st = v["stage"]
            key = "Z" if st == "Z" else st
            method = "A" if key.startswith("A") else "F"
            fails0 = len(FAILS)
            check_log("%s %s" % (name, run), v["log"], 909, key, method, 12, b1)
            cmp("%s %s steps_run" % (name, run), v["steps_run"], 12, show=False)
            cmp("%s %s learning_rate" % (name, run), v["learning_rate"], 0.0 if key == "Z" else PEAK[method], show=False)
            total_steps += len(v["log"])
            print("  %-18s %-14s steps %3d  first step rows %s  -> %s" % (
                run, key, len(v["log"]), v["log"][0]["rows"], "all equal" if len(FAILS) == fails0 else "MISMATCH"))

    print("\n== D4. cost sentence counts from the logs (one line per stage and seed of the normal drill)")
    for run, c in COST_SEEN[:24]:
        print("  %-14s %s" % (run, c))
    print("  runs checked (all drills):", len(COST_SEEN))
    print("\n  logged steps checked", total_steps, "; comparisons", N[0], "; mismatches", len(FAILS))
    print("\nITEM D RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS[:20]))


if __name__ == "__main__":
    main()
