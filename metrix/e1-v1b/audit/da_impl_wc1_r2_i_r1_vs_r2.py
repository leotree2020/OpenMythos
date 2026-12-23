"""Part I (round 2): the rerun smoke (tree 2f0803f3) against the round-1 smoke (tree 4f87f084).

The round-1 fix changes only termination.py (the conclusion word when a method ended early), pipeline.step1 (the
order of the machine check and step_start) and texts; data, leakage, training, iso and TEST-list code are unchanged
(part A). So these values must be identical in the two smoke runs (fixed a priori, before the comparison):
  M1 data hashes: step1_record files (canonical, byte), content_hashes; trial records data_hashes (both bundles);
  M2 leakage: step1_record leakage (the whole object);
  M3 learning-quantity sequences: every run record's [(q, a_q)] (the smoke's designed a_q), q0, stop_step,
     stop_reason, steps_run; the L-selection candidates' [(q, a_q)], status at 0.80; the trial records' [(q, a_q)];
  M4 iso: for every method, t, seed: status, reason, s_t, a_s_t, run; the 'comparable' table;
  M5 TEST list: test_checkpoints as (method, run, seed, s_t, targets);
  M6 not_run, early_stop, l_selection (R, selected, excluded, statuses), v1_equality, Gate D / Gate 0 smoke words;
  M7 the smoke log: the segment sequence, the 'checks [...]' lines, the step-9 line, the termination-check result.
Values that may differ (informational, printed): commit hashes, dates, seconds and timings (preflight E),
checkpoint paths; state_sha256 and losses (equal only if the CPU training is bit-deterministic across processes).
I0 binds the scratch <work> directories (read by parts B, C, C2, D, G) to the new bundles: the HEAD of
<work>/smoke_repo == the HEAD of the bundle clone (git rev-parse only).
I8 lists every JSON leaf that differs between the two smoke repositories, by key name (leaves inside the embedded
copies of the interpretation entries are counted per entry id: only V1B-I16 / V1B-I18 may differ, change (3)); no
differing leaf may carry a must-equal key name.
I9 compares the auditor's own stdout of round 1 and round 2, part by part (comparisons, differences, and the lines
that differ after replacing tree / script names).
data-auditor; independent (no Executor code imported, called or copied); standard library only.
"""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r2_lib import (ROOT, TREE, TREE_R1, V1B, WORKDIR, SMOKE_WORK, TRIAL_WORK, BUNDLES, run, git_blob,  # noqa: E402
                                sha, header, Tally, clone_dirs)

header("da_impl_wc1_r2_i_r1_vs_r2.py")
T = Tally()
new = clone_dirs()

print("== I0. the round-1 bundles (tree %s) and the binding of the scratch <work> directories" % TREE_R1[:8])
old = {}
os.makedirs(WORKDIR + "/r1_bundles", exist_ok=True)
for name, rel in BUNDLES.items():
    b = git_blob(TREE_R1, rel)
    p = "%s/r1_bundles/%s.bundle" % (WORKDIR, name)
    open(p, "wb").write(b)
    dest = "%s/r1_%s" % (WORKDIR, name)
    if os.path.isdir(dest):
        shutil.rmtree(dest)          # the auditor's own temporary clone
    run(["git", "clone", "-q", p, dest], cwd=WORKDIR)
    run(["git", "-C", dest, "bundle", "verify", "-q", p], cwd=WORKDIR)
    old[name] = dest
    print("  round-1 %s bundle sha256 %s -> %s HEAD %s" % (name, sha(b), dest, run(["git", "-C", dest, "rev-parse", "HEAD"]).decode().strip()))
for name, w in (("smoke", SMOKE_WORK), ("trial", TRIAL_WORK)):
    h_work = run(["git", "-C", w + "/smoke_repo", "rev-parse", "HEAD"]).decode().strip()
    h_new = run(["git", "-C", new[name], "rev-parse", "HEAD"]).decode().strip()
    h_old = run(["git", "-C", old[name], "rev-parse", "HEAD"]).decode().strip()
    T.eq("%s: HEAD of %s/smoke_repo == HEAD of the round-2 bundle (%s)" % (name, w.split("/")[-1], h_new[:8]), h_work, h_new, width=96)
    T.true("%s: round-2 HEAD differs from round-1 HEAD %s (a new run)" % (name, h_old[:8]), h_new != h_old, width=96)
print()


def J(repo, path):
    return json.loads(git_blob("HEAD", path, repo))


def ls(repo, d):
    return sorted(x for x in run(["git", "-C", repo, "ls-tree", "-r", "--name-only", "HEAD", d]).decode().split("\n") if x)


R = V1B + "/results/"
S_old, S_new = old["smoke"], new["smoke"]

print("== I1. M1 data hashes")
o1, n1 = J(S_old, R + "step1_record.json"), J(S_new, R + "step1_record.json")
for f in sorted(n1["files"]):
    T.eq("step1 files[%s] (canonical, byte)" % f, (n1["files"][f]["canonical_sha256"], n1["files"][f]["byte_sha256"]),
         (o1["files"][f]["canonical_sha256"], o1["files"][f]["byte_sha256"]), width=96)
T.eq("step1 files: same names (%d)" % len(n1["files"]), sorted(n1["files"]), sorted(o1["files"]), width=96)
T.eq("step1 content_hashes (%d keys)" % len(n1["content_hashes"]), n1["content_hashes"], o1["content_hashes"], width=96)
for name in ("smoke", "trial"):
    a, b = J(old[name], V1B + "/gpu_trial/trial_record.json"), J(new[name], V1B + "/gpu_trial/trial_record.json")
    T.eq("%s bundle trial_record data_hashes" % name, b["data_hashes"], a["data_hashes"], width=96)
print()

print("== I2. M2 leakage (step1_record.leakage, the whole object)")
for k in sorted(n1["leakage"]["checks"]):
    c = n1["leakage"]["checks"][k]
    print("  %-4s value %s limit %s within %s" % (k, c.get("value"), c.get("limit"), c.get("within_limit")))
T.eq("step1 leakage object", n1["leakage"], o1["leakage"], width=96)
print()

print("== I3. M3 learning-quantity sequences")
runs_old, runs_new = ls(S_old, R + "runs/"), ls(S_new, R + "runs/")
T.eq("run records: same names (%d)" % len(runs_new), [os.path.basename(x) for x in runs_new],
     [os.path.basename(x) for x in runs_old], width=96)
for p in runs_new:
    a, b = J(S_old, p), J(S_new, p)
    seq = lambda r: [(c["step"], c["a_q"]) for c in r["checks"]]   # noqa: E731
    key = lambda r: (r["q0"], r["stop_step"], r["stop_reason"], r["steps_run"])   # noqa: E731
    if b["checks"]:
        print("  %-22s %s" % (os.path.basename(p)[:-5], " ".join("%d:%s" % x for x in seq(b))))
    T.eq("  %s: [(q, a_q)], (q0, stop_step, stop_reason, steps_run)" % os.path.basename(p)[:-5],
         (seq(b), key(b)), (seq(a), key(a)), width=96)
a, b = J(S_old, R + "l_selection_record.json"), J(S_new, R + "l_selection_record.json")
for lr in sorted(b["candidates"]):
    ca, cb = a["candidates"][lr], b["candidates"][lr]
    T.eq("  L_select %s: [(q, a_q)], stop_step, status_0.80" % lr,
         ([(c["step"], c["a_q"]) for c in cb["checks"]], cb["stop_step"], cb["status_0.80"]),
         ([(c["step"], c["a_q"]) for c in ca["checks"]], ca["stop_step"], ca["status_0.80"]), width=96)
for name in ("smoke", "trial"):
    a, b = J(old[name], V1B + "/gpu_trial/trial_record.json"), J(new[name], V1B + "/gpu_trial/trial_record.json")
    for arm in sorted(b["runs"]):
        T.eq("  %s bundle trial %s: [(q, a_q)]" % (name, arm), [(c["step"], c["a_q"]) for c in b["runs"][arm]["checks"]],
             [(c["step"], c["a_q"]) for c in a["runs"][arm]["checks"]], width=96)
    T.eq("  %s bundle trial decision" % name, b["decision"], a["decision"], width=96)
print()

print("== I4. M4 iso (selection_freeze_record.iso, comparable)")
so, sn = J(S_old, R + "selection_freeze_record.json"), J(S_new, R + "selection_freeze_record.json")
FIELDS = ("status", "reason", "s_t", "a_s_t", "run")
for m in sorted(sn["iso"]):
    for t in sorted(sn["iso"][m]):
        for s in sorted(sn["iso"][m][t]["seeds"]):
            x, y = sn["iso"][m][t]["seeds"][s], so["iso"][m][t]["seeds"][s]
            T.eq("  %s t=%s seed %s: %s" % (m, t, s, " ".join("%s=%s" % (f, x.get(f)) for f in FIELDS)),
                 [x.get(f) for f in FIELDS], [y.get(f) for f in FIELDS], width=96)
        mo = {k: v for k, v in sn["iso"][m][t].items() if k != "seeds"}
        mo_old = {k: v for k, v in so["iso"][m][t].items() if k != "seeds"}
        T.eq("  %s t=%s method-level fields %s" % (m, t, sorted(mo)), mo, mo_old, width=96)
T.eq("comparable %s" % json.dumps(sn["comparable"], sort_keys=True), sn["comparable"], so["comparable"], width=40)
print()

print("== I5. M5 TEST list")
tl = lambda r: [(x["method"], x["run"], x["seed"], x["s_t"], x["targets"]) for x in r["test_checkpoints"]]   # noqa: E731
for x in tl(sn):
    print("  %s" % (x,))
T.eq("test_checkpoints (method, run, seed, s_t, targets): %d entries" % len(sn["test_checkpoints"]), tl(sn), tl(so), width=96)
print()

print("== I6. M6 not_run, early_stop, l_selection, v1_equality, smoke words of Gate D / Gate 0")
print("  not_run %s; early_stop %s" % (sn["not_run"], json.dumps(sn["early_stop"], sort_keys=True)))
T.eq("not_run", sn["not_run"], so["not_run"], width=96)
T.eq("early_stop (method_early_end [], stop None, ...)", sn["early_stop"], so["early_stop"], width=96)
T.eq("early_stop.method_early_end == [] (no method early end in the smoke)", sn["early_stop"]["method_early_end"], [], width=96)
T.eq("l_selection", sn["l_selection"], so["l_selection"], width=96)
T.eq("v1_equality", sn["v1_equality"], so["v1_equality"], width=96)
GD = ("gate_d_status", "d2_status", "conditions", "d1_conditions", "d2_conditions", "reasons", "st14")
a, b = J(S_old, R + "gate_d_record.json"), J(S_new, R + "gate_d_record.json")
T.true("gate_d_record.json: gate_d has the keys %s" % (GD,), all(x in b["gate_d"] for x in GD), width=96)
T.eq("gate_d_record.json: gate_d.{%s} (%s / %s)" % (", ".join(GD), b["gate_d"]["gate_d_status"], b["gate_d"]["d2_status"]),
     {x: b["gate_d"][x] for x in GD}, {x: a["gate_d"][x] for x in GD}, width=96)
a, b = J(S_old, R + "gate0_record.json"), J(S_new, R + "gate0_record.json")
T.eq("gate0_record.json: the whole gate0 object (keys %s)" % sorted(b["gate0"]), b["gate0"], a["gate0"], width=96)
ex_o = [x for x in ls(S_old, R) if "experiment_record_" in x]
ex_n = [x for x in ls(S_new, R) if "experiment_record_" in x]
for po, pn in zip(ex_o, ex_n):
    a, b = J(S_old, po), J(S_new, pn)
    T.eq("%s: Status; Actual.method_early_end; Actual.not_run" % re.sub(r"_\d{8}T\d{6}Z", "", os.path.basename(pn)),
         (b["template"]["Status"], b["template"]["Actual"].get("method_early_end"), b["template"]["Actual"].get("not_run")),
         (a["template"]["Status"], a["template"]["Actual"].get("method_early_end"), a["template"]["Actual"].get("not_run")), width=96)
print()

print("== I7. M7 the smoke logs (wc1_smoke.txt of both trees)")
lo = git_blob(TREE_R1, V1B + "/reports/impl/wc1_smoke.txt").decode()
ln = git_blob(TREE, V1B + "/reports/impl/wc1_smoke.txt").decode()


def strip_ts(s):
    return re.sub(r"^\[\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ\] ", "", s)


for lab, pat in (("segments ended", r"\] segment (\S+) ended"),
                 ("checks lines", r"\] ((?:\S+): \d+ steps; checks \[.*\]; \d+ checkpoints saved)"),
                 ("step 9 line", r"\] (step 9: comparable .*)"),
                 ("L selection line", r"\] (L selection: .*)"),
                 ("smoke stop lines", r"\] (smoke: ST\d+ would stop here.*)"),
                 ("smoke result", r"^(smoke completed: .*)$"),
                 ("termination-check result", r"^(termination-check result: .*)$"),
                 ("termination-check present lines", r"^(present: .*)$"),
                 ("termination-check pending", r"^(pending: .*)$")):
    a, b = re.findall(pat, lo, re.M), re.findall(pat, ln, re.M)
    a, b = [re.sub(r"_\d{8}T\d{6}Z", "_<start>", x) for x in a], [re.sub(r"_\d{8}T\d{6}Z", "_<start>", x) for x in b]
    print("  %s: %d lines%s" % (lab, len(b), (": %s" % b) if len(b) <= 3 else ""))
    T.eq("  %s (round 2 == round 1)" % lab, b, a, width=96)
t2 = re.findall(r"^termination-check result: (\S+)", ln, re.M)
T.eq("round-2 termination self-check: PASS (no method early end, no stop)", t2, ["PASS"], width=96)
tc = ln[ln.index("run_v1b.py termination-check"):]
tc = tc[:tc.index("\nexit=") + 8]
T.true("round-2 termination-check block: no 'method early end' line, no NOT_PRODUCED / NOT_RUN line",
       "method early end" not in tc and "NOT_PRODUCED" not in tc and "NOT_RUN" not in tc, width=96)
print("  preflight lines (timings: may differ):")
for x in re.findall(r"\] (preflight \(smoke\).*)", lo):
    print("    round 1: %s" % x)
for x in re.findall(r"\] (preflight \(smoke\).*)", ln):
    print("    round 2: %s" % x)
print()

print("== I8. informational: every JSON leaf that differs between the two smoke repositories (HEAD), by key name")
from collections import Counter  # noqa: E402


def leaves(o, p=()):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from leaves(v, p + (str(k),))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from leaves(v, p + ("[%d]" % i,))
    else:
        yield p, o


def norm_path(path):
    return re.sub(r"_\d{8}T\d{6}Z", "_<start>", path)


for name in ("smoke", "trial"):
    po = {norm_path(x): x for x in ls(old[name], V1B) if x.endswith(".json")}
    pn = {norm_path(x): x for x in ls(new[name], V1B) if x.endswith(".json")}
    T.eq("%s: the same JSON files (%d; start time in the experiment-record names normalised)" % (name, len(pn)),
         sorted(pn), sorted(po), width=96)
    keys, ident, files_diff, interp, st_sha = Counter(), 0, 0, Counter(), [0, 0]
    for k in sorted(pn):
        ob, nb = J(old[name], po[k]), J(new[name], pn[k])
        a, b = dict(leaves(ob)), dict(leaves(nb))
        d = [p for p in set(a) | set(b) if a.get(p, "<absent>") != b.get(p, "<absent>")]
        files_diff += bool(d)
        ident += not d
        for p in set(a) | set(b):
            if p and p[-1] == "state_sha256":
                st_sha[0] += 1
                st_sha[1] += a.get(p, "<absent>") != b.get(p, "<absent>")
        for p in d:
            if "interpretations" in p:          # an embedded copy of interpretations.V1B_ENTRIES / V1_ENTRIES
                i = p.index("interpretations")
                node = nb
                for x in p[:i + 2]:
                    node = node[int(x[1:-1])] if x.startswith("[") else node[x]
                interp["%s.%s" % (node.get("id"), p[i + 2])] += 1
                continue
            last = [x for x in p if not x.startswith("[")]
            keys[last[-1] if last else "<list>"] += 1
    print("  %s: JSON files identical %d, with differences %d; differing leaves by key name:" % (name, ident, files_diff))
    for k, v in sorted(keys.items()):
        print("    %-40s %d" % (k, v))
    print("  %s: differing leaves inside the embedded interpretation entries (by entry id and field): %s" % (
        name, dict(sorted(interp.items()))))
    T.true("  %s: the interpretation entries that differ are only V1B-I16 and V1B-I18 (change (3))" % name,
           {x.split(".")[0] for x in interp} <= {"V1B-I16", "V1B-I18"}, width=96)
    print("  %s: state_sha256 leaves %d, differing %d (informational: CPU training bit-identical across the two runs)"
          % (name, st_sha[0], st_sha[1]))
    MUST = {"a_q", "s_t", "a_s_t", "status", "reason", "canonical_sha256", "byte_sha256", "value", "within_limit",
            "q0", "stop_step", "stop_reason", "steps_run", "targets", "status_0.80", "selected_learning_rate", "result"}
    T.eq("  %s: no differing leaf under a must-equal key name %s" % (name, sorted(MUST)), sorted(set(keys) & MUST), [], width=40)
print()

print("== I9. the auditor's stdout, round 1 vs round 2 (parts B, C, C2, D, E, F, G, H)")
AUD = os.path.join(ROOT, V1B, "audit")
for part in ("b_data", "c_leakage", "c2_decode", "d_acquisition", "e_iso", "f_compute", "g_trial", "h_records"):
    a = open("%s/da_impl_wc1_r1_%s_stdout.txt" % (AUD, part), encoding="utf-8").read().split("\n")
    b = open("%s/da_impl_wc1_r2_%s_stdout.txt" % (AUD, part), encoding="utf-8").read().split("\n")
    summ = lambda x: [y for y in x if re.match(r"^(PART \S+: |RESULT: )", y)]   # noqa: E731
    sa, sb = summ(a), summ(b)
    print("  %-14s round 1: %s | round 2: %s" % (part, " / ".join(sa), " / ".join(sb)))
    T.eq("  %s: same number of comparisons and differences, RESULT PASS" % part, sb, sa, width=86)
    T.true("  %s: round 2 RESULT: PASS" % part, "RESULT: PASS" in sb, width=86)

    def nz(x):
        x = [y for y in x if not y.startswith("# ")]
        return [y.replace(TREE_R1, "<TREE>").replace(TREE, "<TREE>").replace("da_impl_wc1_r1", "da_impl_wc1_rN")
                .replace("da_impl_wc1_r2", "da_impl_wc1_rN") for y in x]
    na, nb = nz(a), nz(b)
    only_a = [y for y in na if y not in set(nb)]
    only_b = [y for y in nb if y not in set(na)]
    print("    lines only in round 1: %d; only in round 2: %d (after replacing tree hashes and script names; the "
          "header lines dropped)" % (len(only_a), len(only_b)))
    for y in only_a[:40]:
        print("    - %s" % y[:230])
    if len(only_a) > 40:
        print("    - ... %d more" % (len(only_a) - 40))
    for y in only_b[:40]:
        print("    + %s" % y[:230])
    if len(only_b) > 40:
        print("    + ... %d more" % (len(only_b) - 40))

T.summary("PART I")
