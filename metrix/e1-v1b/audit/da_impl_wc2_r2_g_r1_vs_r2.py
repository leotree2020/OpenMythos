"""data-auditor, implementation work commit 2, round 2, part A (sources of the differences between the round-1 and the
round-2 drill numbers). For each drill, the round-1 bundle (read from the round-1 audited tree R1_TREE with git cat-file)
and the round-2 bundle (from TREE) are cloned into new /tmp directories (branch metrix-e1-v1b-protocol-v1 only); every
JSON file under metrix/e1-v1b/ of the two clones is compared leaf by leaf (exact equality of the parsed values; floats
bit for bit). Differences are grouped by path pattern. Named groups that the regenerated smoke should leave unchanged
(the designed a_q sequences, s_t, iso status, comparability, words, final status, per-unit scores) are listed
separately with their equality. The non-JSON files (LABEL.txt, PROTOCOL_FROZEN, approvals/*.md, ...) are compared as
bytes.
data-auditor; independent (no Executor code imported, called or copied); standard library only; CPU only; no TEST."""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import header, fresh_clone, run, E, TREE, R1_TREE  # noqa: E402

header("da_impl_wc2_r2_g_r1_vs_r2.py")


def walk(o, path=()):
    if isinstance(o, dict):
        if not o:
            yield path, {}
        for k, v in o.items():
            yield from walk(v, path + (k,))
    elif isinstance(o, list):
        if not o:
            yield path, []
        for i, v in enumerate(o):
            yield from walk(v, path + (i,))
    else:
        yield path, o


def pat(fname, path):
    f = re.sub(r"\d{8}T\d{6}Z", "<ts>", fname)
    f = re.sub(r"seed\d+", "seed*", f)
    f = re.sub(r"@\d+", "@*", f)
    out = []
    for p in path:
        if isinstance(p, int):
            out.append("[*]")
        elif re.fullmatch(r"E1V1-[LU]-\w+-(nat|rnd)-\d\d", str(p)):
            out.append("<fact>")
        elif re.fullmatch(r"\d{3}", str(p)):
            out.append("<seed>")
        elif re.fullmatch(r"[A-Za-z_0-9+]+-seed\d+(@\d+)?", str(p)):
            out.append("<run>")
        else:
            out.append(str(p))
    return f + ":" + "/".join(out)


def same(a, b):
    if type(a) is not type(b):
        return False
    if isinstance(a, float):
        return a == b or (a != a and b != b)
    return a == b


ADDED = "ST10 test_load_precheck: ADDED in round 2 (expected to differ: absent in round 1)"
# groups that should not change when the smoke is regenerated (except ADDED) with the same code paths and the same designed values
KEEP = [
    ("a_q of the learning-quantity checks (run records)", re.compile(r"runs/.*:checks/\[\*\]/(a_q|a_q_designed|step)$")),
    ("a_q_measured and per-fact check scores (run records)", re.compile(r"runs/.*:checks/\[\*\]/(a_q_measured|fact_scores/.*)$")),
    ("L selection checks (a_q, step, fact scores, q0, stop, status, choice)", re.compile(
        r"l_selection_record\.json:(candidates/[^/]+/(checks/\[\*\]/(a_q|a_q_designed|a_q_measured|step|fact_scores/.*)|q0|stop_step|status_0\.80)|selection/.*)$")),
    ("iso: s_t, status, reasons (selection freeze)", re.compile(r"selection_freeze_record\.json:iso/.*")),
    ("comparability (selection freeze)", re.compile(r"selection_freeze_record\.json:comparable/.*")),
    ("early stop / final status (selection freeze)", re.compile(r"selection_freeze_record\.json:(early_stop|not_run|test_checkpoints)/?.*")),
    ("DEV comparisons and damage (words, CI, status)", re.compile(r"selection_freeze_record\.json:dev_comparisons/.*")),
    ("per-unit scores of the run evaluations", re.compile(r"runs/.*:evaluations/\[\*\]/units/.*")),
    ("summaries of the run evaluations", re.compile(r"runs/.*:evaluations/\[\*\]/summary/.*")),
    ("N DEV record summary and units", re.compile(r"n_dev_record\.json:(summary|units)/.*")),
    ("Gate D / Gate 0 values", re.compile(r"(gate_d_record|gate0_record)\.json:(gate_d|noise|values|comparisons|d0_damage|p_plus|g_d5)/.*")),
    ("margin values (m, sigma_N, formula)", re.compile(r"margin_record\.json:margin/(m|sigma_N|formula)(/.*)?$")),
    ("TEST-stage values (synthetic): summaries, comparisons, iso_test, final", re.compile(r"test_evaluation_result\.json:(summaries|comparisons|iso_test|final|values|d2c|spill_fpr_em)/.*")),
    ("ST10 counts, files, exclusions", re.compile(r"st10_record\.json:(counts|files|exclusions)/.*")),
    (ADDED, re.compile(r"st10_record\.json:test_load_precheck(/.*)?$")),
]

# kinds of differences that a regeneration changes by construction (time, memory, timestamps, git provenance) or that
# this round changed on purpose (the V1B-I19 text, the test_load_precheck field); anything else is listed as "other"
KINDS = [
    ("elapsed seconds, wall clock and the estimates computed from them",
     re.compile(r"(seconds|per_step_seconds/\[\*\]|mean_seconds_steps_2_on|/t_\w+|/t_chk/\w+|estimate_hours|estimate/terms/.*|"
                r"/steps/[0-9a-zA-Z-]+)$")),
    ("peak memory bytes", re.compile(r"peak_memory_bytes$")),
    ("timestamps and IDs made from them", re.compile(r"(started_utc|ended_utc|experiment_id|Experiment ID)$|"
                                                     r"termination_self_check/checked/\[\*\]/\[\*\]$")),
    ("git provenance (commit, head, status) and the sha256 / commit of records holding times",
     re.compile(r"(code_commit|git/head|status_porcelain|input_record/commit|input_record/sha256|gpu_trial/sha256)$")),
    ("refusal messages of the smoke (hold timestamps)", re.compile(r"refusals/\w+/(stdout|stderr)$")),
    ("interpretations text (V1B-I19 changed in this round)", re.compile(r"interpretations/\[\*\]/(where|text|reason)$")),
    ("ST10 test_load_precheck (added in this round) and the self-check's list of it",
     re.compile(r"test_load_precheck(/.*)?$|termination_self_check/checked/\[\*\]/\[\*\]/\[\*\]$")),
]

TOTAL = {}
for name in ("normal", "declined", "st21"):
    print("=" * 110)
    print("drill %r" % name)
    r1root, r1head, r1info = fresh_clone(name, tree=R1_TREE, log_check=False)
    r2root, r2head, r2info = fresh_clone(name, tree=TREE, log_check=True)
    print("round-1 bundle head %s (sha256 %s); round-2 bundle head %s (sha256 %s)" % (
        r1head, r1info["sha256"][:16], r2head, r2info["sha256"][:16]))
    f1 = sorted(run(["git", "-C", r1root, "ls-files"]).stdout.decode().split("\n"))
    f2 = sorted(run(["git", "-C", r2root, "ls-files"]).stdout.decode().split("\n"))
    f1 = [x for x in f1 if x]
    f2 = [x for x in f2 if x]

    def norm(p):
        return re.sub(r"\d{8}T\d{6}Z", "<ts>", p)
    n1 = {norm(p): p for p in f1}
    n2 = {norm(p): p for p in f2}
    only1 = sorted(set(n1) - set(n2))
    only2 = sorted(set(n2) - set(n1))
    print("files: round 1 %d, round 2 %d; only in round 1 %s; only in round 2 %s (timestamps in names normalised to <ts>)" % (
        len(f1), len(f2), only1, only2))
    diff_groups, same_leaves, diff_leaves, leaf_total = {}, 0, 0, 0
    keep = {lab: [0, 0, []] for lab, _ in KEEP}
    bytes_diff = []
    for k in sorted(set(n1) & set(n2)):
        a = open(os.path.join(r1root, n1[k]), "rb").read()
        b = open(os.path.join(r2root, n2[k]), "rb").read()
        if not k.endswith(".json"):
            if a != b:
                bytes_diff.append(k)
                if len(a) < 600 and len(b) < 600:
                    print("  %s round 1: %r" % (k, a.decode("utf-8", "replace")))
                    print("  %s round 2: %r" % (k, b.decode("utf-8", "replace")))
            continue
        if not k.startswith(E):
            continue
        ja, jb = json.loads(a), json.loads(b)
        la = dict(walk(ja))
        lb = dict(walk(jb))
        rel = k[len(E):]
        for p in sorted(set(la) | set(lb), key=lambda x: [str(y) for y in x]):
            leaf_total += 1
            g = pat(rel, p)
            ok = p in la and p in lb and same(la[p], lb[p])
            if ok:
                same_leaves += 1
            else:
                diff_leaves += 1
                d = diff_groups.setdefault(g, [0, None])
                d[0] += 1
                if d[1] is None:
                    d[1] = (la.get(p, "<absent>"), lb.get(p, "<absent>"))
            for lab, rx in KEEP:
                if rx.search(g):
                    keep[lab][0] += 1
                    if not ok:
                        keep[lab][1] += 1
                        if len(keep[lab][2]) < 3:
                            keep[lab][2].append("%s: %r -> %r" % ("/".join(str(x) for x in p) + " in " + rel,
                                                                   la.get(p, "<absent>"), lb.get(p, "<absent>")))
                    break
    print("non-JSON files whose bytes differ: %s" % bytes_diff)
    print("JSON leaves compared: %d; equal %d; different %d" % (leaf_total, same_leaves, diff_leaves))
    print("groups of leaves that should not change when the smoke is regenerated (leaves / different):")
    for lab, _ in KEEP:
        n, d, ex = keep[lab]
        print("  %-72s %6d / %d%s" % (lab, n, d, "" if not d else "   e.g. " + " | ".join(ex)[:400]))
    kinds = {lab: [] for lab, _ in KINDS}
    other = []
    for g in sorted(diff_groups):
        for lab, rx in KINDS:
            if rx.search(g):
                kinds[lab].append(g)
                break
        else:
            other.append(g)
    print("differences by kind (groups / leaves):")
    for lab, _ in KINDS:
        print("  %-100s %4d / %d" % (lab, len(kinds[lab]), sum(diff_groups[g][0] for g in kinds[lab])))
    print("  %-100s %4d / %d" % ("OTHER (not of these kinds)", len(other), sum(diff_groups[g][0] for g in other)))
    print("all groups with differences (pattern: count; first example round 1 -> round 2):")
    for g in sorted(diff_groups):
        n, (x, y) = diff_groups[g]
        sx, sy = repr(x), repr(y)
        print("  %5d  %s%s: %s -> %s" % (n, "OTHER " if g in other else "", g, sx[:90], sy[:90]))
    TOTAL[name] = {"leaves": leaf_total, "diff": diff_leaves, "keep_diff": {lab: keep[lab][1] for lab, _ in KEEP},
                   "only1": only1, "only2": only2, "bytes_diff": bytes_diff, "other": other}
    for root in (r1root, r2root):
        d = os.path.dirname(root)
        if d.startswith("/tmp/da_impl_wc2_r2_"):
            shutil.rmtree(d)
    print()

print("=" * 110)
print("SUMMARY")
for name, t in TOTAL.items():
    kd = {k: v for k, v in t["keep_diff"].items() if v and k != ADDED}
    print("  %-9s JSON leaves %d, different %d; files only in round 1 %s, only in round 2 %s; groups expected unchanged "
          "that differ: %s; differences of another kind: %s; non-JSON files that differ: %s" % (
              name, t["leaves"], t["diff"], t["only1"], t["only2"], kd or "none", t["other"] or "none", t["bytes_diff"]))
