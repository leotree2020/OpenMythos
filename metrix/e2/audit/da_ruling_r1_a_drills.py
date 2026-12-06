"""data-auditor, METRIX-E2 implementation-ruling patch (Owner message metrix/e2/tasks/E2_IMPL_RULING_OWNER_MESSAGE.md,
part C item 4), work commit round 1 (staged tree a542453d on HEAD 8d0c5d2b), item A: the two termination-check drills.

Copied from my own da_impl_r2_a_drills.py (implementation work commit 1, round 2) and changed for this round:
  - the drills are metrix/e2/reports/ruling/drills/<normal|st10_d1>.bundle (expected PASS / PASS_EARLY_STOP);
  - st10_d1 (E2-I7 reading (a), Owner message part A item 3): segments T-8 as in a formal-like run, then step 10
    stops with ST10 because a D1 TEST domain keeps fewer than 60 windows (made-up rows, no TEST data: c4 rows
    125-140 excluded by L6, 59 kept). The st10 record (results/st10_record.json) must hold only the stop (code ST10,
    reason) and d1_test.domains (per domain rows, kept, excluded, excluded_positions, excluded_reasons): no TEST file,
    no hash, no TEST text; its per-domain values must equal my own derivation from the drill rule and the steps 10-12
    experiment record (Stop Conditions stop.d1_test, Actual d1_test) and the stop file kept in <work>; it is one commit
    of its own and pushed. Its other reported fields (files, v1b_regeneration, counts, exclusions, test_load) and
    step 11 (test_evaluation_result.json, test_details/) are NOT_PRODUCED; no run is NOT_RUN;
  - the D1 TEST exclusions of each drill are my constants (normal: books@131 L8, c4@160 L6, the synthetic TEST
    stage; st10_d1: c4@125..140 L6);
  - the steps 10-12 experiment record of st10_d1 has Status BLOCKED (v1b 9.6 / v1 13: the D1 / D2 part of ST10).

For each bundle: a fresh `git clone --branch metrix-e2` outside the repository (only the pushed branch), then, with my
own code only:
  (1) every file and field of ARM_SPACE.json reported_values exists; on an early end the items of the steps not
      executed are listed NOT_PRODUCED (with the reason) and the runs not executed NOT_RUN;
  (2) the summary values of the records are recomputed from the per-unit values in the clone and compared item by
      item (floats |a - b| <= 1e-12, exact values exactly, integers / strings / booleans exactly): per check Acq1 and
      Acq2, the designed check values (E2-I1), check steps, q0, s*, status and reason (protocol 6.2, 6.3), full DEV
      evaluations, cost, F-rep1 draws, Z, statuses / comparability / NOT_RUN, ST25, the selection freeze record (E2,
      E3, TEST list, all DEV quantities of protocol 10), the ST10 record (full: D1 TEST rows / kept / excluded /
      positions / reasons, kept_total, counts, test_load; E2-I7 (a): as above), the TEST result of the normal drill
      (protocol 10 and 11: primary family, matching, F-cons R, secondary, interference, F-rep1 groups, RAG
      comparison, T1, T3, final status, d1_windows), the preflight estimate and the experiment records' constants.
Writes metrix/e2/audit/da_ruling_r1_drill_<name>.json (result, compared, mismatches, missing, clone_head, and on an
early end not_produced / not_run).

My own code (da_ruling_r1_lib.py); nothing of the Executor is imported, called or copied. CPU only, standard library,
no model weights, no TEST data (the TEST-stage records of the normal drill are SYNTHETIC values; the st10_d1 D1 TEST
values are made-up positions). Reads of the drills' <work> (outside the clones): data/facts.jsonl (non-TEST, hash
checked) and the st10_d1 stop file test_generate_stop_*.json (supplementary comparison only).
Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_ruling_r1_a_drills.py
"""
import glob
import re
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
from da_ruling_r1_lib import F  # noqa: E402

CLONES = L.WORK + "/clones"
AUDIT = L.REPO + "/metrix/e2/audit"
BUNDLES = L.REPO + "/metrix/e2/reports/ruling/drills"
DRILLS = ["normal", "st10_d1"]
EXPECTED = {"normal": "PASS", "st10_d1": "PASS_EARLY_STOP"}

# designed check values (numerators over 240), as stated in metrix/e2/src/metrix_e2/synthetic.py (docstring part 1,
# the table DEFAULT) and metrix/e2/reports/impl/drills/make_drill_inputs.py (NO_FORGETTING); written here from the
# text: stage -> q -> (Acq1, Acq2)
DESIGN = {
    "F-stage1": lambda q: (4 * q + 64, 40),
    "A-stage1": lambda q: (4 * q + 70, 40),
    "F-seq.stage2": lambda q: (196 - 3 * q, 40 + 8 * q),
    "F-rep4.stage2": lambda q: (196 - q, 40 + 6 * q),
    "F-rep1.stage2": lambda q: (196 - 2 * q, 40 + 7 * q),
    "F-cons.stage3": lambda q: (133 + 5 * q, 208 - 2 * q),
    "A-seq.stage2": lambda q: (202 - 3 * q, 40 + 8 * q),
}
OVERRIDES = {"no_forgetting": {"F-seq.stage2": lambda q: (196 - q, 40 + 8 * q)}}
# the D1 TEST exclusions of each drill (made-up positions, no TEST data): normal = the synthetic TEST stage
# (synthetic.py docstring: one L8, one L6); st10_d1 = c4 rows 125-140 excluded by L6 (16 windows, 59 kept; the
# make_drill_inputs.py docstring and the invocation of this round)
EXCLUSIONS = {"normal": {("books", 131): "L8", ("c4", 160): "L6"},
              "st10_d1": {("c4", p): "L6" for p in range(125, 141)}}
D1_TEST_MIN = 60                                      # protocol 4.2 / 11.2 ST10: fewer than 60 kept in a domain
DOMAIN_KEYS = ["excluded", "excluded_positions", "excluded_reasons", "kept", "rows"]
HEX64 = re.compile(r"[0-9a-fA-F]{64}")
ST10_REL = "metrix/e2/results/st10_record.json"

ARMS = ["F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"]
FAMILY = [("F-rep4", "R", 1), ("F-rep1", "R", 1), ("A-seq", "R", 1), ("F-cons", "Acq2", 2)]
STAGE_OF = {"F-stage1": "F-stage1", "A-stage1": "A-stage1", "F-seq": "F-seq.stage2", "F-rep4": "F-rep4.stage2",
            "F-rep1": "F-rep1.stage2", "F-cons": "F-cons.stage3", "A-seq": "A-seq.stage2", "Z": "Z"}
STAGE_NUM = {"F-stage1": 1, "A-stage1": 1, "F-seq.stage2": 2, "F-rep4.stage2": 2, "F-rep1.stage2": 2,
             "A-seq.stage2": 2, "F-cons.stage3": 3, "Z": 2}
SEGMENT = {"F-stage1": "2", "Z": "2", "F-seq": "3", "F-rep4": "4", "F-rep1": "5", "F-cons": "6", "A-stage1": "7",
           "A-seq": "7"}
ARM_RUNS = {"F-stage1": ["F-stage1"], "A-stage1": ["A-stage1"], "F-seq": ["F-stage1", "F-seq"],
            "F-rep4": ["F-stage1", "F-rep4"], "F-rep1": ["F-stage1", "F-rep1"],
            "F-cons": ["F-stage1", "F-seq", "F-cons"], "A-seq": ["A-stage1", "A-seq"]}
COST_RUNS = {"F-seq": ["F-seq"], "F-rep4": ["F-rep4"], "F-rep1": ["F-rep1"], "F-cons": ["F-seq", "F-cons"],
             "A-seq": ["A-seq"]}
PRED = {"F-seq": "F-stage1", "F-rep4": "F-stage1", "F-rep1": "F-stage1", "Z": "F-stage1", "F-cons": "F-seq",
        "A-seq": "A-stage1"}
PURPOSE_FMT = {"F-stage1": "e2:stage1:order:%d", "A-stage1": "e2:stage1:order:%d", "stage2": "e2:stage2:order:%d",
               "replay": "e2:replay:batch1:%d", "stage3": "e2:stage3:order:%d"}
COST_KEYS = ["gpu_seconds_evaluation", "gpu_seconds_reload", "gpu_seconds_save", "gpu_seconds_train_and_checks",
             "new_sentences", "replay_sentences", "sentences", "stage3_sentences", "steps"]
STAT_PLAN = {"n_boot": 10000, "bootstrap_seed": 20261130, "strata": ["natural", "random"], "ci95": [2.5, 97.5],
             "ci_primary": [0.625, 99.375], "d2_items": 700}
DRILL_WORK = "/tmp/claude-0/s/777108280449/scratchpad/drills_r1"
NOT_PRODUCED = "NOT_PRODUCED"
DEV_VALUES_SOURCE = "results/selection_freeze_record.json: dev_values.comparisons"
FIXED_CONS = "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。"
FIXED_RAG = "RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。"
PN_RANGES = {"acc_learned": (Fraction("0.15"), Fraction("0.35")), "acc_learned:natural": (Fraction("0.10"), Fraction("0.40")),
             "acc_learned:random": (Fraction("0.10"), Fraction("0.40")), "acc_unread": (Fraction("0.10"), Fraction("0.40")),
             "acc_cb": (Fraction("0.15"), Fraction("0.35"))}


def arm_of(run):
    return run.rsplit("-", 1)[0]


def seed_of(run):
    return int(run.rsplit("-", 1)[1])


def stream_rows(seed, purpose_fmt, n, m, steps):
    """Protocol 5.3 stream: P_k = rng_rule(seed, purpose with k).shuffle(list(range(n))), k = 1, 2, ..., joined;
    step s takes positions (s-1)m .. sm-1. Returns the list of per-step row lists."""
    need = m * steps
    out, k = [], 0
    while len(out) < need:
        k += 1
        p = list(range(n))
        L.rng_rule(seed, purpose_fmt % k).shuffle(p)
        out += p
    return [out[(s - 1) * m:s * m] for s in range(1, steps + 1)]


class Drill:
    def __init__(self, name):
        self.name = name
        self.repo = os.path.join(CLONES, name)
        self.root = os.path.join(self.repo, "metrix", "e2")
        self.C = L.Cmp(name)
        self.not_produced = []
        self.not_run = []
        self.notes = []
        self.test_not_reached = []
        self.excl = EXCLUSIONS[name]

    # ------------------------------------------------------------------------------------------ helpers
    def path(self, rel):
        rel = rel[len("metrix/e2/"):] if rel.startswith("metrix/e2/") else rel
        return os.path.join(self.root, rel)

    def has(self, rel):
        return os.path.exists(self.path(rel))

    def rec(self, rel):
        return L.load(self.path(rel))

    def deep(self, label, mine, rec, strict=True):
        """Compare my value with the record's, recursively (dict keys: my keys must be present; strict: same key
        sets)."""
        C = self.C
        if isinstance(mine, dict):
            if not isinstance(rec, dict):
                C.eq(label + " (type)", "dict", type(rec).__name__)
                return
            if strict:
                C.eq(label + " keys", sorted(map(str, mine)), sorted(map(str, rec)))
            for k, v in mine.items():
                if str(k) not in rec and k not in rec:
                    C.eq(label + "." + str(k) + " present", True, False)
                    continue
                self.deep(label + "." + str(k), v, rec[str(k)] if str(k) in rec else rec[k], strict)
        elif isinstance(mine, list):
            if not isinstance(rec, list) or len(rec) != len(mine):
                C.eq(label + " (list length)", len(mine), len(rec) if isinstance(rec, list) else type(rec).__name__)
                return
            for i, (a, b) in enumerate(zip(mine, rec)):
                self.deep("%s[%d]" % (label, i), a, b, strict)
        else:
            C.eq(label, mine, rec)

    def traj(self, stage, q):
        fn = OVERRIDES.get(self.name, {}).get(stage) or DESIGN[stage]
        a1, a2 = fn(q)
        return Fraction(min(240, max(0, a1)), 240), Fraction(min(240, max(0, a2)), 240)

    # ------------------------------------------------------------------------------------------ G. clone
    def clone(self):
        print("\n== %s: G. fresh clone of the bundle (only the pushed branch metrix-e2)" % self.name)
        if os.path.exists(self.repo):
            shutil.rmtree(self.repo)
        b = os.path.join(BUNDLES, self.name + ".bundle")
        print("  $ git bundle list-heads", b)
        print("   ", subprocess.run(["git", "bundle", "list-heads", b], capture_output=True, text=True).stdout.strip())
        subprocess.run(["git", "clone", "-q", "--branch", "metrix-e2", b, self.repo], check=True)
        self.head = L.git(self.repo, "rev-parse", "HEAD").decode().strip()
        heads = L.git(self.repo, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").decode().split()
        status = L.git(self.repo, "status", "--porcelain").decode()
        commits = int(L.git(self.repo, "rev-list", "--count", "HEAD").decode())
        print("  clone HEAD", self.head, "; refs", heads, "; commits", commits, "; git status --porcelain:",
              repr(status))
        self.C.start("G clone")
        self.C.eq("working tree clean", status, "")
        self.C.eq("only the branch metrix-e2 (+ its remote-tracking ref)", sorted(heads),
                  ["refs/heads/metrix-e2", "refs/remotes/origin/HEAD", "refs/remotes/origin/metrix-e2"]
                  if "refs/remotes/origin/HEAD" in heads else ["refs/heads/metrix-e2", "refs/remotes/origin/metrix-e2"])
        for f in L.FROZEN_FILES:
            mine = L.git(L.REPO, "show", "%s:%s" % (L.E2_FREEZE, f))
            with open(os.path.join(self.repo, f), "rb") as fh:
                self.C.eq("frozen file bytes = freeze commit 5d9cd85c: " + f, L.sha_bytes(fh.read()), L.sha_bytes(mine))
        with open(os.path.join(self.repo, "metrix/e2/PROTOCOL_FROZEN"), "rb") as fh, \
                open(os.path.join(L.REPO, "metrix/e2/PROTOCOL_FROZEN"), "rb") as fr:
            self.C.eq("PROTOCOL_FROZEN bytes = the repository's", L.sha_bytes(fh.read()), L.sha_bytes(fr.read()))
        self.arm = self.rec("ARM_SPACE.json")
        sm = self.rec("SPLIT_MANIFEST.json")["batches"]
        self.b1, self.b2 = sm["batch1"], sm["batch2"]
        self.batch = {1: self.b1, 2: self.b2}
        with open(self.path("LABEL.txt"), encoding="utf-8") as fh:
            print("  LABEL.txt:", fh.read().strip().replace("\n", " / "))

    # ------------------------------------------------------------------------------------------ A1 presence
    def presence(self):
        C = self.C
        print("\n== %s: A1. ARM_SPACE.json reported_values: every file and field" % self.name)
        rv = self.arm["reported_values"]
        for i, it in enumerate(rv):
            print("  [%d] %s | field: %s" % (i, it["file"], it["field"]))
        self.declined = self.has("approvals/02_test_declined.md")
        self.freeze = self.rec("results/selection_freeze_record.json") if self.has(
            "results/selection_freeze_record.json") else None
        self.stop = (self.freeze or {}).get("early_stop", {}).get("stop")
        self.test_done = self.has("results/test_evaluation_result.json")
        # E2-I7 (a): an st10 record with a "stop" or without "files" (a completed generation's field) is the record of the
        # ST10 of the D1 TEST exclusion; it is validated in full by st10_stop_check (layout, values, commit)
        self.st10_rec = self.rec("results/st10_record.json") if self.has("results/st10_record.json") else None
        self.st10_stop = isinstance(self.st10_rec, dict) and ("stop" in self.st10_rec or "files" not in self.st10_rec)
        print("  st10 record: %s" % ("absent" if self.st10_rec is None else
                                     "the record of the D1 TEST stop (E2-I7 (a)); keys %s" % sorted(self.st10_rec)
                                     if self.st10_stop else "a completed generation's record"))

        def fields(rel, keys, label):
            ok = C.need("%s %s" % (label, rel), self.has(rel), "(file absent)")
            if not ok:
                return None
            r = self.rec(rel)
            for k in keys:
                C.need("%s %s:%s" % (label, rel, k), k in r, "(field absent)")
            return r

        # [0]
        t = fields("gpu_trial/trial_record.json", ["parts", "device", "equality", "decision"], "[0]")
        if t:
            C.need("[0] trial parts non-empty", bool(t["parts"]))
            for k in ("E1", "Z"):
                C.need("[0] trial equality." + k, k in t["equality"])
        C.need("[0] gpu_trial/gpu_clock.json (whole file)", self.has("gpu_trial/gpu_clock.json"))
        # [1]
        fields("results/step1_record.json", ["files", "batches", "leakage", "d1_dev", "device"], "[1]")
        # [2]
        p = fields("results/preflight_record.json", ["preflight"], "[2]")
        if p:
            for k in ("t_chk", "memory_check", "estimate", "estimate_hours", "st11_bound_hours", "measured_seconds"):
                C.need("[2] preflight." + k, k in p["preflight"])
        # [3]
        n = fields("results/n_dev_record.json", ["summary", "units", "pn"], "[3]")
        if n:
            for k in ("acq1", "acq2", "acc_learned", "acc_learned:natural", "acc_learned:random", "acc_unread",
                      "acc_cb", "levels", "acc_d2", "acc_c"):
                C.need("[3] summary." + k, k in n["summary"])
            for k in ("scores", "scores_cb", "d1", "d2", "qa", "cb"):
                C.need("[3] units." + k, k in n["units"])
            C.need("[3] per-window NLL", all("nll" in u for u in n["units"]["d1"]))
            C.need("[3] per-item letter scores", all(len(u["scores"]) == 4 for u in n["units"]["d2"]))
            C.need("[3] pn.holds", "holds" in n["pn"])
        # [4]
        r = fields("results/rag_dev_record.json", ["summary", "retrieval", "units"], "[4]")
        if r:
            for k in ("acq1", "acq2", "acc_unread"):
                C.need("[4] summary." + k, k in r["summary"])
            C.need("[4] retrieval: 4 library indices per question", all(len(x["library"]) == 4 for x in r["retrieval"]))
            C.need("[4] units.scores (per-fact Score)", "scores" in r["units"])
        # [5]
        self.runs = {}
        for f in sorted(glob.glob(self.path("results/runs/*.json"))):
            rr = L.load(f)
            self.runs[rr["run"]] = rr
        for name, rr in self.runs.items():
            for k in ("start", "checks", "stop", "evaluation", "cost", "draws", "z"):
                C.need("[5] runs/%s.json:%s" % (name, k), k in rr)
            for c in rr["checks"]:
                for k in ("step", "acq1", "acq2", "scores"):
                    C.need("[5] %s check %s:%s" % (name, c.get("step"), k), k in c)
            st = rr["stop"]
            if rr["stage"] != "Z":
                for k in ("q0", "s_star", "status", "reason"):
                    C.need("[5] %s stop.%s" % (name, k), k in st)
                if st.get("status") == "REACHED" or st.get("reason") == "OVERSHOOT":
                    C.need("[5] %s end.state_sha256" % name, bool((rr.get("end") or {}).get("state_sha256")))
                    if st.get("s_star"):
                        ev = rr.get("evaluation") or {}
                        C.need("[5] %s evaluation summary + units" % name, "summary" in ev and "units" in ev)
            for k in ("steps", "sentences", "gpu_seconds_train_and_checks"):
                C.need("[5] %s cost.%s" % (name, k), k in rr["cost"])
            if rr["stage"] == "F-rep1.stage2":
                C.need("[5] %s draws over the 120 batch-1 facts" % name,
                       isinstance(rr["draws"], dict) and sorted(rr["draws"]) == sorted(self.b1))
            if rr["stage"] == "Z":
                C.need("[5] %s z (per-question comparisons)" % name,
                       isinstance(rr["z"], dict) and all("z_compare" in c for c in rr["checks"]))
        # [6]
        fields("results/selection_freeze_record.json",
               ["statuses", "not_run", "equality", "early_stop", "dev_values", "test_checkpoints"], "[6]")
        # [7], [8]: steps 10, 11
        why = None
        if self.st10_stop:
            st = self.st10_rec
            why = ("stop ST10 at step 10 (BLOCKED): a D1 TEST domain keeps fewer than %d windows (protocol 4.2, 11.2 "
                   "ST10; E2-I7 (a): the st10 record holds only the stop and the per-domain values); TEST not "
                   "generated in full and not evaluated" % D1_TEST_MIN)
            C.need("[7] results/st10_record.json (the E2-I7 (a) record)", True)
            C.need("[7] results/st10_record.json:d1_test", "d1_test" in st, "(field absent)")
            C.need("[7] results/st10_record.json:stop (E2-I7 (a))", "stop" in st, "(field absent)")
            doms = (st.get("d1_test") or {}).get("domains") or {}
            for d in L.DOMAINS:
                for k in DOMAIN_KEYS:
                    C.need("[7] d1_test.domains.%s.%s" % (d, k), k in doms.get(d, {}), "(field absent)")
            C.start("presence: E2-I7 (a) record and step 11 absent")
            for f in ("files", "v1b_regeneration", "counts", "exclusions", "test_load"):
                C.eq("[7] st10_record.json has no field %s (E2-I7 (a))" % f, False, f in st)
                self.not_produced.append({
                    "item": "[7] results/st10_record.json: %s" % f, "step": "step 10", "reason": why + (
                        "; the data-auditor's TEST-part counts audit/st10_test_counts.json were not made either"
                        if f == "counts" else "")})
            C.eq("[7] audit/st10_test_counts.json absent (no TEST-part counts)", False,
                 self.has("audit/st10_test_counts.json"))
            for rel, lab in (("results/test_evaluation_result.json", "[8] results/test_evaluation_result.json "
                              "(step 11: TEST evaluation, protocol 10 and 11 TEST values, final status)"),
                             ("results/test_details", "[8] results/test_details/ (step 11: per-model TEST units)")):
                C.eq("%s absent" % rel, False, self.has(rel))
                self.not_produced.append({"item": lab, "step": "step 11", "reason": why})
        elif self.test_done or self.has("results/st10_record.json"):
            s = fields("results/st10_record.json", ["files", "v1b_regeneration", "counts", "exclusions", "d1_test",
                                                    "test_load"], "[7]")
            if s:
                for k in ("L3a", "L3b", "L4", "L5", "L6", "L8"):
                    C.need("[7] counts." + k, k in (s.get("counts") or {}))
                for d in L.DOMAINS:
                    dd = ((s.get("d1_test") or {}).get("domains") or {}).get(d, {})
                    for k in ("rows", "kept", "excluded", "excluded_positions", "excluded_reasons"):
                        C.need("[7] d1_test.%s.%s" % (d, k), k in dd)
                C.need("[7] the data-auditor's counts audit/st10_test_counts.json", self.has("audit/st10_test_counts.json"))
                C.need("[7] test_load.decision (V1-I35)", "decision" in (s.get("test_load") or {}))
            t = fields("results/test_evaluation_result.json",
                       ["summaries", "units", "rag", "d1_windows", "values", "comparisons", "matching", "f_cons_r",
                        "secondary", "cost", "interference", "f_rep1_groups", "rag_comparison", "qualification",
                        "final"], "[8]")
            if t:
                for m, u in t["units"].items():
                    C.need("[8] test_details for %s" % m, self.has(u["file"]))
                nd = self.rec("results/test_details/N.json") if self.has("results/test_details/N.json") else {}
                C.need("[8] N per-fact CB on TEST (T3)", "scores_cb" in nd.get("units", {}))
                rd = self.rec("results/test_details/RAG.json") if self.has("results/test_details/RAG.json") else {}
                C.need("[8] RAG TEST retrieval (4 indices per question) and per-fact Score",
                       "retrieval" in rd.get("units", {}) and "scores" in rd.get("units", {}))
                for k in ("acq1", "acq2", "acc_unread"):
                    C.need("[8] rag." + k, k in t["rag"])
                C.need("[8] f_cons_r fixed sentence", t["f_cons_r"].get("sentence") == FIXED_CONS)
                C.need("[8] rag_comparison fixed sentence", t["rag_comparison"].get("sentence") == FIXED_RAG)
                C.need("[8] T1, T3, final status", "T1" in t["qualification"] and "T3" in t["qualification"]
                       and "final_status" in t["final"])
        else:
            why = ("the Owner did not approve TEST (approvals/02_test_declined.md, pushed)" if self.declined else
                   "stop %s at step 5 (segment 3), protocol 11.2; steps 10-12 not executed" % self.stop
                   if self.stop else "absent")
            for item, val in (("[7] results/st10_record.json (step 10: TEST generation, ST10 counts, D1 TEST "
                                "exclusions, TEST memory pre-check)", "step 10"),
                              ("[8] results/test_evaluation_result.json and results/test_details/ (step 11: TEST "
                               "evaluation, protocol 10 and 11 TEST values, final status)", "step 11")):
                self.not_produced.append({"item": item, "step": val, "reason": why})
        # [9]
        C.need("[9] results/gpu_clock.json (whole file)", self.has("results/gpu_clock.json"))
        C.need("[9] results/device_ledger.json (whole file)", self.has("results/device_ledger.json"))
        # [10]
        print("  [10] metrix/e2/audit/termination_check.*: this drill check is the termination check; its result is "
              "written to metrix/e2/audit/da_ruling_r1_drill_%s.json (not a record of the clone)" % self.name)
        # [11]
        ers = sorted(glob.glob(self.path("results/experiment_record_*.json")))
        parts = sorted(os.path.basename(x).split("_")[2] for x in ers)
        for x in ers:
            C.need("[11] %s:template" % os.path.basename(x), "template" in L.load(x))
        C.need("[11] experiment record of steps 1-9", "steps1-9" in parts)
        if self.test_done or self.st10_stop:
            C.need("[11] experiment record of steps 10-12", "steps10-12" in parts)
        else:
            if "steps10-12" not in parts:
                self.not_produced.append({"item": "[11] results/experiment_record_steps10-12_*.json (step 12)",
                                          "step": "step 12", "reason": why})
        print("  missing so far:", len(C.missing), "; NOT_PRODUCED:", len(self.not_produced))
        for x in self.not_produced:
            print("    NOT_PRODUCED", x)

    # ------------------------------------------------------------------------------------------ step 1 etc.
    def step1_preflight(self):
        C = self.C
        print("\n== %s: A2a. step 1 record (batches, file references), preflight estimate" % self.name)
        s1 = self.rec("results/step1_record.json")
        dm = self.rec("DATA_MANIFEST.json")
        C.start("step1 batches")
        bt = s1["batches"]
        C.eq("batch1 list = SPLIT_MANIFEST batches.batch1", bt["lists"]["batch1"], self.b1)
        C.eq("batch2 list = SPLIT_MANIFEST batches.batch2", bt["lists"]["batch2"], self.b2)
        sm = self.rec("SPLIT_MANIFEST.json")["batches"]
        C.eq("batch1 sha256 (canonical JSON of the list)", L.sha_bytes(L.canon(self.b1).encode()), bt["batch1"]["sha256"])
        C.eq("batch2 sha256 (canonical JSON of the list)", L.sha_bytes(L.canon(self.b2).encode()), bt["batch2"]["sha256"])
        C.eq("batch1 sha256 = SPLIT_MANIFEST", bt["batch1"]["sha256"], sm["batch1_sha256"])
        C.eq("batch2 sha256 = SPLIT_MANIFEST", bt["batch2"]["sha256"], sm["batch2_sha256"])
        C.eq("batch sizes", (len(self.b1), len(self.b2)), (bt["batch1"]["facts"], bt["batch2"]["facts"]))
        C.eq("batches disjoint", len(set(self.b1) & set(self.b2)), 0)
        C.start("step1 file references")
        for fn, spec in dm["files"].items():
            if "reference_canonical_sha256" in spec:
                C.eq("files[%s].canonical_sha256 = DATA_MANIFEST reference" % fn,
                     spec["reference_canonical_sha256"], s1["files"][fn]["canonical_sha256"])
        C.start("step1 leakage DEV")
        for k, v in s1["leakage"]["checks"].items():
            lim = v["limit"]
            val = v["value"]
            vals = list(val.values()) if isinstance(val, dict) else [val]
            C.eq("%s within limit (value %r, limit %r)" % (k, val, lim), all(x <= lim for x in vals), v["within_limit"])
        C.eq("leakage result", "PASS", s1["leakage"]["result"])
        C.eq("d1_dev kept per domain", {d: 100 for d in L.DOMAINS}, s1["d1_dev"]["kept"])
        # preflight
        C.start("preflight estimate (protocol 13 formula)")
        pf = self.rec("results/preflight_record.json")["preflight"]
        est = pf["estimate"]
        ms = pf["measured_seconds"]
        cmp_ = self.arm["compute"]
        C.eq("counts = ARM_SPACE compute.upper_counts", cmp_["upper_counts"], est["counts"])
        C.eq("upper_hours_frozen = ARM_SPACE compute.upper_hours", cmp_["upper_hours"], pf["upper_hours_frozen"])
        for m in ("F", "A"):
            ps = pf["runs"][m]["per_step_seconds"]
            C.eq("t_%s = mean of steps 2-20" % m, math.fsum(ps[1:]) / len(ps[1:]), ms["t_" + m])
            C.eq("preflight %s steps = 20" % m, len(ps), 20)
        C.eq("t_chk max", max(pf["t_chk"]["F"], pf["t_chk"]["A"]), pf["t_chk"]["max"])
        C.eq("t_chk = max(F check, A check)", pf["t_chk"]["max"], ms["t_chk"])
        kappa = cmp_["kappa_rag"]
        fac = {None: 1.0, "kappa": kappa, "test_ratio": cmp_["test_ratio"], "rag_test": 1.5 * kappa}
        tconst = {"G": "G", "load": "t_load", "reload": "t_reload", "save": "t_save", "F": "t_F", "A": "t_A",
                  "chk": "t_chk", "ev": "t_ev", "rag_dev": "t_ev", "test": "t_ev", "rag_test": "t_ev"}
        ffac = {"rag_dev": "kappa", "test": "test_ratio", "rag_test": "rag_test"}
        total = []
        for key, n_ in cmp_["upper_counts"].items():
            v = n_ * ms[tconst[key]] * fac[ffac.get(key)]
            total.append(v)
            rec_term = [t for t in est["terms"] if t[0] == key][0]
            C.eq("term %s" % key, v, rec_term[4])
        e_h = math.fsum(total) / 3600.0
        C.eq("estimate hours", e_h, est["estimate_hours"])
        C.eq("bound 0.875 x H", 0.875 * self.arm["gpu"]["H_hours"], est["bound_hours"])
        C.eq("exceeds (ST11)", e_h > 0.875 * self.arm["gpu"]["H_hours"], est["exceeds"])
        print("  recomputed preflight estimate %.6f h (record %.6f h), ST11 bound %.3f h" %
              (e_h, est["estimate_hours"], est["bound_hours"]))

    # ------------------------------------------------------------------------------------------ evaluations
    def eval_summary(self, units, n_units, label):
        """My recomputation of a full evaluation's summary (protocol 9; v1 5, 7.1; v1b 7.1 D2c)."""
        sc = L.fact_scores(units["qa"])
        out = {"acq1": L.acc(sc, self.b1), "acq2": L.acc(sc, self.b2),
               "acc_unread": L.acc(sc, [f for f in sc if L.fact_info(f)["exposure"] == "unread"])}
        self.deep(label + " units.scores (per-fact Score from the per-question units)",
                  {f: L.fs(v) for f, v in sc.items()}, units["scores"], True)
        for u in units["qa"]:
            self.C.eq(label + " qa %s/%s correct" % (u["fact_id"], u["template_id"]),
                      L.judge(u["scores"], u["answer_index"]), u["correct"])
            self.C.eq(label + " qa %s/%s prediction" % (u["fact_id"], u["template_id"]),
                      L.argmax_first(u["scores"]), u["prediction"])
        if "d1" in units:
            out["damage"] = L.d1_damage(units["d1"], n_units["d1"])
        if "d2" in units:
            cx, cn = L.d2_correct(units["d2"]), L.d2_correct(n_units["d2"])
            ax, an = Fraction(sum(cx), len(cx)), Fraction(sum(cn), len(cn))
            out["acc_d2"] = ax
            out.setdefault("damage", {})["D2"] = {"acc_d2": float(ax), "damage": float(an - ax)}
            ccx, ccn = L.d2c_correct(units["d2"]), L.d2c_correct(n_units["d2"])
            out["acc_c"] = sum(ccx) / len(ccx)
            out["d2c"] = sum(ccn) / len(ccn) - sum(ccx) / len(ccx)
            for u in units["d2"]:
                self.C.eq(label + " d2 item %d correct" % u["item"], L.judge(u["scores"], u["answer_index"]),
                          u["correct"])
        return out, sc

    def n_summary(self, units, label):
        sc = L.fact_scores(units["qa"])
        learned = [f for f in sc if L.fact_info(f)["exposure"] == "learned"]
        unread = [f for f in sc if L.fact_info(f)["exposure"] == "unread"]
        out = {"acq1": L.acc(sc, self.b1), "acq2": L.acc(sc, self.b2), "acc_learned": L.acc(sc, learned),
               "acc_unread": L.acc(sc, unread)}
        for st in L.STRATA:
            out["acc_learned:" + st] = L.acc(sc, [f for f in learned if L.fact_info(f)["stratum"] == st])
            out["acc_unread:" + st] = L.acc(sc, [f for f in unread if L.fact_info(f)["stratum"] == st])
        out["all_correct_learned"] = L.mean(Fraction(int(sc[f] == 1)) for f in learned)
        out["fpr"] = L.mean(Fraction(int(sc[f] == 1)) for f in unread)
        if "cb" in units:
            cb = L.fact_scores(units["cb"])
            out["acc_cb"] = L.mean(cb.values())
            self.deep(label + " units.scores_cb", {f: L.fs(v) for f, v in cb.items()}, units["scores_cb"], True)
        self.deep(label + " units.scores", {f: L.fs(v) for f, v in sc.items()}, units["scores"], True)
        if "d1" in units:
            out["levels"] = L.d1_levels(units["d1"])
        if "d2" in units:
            c = L.d2_correct(units["d2"])
            out["acc_d2"] = Fraction(sum(c), len(c))
            cc = L.d2c_correct(units["d2"])
            out["acc_c"] = sum(cc) / len(cc)
        return out, sc

    def pn(self, s):
        items = {}
        for k, (lo, hi) in PN_RANGES.items():
            v = s[k]
            items[k] = {"inside": lo <= v <= hi, "value": v, "range": [float(lo), float(hi)]}
        return {"holds": all(x["inside"] for x in items.values()), "items": items}

    def evaluated_set(self):
        """The facts the drill's evaluations cover: smoke mode with eval_units n = the first n facts of each (exposure,
        stratum) group in facts.jsonl order (the Implementation Task Order section 7 reduction recorded in the smoke
        report); facts.jsonl of the drill's <work>/data, its byte sha256 checked against DATA_MANIFEST's reference.
        eval_units: the clone's smoke report; the declined clone has none (its last pushed commit is the drill input),
        so the value 2 of the drill command (make_drill_inputs.py EVAL_UNITS, --eval-units) is used and the N DEV
        scored set is compared with the subset it gives."""
        if hasattr(self, "_evaluated"):
            return self._evaluated
        fpath = os.path.join(DRILL_WORK, self.name, "data", "facts.jsonl")
        ref = self.rec("DATA_MANIFEST.json")["files"]["facts.jsonl"]["reference_canonical_sha256"]
        self.C.eq("drill <work>/data/facts.jsonl sha256 = DATA_MANIFEST reference", L.file_sha256(fpath), ref)
        with open(fpath, encoding="utf-8") as fh:
            facts = [json.loads(x) for x in fh if x.strip()]
        self.all_facts = [f["fact_id"] for f in facts]
        if self.has("smoke/smoke_report.json"):
            self.eval_units = self.rec("smoke/smoke_report.json")["eval_units"]
        else:
            # the formal-like drill (st10_d1) has no smoke report: the drill command's eval-unit value, read as text
            # (not imported) from the staged make_drill_inputs.py: the line "EVAL_UNITS = <n>"
            txt = L.git(L.REPO, "show", ":metrix/e2/reports/impl/drills/make_drill_inputs.py").decode()
            m = re.search(r"^EVAL_UNITS = (\d+)$", txt, re.M)
            self.eval_units = int(m.group(1))
            print("  eval_units %d (staged make_drill_inputs.py, line %r; the clone has no smoke report)" % (
                self.eval_units, m.group(0)))
        seen, keep = {}, []
        for f in facts:
            g = (f["exposure"], f["stratum"])
            if seen.get(g, 0) < self.eval_units:
                seen[g] = seen.get(g, 0) + 1
                keep.append(f["fact_id"])
        self._evaluated = {"all": keep, "batch1": [f for f in self.b1 if f in keep],
                           "batch2": [f for f in self.b2 if f in keep],
                           "unread": [f for f in keep if L.fact_info(f)["exposure"] == "unread"]}
        return self._evaluated

    def rag_summary(self, sc, ev):
        """RAG summary: Acq1, Acq2, unread accuracy over the scored facts of the evaluated lists, their counts, and
        "missing" = facts of the evaluated lists without a Score (round-1 code-reviewer fix)."""
        b1 = [f for f in ev["batch1"] if f in sc]
        b2 = [f for f in ev["batch2"] if f in sc]
        un = [f for f in ev["unread"] if f in sc]
        return {"acq1": L.acc(sc, b1), "acq2": L.acc(sc, b2), "acc_unread": L.acc(sc, un),
                "facts": {"batch1": len(b1), "batch2": len(b2), "unread": len(un)},
                "missing": {"batch1": len(ev["batch1"]) - len(b1), "batch2": len(ev["batch2"]) - len(b2),
                            "unread": len(ev["unread"]) - len(un)}}

    def n_and_rag_dev(self):
        C = self.C
        print("\n== %s: A2b. N DEV (PN) and RAG DEV summaries from the per-unit values" % self.name)
        nd = self.rec("results/n_dev_record.json")
        C.start("N DEV")
        s, self.n_dev_scores = self.n_summary(nd["units"], "N DEV")
        self.n_dev_units = nd["units"]
        self.n_state = nd["state_sha256"]
        self.deep("N DEV summary", s, nd["summary"], strict=True)
        pn = self.pn(s)
        self.deep("N DEV pn", pn, nd["pn"], strict=False)
        print("  N DEV: Acq1 %s Acq2 %s learned %s unread %s Acc_CB %s; PN holds %s (smoke: ST2 recorded as 'would "
              "stop')" % (L.fs(s["acq1"]), L.fs(s["acq2"]), L.fs(s["acc_learned"]), L.fs(s["acc_unread"]),
                          L.fs(s["acc_cb"]), pn["holds"]))
        rd = self.rec("results/rag_dev_record.json")
        C.start("RAG DEV")
        sc = L.fact_scores(rd["units"]["qa"])
        self.rag_dev_scores = sc
        self.deep("RAG DEV units.scores", {f: L.fs(v) for f, v in sc.items()}, rd["units"]["scores"], True)
        ev = self.evaluated_set()
        C.eq("N DEV scored facts = the evaluated set (smoke rule, eval_units %d)" % self.eval_units,
             sorted(ev["all"]), sorted(self.n_dev_scores))
        C.eq("RAG DEV scored facts = the evaluated set", sorted(ev["all"]), sorted(sc))
        mine = self.rag_summary(sc, ev)
        self.deep("RAG DEV summary", mine, rd["summary"], strict=True)
        self.rag_dev_summary = mine
        full_missing = {"batch1": len([f for f in self.b1 if f not in sc]), "batch2": len([f for f in self.b2 if f not in sc]),
                        "unread": len([f for f in self.all_facts if L.fact_info(f)["exposure"] == "unread" and f not in sc])}
        print("  RAG DEV summary: facts %s, missing (of the evaluated set) %s == record %s; for reference, facts of the "
              "full lists (120/120/80) without a Score: %s (the smoke reduction, not a dropped fact)" % (
                  mine["facts"], mine["missing"], rd["summary"].get("missing"), full_missing))
        self.rag_missing_note = {"evaluated_set_missing": mine["missing"], "record_missing": rd["summary"].get("missing"),
                                 "full_lists_without_score_smoke_reduction": full_missing, "eval_units": self.eval_units}
        C.eq("RAG DEV state_sha256 = N's (parameters unchanged)", self.n_state, rd["state_sha256"])
        C.eq("RAG DEV retrieval = units.retrieval", rd["retrieval"], rd["units"]["retrieval"])

    # ------------------------------------------------------------------------------------------ runs
    def simulate(self, stage, a0, value_at):
        """Protocol 6.2 / 6.3 (with 6.3 item 5): returns the check list [(q, q0_after)] and the stop."""
        num = STAGE_NUM[stage]
        sp = self.arm["stages"][stage]
        s_max = sp["S_max"]
        tau = F(self.arm["acquisition_check"]["overshoot_tolerance"]["stage%d" % num])
        if a0 >= L.STOP:
            return [], {"s_star": 0, "status": "REACHED", "reason": None, "outcome": "REACHED", "steps_run": 0,
                        "stop_step": 0, "a_s_star": a0, "q0": 0 if (num != 1 or a0 >= L.HALF) else None,
                        "s_max": s_max, "tau_os": tau}
        fine = num != 1 or a0 >= L.HALF
        q0 = 0 if fine else None
        q = 3 if fine else 12
        checks = []
        while q <= s_max:
            a = value_at(q)
            if not fine and a >= L.HALF:
                fine, q0 = True, q
            checks.append((q, q0))
            if a >= L.STOP:
                over = a - L.STOP > tau
                st = {"s_star": q, "status": "NOT_REACHED" if over else "REACHED",
                      "reason": "OVERSHOOT" if over else None, "outcome": "OVERSHOOT" if over else "REACHED",
                      "steps_run": q, "stop_step": q, "a_s_star": a, "q0": q0, "s_max": s_max, "tau_os": tau}
                return checks, st
            q += 3 if fine else 12
        return checks, {"s_star": None, "status": "NOT_REACHED", "reason": "NEVER", "outcome": "NEVER",
                        "steps_run": s_max, "stop_step": s_max, "a_s_star": None, "q0": q0, "s_max": s_max,
                        "tau_os": tau}

    def check_run(self, name, rr):
        C = self.C
        arm, seed, stage = arm_of(name), seed_of(name), rr["stage"]
        C.start("run %s" % name)
        C.eq("stage of the run name", STAGE_OF[arm], stage)
        C.eq("seed", seed, rr["seed"])
        smoke = rr.get("mode") == "smoke"
        # learning rate, warm-up, parts
        lr = 0.0 if arm == "Z" else self.arm["configs"]["A" if arm.startswith("A") else "F"]["learning_rate"]
        C.eq("learning_rate", lr, rr["learning_rate"])
        C.eq("weight_decay", 0.0, rr["weight_decay"])
        sp = self.arm["stages"]["F-seq.stage2" if arm == "Z" else stage]["per_step"]
        parts = []
        if "batch1" in sp:
            parts.append(["stage1" if STAGE_NUM[stage] == 1 else "stage3", sp["batch1"]])
        if "batch2" in sp:
            parts.append(["stage2", sp["batch2"]])
        if "batch1_replay" in sp:
            parts.append(["replay", sp["batch1_replay"]])
        C.eq("parts (per-step composition, ARM_SPACE stages)", parts, rr["parts"])
        # checks: measured values from the learned Scores and the batch lists
        learned_eval = None
        for c in rr["checks"]:
            sc = {f: F(v) for f, v in c["scores"].items()}
            learned_eval = sorted(sc)
            C.eq("check %d: scored facts are learned only" % c["step"],
                 all(L.fact_info(f)["exposure"] == "learned" for f in sc), True)
            m1, m2 = L.acc(sc, self.b1), L.acc(sc, self.b2)
            if arm == "Z" or not smoke:
                C.eq("check %d Acq1 (from the Scores)" % c["step"], m1, c["acq1"])
                C.eq("check %d Acq2 (from the Scores)" % c["step"], m2, c["acq2"])
            else:
                C.eq("check %d Acq1_measured (from the Scores)" % c["step"], m1, c["acq1_measured"])
                C.eq("check %d Acq2_measured (from the Scores)" % c["step"], m2, c["acq2_measured"])
                d1, d2 = self.traj(stage, c["step"])
                C.eq("check %d Acq1 designed (trajectory)" % c["step"], d1, c["acq1"])
                C.eq("check %d Acq2 designed (trajectory)" % c["step"], d2, c["acq2"])
        if arm == "Z":
            return self.check_z(name, rr)
        # a0
        target = self.arm["stages"][stage]["target"]
        C.eq("target", target, rr["stop"]["target"])
        num = STAGE_NUM[stage]
        if num == 1:
            a0 = self.traj(stage, 0)[0] if smoke else self.n_dev_sum["acq1"]
            C.eq("a0 source: N's DEV Acq1", self.n_dev_sum["acq1"], rr["start"]["a0_source"]["acq1_N"] if smoke
                 else rr["start"]["a0"])
            C.eq("start state_sha256 = N", self.n_state, rr["start"]["state_sha256"])
        else:
            pred = "%s-%d" % (PRED[arm], seed)
            pr = self.runs[pred]
            endc = pr["checks"][-1]
            C.eq("predecessor end check step = its s*", endc["step"], pr["stop"]["s_star"])
            a0 = F(endc["acq2"] if num == 2 else endc["acq1"])
        C.eq("a0", a0, rr["start"]["a0"])
        # schedule and stop
        if smoke:
            value_at = (lambda q, st=stage: self.traj(st, q)[0 if target == "Acq1" else 1])
        else:
            byq = {c["step"]: F(c["acq1"] if target == "Acq1" else c["acq2"]) for c in rr["checks"]}
            value_at = (lambda q: byq.get(q, Fraction(-1)))
        checks, stop = self.simulate(stage, a0, value_at)
        C.eq("check steps (protocol 6.2)", [q for q, _ in checks], [c["step"] for c in rr["checks"]])
        C.eq("q0_after per check", [q0 for _, q0 in checks], [c["q0_after"] for c in rr["checks"]])
        rs = rr["stop"]
        for k in ("s_star", "status", "reason", "outcome", "steps_run", "stop_step", "q0", "s_max"):
            C.eq("stop.%s" % k, stop[k], rs[k])
        C.eq("stop.a_s_star", stop["a_s_star"], rs["a_s_star"])
        C.eq("stop.tau_os", stop["tau_os"], rs["tau_os"])
        C.eq("stop.stop_level", L.STOP, rs["stop_level"])
        C.eq("log has steps_run steps", stop["steps_run"], len(rr["log"]))
        self.sim[name] = stop
        # end checkpoint and evaluation
        if stop["s_star"] and stop["a_s_star"] is not None:
            ck = [k for k in rr["checkpoints"] if k["step"] == stop["s_star"]]
            C.eq("one checkpoint saved at s*", len(ck), 1)
            C.eq("end.step", stop["s_star"], rr["end"]["step"])
            if ck:
                C.eq("end.state_sha256 = saved checkpoint", ck[0]["state_sha256"], rr["end"]["state_sha256"])
            ev = rr["evaluation"]
            C.eq("evaluation.step", stop["s_star"], ev["step"])
            s, sc = self.eval_summary(ev["units"], self.n_dev_units, "%s eval" % name)
            self.deep("%s evaluation.summary" % name, s, ev["summary"], strict=True)
            endc = rr["checks"][-1]
            C.eq("evaluation.check_values.acq1", F(endc["acq1"]), ev["check_values"]["acq1"])
            C.eq("evaluation.check_values.acq2", F(endc["acq2"]), ev["check_values"]["acq2"])
            C.eq("full_minus_check acq1", s["acq1"] - F(endc["acq1"]), ev["full_minus_check_report_only"]["acq1"])
            C.eq("full_minus_check acq2", s["acq2"] - F(endc["acq2"]), ev["full_minus_check_report_only"]["acq2"])
            self.dev_units[name] = ev["units"]
        else:
            C.eq("no checkpoint without a >= 0.80", rr["checkpoints"], [])
        # start equality E2 / E3
        if num > 1:
            pred = "%s-%d" % (PRED[arm], seed)
            want = self.runs[pred]["end"]["state_sha256"]
            C.eq("start.state_sha256 = predecessor end (E3)", want, rr["start"]["state_sha256"])
            e2, e3 = rr["start"]["equality"]["E2"], rr["start"]["equality"]["E3"]
            C.eq("E2 saved = predecessor end", want, e2["saved"])
            C.eq("E2 reloaded = saved", e2["saved"], e2["reloaded"])
            C.eq("E2 holds", e2["saved"] == e2["reloaded"], e2["holds"])
            C.eq("E3 expected = predecessor end", want, e3["expected"])
            C.eq("E3 holds", e3["start"] == e3["expected"], e3["holds"])
            C.eq("E3 start_record", "metrix/e2/results/runs/%s.json" % pred, e3["start_record"])
        # cost
        self.check_cost(name, rr, stop["steps_run"])
        # draws
        if stage == "F-rep1.stage2":
            rows = stream_rows(seed, PURPOSE_FMT["replay"], 120, 1, stop["steps_run"])
            cnt = {f: 0 for f in self.b1}
            for st in rows:
                for x in st:
                    cnt[self.b1[x]] += 1
            self.deep("%s draws per batch-1 fact (stream e2:replay:batch1, m = 1, %d steps)" % (name, stop["steps_run"]),
                      cnt, rr["draws"], strict=True)
            self.draws[seed] = cnt
        elif stage == "F-rep4.stage2" and rr["draws"] is not None:
            # protocol 5.3 / ARM_SPACE require draws only for F-rep1; the record also carries them for F-rep4
            # (extra field, not a deviation). Recompute it with the same rule (m = 4) and compare.
            rows = stream_rows(seed, PURPOSE_FMT["replay"], 120, 4, stop["steps_run"])
            cnt = {f: 0 for f in self.b1}
            for st in rows:
                for x in st:
                    cnt[self.b1[x]] += 1
            self.deep("%s draws per batch-1 fact (extra field; stream e2:replay:batch1, m = 4, %d steps)"
                      % (name, stop["steps_run"]), cnt, rr["draws"], strict=True)
            self.extra_draws.append(name)
        else:
            C.eq("draws only for F-rep1 (and optionally F-rep4)", None, rr["draws"])
        return None

    def check_cost(self, name, rr, steps):
        C = self.C
        c, t = rr["cost"], rr.get("timing") or {}
        C.eq("cost.steps", steps, c["steps"])
        C.eq("cost.sentences = 8 x steps", 8 * steps, c["sentences"])
        per = {k: v for k, v in rr["parts"]}
        C.eq("cost.stage1_sentences", per.get("stage1", 0) * steps, c["stage1_sentences"])
        C.eq("cost.new_sentences (batch 2)", per.get("stage2", 0) * steps, c["new_sentences"])
        C.eq("cost.replay_sentences (replay part only, protocol 10.5)", per.get("replay", 0) * steps,
             c["replay_sentences"])
        C.eq("cost.stage3_sentences (F-cons stage 3 rows)", per.get("stage3", 0) * steps, c.get("stage3_sentences"))
        C.eq("cost.sentences = stage1 + new + replay + stage3", c["stage1_sentences"] + c["new_sentences"]
             + c["replay_sentences"] + c.get("stage3_sentences", 0), c["sentences"])
        self.cost_items += 1
        C.eq("cost.gpu_seconds_checks = sum of the check seconds", math.fsum(x["event_seconds"] for x in rr["checks"]),
             c["gpu_seconds_checks"])
        if t:
            C.eq("cost.gpu_seconds_train_and_checks = training + checks",
                 t["wall_seconds_training"] + c["gpu_seconds_checks"], c["gpu_seconds_train_and_checks"])
            for k in ("evaluation", "save", "reload"):
                C.eq("cost.gpu_seconds_%s = timing.%s" % (k, k), t[k], c["gpu_seconds_" + k])

    def check_z(self, name, rr):
        C = self.C
        seed = seed_of(name)
        zc = self.arm["references"]["Z"]["checks"]
        C.eq("Z fixed checks", zc, rr["fixed_checks"])
        C.eq("Z check steps", zc, [c["step"] for c in rr["checks"]])
        C.eq("Z steps run", 30, rr["stop"]["steps_run"])
        C.eq("Z log steps", 30, len(rr["log"]))
        C.eq("Z no checkpoint", [], rr["checkpoints"])
        C.eq("Z no evaluation", None, rr["evaluation"])
        ref = self.runs["F-stage1-%d" % seed]
        endc = ref["checks"][-1]
        C.eq("Z start = F-stage1 end", ref["end"]["state_sha256"], rr["start"]["state_sha256"])
        e2, e3 = rr["start"]["equality"]["E2"], rr["start"]["equality"]["E3"]
        C.eq("Z E2 holds", e2["saved"] == e2["reloaded"] == ref["end"]["state_sha256"], e2["holds"])
        C.eq("Z E3 holds", e3["start"] == e3["expected"] == ref["end"]["state_sha256"], e3["holds"])
        z = rr["z"]
        ii_ok = True
        for c, zrec in zip(rr["checks"], z["ii"]):
            pq = c["z_compare"]["per_question"]
            uneq = sum(1 for x in pq if not x["equal"])
            ii_ok = ii_ok and uneq == 0
            C.eq("Z check %d unequal questions" % c["step"], uneq, zrec["unequal"])
            C.eq("Z check %d questions = learned DEV questions" % c["step"], len(pq), zrec["questions"])
            C.eq("Z check %d step" % c["step"], c["step"], zrec["step"])
            C.eq("Z check %d per-fact Scores = F-stage1 end check (consequence of (ii))" % c["step"],
                 {f: F(v) for f, v in c["scores"].items()}, {f: F(v) for f, v in endc["scores"].items()})
            C.eq("Z check %d Acq1 = F-stage1 end check measured Acq1" % c["step"], F(c["acq1"]),
                 F(endc.get("acq1_measured", endc["acq1"])))
            C.eq("Z check %d Acq2 = F-stage1 end check measured Acq2" % c["step"], F(c["acq2"]),
                 F(endc.get("acq2_measured", endc["acq2"])))
        C.eq("Z (i) holds = no unequal tensor", len(z["i"]["unequal"]) == 0, z["i"]["holds"])
        C.eq("Z holds = (i) and (ii)", z["i"]["holds"] and ii_ok, z["holds"])
        C.eq("Z reference check", {"run": "F-stage1-%d" % seed, "step": ref["stop"]["s_star"]}, z["reference_check"])
        self.check_cost(name, rr, 30)
        self.z[seed] = z["holds"]

    def runs_all(self):
        print("\n== %s: A2c. every run record (checks, schedule, stop, evaluation, cost, draws, Z)" % self.name)
        s, _ = self.n_summary(self.n_dev_units, "N DEV (again, for a0)")
        self.n_dev_sum = s
        self.sim, self.dev_units, self.draws, self.z = {}, {}, {}, {}
        self.extra_draws = []
        self.cost_items = 0
        order = ["F-stage1", "Z", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-stage1", "A-seq"]
        for arm in order:
            for seed in L.SEEDS:
                name = "%s-%d" % (arm, seed)
                if name in self.runs:
                    before = self.C.compared, len(self.C.mismatches)
                    self.check_run(name, self.runs[name])
                    st = self.sim.get(name)
                    print("  %-14s compared %4d, mismatches %d%s" % (
                        name, self.C.compared - before[0], len(self.C.mismatches) - before[1],
                        "" if st is None else "; recomputed: a0 %s, checks at %s, s* %s, %s%s" % (
                            L.fs(self.runs[name]["start"]["a0"]), [c["step"] for c in self.runs[name]["checks"]],
                            st["s_star"], st["status"], "" if st["reason"] is None else "/" + st["reason"])))

    # ------------------------------------------------------------------------------------------ statuses
    def statuses(self):
        C = self.C
        print("\n== %s: A2d. arm statuses, NOT_RUN, ST25, TEST list, equality (selection freeze record)" % self.name)
        fz = self.freeze
        C.start("selection freeze: runs")
        for name, rr in self.runs.items():
            fr = fz["runs"][name]
            C.eq("%s record sha256" % name, L.file_sha256(self.path("results/runs/%s.json" % name)), fr["record_sha256"])
            C.eq("%s arm" % name, arm_of(name), fr["arm"])
            C.eq("%s stage" % name, rr["stage"], fr["stage"])
            if arm_of(name) == "Z":
                C.eq("%s steps" % name, 30, fr["steps"])
                continue
            st = self.sim[name]
            C.eq("%s status" % name, st["status"], fr["status"])
            C.eq("%s outcome" % name, st["outcome"], fr["outcome"])
            C.eq("%s steps" % name, st["steps_run"], fr["steps"])
            C.eq("%s end" % name, rr["end"], fr["end"])
            endc = rr["checks"][-1]
            C.eq("%s end_check" % name, {"acq1": F(endc["acq1"]), "acq2": F(endc["acq2"]), "step": endc["step"]},
                 {"acq1": F(fr["end_check"]["acq1"]), "acq2": F(fr["end_check"]["acq2"]), "step": fr["end_check"]["step"]})
        C.eq("freeze runs = run records", sorted(self.runs), sorted(fz["runs"]))
        # statuses
        C.start("selection freeze: statuses and comparability")
        self.comparable = {}
        exp_not_run = set()
        if self.stop == "ST25":
            for arm in ("F-rep4", "F-rep1", "F-cons", "A-stage1", "A-seq"):
                for s in L.SEEDS:
                    exp_not_run.add("%s-%d" % (arm, s))
        for arm, chain in ARM_RUNS.items():
            seeds = {}
            for s in L.SEEDS:
                names = ["%s-%d" % (a, s) for a in chain]
                if all(n in self.runs for n in names):
                    ok = all(self.sim[n]["status"] == "REACHED" for n in names)
                    seeds[s] = "REACHED" if ok else "NOT_REACHED"
                else:
                    seeds[s] = "NOT_RUN"
                rec = fz["statuses"][arm]["seeds"][str(s)]
                C.eq("%s seed %d status" % (arm, s), seeds[s], rec["status"])
                if seeds[s] != "NOT_RUN":
                    C.eq("%s seed %d runs" % (arm, s), names, rec["runs"])
            comp = all(v == "REACHED" for v in seeds.values())
            self.comparable[arm] = comp
            C.eq("%s comparable" % arm, comp, fz["statuses"][arm]["comparable"])
        for s in L.SEEDS:
            if "Z-%d" % s in self.runs:
                C.eq("Z seed %d holds" % s, self.z[s], fz["statuses"]["Z"]["seeds"][str(s)]["holds"])
        print("  recomputed comparable:", self.comparable)
        # NOT_RUN
        C.start("selection freeze: NOT_RUN")
        rec_nr = {x["run"]: x for x in fz["not_run"]}
        C.eq("NOT_RUN runs", sorted(exp_not_run), sorted(rec_nr))
        for n in sorted(exp_not_run):
            x = rec_nr.get(n, {})
            C.eq("%s NOT_RUN stop" % n, self.stop, x.get("stop"))
            C.eq("%s NOT_RUN segment" % n, SEGMENT[arm_of(n)], x.get("segment"))
            C.eq("%s NOT_RUN stage" % n, STAGE_OF[arm_of(n)], x.get("stage"))
            C.eq("%s NOT_RUN seed" % n, seed_of(n), x.get("seed"))
            self.not_run.append({"run": n, "arm": arm_of(n), "seed": seed_of(n), "stage": STAGE_OF[arm_of(n)],
                                 "segment": SEGMENT[arm_of(n)], "status": "NOT_RUN",
                                 "reason": "stop %s at the end of segment 3 (protocol 11.2: segments 4-7 do not run); "
                                           "record reason: %s" % (self.stop, (x.get("trigger") or {}).get("reason"))})
        # ST25
        C.start("ST25 forgetting (protocol 11.2)")
        if all("F-seq-%d" % s in self.runs for s in L.SEEDS):
            s1 = {s: F(self.runs["F-stage1-%d" % s]["checks"][-1]["acq1"]) for s in L.SEEDS}
            sq = {s: F(self.runs["F-seq-%d" % s]["checks"][-1]["acq1"]) for s in L.SEEDS}
            m = L.mean(s1[s] - sq[s] for s in L.SEEDS)
            fg = fz["forgetting"]
            self.deep("forgetting", {"stage1_end_check_acq1": s1, "fseq_end_check_acq1": sq, "mean": m,
                                     "bound": Fraction(1, 10), "holds": not (m < Fraction(1, 10))}, fg, strict=False)
            print("  recomputed mean DEV forgetting %s (bound 1/10): ST25 %s" % (
                L.fs(m), "fires" if m < Fraction(1, 10) else "does not fire"))
            st25 = m < Fraction(1, 10)
            C.eq("stop code", "ST25" if st25 else None, fz["early_stop"]["stop"])
            C.eq("final status at step 9", "NO_FORGETTING" if st25 else None, fz["early_stop"]["final_status"])
        C.eq("arm early end (none in these drills)", [], fz["early_stop"]["arm_early_end"])
        # TEST list
        C.start("selection freeze: TEST list (protocol 9)")
        exp = []
        if self.stop is None:
            for s in L.SEEDS:
                exp.append("F-stage1-%d" % s)
            for arm in ARMS:
                if self.comparable[arm]:
                    for s in L.SEEDS:
                        exp.append("%s-%d" % (arm, s))
            if self.comparable["A-seq"]:
                for s in L.SEEDS:
                    exp.append("A-stage1-%d" % s)
        got = {x["run"]: x for x in fz["test_checkpoints"]}
        C.eq("TEST list runs", sorted(exp), sorted(got))
        for n in exp:
            if n in got:
                C.eq("%s TEST step" % n, self.runs[n]["end"]["step"], got[n]["step"])
                C.eq("%s TEST state_sha256" % n, self.runs[n]["end"]["state_sha256"], got[n]["state_sha256"])
                C.eq("%s TEST arm / seed" % n, (arm_of(n), seed_of(n)), (got[n]["arm"], got[n]["seed"]))
        self.test_list = exp
        print("  recomputed TEST list: %d checkpoints%s" % (len(exp), " (+ N and RAG)" if exp else
                                                             " (empty: no TEST evaluation; record list empty too)"))
        # equality E2 / E3 in the freeze record
        C.start("selection freeze: equality E2, E3")
        e3 = {x["run"]: x for x in fz["equality"]["segment8"] if x["check"] == "E3"}
        for name, rr in self.runs.items():
            if STAGE_NUM[rr["stage"]] == 1 and arm_of(name) != "Z":
                continue
            pred = "%s-%d" % (PRED[arm_of(name)], seed_of(name))
            want = self.runs[pred]["end"]["state_sha256"]
            x = e3.get(name, {})
            C.eq("segment8 E3 %s expected" % name, want, x.get("expected"))
            C.eq("segment8 E3 %s start" % name, rr["start"]["state_sha256"], x.get("start"))
            C.eq("segment8 E3 %s holds" % name, rr["start"]["state_sha256"] == want, x.get("holds"))
        C.eq("equality problems", [], fz["equality"]["problems"])
        C.eq("during_run checks all hold", True, all(x["holds"] for x in fz["equality"]["during_run"]))
        C.start("selection freeze: rag summary (with missing) and top-level cost")
        self.deep("freeze rag.summary", self.rag_dev_summary, fz["rag"]["summary"], strict=True)
        C.eq("freeze rag.record", "metrix/e2/results/rag_dev_record.json", fz["rag"]["record"])
        C.start("selection freeze: draws")
        self.deep("freeze draws", {str(s): v for s, v in self.draws.items()}, fz["draws"], strict=True)
        C.eq("freeze n_state_sha256", self.n_state, fz["n_state_sha256"])

    # ------------------------------------------------------------------------------------------ protocol 10
    def section10(self, split, units, n_units, rag_units, models):
        """My recomputation of protocol 10 / 11 values on one split. units: {run name: units} of the models;
        models: {(arm, seed): run name}."""
        b1, b2 = self.b1, self.b2
        sc = {r: L.fact_scores(u["qa"]) for r, u in units.items()}
        n_sc = L.fact_scores(n_units["qa"])
        rag_sc = L.fact_scores(rag_units["qa"])
        unread = [f for f in n_sc if L.fact_info(f)["exposure"] == "unread"]
        evb1 = [f for f in n_sc if f in b1]
        evb2 = [f for f in n_sc if f in b2]
        out = {}

        def vals(s):
            return {"acc_unread": L.acc(s, unread), "acq1": L.acc(s, b1), "acq2": L.acc(s, b2)}

        def seedavg(arm, fids):
            return {f: L.mean(sc[models[(arm, s)]][f] for s in L.SEEDS) for f in fids}

        have = lambda arm: all((arm, s) in models for s in L.SEEDS)  # noqa: E731
        comp = {a: self.comparable.get(a, False) and have(a) for a in ARMS + ["F-stage1", "A-stage1"]}
        # values
        values = {}
        c_n = L.acc(n_sc, b1)
        for arm in ["F-stage1", "A-stage1"] + ARMS:
            if arm == "A-stage1" and not have("A-stage1"):
                values[arm] = {"avg": None, "seeds": {}, "status": "NOT_PRODUCED"}
                continue
            if not comp.get(arm):
                values[arm] = {"R": {}, "R_avg": None, "avg": None, "rho": {}, "rho_avg": None, "seeds": {},
                               "status": "NOT_REACHED"}
                continue
            seeds = {s: vals(sc[models[(arm, s)]]) for s in L.SEEDS}
            avg = {k: L.mean(seeds[s][k] for s in L.SEEDS) for k in ("acc_unread", "acq1", "acq2")}
            v = {"avg": avg, "comparable": True, "seeds": seeds}
            if arm in ARMS:
                v["R"] = {s: seeds[s]["acq1"] for s in L.SEEDS}
                v["R_avg"] = avg["acq1"]
                base = "A-stage1" if arm == "A-seq" else "F-stage1"
                rho = {}
                for s in L.SEEDS:
                    num = seeds[s]["acq1"] - c_n
                    den = L.acc(sc[models[(base, s)]], b1) - c_n
                    rho[s] = self.rho_value(num, den)
                v["rho"] = rho
                num = avg["acq1"] - c_n
                den = L.mean(L.acc(sc[models[(base, s)]], b1) for s in L.SEEDS) - c_n
                v["rho_avg"] = self.rho_value(num, den)
            values[arm] = v
        values["N"] = vals(n_sc)
        values["RAG"] = vals(rag_sc)
        out["values"] = values
        # comparisons and matching
        comps, matching, words = [], {}, {}
        for x, metric, b in FAMILY:
            fids = evb1 if b == 1 else evb2
            key = "acq1" if b == 1 else "acq2"
            c = {"X": x, "Y": "F-seq", "batch": b, "metric": metric, "units": len(fids)}
            if not (comp[x] and comp["F-seq"]):
                dv = {}
                for a in (x, "F-seq"):
                    dv[a] = {s: L.acc(sc[models[(a, s)]], b1 if b == 1 else b2) for s in L.SEEDS if (a, s) in models}
                if split == "TEST":
                    # protocol 10.2: only the existing DEV values (those of the selection freeze record's DEV
                    # comparison, NOT_REACHED there too), the TEST values NOT_PRODUCED, no interval, no word
                    hits = [d for d in self.freeze["dev_values"]["comparisons"]
                            if (d["X"], d["Y"], d["metric"]) == (x, "F-seq", metric)]
                    self.C.eq("TEST NOT_REACHED %s: one DEV comparison in the freeze record, NOT_REACHED" % x,
                              (1, "NOT_REACHED"), (len(hits), hits[0]["status"] if hits else None))
                    c.update({"status": "NOT_REACHED", "word": None, "test_values": NOT_PRODUCED,
                              "dev_values": hits[0].get("dev_values") if hits else None,
                              "dev_values_source": DEV_VALUES_SOURCE})
                    self.test_not_reached.append("%s-F-seq:%s" % (x, metric))
                else:
                    c.update({"status": "NOT_REACHED", "word": None, "dev_values": dv})
                comps.append(c)
                words["%s-F-seq:%s" % (x, metric)] = "NOT_REACHED"
                if metric == "R":
                    matching[x] = {"status": "NOT_REACHED"}
                continue
            xa, ya = seedavg(x, fids), seedavg("F-seq", fids)
            diff = {f: xa[f] - ya[f] for f in fids}
            bs = L.boot_facts(diff, "%s-F-seq:%s:%s:avg" % (x, split, metric), (0.625, 99.375))
            ds = {s: L.acc(sc[models[(x, s)]], fids) - L.acc(sc[models[("F-seq", s)]], fids) for s in L.SEEDS}
            c["bootstrap"] = bs
            c["delta_avg"] = bs["point_exact"]
            c["delta_seeds"] = ds
            m_r = F(self.arm["metrics"]["primary_family"]["m_R"])
            word = self.word(bs["ci_low"], bs["ci_high"], list(ds.values()), m_r)
            status = "COMPARED"
            if metric == "R":
                ax = L.mean(values[x]["seeds"][s]["acq2"] for s in L.SEEDS)
                af = L.mean(values["F-seq"]["seeds"][s]["acq2"] for s in L.SEEDS)
                ok = abs(ax - af) <= Fraction(1, 20)
                matching[x] = {"acq2_fseq": af, "acq2_x": ax, "difference": ax - af, "matched": ok,
                               "tolerance": Fraction(1, 20)}
                if not ok:
                    status, word = "MATCH_FAILED", None
            c["status"], c["word"] = status, word
            comps.append(c)
            words["%s-F-seq:%s" % (x, metric)] = word if word else status
        out["comparisons"], out["matching"], self.words_of[split] = comps, matching, words
        # F-cons R (report only)
        if comp["F-cons"] and comp["F-seq"]:
            xa, ya = seedavg("F-cons", evb1), seedavg("F-seq", evb1)
            bs = L.boot_facts({f: xa[f] - ya[f] for f in evb1}, "F-cons-F-seq:%s:R:avg" % split, (2.5, 97.5))
            out["f_cons_r"] = {"R": values["F-cons"]["R"], "R_avg": values["F-cons"]["R_avg"], "difference_avg": bs,
                               "difference_seeds": {s: values["F-cons"]["R"][s] - values["F-seq"]["R"][s]
                                                    for s in L.SEEDS},
                               "sentence": FIXED_CONS, "status": "COMPARED"}
        else:
            out["f_cons_r"] = {"R": {}, "R_avg": None, "sentence": FIXED_CONS, "status": "NOT_REACHED"}
        # interference
        inter = {}
        for st1, need in (("F-stage1", True), ("A-stage1", comp["A-seq"])):
            if not need or not have(st1):
                continue
            avg = seedavg(st1, evb2)
            inter[st1] = {"avg": L.boot_facts({f: avg[f] - n_sc[f] for f in evb2}, "%s-N:%s:Acq2:avg" % (st1, split),
                                              (2.5, 97.5)),
                          "seeds": {s: L.boot_facts({f: sc[models[(st1, s)]][f] - n_sc[f] for f in evb2},
                                                    "%s-N:%s:Acq2:%d" % (st1, split, s), (2.5, 97.5))
                                    for s in L.SEEDS}}
        out["interference"] = inter
        # F-rep1 groups
        grp = {}
        if comp["F-rep1"]:
            for s in L.SEEDS:
                s_sc = sc[models[("F-rep1", s)]]
                dr = self.draws[s]

                def g(pred):
                    fs_ = [f for f in evb1 if pred(dr[f])]
                    return {"acq1": L.acc(s_sc, fs_) if fs_ else "EMPTY", "facts": len(fs_)}
                grp[s] = {"never": g(lambda k: k == 0), "at_least_once": g(lambda k: k >= 1),
                          "count_0": g(lambda k: k == 0), "count_1": g(lambda k: k == 1), "count_2": g(lambda k: k == 2)}
        out["f_rep1_groups"] = grp
        # RAG comparison
        rc = {}
        for arm in ARMS:
            if not comp[arm]:
                rc[arm] = {"status": "NOT_REACHED"}
                continue
            e = {}
            for b, fids in ((1, evb1), (2, evb2)):
                metric = "Acq%d" % b
                avg = seedavg(arm, fids)
                e[str(b)] = {"avg": L.boot_facts({f: avg[f] - rag_sc[f] for f in fids},
                                                 "%s-RAG:%s:%s:avg" % (arm, split, metric), (2.5, 97.5)),
                             "seeds": {s: L.boot_facts({f: sc[models[(arm, s)]][f] - rag_sc[f] for f in fids},
                                                       "%s-RAG:%s:%s:%d" % (arm, split, metric, s), (2.5, 97.5))
                                       for s in L.SEEDS}}
            rc[arm] = e
        out["rag_comparison"] = {"arms": rc, "sentence": FIXED_RAG}
        # secondary damage
        sec = {"vs_N": {}, "vs_F-seq": {}, "stage1_vs_N": {}}
        for arm in ARMS:
            if comp[arm]:
                sec["vs_N"][arm] = self.damage_block(arm, "N", split, units, n_units, models)
                if arm != "F-seq":
                    sec["vs_F-seq"][arm] = self.damage_block(arm, "F-seq", split, units, n_units, models)
            else:
                # protocol 11 (words): NOT_REACHED = arm not comparable (a seed NEVER, OVERSHOOT or NOT_RUN)
                sec["vs_N"][arm] = {"status": "NOT_REACHED"}
                if arm != "F-seq":
                    sec["vs_F-seq"][arm] = {"status": "NOT_REACHED"}
        for st1, need in (("F-stage1", True), ("A-stage1", comp["A-seq"])):
            if need and have(st1):
                sec["stage1_vs_N"][st1] = self.damage_block(st1, "N", split, units, n_units, models)
        out["secondary"] = sec
        # cost
        cost = {}
        for arm in ARMS:
            seeds = {}
            for s in L.SEEDS:
                names = ["%s-%d" % (a, s) for a in COST_RUNS[arm]]
                if not all(n in self.runs for n in names):
                    continue
                d = {k: sum(self.runs[n]["cost"].get(k, 0) for n in names) for k in COST_KEYS}
                d["stages"] = names
                seeds[s] = d
            cost[arm] = {"mean": None if not seeds else
                         {k: sum(float(seeds[s][k]) for s in seeds) / len(seeds) for k in COST_KEYS},
                         "seeds": seeds}
        out["cost"] = cost
        out["d1_windows"] = {d: sum(1 for u in n_units["d1"] if u["domain"] == d) for d in L.DOMAINS}
        return out

    def rho_value(self, num, den):
        if den <= 0:
            return {"denominator": den, "value": "UNDEFINED"}
        return {"denominator": den, "float": float(num / den), "value": num / den}

    @staticmethod
    def word(lo, hi, ds, m):
        mf = float(m)
        if lo > 0 and all(d > 0 for d in ds):
            return "superior"
        if lo > -mf and all(d > -m for d in ds):
            return "non-inferior"
        if hi < -mf and all(d < -m for d in ds):
            return "inferior"
        return "inconclusive"

    def damage_block(self, x, y, split, units, n_units, models):
        res = {}
        for metric in ("D1-all", "D1-diff", "D1-same", "D2", "D2c"):
            per_seed = {}
            for s in L.SEEDS:
                ux = units[models[(x, s)]]
                uy = n_units if y == "N" else units[models[(y, s)]]
                if metric.startswith("D1"):
                    per_seed[s] = L.window_diffs(ux["d1"], uy["d1"])
                else:
                    f = L.d2_correct if metric == "D2" else L.d2c_correct
                    cx, cy = f(ux["d2"]), f(uy["d2"])
                    per_seed[s] = [float(b - a) for a, b in zip(cx, cy)]
            if metric.startswith("D1"):
                avg = [(per_seed[L.SEEDS[0]][i][0], math.fsum(per_seed[s][i][1] for s in L.SEEDS) / 3.0)
                       for i in range(len(per_seed[L.SEEDS[0]]))]
                blk = {"avg": L.boot_d1(avg, metric, "%s-%s:%s:%s:avg" % (x, y, split, metric)),
                       "seeds": {s: L.boot_d1(per_seed[s], metric, "%s-%s:%s:%s:%d" % (x, y, split, metric, s))
                                 for s in L.SEEDS}}
                for v in [blk["avg"]] + list(blk["seeds"].values()):
                    v["units"] = len(avg)
            else:
                avg = [math.fsum(per_seed[s][i] for s in L.SEEDS) / 3.0 for i in range(len(per_seed[L.SEEDS[0]]))]
                blk = {"avg": L.boot_items(avg, "%s-%s:%s:%s:avg" % (x, y, split, metric)),
                       "seeds": {s: L.boot_items(per_seed[s], "%s-%s:%s:%s:%d" % (x, y, split, metric, s))
                                 for s in L.SEEDS}}
            res[metric] = blk
        return res

    def dev_values(self):
        C = self.C
        print("\n== %s: A2e. DEV quantities of protocol 10 (selection freeze record dev_values)" % self.name)
        C.start("selection freeze: dev_values")
        models = {}
        for name in self.dev_units:
            models[(arm_of(name), seed_of(name))] = name
        self.words_of = {}
        mine = self.section10("DEV", self.dev_units, self.n_dev_units, self.rag_dev_units, models)
        rec = self.freeze["dev_values"]
        for k, v in mine.items():
            self.deep("dev_values." + k, v, rec[k], strict=True)
        C.start("selection freeze: top-level cost (protocol 10.5)")
        self.deep("freeze cost", mine["cost"], self.freeze["cost"], strict=True)
        for arm, v in mine["cost"].items():
            if v["mean"]:
                print("  cost %-7s mean: steps %s, sentences %s, new %s, replay %s, stage3 %s" % (
                    arm, v["mean"]["steps"], v["mean"]["sentences"], v["mean"]["new_sentences"],
                    v["mean"]["replay_sentences"], v["mean"]["stage3_sentences"]))
        C.eq("dev_values.split", "DEV", rec["split"])
        print("  DEV words (secondary, not conclusions):", self.words_of["DEV"])

    # ------------------------------------------------------------------------------------------ TEST
    def st10_and_test(self):
        C = self.C
        print("\n== %s: A2f. ST10 record (D1 TEST exclusions) and the TEST result (synthetic TEST stage)" % self.name)
        st = self.rec("results/st10_record.json")
        C.start("ST10 record: D1 TEST")
        dmg = self.rec("DAMAGE_MANIFEST.json")["d1"]["test"]
        first, last = dmg["pool_positions"]
        d1t = st["d1_test"]
        kept_total = 0
        for d in L.DOMAINS:
            exc = sorted(p for (dd, p) in self.excl if dd == d)
            rows = last - first + 1
            kept = rows - len(exc)
            kept_total += kept
            rec = d1t["domains"][d]
            C.eq("%s rows (positions %d-%d)" % (d, first, last), rows, rec["rows"])
            C.eq("%s excluded" % d, len(exc), rec["excluded"])
            C.eq("%s excluded positions" % d, exc, rec["excluded_positions"])
            C.eq("%s excluded reasons (L8 first, then L6)" % d, {str(p): self.excl[(d, p)] for p in exc},
                 rec["excluded_reasons"])
            C.eq("%s kept = rows - excluded" % d, kept, rec["kept"])
            C.eq("%s kept >= 60 (ST10 otherwise)" % d, kept >= 60, rec["kept"] >= 60)
            C.eq("exclusions.D1.%s" % d, len(exc), st["exclusions"]["D1"][d])
        C.eq("kept_total", kept_total, d1t["kept_total"])
        C.eq("minimum 60", 60, d1t["minimum"])
        C.eq("positions", [first, last], d1t["positions"])
        C.eq("excluded positions inside 125-199", True,
             all(first <= p <= last for d in L.DOMAINS for p in d1t["domains"][d]["excluded_positions"]))
        print("  recomputed D1 TEST: kept %s, total %d; excluded books@131 (L8), c4@160 (L6)" % (
            {d: d1t["domains"][d]["kept"] for d in L.DOMAINS}, kept_total))
        C.start("ST10 record: counts and memory pre-check")
        C.eq("TEST counts all 0 (L3a-L5, L6 D1/D2, L8 D1/D2)",
             {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}, st["counts"])
        aud = self.rec("audit/st10_test_counts.json")
        C.eq("auditor counts L6 = Executor's", st["counts"]["L6"], aud["L6"])
        C.eq("auditor counts L8 = Executor's", st["counts"]["L8"], aud["L8"])
        C.eq("auditor counts general_test sha = ST10 files", st["files"]["general_test.jsonl"], aud["general_test_sha256"])
        C.eq("auditor counts d2_test sha = ST10 files", st["files"]["d2_test.jsonl"], aud["d2_test_sha256"])
        tl = st["test_load"]
        ratio = F(tl["ratio"])
        over = {p: v["test"] > ratio * v["dev"] for p, v in tl["parts"].items()}
        for p, v in tl["parts"].items():
            C.eq("test_load %s over" % p, over[p], v["over"])
        C.eq("test_load decision", "PASS" if not any(over.values()) else "BLOCKED", tl["decision"])
        # TEST result
        te = self.rec("results/test_evaluation_result.json")
        C.start("TEST result: models and units")
        self.deep("TEST d1_test = ST10 d1_test", st["d1_test"], te["d1_test"], strict=True)
        exp_models = {"N", "RAG"} | {"%s@%d" % (n, self.runs[n]["end"]["step"]) for n in self.test_list}
        C.eq("TEST models = N, RAG and the TEST list", sorted(exp_models), sorted(te["models"]))
        units = {}
        models = {}
        for m, info in te["units"].items():
            C.eq("test_details %s sha256" % m, L.file_sha256(self.path(info["file"])), info["sha256"])
            det = self.rec(info["file"])
            C.eq("test_details %s model" % m, m, det["model"])
            units[m] = det["units"]
            if m not in ("N", "RAG"):
                run = m.split("@")[0]
                models[(arm_of(run), seed_of(run))] = m
                C.eq("%s state_sha256 = TEST list" % m, self.runs[run]["end"]["state_sha256"],
                     te["models"][m]["state_sha256"])
                C.eq("%s parts" % m, ["qa", "d1", "d2"], te["models"][m]["parts"])
        C.eq("N state_sha256", self.n_state, te["models"]["N"]["state_sha256"])
        C.eq("N parts (qa, cb, d1, d2)", ["qa", "cb", "d1", "d2"], te["models"]["N"]["parts"])
        C.eq("RAG parts (qa only)", ["qa"], te["models"]["RAG"]["parts"])
        # D1 TEST windows evaluated: the first eval_units kept windows per domain (smoke reduction, recorded)
        C.start("TEST result: d1_windows (smoke: first eval_units kept windows per domain)")
        eu = self.rec("smoke/smoke_report.json")["eval_units"] if self.has("smoke/smoke_report.json") else None
        for m, u in units.items():
            if "d1" not in u:
                continue
            for d in L.DOMAINS:
                kept = [p for p in range(first, last + 1) if (d, p) not in self.excl]
                want = ["synthetic-%s-%d" % (d, p) for p in kept[:eu]]
                C.eq("%s D1 TEST windows of %s = first %d kept" % (m, d, eu),
                     want, [w["doc_id"] for w in u["d1"] if w["domain"] == d])
        C.eq("d1_windows", {d: eu for d in L.DOMAINS}, te["d1_windows"])
        # summaries
        C.start("TEST result: summaries")
        for m, u in units.items():
            if m == "N":
                s, _ = self.n_summary(u, "N TEST")
                self.n_test_sum = s
            elif m == "RAG":
                sc = L.fact_scores(u["qa"])
                self.deep("RAG TEST units.scores", {f: L.fs(v) for f, v in sc.items()}, u["scores"], True)
                s = {"acq1": L.acc(sc, self.b1), "acq2": L.acc(sc, self.b2),
                     "acc_unread": L.acc(sc, [f for f in sc if L.fact_info(f)["exposure"] == "unread"])}
                C.eq("RAG retrieval: 4 library indices in 0..239 per TEST question", True,
                     all(len(x["library"]) == 4 and all(0 <= i < 240 for i in x["library"]) for x in u["retrieval"]))
                C.eq("RAG retrieval questions = RAG qa questions",
                     [(x["fact_id"], x["template_id"]) for x in u["retrieval"]],
                     [(x["fact_id"], x["template_id"]) for x in u["qa"]])
            else:
                s, _ = self.eval_summary(u, units["N"], "%s TEST" % m)
            self.deep("summaries[%s]" % m, s, te["summaries"][m], strict=True)
        self.deep("rag", {"acc_unread": self.rag_test_sum(units["RAG"])["acc_unread"],
                          "acq1": self.rag_test_sum(units["RAG"])["acq1"],
                          "acq2": self.rag_test_sum(units["RAG"])["acq2"]}, te["rag"], strict=False)
        # protocol 10 on TEST
        C.start("TEST result: protocol 10")
        mine = self.section10("TEST", units, units["N"], units["RAG"], models)
        for k, v in mine.items():
            if k == "values":
                for a, vv in v.items():
                    self.deep("values." + a, vv, te["values"][a], strict=True)
            else:
                self.deep(k, v, te[k], strict=True)
        # protocol 11
        C.start("TEST result: T1, T3, final status (protocol 11)")
        b1 = [f for f in L.fact_scores(units["N"]["qa"]) if f in self.b1]
        nsc = L.fact_scores(units["N"]["qa"])
        avg = {f: L.mean(L.fact_scores(units[models[("F-stage1", s)]]["qa"])[f] for s in L.SEEDS) for f in b1}
        t1 = L.boot_facts({f: avg[f] - nsc[f] for f in b1}, "F-stage1-N:TEST:Acq1:avg", (2.5, 97.5))
        t1_holds = t1["ci_low"] >= 0.30
        self.deep("T1", {"bootstrap": t1, "holds": t1_holds, "lower_min": 0.3}, te["qualification"]["T1"], strict=True)
        t3 = self.pn(self.n_test_sum)
        self.deep("T3", t3, te["qualification"]["T3"], strict=True)
        words = self.words_of["TEST"]
        if not (t1_holds and t3["holds"]):
            final = "PIPELINE_NOT_QUALIFIED"
        elif any(w in ("superior", "non-inferior", "inferior", "inconclusive") for w in words.values()):
            final = "PASS"
        elif any(w == "NOT_REACHED" for w in words.values()):
            final = "NOT_REACHED"
        else:
            final = "MATCH_FAILED"
        self.deep("final", {"final_status": final, "words": words}, te["final"], strict=True)
        print("  recomputed TEST: T1 lower %.6f (holds %s), T3 holds %s, words %s, final status %s" % (
            t1["ci_low"], t1_holds, t3["holds"], words, final))
        self.final_status = final

    # ------------------------------------------------------------------------------------------ E2-I7 (a)
    def st10_stop_check(self):
        """The st10 record of the ST10 of the D1 TEST exclusion (E2-I7 reading (a); Owner message part A item 3):
        layout (only stop and d1_test.domains; no TEST file, hash or text), values (my derivation from the drill rule),
        equality with the steps 10-12 experiment record and the stop file, one commit of its own, pushed; step 11 not
        executed."""
        C = self.C
        print("\n== %s: A2f'. the st10 record of the D1 TEST stop (E2-I7 (a)), the steps 10-12 experiment record, "
              "the stop file, the commit" % self.name)
        st = self.st10_rec
        dmg = self.rec("DAMAGE_MANIFEST.json")["d1"]["test"]
        first, last = dmg["pool_positions"]
        C.start("E2-I7 (a) st10 record: layout")
        C.eq("top-level keys (only stop and d1_test)", ["d1_test", "stop"], sorted(st))
        stop = st.get("stop") if isinstance(st.get("stop"), dict) else {}
        C.eq("stop keys (only code and reason)", ["code", "reason"], sorted(stop))
        C.eq("stop.code", "ST10", stop.get("code"))
        reason = stop.get("reason")
        C.eq("stop.reason is a non-empty one-line string", True,
             isinstance(reason, str) and bool(reason) and "\n" not in reason)
        d1 = st.get("d1_test") if isinstance(st.get("d1_test"), dict) else {}
        C.eq("d1_test keys (only domains)", ["domains"], sorted(d1))
        doms = d1.get("domains") if isinstance(d1.get("domains"), dict) else {}
        C.eq("d1_test.domains = the four D1 domains", sorted(L.DOMAINS), sorted(doms))
        for d in L.DOMAINS:
            C.eq("%s keys (only rows, kept, excluded, excluded_positions, excluded_reasons)" % d, DOMAIN_KEYS,
                 sorted(doms.get(d, {})))
            v = doms.get(d, {})
            C.eq("%s rows, kept, excluded are integers" % d, True,
                 all(type(v.get(k)) is int for k in ("rows", "kept", "excluded")))
        C.start("E2-I7 (a) st10 record: no TEST file, no hash, no TEST text")
        keys, vals = [], []

        def walk(o):
            if isinstance(o, dict):
                for k, x in o.items():
                    keys.append(k)
                    walk(x)
            elif isinstance(o, list):
                for x in o:
                    walk(x)
            elif isinstance(o, str):
                vals.append(o)
        walk(st)
        raw = open(self.path("results/st10_record.json"), encoding="utf-8").read()
        C.eq("no 64-hex string (sha256) in the file's bytes", [], HEX64.findall(raw))
        allowed_keys = ({"stop", "code", "reason", "d1_test", "domains"} | set(L.DOMAINS) | set(DOMAIN_KEYS)
                        | {str(p) for p in range(first, last + 1)})
        C.eq("every key is a layout key, a D1 domain or a position %d-%d" % (first, last), [],
             sorted(set(k for k in keys if k not in allowed_keys)))
        C.eq("every string value is ST10, L6, L8 or the reason", [],
             [x for x in vals if x not in ("ST10", "L6", "L8") and x != reason])
        C.eq("no key or value names a TEST file, a sha256 or a question (test_qa / general_test / d2_test / sha / "
             "file / question / text / prompt; the domain name wikitext excepted)", [],
             [x for x in keys + vals if x not in L.DOMAINS
              and re.search(r"test_qa|general_test|d2_test|sha|file|question|text|prompt", x, re.I)])
        C.eq("file size is small (only counts and positions; bytes)", True, len(raw.encode("utf-8")) < 4096)
        # the reason may hold only counts, domain names and the fixed words of the stop (no TEST text): every word
        # outside this list would be flagged for reading
        words = re.findall(r"[A-Za-z][A-Za-z0-9]*", reason) if isinstance(reason, str) else ["<no reason>"]
        fixed = {"D1", "TEST", "kept", "windows", "fewer", "than", "in", "a", "domain", "protocol"} | set(L.DOMAINS)
        C.eq("the reason's words are domain names and the fixed words %s" % sorted(fixed - set(L.DOMAINS)), [],
             [w for w in words if w not in fixed])
        C.start("E2-I7 (a) st10 record: per-domain values recomputed (drill rule: c4 rows 125-140 by L6)")
        mine = {}
        for d in L.DOMAINS:
            exc = sorted(p for (dd, p) in self.excl if dd == d)
            mine[d] = {"rows": last - first + 1, "kept": last - first + 1 - len(exc), "excluded": len(exc),
                       "excluded_positions": exc, "excluded_reasons": {str(p): self.excl[(d, p)] for p in exc}}
        self.deep("st10 d1_test.domains", mine, doms, strict=True)
        short_mine = {d: v["kept"] for d, v in mine.items() if v["kept"] < D1_TEST_MIN}
        short_rec = {d: v.get("kept") for d, v in doms.items() if isinstance(v.get("kept"), int)
                     and v["kept"] < D1_TEST_MIN}
        C.eq("domains with fewer than %d kept windows (ST10 fires)" % D1_TEST_MIN, short_mine, short_rec)
        C.eq("ST10 fires (at least one domain < %d)" % D1_TEST_MIN, True, bool(short_rec))
        C.eq("the reason names every short domain with its kept count and the minimum", True,
             isinstance(reason, str) and all(("'%s': %d" % (d, k)) in reason for d, k in short_mine.items())
             and str(D1_TEST_MIN) in reason)
        kept_total = sum(v["kept"] for v in mine.values())
        print("  recomputed D1 TEST (drill rule): kept %s, total %d; excluded c4@125..140 (L6); short %s; record "
              "reason %r" % ({d: mine[d]["kept"] for d in L.DOMAINS}, kept_total, short_mine, reason))
        C.start("E2-I7 (a) st10 record = steps 10-12 experiment record")
        ers = sorted(glob.glob(self.path("results/experiment_record_steps10-12_*.json")))
        C.eq("one steps 10-12 experiment record", 1, len(ers))
        tp = L.load(ers[0])["template"]
        sc = (tp.get("Stop Conditions") or {}).get("stop") or {}
        ac = tp.get("Actual") or {}
        C.eq("Status (ST10, D1 part: BLOCKED)", "BLOCKED", tp.get("Status"))
        C.eq("Stop Conditions.stop.code", "ST10", sc.get("code"))
        C.eq("Stop Conditions.stop.status", "BLOCKED", sc.get("status"))
        C.eq("Stop Conditions.stop.step", 10, sc.get("step"))
        want_d1 = {"domains": mine, "kept_total": kept_total, "minimum": D1_TEST_MIN, "positions": [first, last]}
        self.deep("Stop Conditions.stop.d1_test", want_d1, sc.get("d1_test"), strict=True)
        self.deep("Actual.d1_test", want_d1, ac.get("d1_test"), strict=True)
        C.eq("st10 record domains == Stop Conditions.stop.d1_test.domains (as stored)", doms,
             (sc.get("d1_test") or {}).get("domains"))
        C.eq("st10 record domains == Actual.d1_test.domains (as stored)", doms, (ac.get("d1_test") or {}).get("domains"))
        C.eq("Actual.stopped = Stop Conditions.stop.message", sc.get("message"), ac.get("stopped"))
        C.eq("the stop message ends with the st10 record's reason", True,
             isinstance(sc.get("message"), str) and isinstance(reason, str) and sc["message"].endswith(reason))
        C.eq("Actual.test_begun", False, ac.get("test_begun"))
        C.eq("Actual.test_files_present", [], ac.get("test_files_present"))
        C.eq("Actual.records_written (the st10 record named)", [ST10_REL], ac.get("records_written"))
        C.eq("Next (single) names ST10 at step 10", True, "ST10" in str(tp.get("Next (single)")))
        C.eq("no 64-hex string in Stop Conditions and Actual", [],
             HEX64.findall(json.dumps([tp.get("Stop Conditions"), ac])))
        C.start("E2-I7 (a) st10 record = the stop file in <work> (supplementary; outside the clone)")
        sfs = sorted(glob.glob(os.path.join(DRILL_WORK, self.name, "test_generate_stop_*.json")))
        C.eq("one stop file in <work>", 1, len(sfs))
        if sfs:
            sf = L.load(sfs[0])
            print("  stop file", sfs[0])
            C.eq("stop file code", "ST10", sf.get("code"))
            C.eq("stop file status", "BLOCKED", sf.get("status"))
            C.eq("stop file message = experiment record stop message", sc.get("message"), sf.get("message"))
            self.deep("stop file d1_test", want_d1, sf.get("d1_test"), strict=True)
            C.eq("stop file d1_test == Stop Conditions.stop.d1_test (as stored)", sc.get("d1_test"), sf.get("d1_test"))
        C.start("E2-I7 (a) st10 record: one commit of its own, pushed")
        commits = L.git(self.repo, "log", "--format=%H", "--", ST10_REL).decode().split()
        C.eq("commits touching %s" % ST10_REL, 1, len(commits))
        if commits:
            c = commits[0]
            names = L.git(self.repo, "show", "--name-status", "--format=", c).decode().strip().split("\n")
            C.eq("that commit adds only the st10 record", ["A\t" + ST10_REL], names)
            msg = L.git(self.repo, "log", "-1", "--format=%s", c).decode().strip()
            print("  st10 commit %s: %s" % (c, msg))
            C.eq("the st10 blob at its commit == at HEAD (unchanged since)",
                 L.git(self.repo, "rev-parse", "%s:%s" % (c, ST10_REL)).decode().strip(),
                 L.git(self.repo, "rev-parse", "HEAD:%s" % ST10_REL).decode().strip())
            pushed = subprocess.run(["git", "-C", self.repo, "merge-base", "--is-ancestor", c,
                                     "refs/remotes/origin/metrix-e2"]).returncode == 0
            C.eq("the st10 commit is on the pushed branch (bundle = the remote's metrix-e2)", True, pushed)
            parent = L.git(self.repo, "rev-parse", c + "^").decode().strip()
            ptree = L.git(self.repo, "ls-tree", "-r", "--name-only", parent).decode().split("\n")
            C.eq("before it: the steps 1-9 experiment record and the selection freeze record are committed", True,
                 any(x.startswith("metrix/e2/results/experiment_record_steps1-9_") for x in ptree)
                 and "metrix/e2/results/selection_freeze_record.json" in ptree)
            C.eq("before it: no steps 10-12 experiment record", False,
                 any(x.startswith("metrix/e2/results/experiment_record_steps10-12_") for x in ptree))
            after = L.git(self.repo, "rev-list", "--reverse", "%s..HEAD" % c).decode().split()
            later = [L.git(self.repo, "show", "--name-status", "--format=", x).decode().strip() for x in after]
            C.eq("after it: only the steps 10-12 experiment record, one commit",
                 [["A\tmetrix/e2/results/" + os.path.basename(ers[0])]], [x.split("\n") for x in later])
            C.eq("HEAD = refs/remotes/origin/metrix-e2", L.git(self.repo, "rev-parse", "HEAD").decode().strip(),
                 L.git(self.repo, "rev-parse", "refs/remotes/origin/metrix-e2").decode().strip())
        C.start("E2-I7 (a): step 11 not executed")
        for rel in ("results/test_evaluation_marker.json", "results/test_evaluation_result.json",
                    "results/test_details", "audit/st10_test_counts.json"):
            C.eq("%s absent" % rel, False, self.has(rel))
        if not self.has("approvals"):
            self.notes.append("st10_d1: no approvals/ directory in the clone: the drill's step 10 is a direct call of "
                              "the D1 TEST exclusion with made-up rows (make_drill_inputs.st10_d1), not the generator "
                              "after a pushed test_generation approval; approvals are not in reported_values (not "
                              "counted)")

    def rag_test_sum(self, u):
        sc = L.fact_scores(u["qa"])
        return {"acq1": L.acc(sc, self.b1), "acq2": L.acc(sc, self.b2),
                "acc_unread": L.acc(sc, [f for f in sc if L.fact_info(f)["exposure"] == "unread"])}

    # ------------------------------------------------------------------------------------------ others
    def trial_and_records(self):
        C = self.C
        print("\n== %s: A2g. GPU trial (E1, decision), experiment records (protocol constants, status)" % self.name)
        C.start("GPU trial")
        t = self.rec("gpu_trial/trial_record.json")
        e1 = t["equality"]["E1"]
        C.eq("E1 holds = (with checks == without checks)", e1["with_checks"] == e1["without_checks"], e1["holds"])
        C.eq("trial E2 entries hold", True, all(x["saved"] == x["reloaded"] and x["holds"] for x in t["equality"]["E2"]))
        C.eq("trial decision PASS iff no problem", "PASS" if not t["decision"]["problems"] else "FAIL",
             t["decision"]["result"])
        C.eq("trial seed = TRIAL_SEED", self.rec("DATA_MANIFEST.json")["seeds"]["TRIAL_SEED"], t["seed"])
        C.eq("trial gpu_hours_cap", 0.5, t["decision"]["gpu_hours_cap"])
        if "rag_dev" in t:
            q = t["rag_dev"].get("questions")
            tsc = L.fact_scores(q) if isinstance(q, list) and q and "scores" in q[0] else None
            if tsc is not None:
                self.deep("trial rag_dev.summary (with missing) from its questions", self.rag_summary(tsc, self.evaluated_set()),
                          t["rag_dev"]["summary"], strict=True)
            else:
                # the trial record keeps only the question count, not per-question scores: the accuracies cannot be
                # recomputed from it; checked: keys, facts + missing = the evaluated set, the question count
                self.notes.append("trial rag_dev: per-question scores not in the record (questions = count); "
                                  "checked keys, facts + missing = evaluated lists, question count")
                ev = self.evaluated_set()
                ts = t["rag_dev"]["summary"]
                C.eq("trial rag_dev.summary keys", ["acc_unread", "acq1", "acq2", "facts", "missing"], sorted(ts))
                tm = ts.get("missing") or {}
                for k in ("batch1", "batch2", "unread"):
                    C.eq("trial rag_dev facts.%s + missing.%s = evaluated %s" % (k, k, k), len(ev[k]),
                         ts["facts"][k] + tm[k] if k in tm else None)
                    C.eq("trial rag_dev missing.%s (every evaluated fact scored)" % k, 0, tm.get(k))
                C.eq("trial rag_dev questions = RAG DEV record questions (same evaluated set)",
                     len(self.rec("results/rag_dev_record.json")["units"]["qa"]), q)
        C.start("experiment records: protocol constants")
        pf = self.arm["metrics"]["primary_family"]
        dmg = self.rec("DAMAGE_MANIFEST.json")
        for x in sorted(glob.glob(self.path("results/experiment_record_*.json"))):
            tp = L.load(x)["template"]
            nm = os.path.basename(x)
            acc_ = tp["Acceptance (quantified)"]
            C.eq("%s Acceptance ci_primary (98.75%%: 0.625, 99.375)" % nm, [0.625, 99.375], acc_["metrics"]["ci_primary"])
            C.eq("%s Acceptance m_r" % nm, F(pf["m_R"]), acc_["metrics"]["m_r"])
            C.eq("%s Acceptance match_tol" % nm, Fraction(1, 20), acc_["metrics"]["match_tol"])
            C.eq("%s Acceptance forgetting_min" % nm, Fraction(1, 10), acc_["metrics"]["forgetting_min"])
            C.eq("%s Acceptance family" % nm, [[x_, "F-seq", m_, b_] for x_, m_, b_ in FAMILY], acc_["metrics"]["family"])
            C.eq("%s Acceptance tau" % nm, {"1": Fraction(1, 20), "2": Fraction(1, 10), "3": Fraction(1, 10)},
                 {k: F(v) for k, v in acc_["checks"]["tau"].items()})
            C.eq("%s Acceptance coarse / fine / threshold / stop level" % nm, (12, 3, L.HALF, L.STOP),
                 (acc_["checks"]["coarse_stage1"], acc_["checks"]["fine"], F(acc_["checks"]["fine_threshold"]),
                  F(acc_["checks"]["stop_level"])))
            C.eq("%s Acceptance T1 lower min" % nm, 0.3, acc_["metrics"]["t1_lower_min"])
            sp = tp["Statistical plan"]
            C.eq("%s Statistical plan keys" % nm, sorted(list(STAT_PLAN) + ["note"]), sorted(sp))
            C.eq("%s Statistical plan ci_primary (E2 10.2: 98.75%%, percentiles 0.625 and 99.375)" % nm,
                 STAT_PLAN["ci_primary"], sp.get("ci_primary"))
            C.eq("%s Statistical plan ci95 (E2 10.4 / v1 8: percentiles 2.5 and 97.5)" % nm, STAT_PLAN["ci95"],
                 sp.get("ci95"))
            C.eq("%s Statistical plan d2_items (E2 DAMAGE_MANIFEST d2.dev.items = d2.test.items)" % nm,
                 dmg["d2"]["dev"]["items"], sp.get("d2_items"))
            C.eq("%s DAMAGE_MANIFEST d2.test.items = 700" % nm, STAT_PLAN["d2_items"], dmg["d2"]["test"]["items"])
            C.eq("%s Statistical plan n_boot (v1 8: 10,000)" % nm, STAT_PLAN["n_boot"], sp.get("n_boot"))
            C.eq("%s Statistical plan bootstrap_seed (E2 0: BOOTSTRAP_SEED)" % nm,
                 self.rec("DATA_MANIFEST.json")["seeds"]["BOOTSTRAP_SEED"], sp.get("bootstrap_seed"))
            C.eq("%s Statistical plan strata (v1 8: natural, random)" % nm, STAT_PLAN["strata"], sp.get("strata"))
            C.eq("%s Status (smoke: NOT_TESTED; ST25 steps 1-9: NO_FORGETTING; ST10 steps 10-12: BLOCKED)" % nm,
                 "NO_FORGETTING" if (self.stop == "ST25" and "steps1-9" in nm) else
                 "BLOCKED" if (self.st10_stop and "steps10-12" in nm) else "NOT_TESTED", tp["Status"])
            print("  %s: Status %r; Statistical plan %s" % (nm, tp["Status"], json.dumps(sp)))

    # ------------------------------------------------------------------------------------------ run all
    def run(self):
        print("\n" + "=" * 110 + "\nDRILL %s (expected %s)\n" % (self.name, EXPECTED[self.name]) + "=" * 110)
        self.clone()
        self.presence()
        self.step1_preflight()
        self.n_and_rag_dev()
        self.rag_dev_units = self.rec("results/rag_dev_record.json")["units"]
        self.runs_all()
        self.statuses()
        self.dev_values()
        if self.test_done:
            self.st10_and_test()
        elif self.st10_stop:
            self.st10_stop_check()
        self.trial_and_records()
        C = self.C
        # result (v1b 14 as kept by E2 14)
        early = self.stop is not None or self.declined or self.st10_stop
        if not early and self.test_done and not self.not_run and not C.mismatches and not C.missing:
            result = "PASS"
        elif early and not C.mismatches and not C.missing and self.not_produced:
            result = "PASS_EARLY_STOP"
        else:
            result = "FAIL"
        out = {"result": result, "compared": C.compared, "mismatches": len(C.mismatches), "missing": len(C.missing),
               "clone_head": self.head, "drill": self.name, "expected": EXPECTED[self.name],
               "mismatch_list": C.mismatches, "missing_list": C.missing,
               "groups": {g: {"compared": v[0], "mismatches": v[1]} for g, v in C.groups.items()},
               "script": "metrix/e2/audit/da_ruling_r1_a_drills.py", "host": socket.gethostname()}
        if early:
            out["not_produced"] = self.not_produced
            out["not_run"] = self.not_run
            out["early_end_case"] = ("(b) the Owner did not approve TEST: approvals/02_test_declined.md" if self.declined
                                     else "(a) stop ST10 at step 10, BLOCKED (protocol 4.2, 11.2; E2-I7 (a))"
                                     if self.st10_stop else "(a) stop %s (protocol 11.2)" % self.stop)
        if self.test_done:
            out["final_status_recomputed"] = self.final_status
        out["observations"] = {"extra_draws_field_runs_recomputed (F-rep4; see mismatch_list for any difference)": self.extra_draws,
                               "rag_dev_missing": self.rag_missing_note,
                               "test_not_reached_comparisons_checked": self.test_not_reached,
                               "runs_with_cost_checked (stage3_sentences, replay only)": self.cost_items,
                               "notes": self.notes}
        with open(os.path.join(AUDIT, "da_ruling_r1_drill_%s.json" % self.name), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True, default=str)
            f.write("\n")
        print("\n-- %s summary by group:" % self.name)
        for line in C.summary_lines():
            print(line)
        print("-- %s: result %s (expected %s); compared %d, mismatches %d, missing %d, NOT_PRODUCED %d, NOT_RUN %d; "
              "clone HEAD %s" % (self.name, result, EXPECTED[self.name], C.compared, len(C.mismatches), len(C.missing),
                                 len(self.not_produced), len(self.not_run), self.head))
        return out


def main():
    print("data-auditor ruling patch r1 item A (termination-check drills: normal, st10_d1); host", socket.gethostname(), "; python",
          platform.python_version(), "; CPU only, standard library; no model weights; no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree (git write-tree on a scratch copy of the index)",
          L.staged_tree(L.REPO))
    os.makedirs(CLONES, exist_ok=True)
    res = {}
    for name in DRILLS:
        res[name] = Drill(name).run()
    print("\n" + "=" * 110)
    for name in DRILLS:
        r = res[name]
        print("DRILL %-14s result %-16s expected %-16s compared %5d mismatches %3d missing %d not_produced %d "
              "not_run %d clone_head %s" % (name, r["result"], r["expected"], r["compared"], r["mismatches"],
                                            r["missing"], len(r.get("not_produced", [])), len(r.get("not_run", [])),
                                            r["clone_head"]))
    ok = all(res[n]["result"] == EXPECTED[n] for n in DRILLS)
    print("ITEM A RESULT:", "BOTH AS EXPECTED" if ok else "NOT AS EXPECTED")


if __name__ == "__main__":
    main()
