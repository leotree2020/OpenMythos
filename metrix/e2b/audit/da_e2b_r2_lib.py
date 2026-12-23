"""data-auditor, METRIX-E2B staged tree round 2: shared helpers (my own code; a copy of my round-1 module
da_e2b_r1_lib.py with the tree under review changed; no stdout of its own).

Reads only: the staged tree 27a3cc4217594ccb4dfd0d84d82f2253628ce167 (protocol, four JSON files, E2B_CHANGES.md,
R1_HANDLING.md and the review diffs, the Executor's stdout for comparison), the round-1 staged tree 2195256d94df... (git
cat-file, for R6 / R7), the METRIX-E2 frozen files (git cat-file at 5d9cd85c...), and the records
named in the invocation (SB1, SB2 = SANDBOX, not evidence; METRIX-E2 run, preflight, N DEV and trial records;
v1b gate0_record.json values.G0.8 for the ST24 sample). No TEST file, no model weights, no network.
It does not import, call or copy any Executor code (metrix/e2b/audit/e2b_*.py, metrix/e2/audit/e2_*.py, src/).
"""
import json
import os
import platform
import socket
import subprocess
import sys
from fractions import Fraction as Fr

REPO = "/home/user/OpenMythos"
TREE = "27a3cc4217594ccb4dfd0d84d82f2253628ce167"      # staged tree under review, round 2 (git write-tree by the Executor)
TREE_R1 = "2195256d94dffb21c00416ec86879463ff176411"   # staged tree of round 1
E2_FROZEN = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"  # METRIX-E2 freeze commit
FAILS = []
NOTES = []

STOP = Fr(4, 5)
T = {1: Fr(2, 5), 2: Fr(1, 5), 3: Fr(1, 5)}
SMAX = {"F-stage1": 160, "A-stage1": 160, "F-seq.stage2": 120, "A-seq.stage2": 120,
        "F-rep1.stage2": 150, "F-rep4.stage2": 200, "F-cons.stage3": 60}
STAGE_NO = {"F-stage1": 1, "A-stage1": 1, "F-seq.stage2": 2, "A-seq.stage2": 2, "F-rep1.stage2": 2,
            "F-rep4.stage2": 2, "F-cons.stage3": 3}
COARSE = 6

SB2 = f"{REPO}/metrix/sandbox/sb2/results/sb2_result.json"
SB1 = f"{REPO}/metrix/sandbox/sb1/results/sb1_result.json"
E2RUNS = f"{REPO}/metrix/e2/results/runs"
PREFLIGHT = f"{REPO}/metrix/e2/results/preflight_record.json"
NDEV = f"{REPO}/metrix/e2/results/n_dev_record.json"
TRIAL = f"{REPO}/metrix/e2/gpu_trial/redo_01/trial_record.json"
GATE0_V1B = f"{REPO}/metrix/e1-v1b/results/gate0_record.json"
EXEC_STDOUT = "metrix/e2b/audit/e2b_ruling_numbers_stdout.txt"


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, check=True).stdout


def header(title):
    print(title)
    print(f"host {socket.gethostname()} (Claude Code remote cloud container, CPU only); python {platform.python_version()}")
    print(f"HEAD {git('rev-parse', 'HEAD').decode().strip()}; staged tree under review {TREE}")
    r1 = subprocess.run(["git", "-C", REPO, "diff-index", "--cached", "--quiet", TREE]).returncode
    r2 = subprocess.run(["git", "-C", REPO, "diff-files", "--quiet"]).returncode
    print(f"git diff-index --cached --quiet {TREE[:12]} -> rc {r1} (index == tree); git diff-files --quiet -> rc {r2} (tracked worktree == index)")
    if r1 or r2:
        FAILS.append("staged tree / index / worktree differ")
    print()


def tree_text(path):
    """Bytes of a file in the staged tree, also checked against the worktree."""
    b = git("cat-file", "-p", f"{TREE}:{path}")
    with open(f"{REPO}/{path}", "rb") as f:
        if f.read() != b:
            FAILS.append(f"worktree != tree: {path}")
    return b


def r1_text(path):
    """Bytes of a file in the round-1 staged tree."""
    return git("cat-file", "-p", f"{TREE_R1}:{path}")


def e2_text(path):
    return git("cat-file", "-p", f"{E2_FROZEN}:{path}")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def f4(x):
    return f"{float(x):.4f}"


def fr240(x):
    x = Fr(x)
    n = x * 240
    return f"{n.numerator}/240" if n.denominator == 1 else str(x)


def cmp(label, got, want, tag="protocol/JSON", width=78):
    ok = got == want
    if not ok:
        FAILS.append(f"{label}: mine {got!r} vs {tag} {want!r}")
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def has(label, text, needle, where="protocol"):
    """The exact string built from my own numbers must occur in the text."""
    n = text.count(needle)
    ok = n >= 1
    if not ok:
        FAILS.append(f"{label}: string not found in {where}: {needle!r}")
    short = needle if len(needle) <= 150 else needle[:147] + "..."
    print(f"  [{'found x' + str(n) if ok else 'NOT FOUND'}] {where}: {label}: «{short}»")
    return ok


def footer():
    print()
    if NOTES:
        print("NOTES (not mismatches):")
        for n in NOTES:
            print("  - " + n)
    print(f"MISMATCHES: {len(FAILS)}")
    for f in FAILS:
        print("  - " + f)
    print("RESULT: " + ("PASS" if not FAILS else "FAIL"))


# ---------------------------------------------------------------- records

def sb2_runs():
    """SB2 runs as dicts: name, stage, seed, a0, target key, checks (step, kind, zone, a, other, seconds)."""
    d = load(SB2)
    out = []
    for r in d["runs"]:
        key = "acq1" if r["target_batch"] == "batch1" else "acq2"
        okey = "acq2" if key == "acq1" else "acq1"
        cs = []
        for c in r["checks"]:
            cs.append({"step": c["step"], "kind": c["kind"], "zone": c.get("zone"),
                       "a": Fr(c[key]) if key in c else None,
                       "other": Fr(c[okey]) if okey in c else None,
                       "acq1": Fr(c["acq1"]) if "acq1" in c else None,
                       "seconds": c["seconds"], "events": c.get("events", [])})
        out.append({"run": r["run"], "stage": r["stage"], "seed": r["seed"], "a0": Fr(r["start"]["a0"]),
                    "key": key, "checks": cs, "rec_first": r["first_080"], "rec_switch": r["switch_step"],
                    "raw": r})
    return d, out


def sb2_coarse(run):
    """(step, a) of the coarse checks (check_full) of a run, in step order."""
    return [(c["step"], c["a"]) for c in run["checks"] if c["kind"] == "check_full"]


def sb2_target_by_step(run):
    """step -> a from every check that scored the target batch (coarse or per-step); equal values asserted."""
    m = {}
    for c in run["checks"]:
        if c["a"] is None:
            continue
        if c["step"] in m and m[c["step"]] != c["a"]:
            FAILS.append(f"SB2 {run['run']} step {c['step']}: two target values differ")
        m[c["step"]] = c["a"]
    return m


def sb1_arms():
    """SB1 arms: name -> {1: [(step, acq1, acq2)], 2: [...]} plus a0 of stage 1 (N's Acq1 in SB1)."""
    d = load(SB1)
    n_acq1 = Fr(d["n_evaluation"]["acq1"])
    n_acq2 = Fr(d["n_evaluation"]["acq2"])
    arms = {}
    for a in d["arms"]:
        st = {1: [], 2: []}
        for c in a["checks"]:
            st[c["stage"]].append((c["step"], Fr(c["acq1"]), Fr(c["acq2"])))
        arms[a["arm"]] = {"checks": st, "stages": a["stages"], "memory": a["memory"]}
    return d, arms, n_acq1, n_acq2


def e2_formal(name):
    d = load(f"{E2RUNS}/{name}.json")
    return d, [(c["step"], Fr(c["acq1"]), Fr(c["acq2"])) for c in d["checks"]]


def exec_stdout():
    return tree_text(EXEC_STDOUT).decode()


# ---------------------------------------------------------------- the E2B check rule, written from protocol 6.2 / 6.3

def replay(a0, t, s_max, known, bracket=True):
    """Replay of the E2B rule on a record. known: step -> target value a (exact) for the steps whose value is recorded
    (coarse or per-step; equal parameters give equal judgments). Returns a list of branches, one per possible switch
    step (a coarse step without a record may or may not be >= T; with bracket=True only the unrecorded coarse steps
    after the last recorded coarse value < T are such candidates); each branch is a dict:
      switch: the coarse step whose a >= T (0 if T <= a0 < 4/5), coarse: number of coarse checks done,
      outcome: REACHED / COARSE_JUMP / NEVER / UNDECIDED, s_star (REACHED), value (if recorded),
      s_star_candidates: steps that can be s* when unrecorded per-step steps are allowed to be >= 4/5 only after the
        last recorded value < 4/5 (the convention: an unrecorded step lying between two recorded values < 4/5 is < 4/5),
      unrecorded_below: unrecorded per-step steps before s* taken as < 4/5 by that convention.
    """
    if a0 >= STOP:
        return [dict(switch=None, coarse=0, outcome="REACHED", s_star=0, value=a0, s_star_candidates=[0], unrecorded_below=[])]
    starts = []                              # (switch step, coarse checks done) of each branch
    jump = None                              # a recorded coarse value >= 4/5 reached in the coarse zone
    if a0 >= t:
        starts.append((0, 0))
    else:
        q = COARSE
        while q <= s_max:
            if q in known:
                if known[q] >= STOP:
                    jump = (q, known[q])
                    break
                if known[q] >= t:
                    starts.append((q, q // COARSE))
                    break
            else:
                starts.append((q, q // COARSE))   # an unrecorded coarse step: it may be the switch (assumed < 4/5)
            q += COARSE
    if bracket:
        # convention: an unrecorded coarse step lying before a recorded coarse value < T is taken as < T
        rec_below = [q for q in known if q % COARSE == 0 and q <= s_max and known[q] < t]
        if rec_below and starts:
            lim = max(q for q in rec_below if q < starts[-1][0]) if any(q < starts[-1][0] for q in rec_below) else 0
            starts = [(s_, c_) for s_, c_ in starts if s_ > lim]
    head = []
    if jump is not None:
        head.append(dict(switch=None, coarse=jump[0] // COARSE, outcome="COARSE_JUMP", s_star=None, value=jump[1],
                         s_star_candidates=[], unrecorded_below=[], jump_step=jump[0]))
    elif not starts:
        head.append(dict(switch=None, coarse=s_max // COARSE, outcome="NEVER", s_star=None, value=None,
                         s_star_candidates=[], unrecorded_below=[]))
    out = []
    for sw, nc in starts:
        steps = range(sw + 1, s_max + 1)
        rec = [(q, known[q]) for q in steps if q in known]
        first = next(((q, a) for q, a in rec if a >= STOP), None)
        if first is None:
            out.append(dict(switch=sw, coarse=nc, outcome="NEVER" if len(rec) == len(steps) else "UNDECIDED",
                            s_star=None, value=None, s_star_candidates=[], unrecorded_below=[q for q in steps if q not in known]))
            continue
        last_below = max([q for q, a in rec if q < first[0]], default=sw)
        cands = [q for q in range(max(last_below + 1, sw + 1), first[0]) if q not in known] + [first[0]]
        below = [q for q in range(sw + 1, last_below) if q not in known]
        out.append(dict(switch=sw, coarse=nc, outcome="REACHED", s_star=first[0] if len(cands) == 1 else None,
                        value=first[1] if len(cands) == 1 else None, s_star_candidates=cands, unrecorded_below=below,
                        first_recorded=first))
    return head + out


def feasible_at_least(known, u, up, down):
    """Largest value an unrecorded step u can take (in units of 1/240) given recorded neighbours and per-step rises
    <= up/240 and drops <= down/240 (both from measured extremes); None when u has no recorded neighbour."""
    lo = max((q for q in known if q < u), default=None)
    hi = min((q for q in known if q > u), default=None)
    bounds = []
    if lo is not None:
        bounds.append(known[lo] * 240 + up * (u - lo))
    if hi is not None:
        bounds.append(known[hi] * 240 + down * (hi - u))
    return min(bounds) if bounds else None


def run_main(main):
    try:
        main()
    except Exception as e:  # any failure to recompute is a mismatch (not recomputable)
        import traceback
        traceback.print_exc(file=sys.stdout)
        FAILS.append(f"exception: {e!r}")
    footer()
