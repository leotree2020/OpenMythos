#!/usr/bin/env python3
"""METRIX-E2 termination check (protocol 12 step 13, protocol 14; RUNBOOK_A100_E2.md section 6 item 2).

Independent data-auditor script. It does not import or call anything from metrix/e2/src or
metrix/e2/run_e2.py. Definitions come from metrix/e2/METRIX_E2_PROTOCOL.md (frozen commit
5d9cd85cc5c48da42571060f4b583b65f3584b1f), the v1b / v1 / Pilot clauses it keeps, and
RUNBOOK_A100_E2.md section 6.

Usage:
    python3 termination_check.formal.py <clone root> [--json-out <path>]

Reads only the given clone (git objects and the working tree of the clone). Reads no TEST data,
loads no model weights, uses no GPU. Does not access /root/metrix-run/.
"""
import hashlib
import json
import math
import os
import random
import subprocess
import sys
from fractions import Fraction as Fr

FROZEN = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
V1B_FROZEN = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_FROZEN = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
BOOTSTRAP_SEED = 20261130
B = 10000
TOL = 1e-12
SEEDS = [101, 202, 303]
STOP_LEVEL = Fr(4, 5)
FINE_THRESHOLD = Fr(1, 2)
TAU = {1: Fr(1, 20), 2: Fr(1, 10), 3: Fr(1, 10)}
H_SECONDS = 11.0 * 3600
LR_PEAK_F = 3e-5
DOMAINS = ["books", "c4", "fineweb", "wikitext"]
D1_SETS = {"D1-all": DOMAINS, "D1-diff": ["books", "c4", "wikitext"], "D1-same": ["fineweb"]}
FIXED_CONS = "F-cons 的终点由「Acq1 ≥ 0.80 即停」的规则决定，它的 R 高于 F-seq 不作为机制有效的证据；F-cons 的信息在 Acq2 的保持与代价。"
FIXED_RAG = "RAG 不改参数，损伤为 0，本实验不主张任何参数学习做法优于 RAG。"

ROOT = None
compared = 0
mismatches = []
missing = []
not_produced = []
not_run = []
present = []


def p(*a):
    print(*a, flush=True)


# ---------------------------------------------------------------- comparison helpers
def _eq(recomputed, recorded):
    if isinstance(recomputed, Fr):
        try:
            rv = Fr(recorded) if isinstance(recorded, str) else Fr(recorded)
        except (ValueError, TypeError):
            return False
        if isinstance(recorded, float):
            return abs(float(recomputed) - recorded) <= TOL
        return rv == recomputed
    if isinstance(recomputed, bool) or isinstance(recorded, bool):
        return type(recomputed) is type(recorded) and recomputed == recorded
    if isinstance(recomputed, float) or isinstance(recorded, float):
        if recorded is None or recomputed is None:
            return False
        if not isinstance(recorded, (int, float)) or not isinstance(recomputed, (int, float)):
            return False
        return abs(float(recomputed) - float(recorded)) <= TOL
    return recomputed == recorded


def cmp(name, recomputed, recorded):
    global compared
    compared += 1
    ok = _eq(recomputed, recorded)
    if not ok:
        mismatches.append({"item": name, "recomputed": repr(recomputed), "recorded": repr(recorded)})
        p(f"  MISMATCH {name}: recomputed={recomputed!r} recorded={recorded!r}")
    else:
        rs = repr(recomputed)
        p(f"  ok {name}: {rs if len(rs) <= 160 else rs[:160] + '...(equal)'}")
    return ok


def need(name, cond, detail=""):
    """A presence item of the report list (reported_values)."""
    if cond:
        present.append(name)
        p(f"  present  {name}")
    else:
        missing.append({"item": name, "detail": detail})
        p(f"  MISSING  {name} {detail}")
    return cond


def load(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return json.load(fh)


def exists(rel):
    return os.path.exists(os.path.join(ROOT, rel))


def git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], check=True, capture_output=True).stdout


def sha_file(rel):
    with open(os.path.join(ROOT, rel), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def canon_sha(obj):
    s = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def rng(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def pct(vals, q):
    s = sorted(vals)
    x = (len(s) - 1) * q / 100.0
    lo = math.floor(x)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (x - lo)


# ---------------------------------------------------------------- metric definitions (protocol 6.1, Pilot 5)
def correct_from_scores(scores, answer):
    a = scores[answer]
    return all(a > scores[i] for i in range(len(scores)) if i != answer)


def per_fact_scores(qa_units):
    """Score(f) = mean over the fact's questions of correct (ties wrong)."""
    by = {}
    for u in qa_units:
        by.setdefault(u["fact_id"], []).append(1 if correct_from_scores(u["scores"], u["answer_index"]) else 0)
    return {f: Fr(sum(v), len(v)) for f, v in by.items()}, {f: len(v) for f, v in by.items()}


def acc(scores, facts):
    return sum((Fr(scores[f]) if not isinstance(scores[f], Fr) else scores[f]) for f in facts) / len(facts)


def all_correct(qa_units, facts):
    by = {}
    for u in qa_units:
        by.setdefault(u["fact_id"], []).append(correct_from_scores(u["scores"], u["answer_index"]))
    return Fr(sum(1 for f in facts if all(by[f])), len(facts))


def d1_domain_means(units):
    dom = {}
    for u in units:
        dom.setdefault(u["domain"], []).append(u["nll"])
    return {d: sum(v) / len(v) for d, v in dom.items()}


def d1_deltas(x_units, n_units):
    nmap = {(u["domain"], u["doc_id"]): u["nll"] for u in n_units}
    dom = {}
    for u in x_units:
        dom.setdefault(u["domain"], []).append(u["nll"] - nmap[(u["domain"], u["doc_id"])])
    return dom


def d2_correct(units):
    return [1 if correct_from_scores(u["scores"], u["answer_index"]) else 0 for u in units]


def d2c_correct(units):
    n = len(units)
    mu = [math.fsum(u["scores"][l] for u in units) / n for l in range(4)]
    out = []
    for u in units:
        s = [u["scores"][l] - mu[l] for l in range(4)]
        a = u["answer_index"]
        out.append(1 if all(s[a] > s[l] for l in range(4) if l != a) else 0)
    return out


def boot_fact(diff, facts, purpose):
    nat = [diff[f] for f in facts if "-nat-" in f]
    rnd = [diff[f] for f in facts if "-rnd-" in f]
    r = rng(BOOTSTRAP_SEED, purpose)
    vals = []
    n = len(nat) + len(rnd)
    for _ in range(B):
        a = r.choices(nat, k=len(nat))
        b = r.choices(rnd, k=len(rnd))
        vals.append(sum(a + b) / n)
    return vals, len(nat), len(rnd)


def boot_d1(dom, domains, purpose):
    r = rng(BOOTSTRAP_SEED, purpose)
    vals = []
    for _ in range(B):
        ms = []
        for d in domains:
            s = r.choices(dom[d], k=len(dom[d]))
            ms.append(sum(s) / len(s))
        vals.append(sum(ms) / len(ms))
    return vals


def boot_items(e, purpose):
    r = rng(BOOTSTRAP_SEED, purpose)
    return [sum(r.choices(e, k=len(e))) / len(e) for _ in range(B)]


# ---------------------------------------------------------------- stage rules (protocol 6.2, 6.3)
def expected_schedule(stage_number, a0, checks_a, s_max):
    """Return the list of check steps the protocol requires given the observed a values
    (checks_a: dict q -> a). Stops at the first a >= 0.80 or at s_max."""
    steps = []
    if stage_number == 1:
        fine = a0 >= FINE_THRESHOLD
        q = 3 if fine else 12
        while q <= s_max:
            steps.append(q)
            a = checks_a.get(q)
            if a is None:
                break
            if a >= STOP_LEVEL:
                break
            if not fine and a >= FINE_THRESHOLD:
                fine = True
            q = q + 3 if fine else q + 12
    else:
        q = 3
        while q <= s_max:
            steps.append(q)
            a = checks_a.get(q)
            if a is None or a >= STOP_LEVEL:
                break
            q += 3
    return steps


def stage_outcome(stage_number, checks_a, order, s_max):
    s_star = next((q for q in order if checks_a[q] >= STOP_LEVEL), None)
    if s_star is None:
        return None, ("NEVER" if order and order[-1] == s_max else "INCOMPLETE")
    if checks_a[s_star] - STOP_LEVEL > TAU[stage_number]:
        return s_star, "OVERSHOOT"
    return s_star, "REACHED"


def stream_rows(seed, purpose_tpl, n, m, steps):
    out = []
    k = 0
    buf = []
    while len(buf) < m * steps:
        k += 1
        perm = list(range(n))
        rng(seed, purpose_tpl.replace("<k>", str(k))).shuffle(perm)
        buf.extend(perm)
    for s in range(steps):
        out.append(buf[s * m:(s + 1) * m])
    return out


# ---------------------------------------------------------------- main
def main():
    global ROOT
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        sys.exit(2)
    ROOT = os.path.abspath(args[0])
    json_out = None
    if "--json-out" in args:
        json_out = args[args.index("--json-out") + 1]

    head = git("rev-parse", "HEAD").decode().strip()
    p("METRIX-E2 termination check (formal), data-auditor, independent script")
    p(f"clone root: {ROOT}")
    p(f"clone HEAD: {head}")
    p(f"python: {sys.version.split()[0]}")
    p("")

    # ------------------------------------------------------------ part 0: clone state, frozen files
    p("== Part 0: clone state and frozen bytes (protocol 14 / v1b 14 (i); ST12 (2))")
    porcelain = git("status", "--porcelain").decode()
    cmp("clone working tree clean (git status --porcelain empty)", True, porcelain.strip() == "")
    remote = subprocess.run(["git", "-C", ROOT, "ls-remote", "origin", "refs/heads/metrix-e2"],
                            capture_output=True).stdout.decode().split()
    remote_head = remote[0] if remote else None
    p(f"  origin refs/heads/metrix-e2 = {remote_head}")
    cmp("clone HEAD == pushed origin/metrix-e2", head, remote_head)
    frozen_list = {
        "metrix/e2/METRIX_E2_PROTOCOL.md": "81d984ce40fefaf7d5e429c93030108c0df419c05bc1f540f525abc108e0726c",
        "metrix/e2/DATA_MANIFEST.json": "d549533187d5c8eaef934066c1e5cb6e18347a531b53f1660519ea8922bdc65a",
        "metrix/e2/SPLIT_MANIFEST.json": "2b50cd35d6da43faedf51ba2be41242de9da00dc4a312714daff9e12cdbb4bbc",
        "metrix/e2/DAMAGE_MANIFEST.json": "6050e654b930be5818e962842a17afa33095d06c237f9a6edad8ddefd3f28e4b",
        "metrix/e2/ARM_SPACE.json": "ca6298d7f4e7666557f50eb50192a009d4e60e295379cd547b29a0b267d7618a",
    }
    for rel, want in frozen_list.items():
        blob = hashlib.sha256(git("cat-file", "blob", f"{FROZEN}:{rel}")).hexdigest()
        cmp(f"frozen blob sha256 {rel} == PROTOCOL_FROZEN", want, blob)
        cmp(f"working-tree bytes == frozen blob {rel}", blob, sha_file(rel))
    v1b = hashlib.sha256(git("cat-file", "blob", f"{V1B_FROZEN}:metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")).hexdigest()
    cmp("v1b protocol blob sha256", "827cd6aa01a78e2c97e2a1d430d9c33b5734750b6cfceab765d8e445735f7435", v1b)
    v1 = hashlib.sha256(git("cat-file", "blob", f"{V1_FROZEN}:metrix/e1-v1/METRIX_E1V1_PROTOCOL.md")).hexdigest()
    cmp("v1 protocol blob sha256", "df710d1c7ccf3acba4b2ae25df0a0c5f8a07d3cd8d1c02f3de65eae3c40a504e", v1)
    p("")

    arm = load("metrix/e2/ARM_SPACE.json")
    rv = arm["reported_values"]
    p(f"reported_values: {len(rv)} items")
    for i, it in enumerate(rv):
        p(f"  [{i}] file={it['file']!r} field={it['field']!r}")
    p("")

    # ------------------------------------------------------------ part 1: presence
    p("== Part 1: presence of reported_values files and fields")
    # [0] GPU trial
    tr_rel = "metrix/e2/gpu_trial/trial_record.json"
    if need("rv[0] gpu_trial/trial_record.json", exists(tr_rel)):
        tr = load(tr_rel)
        for f in ("parts", "device", "equality", "decision"):
            need(f"rv[0] trial_record.json:{f}", f in tr)
        need("rv[0] trial_record.json:equality.E1", "E1" in tr.get("equality", {}))
        need("rv[0] trial_record.json:equality.Z", "Z" in tr.get("equality", {}))
    need("rv[0] gpu_trial/gpu_clock.json", exists("metrix/e2/gpu_trial/gpu_clock.json"))
    redo_rel = "metrix/e2/gpu_trial/redo_01/trial_record.json"
    if need("rv[0] gpu_trial/redo_01/trial_record.json (redo on this machine, approval 05)", exists(redo_rel)):
        rd = load(redo_rel)
        for f in ("parts", "device", "equality", "decision"):
            need(f"rv[0] redo_01/trial_record.json:{f}", f in rd)
        need("rv[0] redo_01/trial_record.json:equality.E1", "E1" in rd.get("equality", {}))
        need("rv[0] redo_01/trial_record.json:equality.Z", "Z" in rd.get("equality", {}))
    need("rv[0] gpu_trial/redo_01/gpu_clock.json", exists("metrix/e2/gpu_trial/redo_01/gpu_clock.json"))
    # [1] step1
    s1 = load("metrix/e2/results/step1_record.json")
    for f in ("files", "batches", "leakage", "d1_dev", "device"):
        need(f"rv[1] step1_record.json:{f}", f in s1)
    # [2] preflight
    pf_all = load("metrix/e2/results/preflight_record.json")
    need("rv[2] preflight_record.json:preflight", "preflight" in pf_all)
    # [3] N
    nrec = load("metrix/e2/results/n_dev_record.json")
    for f in ("summary", "units", "pn"):
        need(f"rv[3] n_dev_record.json:{f}", f in nrec)
    # [4] RAG
    rag = load("metrix/e2/results/rag_dev_record.json")
    for f in ("summary", "retrieval", "units"):
        need(f"rv[4] rag_dev_record.json:{f}", f in rag)
    # [5] runs
    runs_present = sorted(os.listdir(os.path.join(ROOT, "metrix/e2/results/runs")))
    p(f"  runs/ contains: {runs_present}")
    run_recs = {}
    for name in ("F-stage1-101", "F-stage1-202", "Z-101"):
        rel = f"metrix/e2/results/runs/{name}.json"
        if need(f"rv[5] runs/{name}.json", exists(rel)):
            run_recs[name] = load(rel)
            for f in ("start", "checks", "stop", "evaluation", "cost", "draws", "z"):
                need(f"rv[5] runs/{name}.json:{f}", f in run_recs[name])
    # [6] selection freeze
    sf = load("metrix/e2/results/selection_freeze_record.json")
    for f in ("statuses", "not_run", "equality", "early_stop", "dev_values", "test_checkpoints"):
        need(f"rv[6] selection_freeze_record.json:{f}", f in sf)
    # [9] clock and ledger
    need("rv[9] results/gpu_clock.json", exists("metrix/e2/results/gpu_clock.json"))
    need("rv[9] results/device_ledger.json", exists("metrix/e2/results/device_ledger.json"))
    # [10] this check
    p("  rv[10] metrix/e2/audit/termination_check.*: produced by this check (termination_check.formal.py/.txt/.md/.json)")
    # [11] experiment records
    er_files = sorted(f for f in os.listdir(os.path.join(ROOT, "metrix/e2/results")) if f.startswith("experiment_record_"))
    p(f"  experiment records found: {er_files}")
    er_19 = [f for f in er_files if f.startswith("experiment_record_steps1-9_")]
    er_1012 = [f for f in er_files if f.startswith("experiment_record_steps10-12_")]
    if need("rv[11] experiment_record_steps1-9_*.json (exactly one)", len(er_19) == 1, str(er_19)):
        er = load(f"metrix/e2/results/{er_19[0]}")
        need("rv[11] experiment record steps 1-9: template", "template" in er)
    p("")

    # ------------------------------------------------------------ part 2: TEST absence (scope of the TEST gate)
    p("== Part 2: TEST absence (stop ST23 before step 10; protocol 11.2 ST23, 12 step 9)")
    test_paths = ["metrix/e2/results/st10_record.json", "metrix/e2/results/test_evaluation_result.json",
                  "metrix/e2/results/test_details", "metrix/e2/audit/st10_test_counts.json",
                  "metrix/e2/audit/st10_d1_test_exclusions.json"]
    for tp in test_paths:
        cmp(f"absent in clone: {tp}", False, exists(tp))
    hist = git("log", "--all", "--name-only", "--format=").decode().splitlines()
    pat = ("st10_record", "test_evaluation_result", "test_details/", "test_qa.jsonl", "general_test.jsonl",
           "d2_test.jsonl", "TEST_MARKER", "test_marker")
    hits = sorted({h for h in hist if h.startswith("metrix/e2/") and any(x in h for x in pat)})
    p(f"  paths under metrix/e2/ in any commit of the clone matching TEST outputs: {hits}")
    cmp("no TEST output path ever committed under metrix/e2/", [], hits)
    cmp("experiment record steps 10-12 absent", [], er_1012)
    p("")

    # ------------------------------------------------------------ part 3: step 1
    p("== Part 3: step 1 record (data hashes, batches, leakage, D1 DEV, device)")
    dm = load("metrix/e2/DATA_MANIFEST.json")
    for fname, spec in dm["files"].items():
        ref = spec.get("reference_canonical_sha256")
        if ref is None:
            p(f"  {fname}: no reference hash (TEST file; not generated)")
            cmp(f"step1 files has no TEST file {fname}", False, fname in s1["files"])
            continue
        cmp(f"step1 files[{fname}].canonical_sha256 == DATA_MANIFEST reference", ref, s1["files"][fname]["canonical_sha256"])
        cmp(f"step1 content_hashes file:{fname} == reference", ref, s1["content_hashes"][f"file:{fname}"])
    v1b_dm = json.loads(git("cat-file", "blob", f"{V1B_FROZEN}:metrix/e1-v1b/DATA_MANIFEST.json"))
    v1b_dmg = json.loads(git("cat-file", "blob", f"{V1B_FROZEN}:metrix/e1-v1b/DAMAGE_MANIFEST.json"))
    ins = s1["data_generation"]["input_sha256"]
    for k, v in v1b_dm["model"]["tokenizer"]["files_sha256"].items():
        cmp(f"step1 input qwen:{k}", v, ins[f"qwen:{k}"])
    cmp("step1 input eval_sets", v1b_dmg["d1"]["source_file_sha256"], ins["eval_sets"])
    cmp("step1 input parcae_tokenizer", v1b_dmg["d1"]["decode_tokenizer_json_sha256"], ins["parcae_tokenizer"])
    cmp("step1 input d2_dev_source", v1b_dmg["d2"]["datasets"]["mmlu"]["dev_source"]["sha256"], ins["d2_dev_source"])
    cmp("step1 input d2_test_source (whole-file hash only)", v1b_dmg["d2"]["datasets"]["mmlu"]["test_source"]["sha256"], ins["d2_test_source"])
    anchor_src = v1b_dm["anchor_text"]["source"]
    cmp("step1 input anchor_parquet appears in v1b anchor_text.source", True, ins["anchor_parquet"] in anchor_src)

    spl = load("metrix/e2/SPLIT_MANIFEST.json")["batches"]
    b1 = s1["batches"]["lists"]["batch1"]
    b2 = s1["batches"]["lists"]["batch2"]
    cmp("batch1 sha256 (canonical JSON of the list) == SPLIT_MANIFEST", spl["batch1_sha256"], canon_sha(b1))
    cmp("batch2 sha256 (canonical JSON of the list) == SPLIT_MANIFEST", spl["batch2_sha256"], canon_sha(b2))
    cmp("step1 batches.batch1.sha256", canon_sha(b1), s1["batches"]["batch1"]["sha256"])
    cmp("step1 batches.batch2.sha256", canon_sha(b2), s1["batches"]["batch2"]["sha256"])
    cmp("step1 batch1 facts", 120, s1["batches"]["batch1"]["facts"])
    cmp("step1 batch2 facts", 120, s1["batches"]["batch2"]["facts"])
    if isinstance(spl.get("batch1"), list):
        cmp("SPLIT_MANIFEST batch1 list == step1 list", spl["batch1"], b1)
        cmp("SPLIT_MANIFEST batch2 list == step1 list", spl["batch2"], b2)
    cmp("batches disjoint", 0, len(set(b1) & set(b2)))
    comp = {}
    for bn, lst in (("1", b1), ("2", b2)):
        for f in lst:
            parts = f.split("-")
            comp.setdefault(bn, {}).setdefault((parts[3], parts[2]), 0)
            comp[bn][(parts[3], parts[2])] += 1
    cmp("every (stratum, relation) cell has 15 facts in each batch", True,
        all(v == 15 for bn in comp for v in comp[bn].values()) and all(len(comp[bn]) == 8 for bn in comp))
    learned = [f for f in nrec["units"]["scores"] if f.startswith("E2-L-")]
    unread = [f for f in nrec["units"]["scores"] if f.startswith("E2-U-")]
    cmp("union of batches == 240 learned facts", sorted(learned), sorted(b1 + b2))
    nat = [f for f in learned if "-nat-" in f]
    rnd = [f for f in learned if "-rnd-" in f]
    rule_b1 = [f for f in learned if f in set(nat[0::2] + rnd[0::2])]
    cmp("batch1 == rule of protocol 2.3 applied to the learned order in the records", rule_b1, b1)
    lk = s1["leakage"]
    limits = {"L1": 0, "L2": 0.25, "L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": 0, "L7": 0, "L8": 0}
    for k, lim in limits.items():
        c = lk["checks"][k]
        v = c["value"]
        within = all(x <= lim for x in v.values()) if isinstance(v, dict) else v <= lim
        cmp(f"leakage {k} value within limit {lim}", True, within)
        cmp(f"leakage {k} within_limit flag", within, c["within_limit"])
    cmp("leakage part", "dev", lk["part"])
    cmp("leakage result", "PASS", lk["result"])
    for d in DOMAINS:
        cmp(f"D1 DEV kept {d}", 100, s1["d1_dev"]["kept"][d])
    cmp("D1 DEV excluded", {}, s1["d1_dev"]["excluded"])
    cmp("D2 DEV items", 700, s1["d2_dev"]["items"])
    dev = s1["device"]
    cmp("step1 device name", "NVIDIA A100 80GB PCIe", dev["info"]["name"])
    cmp("step1 this_machine hostname", "b17f683e0421", dev["gpu_trial"]["this_machine"]["hostname"])
    cmp("step1 gpu_trial device hostname == this machine", dev["gpu_trial"]["this_machine"]["hostname"], dev["gpu_trial"]["device"]["hostname"])
    cmp("step1 gpu_trial same_machine", True, dev["gpu_trial"]["same_machine"])
    cmp("step1 gpu_trial record sha256 == redo_01/trial_record.json bytes", sha_file(redo_rel), dev["gpu_trial"]["sha256"])
    cmp("step1 gpu_trial record path", redo_rel, dev["gpu_trial"]["record"])
    p("")

    # ------------------------------------------------------------ part 4: GPU trial
    p("== Part 4: GPU trial (segment T; not evidence)")
    cmp("first trial (host 24561603b642) decision", "BLOCKED", tr["decision"]["result"])
    cmp("first trial stop", "ST20", tr["decision"]["stop"])
    cmp("redo_01 device hostname", "b17f683e0421", rd["device"]["hostname"])
    cmp("redo_01 device name", "NVIDIA A100 80GB PCIe", rd["device"]["name"])
    cmp("redo_01 decision", "PASS", rd["decision"]["result"])
    cmp("redo_01 E1 holds", True, rd["equality"]["E1"]["holds"])
    cmp("redo_01 E1 with_checks == without_checks", rd["equality"]["E1"]["with_checks"], rd["equality"]["E1"]["without_checks"])
    for i, e in enumerate(rd["equality"]["E2"]):
        cmp(f"redo_01 E2[{i}] saved == reloaded", e["saved"], e["reloaded"])
    zt = rd["equality"]["Z"]
    cmp("redo_01 Z holds", True, zt.get("holds") if isinstance(zt, dict) else None)
    rclk = load("metrix/e2/gpu_trial/redo_01/gpu_clock.json")
    tsec = sum(b - a for a, b in rclk["segments"])
    p(f"  redo_01 gpu_clock seconds = {tsec!r} (cap 0.5 h = 1800 s)")
    cmp("redo_01 gpu_clock within 0.5 h", True, tsec <= 1800.0)
    cmp("redo_01 gpu_clock open", None, rclk["open"])
    cmp("redo_01 memory: max_memory_reserved <= 4/5 total in every part", True,
        all(pt["memory"]["max_memory_reserved"] <= Fr(4, 5) * rd["device"]["total_memory"]
            for pt in rd["parts"] if pt.get("memory") and pt["memory"].get("max_memory_reserved") is not None))
    p("")

    # ------------------------------------------------------------ part 5: preflight
    p("== Part 5: preflight (ST11)")
    pf = pf_all["preflight"]
    est = pf["estimate"]
    ms = pf["measured_seconds"]
    cmp("preflight estimate.measured == measured_seconds", ms, est["measured"])
    cmp("t_chk max = max(F, A)", max(pf["t_chk"]["F"], pf["t_chk"]["A"]), pf["t_chk"]["max"])
    cmp("measured t_chk == t_chk max", pf["t_chk"]["max"], ms["t_chk"])
    want_counts = {"load": 14, "reload": 39, "save": 21, "F": 2970, "A": 990, "chk": 1299, "ev": 22,
                   "rag_dev": 1, "test": 22, "rag_test": 1, "G": 1}
    for k, v in want_counts.items():
        cmp(f"preflight count {k} (protocol 13)", v, est["counts"][k])
    kappa = 2.759685
    cmp("factor kappa (protocol 13 kappa = 2.7597, 4 d.p.)", True, abs(est["factors"]["kappa"] - 2.7597) < 5e-5)
    cmp("factor rag_test = 1.5 kappa", 1.5 * est["factors"]["kappa"], est["factors"]["rag_test"])
    cmp("factor test_ratio", 1.26, est["factors"]["test_ratio"])
    tev = ms["t_ev"]
    terms = [ms["G"], 14 * ms["t_load"], 39 * ms["t_reload"], 21 * ms["t_save"], 2970 * ms["t_F"],
             990 * ms["t_A"], 1299 * ms["t_chk"], 22 * tev, 1 * est["factors"]["kappa"] * tev,
             22 * 1.26 * tev, 1 * est["factors"]["rag_test"] * tev]
    e_hours = sum(terms) / 3600.0
    cmp("preflight estimate_hours (protocol 13 formula)", e_hours, est["estimate_hours"])
    cmp("preflight top-level estimate_hours", e_hours, pf["estimate_hours"])
    cmp("ST11 bound 0.875 x 11.0", 0.875 * 11.0, est["bound_hours"])
    cmp("ST11 exceeds", e_hours > 9.625, est["exceeds"])
    cmp("st11 text", "within bound", pf["st11"])
    mc = pf["memory_check"]
    cmp("memory bound 4/5 x total (exact 4/5 x total, as float)", float(Fr(4, 5) * mc["total_memory"]), mc["bound_bytes"])
    for mth in ("F", "A"):
        over = mc["methods"][mth]["max_memory_reserved"] > mc["bound_bytes"]
        cmp(f"memory over {mth}", over, mc["methods"][mth]["over"])
    cmp("memory over list", [], mc["over"])
    p(f"  estimate E = {e_hours!r} h (bound 9.625 h)")
    p("")

    # ------------------------------------------------------------ part 6: N
    p("== Part 6: N full DEV evaluation, TRAIN closed book, PN (segment 1 step 3)")
    nu = nrec["units"]
    nsc, nq = per_fact_scores(nu["qa"])
    cmp("N qa units", 640, len(nu["qa"]))
    cmp("N every fact has 2 DEV questions", True, all(v == 2 for v in nq.values()) and len(nq) == 320)
    bad = sum(1 for u in nu["qa"] if (correct_from_scores(u["scores"], u["answer_index"]) != u["correct"]))
    cmp("N qa: recorded correct == recomputed from the 4 candidate scores (count of disagreements)", 0, bad)
    for f in nsc:
        cmp(f"N Score {f}", nsc[f], nu["scores"][f])
    S = nrec["summary"]
    cmp("N acq1", acc(nsc, b1), S["acq1"])
    cmp("N acq2", acc(nsc, b2), S["acq2"])
    cmp("N acc_learned", acc(nsc, learned), S["acc_learned"])
    cmp("N acc_learned:natural", acc(nsc, nat), S["acc_learned:natural"])
    cmp("N acc_learned:random", acc(nsc, rnd), S["acc_learned:random"])
    cmp("N acc_unread", acc(nsc, unread), S["acc_unread"])
    cmp("N acc_unread:natural", acc(nsc, [f for f in unread if "-nat-" in f]), S["acc_unread:natural"])
    cmp("N acc_unread:random", acc(nsc, [f for f in unread if "-rnd-" in f]), S["acc_unread:random"])
    cmp("N all_correct_learned", all_correct(nu["qa"], learned), S["all_correct_learned"])
    cmp("N fpr = (1/80) sum AllCorrect over unread", all_correct(nu["qa"], unread), S["fpr"])
    cb = {u["fact_id"]: (1 if correct_from_scores(u["scores"], u["answer_index"]) else 0) for u in nu["cb"]}
    cmp("N cb units", 240, len(nu["cb"]))
    for f in learned:
        cmp(f"N CB {f}", Fr(cb[f]), nu["scores_cb"][f])
    acc_cb = Fr(sum(cb[f] for f in learned), 240)
    cmp("N acc_cb", acc_cb, S["acc_cb"])
    nd2 = d2_correct(nu["d2"])
    cmp("N d2 items", 700, len(nu["d2"]))
    cmp("N acc_d2", Fr(sum(nd2), 700), S["acc_d2"])
    ncc = d2c_correct(nu["d2"])
    cmp("N acc_c", sum(ncc) / 700, S["acc_c"])
    nlev = d1_domain_means(nu["d1"])
    cmp("N d1 windows", 400, len(nu["d1"]))
    for d in DOMAINS:
        cmp(f"N level D1-{d}", nlev[d], S["levels"][f"D1-{d}"])
    for k, ds in D1_SETS.items():
        cmp(f"N level {k}", sum(nlev[d] for d in ds) / len(ds), S["levels"][k])
    pn_vals = {"acc_learned": acc(nsc, learned), "acc_learned:natural": acc(nsc, nat),
               "acc_learned:random": acc(nsc, rnd), "acc_unread": acc(nsc, unread), "acc_cb": acc_cb}
    pn_rng = {"acc_learned": (Fr(15, 100), Fr(35, 100)), "acc_learned:natural": (Fr(1, 10), Fr(4, 10)),
              "acc_learned:random": (Fr(1, 10), Fr(4, 10)), "acc_unread": (Fr(1, 10), Fr(4, 10)),
              "acc_cb": (Fr(15, 100), Fr(35, 100))}
    allin = True
    for k, v in pn_vals.items():
        lo, hi = pn_rng[k]
        inside = lo <= v <= hi
        allin = allin and inside
        cmp(f"PN {k} value", v, nrec["pn"]["items"][k]["value"])
        cmp(f"PN {k} inside [{lo}, {hi}]", inside, nrec["pn"]["items"][k]["inside"])
        cmp(f"PN {k} range", [float(lo), float(hi)], nrec["pn"]["items"][k]["range"])
    cmp("PN holds", allin, nrec["pn"]["holds"])
    cmp("ST2", "not triggered" if allin else "triggered", nrec["st2"])
    n_state = nrec["state_sha256"]
    p(f"  N: acq1={acc(nsc, b1)} acq2={acc(nsc, b2)} unread={acc(nsc, unread)} acc_cb={acc_cb} PN holds={allin}")
    p("")

    # ------------------------------------------------------------ part 7: RAG
    p("== Part 7: RAG DEV (protocol 8)")
    ru = rag["units"]
    rsc, rq = per_fact_scores(ru["qa"])
    bad = sum(1 for u in ru["qa"] if (correct_from_scores(u["scores"], u["answer_index"]) != u["correct"]))
    cmp("RAG qa: recorded correct == recomputed (disagreements)", 0, bad)
    cmp("RAG qa units", 640, len(ru["qa"]))
    for f in rsc:
        cmp(f"RAG Score {f}", rsc[f], ru["scores"][f])
    cmp("RAG acq1", acc(rsc, b1), rag["summary"]["acq1"])
    cmp("RAG acq2", acc(rsc, b2), rag["summary"]["acq2"])
    cmp("RAG acc_unread", acc(rsc, unread), rag["summary"]["acc_unread"])
    cmp("RAG facts batch1", 120, rag["summary"]["facts"]["batch1"])
    cmp("RAG facts batch2", 120, rag["summary"]["facts"]["batch2"])
    cmp("RAG facts unread", 80, rag["summary"]["facts"]["unread"])
    for k in ("batch1", "batch2", "unread"):
        cmp(f"RAG missing {k}", 0, rag["summary"]["missing"][k])
    cmp("RAG retrieval (top level) == units.retrieval", rag["retrieval"], ru["retrieval"])
    cmp("RAG retrieval rows align with qa units (fact_id, template_id)",
        [(u["fact_id"], u["template_id"]) for u in ru["qa"]], [(u["fact_id"], u["template_id"]) for u in ru["retrieval"]])
    cmp("RAG every question: 4 distinct library indices in 0..239", True,
        all(len(q["library"]) == 4 and len(set(q["library"])) == 4 and all(0 <= i < 240 for i in q["library"])
            for q in ru["retrieval"]))
    lidx = {f: i for i, f in enumerate(learned)}
    rank1 = sum(1 for q in ru["retrieval"] if q["fact_id"] in lidx and q["library"][0] == lidx[q["fact_id"]])
    p("  (assumption for the next item: train_F row i is the i-th learned fact in facts.jsonl order; protocol 8 authoring: 480 of 480 rank 1)")
    cmp("RAG learned questions whose own training sentence ranks 1", 480, rank1)
    cmp("RAG state_sha256 == N state_sha256", n_state, rag["state_sha256"])
    p(f"  RAG: acq1={acc(rsc, b1)} acq2={acc(rsc, b2)} unread={acc(rsc, unread)}")
    p("")

    # ------------------------------------------------------------ part 8: runs
    p("== Part 8: run records (segment 2): checks, schedule, s*, status, stream, evaluation")
    run_status = {}
    last_check_scores = {}
    for name in ("F-stage1-101", "F-stage1-202"):
        r = run_recs[name]
        seed = int(name.split("-")[-1])
        p(f"  -- {name}")
        cmp(f"{name} seed", seed, r["seed"])
        cmp(f"{name} stage", "F-stage1", r["stage"])
        cmp(f"{name} s_max", 180, r["s_max"])
        cmp(f"{name} learning_rate", LR_PEAK_F, r["learning_rate"])
        cmp(f"{name} weight_decay", 0.0, r["weight_decay"])
        cmp(f"{name} start.from", "N", r["start"]["from"])
        cmp(f"{name} start.state_sha256 == N state_sha256", n_state, r["start"]["state_sha256"])
        a0 = acc(nsc, b1)
        cmp(f"{name} start.a0 == Acq1(N) (protocol 6.2)", a0, r["start"]["a0"])
        checks = r["checks"]
        ca = {}
        for c in checks:
            sc = c["scores"]
            cmp(f"{name} check q={c['step']} has 240 learned Scores", sorted(learned), sorted(sc))
            a1 = acc(sc, b1)
            a2 = acc(sc, b2)
            cmp(f"{name} check q={c['step']} Acq1", a1, c["acq1"])
            cmp(f"{name} check q={c['step']} Acq2", a2, c["acq2"])
            ca[c["step"]] = a1
        order = [c["step"] for c in checks]
        exp_order = expected_schedule(1, a0, ca, 180)
        cmp(f"{name} check steps follow protocol 6.2 (stage 1: 12-step coarse until a >= 1/2, then every 3)", exp_order, order)
        q0 = next((q for q in order if ca[q] >= FINE_THRESHOLD), None)
        cmp(f"{name} q0", q0, r["stop"]["q0"])
        s_star, outcome = stage_outcome(1, ca, order, 180)
        status = "REACHED" if outcome == "REACHED" else "NOT_REACHED"
        reason = None if outcome == "REACHED" else outcome
        p(f"    a0={a0} checks={[(q, str(ca[q])) for q in order]} s*={s_star} a(s*)={ca.get(s_star)} -> {outcome}")
        cmp(f"{name} s*", s_star, r["stop"]["s_star"])
        cmp(f"{name} a(s*)", ca[s_star], r["stop"]["a_s_star"])
        cmp(f"{name} outcome", outcome, r["stop"]["outcome"])
        cmp(f"{name} status", status, r["stop"]["status"])
        cmp(f"{name} reason", reason, r["stop"]["reason"])
        cmp(f"{name} stop_step", s_star, r["stop"]["stop_step"])
        cmp(f"{name} steps_run", s_star, r["stop"]["steps_run"])
        cmp(f"{name} tau_os", TAU[1], r["stop"]["tau_os"])
        cmp(f"{name} stop_level", STOP_LEVEL, r["stop"]["stop_level"])
        run_status[name] = (status, outcome, s_star)
        # stream and learning-rate schedule (protocol 5.1, 5.3)
        rows = stream_rows(seed, "e2:stage1:order:<k>", 120, 8, s_star)
        cmp(f"{name} log has one entry per step", list(range(1, s_star + 1)), [l["step"] for l in r["log"]])
        cmp(f"{name} rows of every step == stream e2:stage1:order:<k> (batch 1, 8 per step)",
            [[["batch1", i] for i in rr] for rr in rows], [l["rows"] for l in r["log"]])
        lr_bad = sum(1 for l in r["log"] if abs(l["lr"] - (LR_PEAK_F * l["step"] / 30 if l["step"] <= 30 else LR_PEAK_F)) > 1e-18)
        cmp(f"{name} lr(s) = peak * s/30 (s <= 30), peak after (count of steps off)", 0, lr_bad)
        # cost
        cmp(f"{name} cost.steps", s_star, r["cost"]["steps"])
        cmp(f"{name} cost.sentences = 8 x steps", 8 * s_star, r["cost"]["sentences"])
        cmp(f"{name} cost.stage1_sentences", 8 * s_star, r["cost"]["stage1_sentences"])
        # checkpoint (saved at s* for REACHED and OVERSHOOT, protocol 6.3 items 1, 3)
        cmp(f"{name} one checkpoint", 1, len(r["checkpoints"]))
        cmp(f"{name} checkpoint step == s*", s_star, r["checkpoints"][0]["step"])
        cmp(f"{name} end.state_sha256 == checkpoint state_sha256", r["checkpoints"][0]["state_sha256"], r["end"]["state_sha256"])
        cmp(f"{name} end.step", s_star, r["end"]["step"])
        cmp(f"{name} device", "NVIDIA A100 80GB PCIe", r["device_name"])
        # full evaluation at s* (protocol 6.3 items 1, 3)
        ev = r["evaluation"]
        u = ev["units"]
        xsc, xq = per_fact_scores(u["qa"])
        bad = sum(1 for q in u["qa"] if (correct_from_scores(q["scores"], q["answer_index"]) != q["correct"]))
        cmp(f"{name} eval qa: recorded correct == recomputed (disagreements)", 0, bad)
        cmp(f"{name} eval qa units", 640, len(u["qa"]))
        nbad = sum(0 if Fr(u["scores"][f]) == xsc[f] else 1 for f in xsc)
        cmp(f"{name} eval per-fact Scores == recomputed from qa (disagreements of 320)", 0, nbad)
        cmp(f"{name} eval Score facts", 320, len(u["scores"]))
        lastc = checks[-1]
        last_check_scores[name] = lastc["scores"]
        cmp(f"{name} evaluation.step == s*", s_star, ev["step"])
        cmp(f"{name} evaluation.check_values.acq1 == check at s*", Fr(lastc["acq1"]), ev["check_values"]["acq1"])
        cmp(f"{name} evaluation.check_values.acq2 == check at s*", Fr(lastc["acq2"]), ev["check_values"]["acq2"])
        sm = ev["summary"]
        ea1, ea2, eun = acc(xsc, b1), acc(xsc, b2), acc(xsc, unread)
        cmp(f"{name} eval acq1", ea1, sm["acq1"])
        cmp(f"{name} eval acq2", ea2, sm["acq2"])
        cmp(f"{name} eval acc_unread", eun, sm["acc_unread"])
        cmp(f"{name} full - check acq1 (report only)", ea1 - Fr(lastc["acq1"]), ev["full_minus_check_report_only"]["acq1"])
        cmp(f"{name} full - check acq2 (report only)", ea2 - Fr(lastc["acq2"]), ev["full_minus_check_report_only"]["acq2"])
        xd2 = d2_correct(u["d2"])
        cmp(f"{name} acc_d2", Fr(sum(xd2), 700), sm["acc_d2"])
        cmp(f"{name} D2.acc_d2", sum(xd2) / 700, sm["damage"]["D2"]["acc_d2"])
        cmp(f"{name} D2.damage = Acc_D2(N) - Acc_D2", sum(nd2) / 700 - sum(xd2) / 700, sm["damage"]["D2"]["damage"])
        xcc = d2c_correct(u["d2"])
        cmp(f"{name} acc_c", sum(xcc) / 700, sm["acc_c"])
        cmp(f"{name} d2c = Acc_c(N) - Acc_c", sum(ncc) / 700 - sum(xcc) / 700, sm["d2c"])
        cmp(f"{name} d1 windows (same order as N)", [(w["domain"], w["doc_id"]) for w in nu["d1"]],
            [(w["domain"], w["doc_id"]) for w in u["d1"]])
        dom = d1_deltas(u["d1"], nu["d1"])
        dmean = {d: sum(v) / len(v) for d, v in dom.items()}
        for d in DOMAINS:
            cmp(f"{name} D1-{d} dnll", dmean[d], sm["damage"][f"D1-{d}"]["dnll"])
            cmp(f"{name} D1-{d} ppl %", 100 * (math.exp(dmean[d]) - 1), sm["damage"][f"D1-{d}"]["ppl_degradation_pct"])
        for k, ds in D1_SETS.items():
            v = sum(dmean[d] for d in ds) / len(ds)
            cmp(f"{name} {k} dnll", v, sm["damage"][k]["dnll"])
            cmp(f"{name} {k} ppl %", 100 * (math.exp(v) - 1), sm["damage"][k]["ppl_degradation_pct"])
        run_recs[name]["_x"] = {"sc": xsc, "d2": xd2, "cc": xcc, "dom": dom}
    # Z-101
    z = run_recs["Z-101"]
    p("  -- Z-101")
    ref = run_recs["F-stage1-101"]
    cmp("Z-101 learning_rate", 0.0, z["learning_rate"])
    cmp("Z-101 fixed checks (protocol 8: 12, 24, 30)", [12, 24, 30], [c["step"] for c in z["checks"]])
    cmp("Z-101 steps", 30, z["cost"]["steps"])
    cmp("Z-101 start.state_sha256 == F-stage1-101 end (E3)", ref["end"]["state_sha256"], z["start"]["state_sha256"])
    cmp("Z-101 start E2 saved == reloaded", z["start"]["equality"]["E2"]["saved"], z["start"]["equality"]["E2"]["reloaded"])
    cmp("Z-101 start E2 saved == F-stage1-101 checkpoint", ref["checkpoints"][0]["state_sha256"], z["start"]["equality"]["E2"]["saved"])
    zrows = stream_rows(101, "e2:stage2:order:<k>", 120, 8, 30)
    cmp("Z-101 rows of every step == stream e2:stage2:order:<k> (batch 2, 8 per step)",
        [[["batch2", i] for i in rr] for rr in zrows], [l["rows"] for l in z["log"]])
    cmp("Z-101 lr == 0 at every step", True, all(l["lr"] == 0.0 for l in z["log"]))
    refsc = last_check_scores["F-stage1-101"]
    ref_a1 = acc(refsc, b1)
    ref_a2 = acc(refsc, b2)
    zii = []
    for c in z["checks"]:
        q = c["step"]
        cmp(f"Z-101 q={q} Acq1 from Scores", acc(c["scores"], b1), c["acq1"])
        cmp(f"Z-101 q={q} Acq2 from Scores", acc(c["scores"], b2), c["acq2"])
        cmp(f"Z-101 q={q} Acq1 == F-stage1-101 end check", ref_a1, c["acq1"])
        cmp(f"Z-101 q={q} Acq2 == F-stage1-101 end check", ref_a2, c["acq2"])
        sb = sum(1 for f in learned if Fr(c["scores"][f]) != Fr(refsc[f]))
        cmp(f"Z-101 q={q} per-fact Scores == F-stage1-101 end check (disagreements of 240)", 0, sb)
        pq = c["z_compare"]["per_question"]
        cmp(f"Z-101 q={q} per-question comparisons", 480, len(pq))
        cmp(f"Z-101 q={q} per-question set == 480 learned DEV questions",
            sorted((u_["fact_id"], u_["template_id"]) for u_ in ref["evaluation"]["units"]["qa"] if u_["fact_id"] in lidx),
            sorted((x["fact_id"], x["template_id"]) for x in pq))
        uneq = sum(1 for x in pq if not x["equal"])
        cmp(f"Z-101 q={q} z_compare.unequal == count of per-question unequal", uneq, c["z_compare"]["unequal"])
        cmp(f"Z-101 q={q} z_compare.questions", 480, c["z_compare"]["questions"])
        cmp(f"Z-101 q={q} unequal == 0 (condition ii)", 0, uneq)
        zii.append({"step": q, "unequal": uneq, "questions": 480, "max_abs_diff": c["z_compare"]["max_abs_diff"]})
    cmp("Z-101 z.ii == per-check comparisons", zii, z["z"]["ii"])
    cmp("Z-101 z.i.holds", True, z["z"]["i"]["holds"])
    cmp("Z-101 z.i.unequal", [], z["z"]["i"]["unequal"])
    zholds = z["z"]["i"]["holds"] and all(x["unequal"] == 0 for x in zii)
    cmp("Z-101 z.holds == (i) and (ii)", zholds, z["z"]["holds"])
    cmp("Z-101 reference check", {"run": "F-stage1-101", "step": run_status["F-stage1-101"][2]}, z["z"]["reference_check"])
    cmp("Z-101 checkpoints (none, protocol 8)", [], z["checkpoints"])
    cmp("Z-101 evaluation (none, protocol 8)", None, z["evaluation"])
    p(f"  Z-101: (i) holds={z['z']['i']['holds']} (ii) unequal={[x['unequal'] for x in zii]} -> ST24 not triggered = {zholds}")
    p("")

    # ------------------------------------------------------------ part 9: stop, statuses, NOT_RUN
    p("== Part 9: ST23, statuses, comparability, NOT_RUN (protocol 6.3, 11.2, 11.3)")
    st101, st202 = run_status["F-stage1-101"], run_status["F-stage1-202"]
    st23 = st202[0] != "REACHED"
    cmp("ST23 triggered (F stage 1 seed 202 not REACHED)", True, st23)
    cmp("ST23 not triggered at seed 101", "REACHED", st101[0])
    es = sf["early_stop"]
    cmp("early_stop.stop", "ST23", es["stop"])
    cmp("early_stop.trigger", {"reason": st202[1], "run": "F-stage1-202", "seed": 202, "stage": "F-stage1"}, es["trigger"])
    cmp("early_stop.final", "NOT_REACHED", es["final"])
    cmp("early_stop.final_status", "NOT_REACHED", es["final_status"])
    cmp("early_stop.arm_early_end", [], es["arm_early_end"])
    trig = {"reason": "OVERSHOOT", "run": "F-stage1-202", "seed": 202, "stage": "F-stage1", "stop": "ST23"}
    exp_nr = [("F-stage1", "F-stage1-303", 303, "F-stage1", "2"), ("Z", "Z-202", 202, "Z", "2"), ("Z", "Z-303", 303, "Z", "2")]
    for armn, seg in (("F-seq", "3"), ("F-rep4", "4"), ("F-rep1", "5"), ("F-cons", "6")):
        stg = f"{armn}.stage3" if armn == "F-cons" else f"{armn}.stage2"
        for s in SEEDS:
            exp_nr.append((armn, f"{armn}-{s}", s, stg, seg))
    for s in SEEDS:
        exp_nr.append(("A-stage1", f"A-stage1-{s}", s, "A-stage1", "7"))
        exp_nr.append(("A-seq", f"A-seq-{s}", s, "A-seq.stage2", "7"))
    rec_nr = {x["run"]: x for x in sf["not_run"]}
    cmp("not_run: set of runs", sorted(x[1] for x in exp_nr), sorted(rec_nr))
    for armn, run, s, stg, seg in exp_nr:
        x = rec_nr.get(run, {})
        cmp(f"not_run {run}", {"arm": armn, "seed": s, "stage": stg, "segment": seg, "status": "NOT_RUN", "stop": "ST23", "trigger": trig},
            {k: x.get(k) for k in ("arm", "seed", "stage", "segment", "status", "stop", "trigger")})
        not_run.append({"run": run, "arm": armn, "seed": s, "stage": stg, "segment": seg,
                        "reason": "ST23: F stage 1 seed 202 NOT_REACHED (OVERSHOOT: a(s*) = 209/240 at s* = 69; 209/240 - 4/5 = 17/240 > tau_OS = 1/20 = 12/240); "
                                  "protocol 11.2 ST23: the remaining seeds of F and segments 3-7 are not run"})
    cmp("experiment record Actual.not_run == not_run runs", sorted(x[1] for x in exp_nr), sorted(er["template"]["Actual"]["not_run"]))
    stt = sf["statuses"]
    cmp("statuses F-stage1 101", "REACHED", stt["F-stage1"]["seeds"]["101"]["status"])
    cmp("statuses F-stage1 202", {"reason": "OVERSHOOT", "run": "F-stage1-202", "stage": "F-stage1", "status": "NOT_REACHED"}, stt["F-stage1"]["seeds"]["202"])
    cmp("statuses F-stage1 303", "NOT_RUN", stt["F-stage1"]["seeds"]["303"]["status"])
    for armn in ("F-seq", "F-rep4", "F-rep1", "F-cons"):
        cmp(f"statuses {armn} 101 (stage-2/3 not run)", "NOT_RUN", stt[armn]["seeds"]["101"]["status"])
        cmp(f"statuses {armn} 202 (shared F stage 1 OVERSHOOT)", "NOT_REACHED", stt[armn]["seeds"]["202"]["status"])
        cmp(f"statuses {armn} 202 reason", "OVERSHOOT", stt[armn]["seeds"]["202"]["reason"])
        cmp(f"statuses {armn} 303", "NOT_RUN", stt[armn]["seeds"]["303"]["status"])
    for armn in ("A-stage1", "A-seq"):
        for s in SEEDS:
            cmp(f"statuses {armn} {s}", "NOT_RUN", stt[armn]["seeds"][str(s)]["status"])
    for armn in ("F-stage1", "F-seq", "F-rep4", "F-rep1", "F-cons", "A-stage1", "A-seq"):
        cmp(f"comparable {armn} (needs 3 REACHED seeds)", False, stt[armn]["comparable"])
        cmp(f"experiment record comparable {armn}", False, er["template"]["Actual"]["comparable"][armn])
    cmp("statuses Z 101", {"holds": zholds, "status": "DONE"}, stt["Z"]["seeds"]["101"])
    cmp("statuses Z 202", "NOT_RUN", stt["Z"]["seeds"]["202"]["status"])
    cmp("statuses Z 303", "NOT_RUN", stt["Z"]["seeds"]["303"]["status"])
    # runs block of the freeze record
    for name in ("F-stage1-101", "F-stage1-202", "Z-101"):
        rr = sf["runs"][name]
        cmp(f"freeze runs[{name}].record_sha256 == file bytes", sha_file(f"metrix/e2/results/runs/{name}.json"), rr["record_sha256"])
        if name != "Z-101":
            st = run_status[name]
            cmp(f"freeze runs[{name}].status", st[0], rr["status"])
            cmp(f"freeze runs[{name}].outcome", st[1], rr["outcome"])
            cmp(f"freeze runs[{name}].steps", st[2], rr["steps"])
            cmp(f"freeze runs[{name}].end", run_recs[name]["end"], rr["end"])
            lc = run_recs[name]["checks"][-1]
            cmp(f"freeze runs[{name}].end_check", {"acq1": lc["acq1"], "acq2": lc["acq2"], "step": lc["step"]}, rr["end_check"])
        else:
            cmp("freeze runs[Z-101].steps", 30, rr["steps"])
    cmp("freeze n_state_sha256 == N record", n_state, sf["n_state_sha256"])
    cmp("freeze frozen_commit", FROZEN, sf["frozen_commit"])
    cmp("freeze mode", "formal", sf["mode"])
    # equality E2, E3
    eq = sf["equality"]
    for i, e in enumerate(eq["during_run"]):
        if e["check"] == "E2":
            cmp(f"equality during_run[{i}] E2 saved == reloaded", e["saved"], e["reloaded"])
            cmp(f"equality during_run[{i}] E2 saved == F-stage1-101 checkpoint", ref["checkpoints"][0]["state_sha256"], e["saved"])
            cmp(f"equality during_run[{i}] holds", e["saved"] == e["reloaded"], e["holds"])
        else:
            cmp(f"equality during_run[{i}] E3 start == expected", e["expected"], e["start"])
            cmp(f"equality during_run[{i}] E3 expected == F-stage1-101 end", ref["end"]["state_sha256"], e["expected"])
            cmp(f"equality during_run[{i}] holds", e["start"] == e["expected"], e["holds"])
    for i, e in enumerate(eq["segment8"]):
        cmp(f"equality segment8[{i}] E3 start == Z-101 record start", z["start"]["state_sha256"], e["start"])
        cmp(f"equality segment8[{i}] E3 expected == F-stage1-101 record end", ref["end"]["state_sha256"], e["expected"])
        cmp(f"equality segment8[{i}] holds", True, e["holds"])
    cmp("equality problems", [], eq["problems"])
    # test list
    cmp("TEST list empty (ST23; protocol 12 step 9)", [], sf["test_checkpoints"])
    cmp("experiment record Actual.test_checkpoints", 0, er["template"]["Actual"]["test_checkpoints"])
    cmp("experiment record Status", "NOT_REACHED", er["template"]["Status"])
    cmp("experiment record stop code", "ST23", er["template"]["Stop Conditions"]["stop"]["code"])
    cmp("experiment record stop status", "NOT_REACHED", er["template"]["Stop Conditions"]["stop"]["status"])
    cmp("experiment record stop step", 4, er["template"]["Stop Conditions"]["stop"]["step"])
    cmp("experiment record negative control == Z-101 z", z["z"], er["template"]["Negative control result"]["Z-101"])
    cmp("experiment record runs_completed", ["F-stage1-101", "F-stage1-202", "Z-101"], sorted(er["template"]["Actual"]["runs_completed"]))
    for rw in er["template"]["Actual"]["records_written"]:
        cmp(f"experiment record records_written exists: {rw}", True, exists(rw))
    for name in ("F-stage1-101", "F-stage1-202", "Z-101"):
        cmp(f"experiment record compute runs[{name}] == run cost", run_recs[name]["cost"],
            er["template"]["Compute accounting (tokens / steps / FLOPs / wall-clock)"]["runs"][name])
    # final status (protocol 11.3 item 2)
    final = "NOT_REACHED" if st23 else None
    cmp("final status (ST23 -> NOT_REACHED)", final, es["final_status"])
    p(f"  ST23 triggered={st23}; final status {final}; NOT_RUN entries {len(exp_nr)}")
    p("")

    # ------------------------------------------------------------ part 10: DEV quantities of the freeze record
    p("== Part 10: DEV report quantities (selection_freeze_record.dev_values; protocol 10, all secondary)")
    dv = sf["dev_values"]
    cmp("dev_values.split", "DEV", dv["split"])
    cmp("dev_values N acq1", acc(nsc, b1), dv["values"]["N"]["acq1"])
    cmp("dev_values N acq2", acc(nsc, b2), dv["values"]["N"]["acq2"])
    cmp("dev_values N acc_unread", acc(nsc, unread), dv["values"]["N"]["acc_unread"])
    cmp("dev_values RAG acq1", acc(rsc, b1), dv["values"]["RAG"]["acq1"])
    cmp("dev_values RAG acq2", acc(rsc, b2), dv["values"]["RAG"]["acq2"])
    cmp("dev_values RAG acc_unread", acc(rsc, unread), dv["values"]["RAG"]["acc_unread"])
    cmp("freeze rag.summary == rag record summary", rag["summary"], sf["rag"]["summary"])
    for s in (101, 202):
        x = run_recs[f"F-stage1-{s}"]["_x"]
        vv = dv["values"]["F-stage1"]["seeds"][str(s)]
        cmp(f"dev_values F-stage1 {s} acq1", acc(x["sc"], b1), vv["acq1"])
        cmp(f"dev_values F-stage1 {s} acq2", acc(x["sc"], b2), vv["acq2"])
        cmp(f"dev_values F-stage1 {s} acc_unread", acc(x["sc"], unread), vv["acc_unread"])
    cmp("dev_values F-stage1 seeds (303 NOT_RUN has no value)", ["101", "202"], sorted(dv["values"]["F-stage1"]["seeds"]))
    cmp("dev_values F-stage1 avg (needs 3 seeds)", None, dv["values"]["F-stage1"]["avg"])
    cmp("dev_values F-stage1 comparable", False, dv["values"]["F-stage1"]["comparable"])
    for armn in ("F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"):
        vv = dv["values"][armn]
        cmp(f"dev_values {armn} status", "NOT_REACHED", vv["status"])
        cmp(f"dev_values {armn} seeds (no values; NOT_RUN)", {}, vv["seeds"])
        cmp(f"dev_values {armn} R_avg", None, vv["R_avg"])
        cmp(f"dev_values {armn} rho_avg", None, vv["rho_avg"])
    cmp("dev_values A-stage1 status", "NOT_PRODUCED", dv["values"]["A-stage1"]["status"])
    fam = [("F-rep4", "R", 1), ("F-rep1", "R", 1), ("A-seq", "R", 1), ("F-cons", "Acq2", 2)]
    for (xa, met, bt), c in zip(fam, dv["comparisons"]):
        cmp(f"comparison {xa}-F-seq identity", {"X": xa, "Y": "F-seq", "metric": met, "batch": bt, "units": 120},
            {k: c[k] for k in ("X", "Y", "metric", "batch", "units")})
        cmp(f"comparison {xa}-F-seq status (one side not comparable)", "NOT_REACHED", c["status"])
        cmp(f"comparison {xa}-F-seq word", None, c["word"])
    cmp("comparisons count", 4, len(dv["comparisons"]))
    for xa in ("F-rep4", "F-rep1", "A-seq"):
        cmp(f"matching {xa}", "NOT_REACHED", dv["matching"][xa]["status"])
    cmp("f_cons_r status", "NOT_REACHED", dv["f_cons_r"]["status"])
    cmp("f_cons_r fixed sentence (protocol 10.2, verbatim)", FIXED_CONS, dv["f_cons_r"]["sentence"])
    cmp("rag_comparison fixed sentence (protocol 10.8, verbatim)", FIXED_RAG, dv["rag_comparison"]["sentence"])
    for armn in ("F-seq", "F-rep4", "F-rep1", "F-cons", "A-seq"):
        cmp(f"rag_comparison {armn}", "NOT_REACHED", dv["rag_comparison"]["arms"][armn]["status"])
        cmp(f"secondary vs_N {armn}", "NOT_REACHED", dv["secondary"]["vs_N"][armn]["status"])
        cmp(f"secondary vs_F-seq {armn}", "NOT_REACHED", dv["secondary"]["vs_F-seq"][armn]["status"])
        cmp(f"cost {armn} (no stage 2/3 run)", {"mean": None, "seeds": {}}, dv["cost"][armn])
        cmp(f"freeze cost {armn}", {"mean": None, "seeds": {}}, sf["cost"][armn])
    cmp("f_rep1_groups (F-rep1 not run)", {}, dv["f_rep1_groups"])
    cmp("draws (F-rep1 not run)", {}, sf["draws"])
    cmp("forgetting (ST25 not reached; F-seq not run)", None, sf["forgetting"])
    for d in DOMAINS:
        cmp(f"d1_windows {d}", 100, dv["d1_windows"][d])
    # interference (protocol 10.6), bootstrap
    for s in (101, 202):
        x = run_recs[f"F-stage1-{s}"]["_x"]
        diff = {f: float(Fr(x["sc"][f]) - Fr(nsc[f])) for f in b2}
        pexact = acc(x["sc"], b2) - acc(nsc, b2)
        purpose = f"F-stage1-N:DEV:Acq2:{s}"
        vals, nn, nr = boot_fact(diff, b2, purpose)
        rec = dv["interference"]["F-stage1"]["seeds"][str(s)]
        cmp(f"interference {s} point_exact", pexact, rec["point_exact"])
        cmp(f"interference {s} point", float(pexact), rec["point"])
        cmp(f"interference {s} ci_low", pct(vals, 2.5), rec["ci_low"])
        cmp(f"interference {s} ci_high", pct(vals, 97.5), rec["ci_high"])
        cmp(f"interference {s} purpose", purpose, rec["purpose"])
        cmp(f"interference {s} units", 120, rec["units"])
        cmp(f"interference {s} units_per_stratum", {"natural": nn, "random": nr}, rec["units_per_stratum"])
        cmp(f"interference {s} replicates", B, rec["replicates"])
        cmp(f"interference {s} ci_percentiles", [2.5, 97.5], rec["ci_percentiles"])
        p(f"  interference {s}: point {pexact} = {float(pexact)!r}, 95% [{pct(vals, 2.5)!r}, {pct(vals, 97.5)!r}]")
    cmp("interference avg (needs 3 seeds)", None, dv["interference"]["F-stage1"]["avg"])
    cmp("interference seeds", ["101", "202"], sorted(dv["interference"]["F-stage1"]["seeds"]))
    # secondary: stage-1 end points vs N (protocol 10.4)
    sec = dv["secondary"]["stage1_vs_N"]["F-stage1"]
    for s in (101, 202):
        x = run_recs[f"F-stage1-{s}"]["_x"]
        for k, ds in D1_SETS.items():
            purpose = f"F-stage1-N:DEV:{k}:{s}"
            dom = x["dom"]
            pt = sum(sum(dom[d]) / len(dom[d]) for d in ds) / len(ds)
            vals = boot_d1(dom, ds, purpose)
            rec = sec[k]["seeds"][str(s)]
            cmp(f"secondary {k} {s} point", pt, rec["point"])
            cmp(f"secondary {k} {s} ci_low", pct(vals, 2.5), rec["ci_low"])
            cmp(f"secondary {k} {s} ci_high", pct(vals, 97.5), rec["ci_high"])
            cmp(f"secondary {k} {s} domains", ds, rec["domains"])
            cmp(f"secondary {k} {s} purpose", purpose, rec["purpose"])
            cmp(f"secondary {k} {s} replicates", B, rec["replicates"])
            p(f"  secondary {k} {s}: point {pt!r} 95% [{pct(vals, 2.5)!r}, {pct(vals, 97.5)!r}]")
        e = [a - b for a, b in zip(nd2, x["d2"])]
        purpose = f"F-stage1-N:DEV:D2:{s}"
        vals = boot_items(e, purpose)
        rec = sec["D2"]["seeds"][str(s)]
        cmp(f"secondary D2 {s} point", sum(e) / 700, rec["point"])
        cmp(f"secondary D2 {s} ci_low", pct(vals, 2.5), rec["ci_low"])
        cmp(f"secondary D2 {s} ci_high", pct(vals, 97.5), rec["ci_high"])
        cmp(f"secondary D2 {s} purpose", purpose, rec["purpose"])
        cmp(f"secondary D2 {s} units", 700, rec["units"])
        p(f"  secondary D2 {s}: point {sum(e) / 700!r} 95% [{pct(vals, 2.5)!r}, {pct(vals, 97.5)!r}]")
        e = [a - b for a, b in zip(ncc, x["cc"])]
        purpose = f"F-stage1-N:DEV:D2c:{s}"
        vals = boot_items(e, purpose)
        rec = sec["D2c"]["seeds"][str(s)]
        cmp(f"secondary D2c {s} point", sum(e) / 700, rec["point"])
        cmp(f"secondary D2c {s} ci_low", pct(vals, 2.5), rec["ci_low"])
        cmp(f"secondary D2c {s} ci_high", pct(vals, 97.5), rec["ci_high"])
        cmp(f"secondary D2c {s} purpose", purpose, rec["purpose"])
        cmp(f"secondary D2c {s} units", 700, rec["units"])
        p(f"  secondary D2c {s}: point {sum(e) / 700!r} 95% [{pct(vals, 2.5)!r}, {pct(vals, 97.5)!r}]")
    for k in ("D1-all", "D1-diff", "D1-same", "D2", "D2c"):
        cmp(f"secondary {k} avg (needs 3 seeds)", None, sec[k]["avg"])
    p("")

    # ------------------------------------------------------------ part 11: GPU clock and device ledger
    p("== Part 11: GPU clock (ST7) and device ledger (ST9)")
    clk = load("metrix/e2/results/gpu_clock.json")
    gsec = sum(b - a for a, b in clk["segments"])
    p(f"  results/gpu_clock.json: {len(clk['segments'])} segment(s), total {gsec!r} s = {gsec / 3600!r} h; open={clk['open']}")
    cmp("gpu_clock open", None, clk["open"])
    cmp("cumulative GPU seconds == experiment record compute gpu_seconds", gsec,
        er["template"]["Compute accounting (tokens / steps / FLOPs / wall-clock)"]["gpu_seconds"])
    cmp("cumulative GPU seconds <= H = 11.0 h (ST7)", True, gsec <= H_SECONDS)
    segs = er["template"]["Actual"]["segments"]
    cmp("experiment record segment gpu_seconds non-decreasing and <= total", True,
        all(segs[i]["gpu_seconds"] <= segs[i + 1]["gpu_seconds"] for i in range(len(segs) - 1)) and segs[-1]["gpu_seconds"] <= gsec)
    led = load("metrix/e2/results/device_ledger.json")
    cmp("device_ledger device_name", "NVIDIA A100 80GB PCIe", led["device_name"])
    cmp("device_ledger == step1 device", s1["device"]["info"]["name"], led["device_name"])
    for name in ("F-stage1-101", "F-stage1-202", "Z-101"):
        cmp(f"device_ledger == {name} device", led["device_name"], run_recs[name]["device_name"])
    cmp("device_ledger == experiment record device", led["device_name"], er["template"]["Environment (CPU/GPU, commit, seed)"]["device"])
    cmp("device_ledger recorded before the GPU clock started", True, led["recorded_at_unix"] <= clk["segments"][0][0])
    p("")

    # ------------------------------------------------------------ NOT_PRODUCED
    p("== Part 12: NOT_PRODUCED (steps not executed; stop ST23 in step 4)")
    why = "not executed: run stopped in protocol 12 step 4 (segment 2) with ST23 (F stage 1 seed 202 OVERSHOOT); protocol 11.2 ST23: segments 3-7 not run, TEST not generated, not evaluated"
    items = [
        ("segment 3 (step 5): F-seq stage 2, runs/F-seq-<seed>.json; ST25 positive control", why),
        ("segment 4 (step 6): F-rep4, runs/F-rep4-<seed>.json", why),
        ("segment 5 (step 7): F-rep1, runs/F-rep1-<seed>.json, draws per batch-1 fact", why),
        ("segment 6 (step 8): F-cons stage 3, runs/F-cons-<seed>.json", why),
        ("segment 7 (step 8a): A-stage1 and A-seq, runs/A-stage1-<seed>.json, runs/A-seq-<seed>.json", why),
        ("DEV quantities of arms' end points (protocol 10.1-10.8: R, rho, comparisons, matching, F-cons R, secondary vs N / vs F-seq, cost, F-rep1 groups, RAG comparison): recorded as NOT_REACHED / empty in selection_freeze_record.json", "arms not run (segments 3-7); every arm not comparable (protocol 10.2: one side not comparable -> NOT_REACHED)"),
        ("seed-averages over 3 seeds of F stage 1 (interference avg, secondary stage1_vs_N avg, F-stage1 avg): null", "F-stage1-303 NOT_RUN (ST23); only seeds 101, 202 have values"),
        ("rv[7] results/st10_record.json (files, v1b_regeneration, counts, exclusions, d1_test, test_load); L3a-L5, L6, L8 TEST counts; TEST memory pre-check V1-I35", "protocol 12 step 10 not executed: " + why),
        ("D1 TEST per domain: windows kept, number excluded, positions of excluded rows (RUNBOOK 6 item 2)", "TEST not generated (step 10 not executed): " + why),
        ("rv[8] results/test_evaluation_result.json and results/test_details/ (all TEST quantities, T1, T3, final status from TEST)", "protocol 12 step 11 not executed: " + why),
        ("rv[11] experiment record steps 10-12 (results/experiment_record_steps10-12_*.json)", "protocol 12 step 12 for TEST not executed: " + why),
    ]
    for it, rs in items:
        not_produced.append({"item": it, "reason": rs})
        p(f"  NOT_PRODUCED: {it} -- {rs}")
    p("")
    p("== Part 13: NOT_RUN (seeds and stages)")
    for x in not_run:
        p(f"  NOT_RUN: {x['run']} (arm {x['arm']}, seed {x['seed']}, stage {x['stage']}, segment {x['segment']}) -- {x['reason']}")
    p("")

    # ------------------------------------------------------------ result
    result = "PASS_EARLY_STOP" if (not mismatches and not missing and st23) else "FAIL"
    p("== Summary")
    p(f"compared: {compared}")
    p(f"mismatches: {len(mismatches)}")
    p(f"missing: {len(missing)}")
    p(f"present items: {len(present)}")
    p(f"not_produced: {len(not_produced)}")
    p(f"not_run: {len(not_run)}")
    p(f"clone_head: {head}")
    p(f"RESULT: {result}")
    out = {"result": result, "compared": compared, "mismatches": len(mismatches), "missing": len(missing),
           "clone_head": head, "mismatch_items": mismatches, "missing_items": missing,
           "not_produced": not_produced, "not_run": not_run,
           "early_stop_case": "(a) stop code ST23 in protocol 12 step 4; final status NOT_REACHED; TEST list empty; TEST not generated, not evaluated"}
    if json_out:
        with open(json_out, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    return 0 if result != "FAIL" else 1


if __name__ == "__main__":
    sys.exit(main())
