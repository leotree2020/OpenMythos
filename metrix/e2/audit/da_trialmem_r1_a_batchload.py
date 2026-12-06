"""data-auditor, METRIX-E2 trial memory patch, work commit (staged tree 33f2fb46), round 1, item A:
independent recomputation of the per-batch batch_token_load (batch size x longest sequence of the batch) of the
evaluation parts (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md, part A item 2), and the
two GPU trial records read part by part (allocated vs reserved; E2 vs v1b).

Written by data-auditor from the protocol texts only:
  - QA input (v1b DATA_MANIFEST model.input_convention.qa / candidate_scoring, read at the v1b freeze cad9de8e):
    chat(q) = the pinned chat template, one user turn, no system prompt, add_generation_prompt=True,
    enable_thinking=False; sequence = encode(chat(q) + "The answer is" + " " + c), add_special_tokens=False; the 4
    candidates of candidates.json; per question in dev_qa.jsonl order, the 4 candidates in list order.
  - TRAIN closed book (input_convention.train_closed_book): encode(prefix(f) + " " + c), prefix(f) = the TRAIN
    template text before " {A}" with {E} replaced; learned facts in facts.jsonl order.
  - D1 (DAMAGE_MANIFEST d1 / general_dev.jsonl record): the stored ids of each window, file order.
  - D2 (input_convention.d2_scoring): context = encode(chat(p) + "The answer is"), file order.
  - learning-quantity check (E2 protocol 6.1 / v1b 6.3): the DEV-QA questions of the learned facts, dev_qa order.
  - RAG (E2 protocol 8 / ARM_SPACE.json references.RAG): library = train_F rows, words = [0-9a-z]+ runs of
    x.lower(), score = |words(q) & words(d)|, sort (score desc, index asc), top 4; user content =
    d1\\n d2\\n d3\\n d4\\n \\n q; then the QA input above.
  - Batches: consecutive slices in the order above; batch sizes qa 64, cb 64, d1 16, d2 32 (read, not imported,
    from metrix/e2/src/metrix_e2/evaluate.py part_batch_sizes / _chunks and metrix/e1-v1b/src/.../evaluate.py).
  - Which parts make up which evaluation (read, not imported): E2 full DEV evaluation = (qa, d1, d2)
    (pipeline.EVAL_PARTS = testgate.CHECKPOINT_PARTS); N also cb (testgate.N_PARTS); v1b full DEV evaluation =
    (qa, cb, d1, d2) (v1b evaluate.DEV_PARTS).

Data (non-TEST only): the E2 files in the Executor's smoke working directory
/tmp/claude-0/s/604568106465/scratchpad/smoke_patch/data/ are used only after their canonical SHA-256 equals the
frozen reference (E2 DATA_MANIFEST.json files.*.reference_canonical_sha256); v1b: v1_facts.jsonl and
v1_d2_dev.jsonl of that directory are checked against the v1b DATA_MANIFEST references (cad9de8e); the v1b dev_qa and
candidates are rebuilt here from the v1 facts and the v1b templates (v1b SPLIT_MANIFEST templates; candidates rule of
Pilot 2.5 / v1: rng_rule(20261129, "cand:<fact_id>"), sample 3 distractors from the same relation x stratum x
exposure, shuffle with the answer) and accepted only if their canonical SHA-256 equals the v1b references; the v1b D1
DEV equals the E2 general_dev.jsonl (same reference hash e8350160..., E2 protocol 4.2).

Does not import, call or copy any Executor code. Tokenizer only (Qwen/Qwen3-1.7B @ 70d244cc, files checked against
the frozen sha256); no model, no weights, no torch call; no TEST row is read (no TEST file exists in the data
directory; the MMLU test parquet is not opened). Run:
  /tmp/claude-0/s/604568106465/scratchpad/venv/bin/python -I -B \\
      /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_a_batchload.py
"""
import hashlib
import json
import os
import platform
import random
import re
import socket
import subprocess
import sys

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

REPO = "/home/user/OpenMythos"
S = "/tmp/claude-0/s/604568106465/scratchpad"
DATA = S + "/smoke_patch/data"
QWEN = S + "/inputs/qwen_tokenizer"
V1B_FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
E2_FREEZE = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
DIAG = {"E2": REPO + "/metrix/e2/reports/trial_memory/diag_e2.json",
        "v1b": REPO + "/metrix/e2/reports/trial_memory/diag_v1b.json"}
TRIAL = {"E2": REPO + "/metrix/e2/gpu_trial/trial_record.json",
         "v1b": REPO + "/metrix/e1-v1b/gpu_trial/trial_record.json"}
BS = {"qa": 64, "cb": 64, "d1": 16, "d2": 32}
ANSWER_PREFIX = "The answer is"
WORD = re.compile(r"[0-9a-z]+")
FAILS = []
NCMP = [0]


def cmp(label, got, want, width=78):
    NCMP[0] += 1
    ok = got == want
    if not ok:
        FAILS.append(label)
    g = str(got)
    g = g if len(g) <= 90 else g[:90] + "..."
    print(f"  {label:<{width}} {g}  " + ("== expected" if ok else "MISMATCH; expected " + str(want)[:300]))
    return ok


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def canon(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def csha_rows(rows):
    return sha("".join(canon(r) + "\n" for r in rows))


def fsha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def jsonl(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    assert text.endswith("\n"), path
    return [json.loads(x) for x in text.split("\n")[:-1]]


def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


# ------------------------------------------------------------------------------------------------ inputs

def tokenizer():
    fm = json.loads(git("show", V1B_FREEZE + ":metrix/e1-v1b/DATA_MANIFEST.json"))
    want = fm["model"]["tokenizer"]["files_sha256"]
    print("tokenizer files (sha256 vs v1b DATA_MANIFEST model.tokenizer.files_sha256 at the v1b freeze):")
    for name, h in sorted(want.items()):
        cmp(f"  {name}", fsha(os.path.join(QWEN, name)), h)
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(QWEN, local_files_only=True)
    return tok, fm


def chat(tok, text):
    return tok.apply_chat_template([{"role": "user", "content": text}], tokenize=False, add_generation_prompt=True,
                                   enable_thinking=False)


def enc(tok, s):
    return tok.encode(s, add_special_tokens=False)


def load_e2():
    dm = json.load(open(REPO + "/metrix/e2/DATA_MANIFEST.json", encoding="utf-8"))
    out = {}
    print("E2 non-TEST data in", DATA, "(canonical sha256 vs E2 DATA_MANIFEST reference_canonical_sha256):")
    for name in ("facts.jsonl", "train_F.jsonl", "dev_qa.jsonl", "candidates.json", "general_dev.jsonl",
                 "d2_dev.jsonl"):
        p = os.path.join(DATA, name)
        if name.endswith(".jsonl"):
            obj = jsonl(p)
            h = csha_rows(obj)
        else:
            obj = json.load(open(p, encoding="utf-8"))
            h = sha(canon(obj))
        cmp(f"  {name} (rows {len(obj)})", h, dm["files"][name]["reference_canonical_sha256"])
        out[name] = obj
    return out


def build_dev_qa(facts, tmpls):
    rows = []
    for f in facts:
        for t in [t for t in tmpls if t["relation"] == f["relation"] and t["set"] == "DEV"]:
            rows.append({"fact_id": f["fact_id"], "template_id": t["template_id"],
                         "question": t["text"].replace("{E}", f["entity"]).replace("{A}", f["answer"])})
    return rows


def build_candidates(facts, seed=20261129):
    out = {}
    for f in facts:
        pool = [g["answer"] for g in facts if g["fact_id"] != f["fact_id"] and g["relation"] == f["relation"]
                and g["stratum"] == f["stratum"] and g["exposure"] == f["exposure"]]
        r = rng_rule(seed, f"cand:{f['fact_id']}")
        c = [f["answer"]] + r.sample(pool, 3)
        r.shuffle(c)
        out[f["fact_id"]] = c
    return out


def load_v1b(fm, e2):
    print("v1b non-TEST data (canonical sha256 vs v1b DATA_MANIFEST files.*.reference_canonical_sha256 at cad9de8e):")
    sm = json.loads(git("show", V1B_FREEZE + ":metrix/e1-v1b/SPLIT_MANIFEST.json"))
    facts = jsonl(os.path.join(DATA, "v1_facts.jsonl"))
    cmp(f"  v1_facts.jsonl (rows {len(facts)}) = v1b facts.jsonl", csha_rows(facts),
        fm["files"]["facts.jsonl"]["reference_canonical_sha256"])
    dq = build_dev_qa(facts, sm["templates"])
    cmp(f"  dev_qa rebuilt here (rows {len(dq)}) = v1b dev_qa.jsonl", csha_rows(dq),
        fm["files"]["dev_qa.jsonl"]["reference_canonical_sha256"])
    cands = build_candidates(facts)
    cmp(f"  candidates rebuilt here (keys {len(cands)}) = v1b candidates.json", sha(canon(cands)),
        fm["files"]["candidates.json"]["reference_canonical_sha256"])
    d2 = jsonl(os.path.join(DATA, "v1_d2_dev.jsonl"))
    cmp(f"  v1_d2_dev.jsonl (rows {len(d2)}) = v1b d2_dev.jsonl", csha_rows(d2),
        fm["files"]["d2_dev.jsonl"]["reference_canonical_sha256"])
    cmp("  E2 general_dev.jsonl canonical = v1b general_dev.jsonl reference (v1b D1 DEV)",
        csha_rows(e2["general_dev.jsonl"]), fm["files"]["general_dev.jsonl"]["reference_canonical_sha256"])
    return {"facts.jsonl": facts, "dev_qa.jsonl": dq, "candidates.json": cands, "d2_dev.jsonl": d2,
            "general_dev.jsonl": e2["general_dev.jsonl"]}, sm["templates"]


# ------------------------------------------------------------------------------------------------ sequences

def qa_seqs(tok, questions, cands, cache):
    out = []
    for q in questions:
        key = q["question"]
        if key not in cache:
            cache[key] = chat(tok, q["question"]) + ANSWER_PREFIX
        ctx = cache[key]
        for c in cands[q["fact_id"]]:
            out.append(enc(tok, ctx + " " + c))
    return out


def cb_seqs(tok, facts, cands, tmpls):
    train = {t["relation"]: t for t in tmpls if t["set"] == "TRAIN"}
    out = []
    for f in facts:
        if f["exposure"] != "learned":
            continue
        text = train[f["relation"]]["text"]
        i = text.index("{A}")
        assert text.count("{A}") == 1 and text[i - 1] == " "
        prefix = text[:i - 1].replace("{E}", f["entity"])
        for c in cands[f["fact_id"]]:
            out.append(enc(tok, prefix + " " + c))
    return out


def d2_seqs(tok, items):
    return [enc(tok, chat(tok, it["prompt"]) + ANSWER_PREFIX) for it in items]


def rag_rows(train_f, questions, k=4):
    lib = [r["text"] for r in train_f]
    lw = [set(WORD.findall(t.lower())) for t in lib]
    out = []
    for q in questions:
        qw = set(WORD.findall(q["question"].lower()))
        order = sorted(range(len(lib)), key=lambda i: (-len(qw & lw[i]), i))[:k]
        content = "".join(lib[i] + "\n" for i in order) + "\n" + q["question"]
        out.append(dict(q, question=content))
    return out


def loads(seqs, bs):
    ld, lg = [], []
    for b in range(0, len(seqs), bs):
        chunk = seqs[b:b + bs]
        m = max(len(s) for s in chunk)
        lg.append(m)
        ld.append(len(chunk) * m)
    return ld, lg


def shape(ld):
    run, new_at = -1, []
    for i, x in enumerate(ld):
        if x > run:
            new_at.append(i)
            run = x
    return {"batches": len(ld), "max": max(ld), "argmax": ld.index(max(ld)), "first": ld[0], "last": ld[-1],
            "min": min(ld), "monotone_non_decreasing": all(a <= b for a, b in zip(ld, ld[1:])),
            "strict_increases": sum(1 for a, b in zip(ld, ld[1:]) if b > a), "new_maxima": len(new_at),
            "new_maxima_at": new_at}


def compare_part(tag, key, seqs, bs, diag):
    ld, lg = loads(seqs, bs)
    sh = shape(ld)
    print(f"--- {tag} {key}: batch size {bs}, {len(seqs)} sequences, {len(ld)} batches; max load {sh['max']} "
          f"(batch {sh['argmax']}); new maxima at {sh['new_maxima_at']}; monotone non-decreasing "
          f"{sh['monotone_non_decreasing']}; total tokens {sum(len(s) for s in seqs)}")
    print(f"    loads   {ld}")
    print(f"    longest {lg}")
    d = diag[key]
    cmp(f"  {key}: batch_size", bs, d["batch_size"])
    cmp(f"  {key}: sequences", len(seqs), d["sequences"])
    cmp(f"  {key}: per-batch loads ({len(ld)} batches, element by element)", ld, d["loads"])
    cmp(f"  {key}: per-batch longest", lg, d["longest_per_batch"])
    for f in ("batches", "max", "argmax", "first", "last", "min", "monotone_non_decreasing", "strict_increases",
              "new_maxima", "new_maxima_at"):
        cmp(f"  {key}: shape.{f}", sh[f], d["shape"][f])
    if "max_logits_bytes" in d["shape"]:
        print(f"    (informational: diag max_logits_bytes / max load = {d['shape']['max_logits_bytes'] / sh['max']}"
              f" bytes per position)")
    return ld, sh, len(seqs)


# ------------------------------------------------------------------------------------------------ trial records

def gb(x):
    return x / 1e9


def trial_parts():
    print()
    print("=== A (trial records): max_memory_allocated / max_memory_reserved of every non-training part (GB = 1e9 B)")
    recs = {k: json.load(open(p, encoding="utf-8")) for k, p in TRIAL.items()}
    for k, r in recs.items():
        print(f"{k}: {TRIAL[k]}: device {r['device']}; decision {r['decision']['result']} "
              f"{r['decision']['stop']}; problems {r['decision']['problems']}; code_commit {r['code_commit']}")
    total = recs["E2"]["device"]["total_memory"]
    cmp("E2 and v1b trial devices have the same total memory", recs["v1b"]["device"]["total_memory"], total)
    bound = total * 4 / 5
    print(f"bound 0.80 x total = {gb(bound):.4f} GB")
    over = {}
    for k, r in recs.items():
        print(f"-- {k}: part / arm / step / allocated / reserved / reserved-allocated / over the bound")
        steps_alloc, steps_res = [], []
        for p in r["parts"]:
            m = p["memory"] or {}
            a, s = m.get("max_memory_allocated"), m.get("max_memory_reserved")
            if p["part"] == "training step":
                steps_alloc.append(a)
                steps_res.append(s)
                continue
            o = s > bound
            if o:
                over.setdefault(k, []).append((p["part"], p["arm"], p["step"]))
            print(f"   {p['part']:<27} {str(p['arm']):<27} {str(p['step']):<5} {gb(a):7.2f} {gb(s):7.2f} "
                  f"{gb(s - a):7.2f}  {'OVER' if o else ''}")
        print(f"   training steps: {len(steps_alloc)}; allocated max {gb(max(steps_alloc)):.2f}; reserved max "
              f"{gb(max(steps_res)):.2f}; any reserved over the bound: {any(x > bound for x in steps_res)}")
        if any(x > bound for x in steps_res):
            over.setdefault(k, []).append(("training step", None, None))
    print("parts over the bound:", over)
    # the Owner message's numbers (Review Gate facts) and the judgement allocated = v1b, reserved larger
    e2p, vp = recs["E2"]["parts"], recs["v1b"]["parts"]

    def pick(parts, part, arm=None):
        return [p for p in parts if p["part"] == part and (arm is None or p["arm"] == arm)]

    def one(parts, part, arm):
        (p,) = pick(parts, part, arm)
        return p["memory"]["max_memory_reserved"], p["memory"]["max_memory_allocated"]

    print("-- the Owner message's numbers (reserved / allocated, GB, 2 decimals) read here:")
    facts = [("E2 F stage 1 full DEV evaluation", one(e2p, "full DEV evaluation", "trial-F-stage1"), (76.17, 41.65)),
             ("E2 F-seq full DEV evaluation", one(e2p, "full DEV evaluation", "trial-F-seq"), (76.35, 41.65)),
             ("E2 A stage 1 full DEV evaluation", one(e2p, "full DEV evaluation", "trial-A-stage1"), (83.43, 48.54)),
             ("E2 RAG DEV evaluation", one(e2p, "RAG DEV evaluation", "RAG"), (81.41, 15.82)),
             ("E2 TEST-code-path", one(e2p, "TEST-code-path evaluation", "trial-F-seq"), (62.20, 27.89)),
             ("v1b F full DEV evaluation", one(vp, "full DEV evaluation", "trial_F-seed909"), (49.37, 41.84)),
             ("v1b A full DEV evaluation", one(vp, "full DEV evaluation", "trial_A-seed909"), (56.95, 48.73)),
             ("v1b TEST-code-path", one(vp, "TEST-code-path evaluation", "trial_F-seed909"), (35.48, 28.08))]
    for label, (res, al), want in facts:
        cmp(f"  {label}", (round(gb(res), 2), round(gb(al), 2)), want)
    chk = [p["memory"]["max_memory_reserved"] for p in pick(e2p, "check")]
    cmp("  E2 checks: reserved min..max (Owner: 35.0 .. 42.7)", (round(gb(min(chk)), 1), round(gb(max(chk)), 1)),
        (35.0, 42.7))
    st = [p["memory"]["max_memory_reserved"] for p in pick(e2p, "training step")]
    cmp("  E2 training steps: reserved max <= 47.7 GB (Owner: <= 47.7)", round(gb(max(st)), 1) <= 47.7, True)
    print(f"    E2 training steps: reserved max {gb(max(st)):.3f} GB")
    print("-- pairs E2 vs v1b (same kind of part): allocated difference and reserved difference")
    pairs = [("full DEV evaluation, F", pick(e2p, "full DEV evaluation", "trial-F-stage1")
              + pick(e2p, "full DEV evaluation", "trial-F-seq"), pick(vp, "full DEV evaluation", "trial_F-seed909")),
             ("full DEV evaluation, A", pick(e2p, "full DEV evaluation", "trial-A-stage1"),
              pick(vp, "full DEV evaluation", "trial_A-seed909")),
             ("check, F (E2: every F-type run)", [p for p in pick(e2p, "check") if not p["arm"].startswith("trial-A")],
              pick(vp, "learning-quantity check", "trial_F-seed909")),
             ("check, A", [p for p in pick(e2p, "check") if p["arm"].startswith("trial-A")],
              pick(vp, "learning-quantity check", "trial_A-seed909")),
             ("TEST-code-path (E2 qa,d1,d2; v1b qa,em,cb,d1,d2)", pick(e2p, "TEST-code-path evaluation"),
              pick(vp, "TEST-code-path evaluation"))]
    alloc_ok = True
    for label, a, b in pairs:
        ea = {p["memory"]["max_memory_allocated"] for p in a}
        va = {p["memory"]["max_memory_allocated"] for p in b}
        er = [p["memory"]["max_memory_reserved"] for p in a]
        vr = [p["memory"]["max_memory_reserved"] for p in b]
        rel = (max(ea) - max(va)) / max(va)
        print(f"   {label:<50} E2 allocated {sorted(gb(x) for x in ea)} v1b {sorted(gb(x) for x in va)}; "
              f"E2 - v1b = {gb(max(ea) - max(va)):+.4f} GB ({100 * rel:+.3f} %)")
        print(f"   {'':<50} E2 reserved {gb(min(er)):.2f}..{gb(max(er)):.2f} v1b {gb(min(vr)):.2f}..{gb(max(vr)):.2f};"
              f" E2 - v1b (max) = {gb(max(er) - max(vr)):+.2f} GB")
        alloc_ok = alloc_ok and max(ea) <= max(va) and abs(rel) < 0.01
    cmp("  allocated: E2 <= v1b and within 1 % in every pair (\"allocated the same as v1b\")", alloc_ok, True)
    f_e2 = pick(e2p, "full DEV evaluation", "trial-F-stage1")[0]["memory"]
    f_v = pick(vp, "full DEV evaluation", "trial_F-seed909")[0]["memory"]
    a_e2 = pick(e2p, "full DEV evaluation", "trial-A-stage1")[0]["memory"]
    a_v = pick(vp, "full DEV evaluation", "trial_A-seed909")[0]["memory"]
    rf = gb(f_e2["max_memory_reserved"] - f_v["max_memory_reserved"])
    ra = gb(a_e2["max_memory_reserved"] - a_v["max_memory_reserved"])
    cmp("  reserved: E2 - v1b for F and A full DEV evaluation both in [25, 29] GB (\"about 27 GB more\")",
        (25 <= rf <= 29, 25 <= ra <= 29), (True, True))
    print(f"    F: {rf:.2f} GB, A: {ra:.2f} GB")
    rag = pick(e2p, "RAG DEV evaluation")[0]["memory"]
    cmp("  RAG: allocated below the bound and reserved over it", (rag["max_memory_allocated"] < bound,
                                                                  rag["max_memory_reserved"] > bound), (True, True))
    return recs, bound


def main():
    print("data-auditor trial memory patch r1, item A; host", socket.gethostname(), "(Claude Code cloud container, "
          "CPU only); python", platform.python_version(), "; tokenizer only, no model weights, no TEST data")
    print("HEAD", git("rev-parse", "HEAD").decode().strip())
    tok, fm = tokenizer()
    e2 = load_e2()
    v1b, v1b_t = load_v1b(fm, e2)
    e2_t = v1b_t                                # E2 uses the v1b templates (E2 protocol 3; fz.v1b.templates)
    diag = {k: json.load(open(p, encoding="utf-8")) for k, p in DIAG.items()}
    res = {}
    for tag, data, tm in (("E2", e2, e2_t), ("v1b", v1b, v1b_t)):
        print()
        print(f"=== {tag}: facts {len(data['facts.jsonl'])}, DEV-QA rows {len(data['dev_qa.jsonl'])}")
        dg = diag[tag][tag]
        cache = {}
        learned = {f["fact_id"] for f in data["facts.jsonl"] if f["exposure"] == "learned"}
        qa = qa_seqs(tok, data["dev_qa.jsonl"], data["candidates.json"], cache)
        res[(tag, "qa")] = compare_part(tag, "full DEV evaluation / qa", qa, BS["qa"], dg)
        res[(tag, "d1")] = compare_part(tag, "full DEV evaluation / d1", [w["ids"] for w in data["general_dev.jsonl"]],
                                        BS["d1"], dg)
        d2 = d2_seqs(tok, data["d2_dev.jsonl"])
        res[(tag, "d2")] = compare_part(tag, "full DEV evaluation / d2", d2, BS["d2"], dg)
        cb = cb_seqs(tok, data["facts.jsonl"], data["candidates.json"], tm)
        res[(tag, "cb")] = compare_part(tag, "N only (step 2 t_ev, step 3) / cb" if tag == "E2"
                                        else "full DEV evaluation / cb", cb, BS["cb"], dg)
        chk = qa_seqs(tok, [q for q in data["dev_qa.jsonl"] if q["fact_id"] in learned], data["candidates.json"], cache)
        res[(tag, "check")] = compare_part(tag, "check / qa (learned)", chk, BS["qa"], dg)
        if tag == "E2":
            rq = rag_rows(data["train_F.jsonl"], data["dev_qa.jsonl"])
            rs = qa_seqs(tok, rq, data["candidates.json"], {})
            res[(tag, "rag")] = compare_part(tag, "RAG DEV evaluation / qa", rs, BS["qa"], dg)
            am = json.load(open(REPO + "/metrix/e2/ARM_SPACE.json", encoding="utf-8"))["references"]["RAG"]
            aut = am["authoring_retrieval_dev"]
            print("    (cross-check with the frozen authoring values, ARM_SPACE.json references.RAG."
                  "authoring_retrieval_dev: sum of the input lengths of the 2560 candidate sequences)")
            cmp("  plain QA input tokens over DEV (ARM_SPACE plain_input_tokens_dev)", sum(len(s) for s in qa),
                aut["plain_input_tokens_dev"])
            cmp("  RAG input tokens over DEV (ARM_SPACE rag_input_tokens_dev)", sum(len(s) for s in rs),
                aut["rag_input_tokens_dev"])
    print()
    print("=== sequence counts vs the protocol (E2 2.3 / 3 / 4.2 / 6.1 / 8; v1b = v1 3 / 7.2)")
    want = {("E2", "qa"): 640 * 4, ("E2", "d1"): 400, ("E2", "d2"): 700, ("E2", "cb"): 240 * 4,
            ("E2", "check"): 480 * 4, ("E2", "rag"): 640 * 4, ("v1b", "qa"): 640 * 4, ("v1b", "d1"): 400,
            ("v1b", "d2"): 800, ("v1b", "cb"): 240 * 4, ("v1b", "check"): 480 * 4}
    for k, n in want.items():
        cmp(f"  {k[0]} {k[1]}: sequences", res[k][2], n)
    print()
    print("=== largest load per part (E2 vs v1b)")
    for part in ("qa", "d1", "d2", "cb", "check", "rag"):
        e = res.get(("E2", part))
        v = res.get(("v1b", part))
        print(f"   {part:<6} E2 max {e[1]['max'] if e else '-':>6} at {e[1]['argmax'] if e else '-':>3} (new maxima "
              f"{e[1]['new_maxima'] if e else '-'}) | v1b max {v[1]['max'] if v else '-':>6} at "
              f"{v[1]['argmax'] if v else '-':>3} (new maxima {v[1]['new_maxima'] if v else '-'})")
    recs, bound = trial_parts()
    # informational: allocated difference E2 - v1b per position of the largest load difference
    e2p, vp = recs["E2"]["parts"], recs["v1b"]["parts"]
    fe = [p for p in e2p if p["part"] == "full DEV evaluation" and p["arm"] == "trial-F-stage1"][0]["memory"]
    fv = [p for p in vp if p["part"] == "full DEV evaluation" and p["arm"] == "trial_F-seed909"][0]["memory"]
    dl = res[("v1b", "d2")][1]["max"] - res[("E2", "d2")][1]["max"]
    da = fv["max_memory_allocated"] - fe["max_memory_allocated"]
    print(f"(informational) full DEV evaluation F: v1b - E2 allocated = {da} B; v1b - E2 largest D2 load = {dl} "
          f"positions; {da / dl:.0f} B per position (fp32 logits of a 151,936-row vocabulary = 607,744 B)")
    ce = [p for p in e2p if p["part"] == "check" and p["arm"] == "trial-F-stage1"][0]["memory"]
    cv = [p for p in vp if p["part"] == "learning-quantity check" and p["arm"] == "trial_F-seed909"][0]["memory"]
    dl = res[("v1b", "check")][1]["max"] - res[("E2", "check")][1]["max"]
    da = cv["max_memory_allocated"] - ce["max_memory_allocated"]
    print(f"(informational) check F: v1b - E2 allocated = {da} B; v1b - E2 largest check load = {dl} positions; "
          f"{da / dl:.0f} B per position")
    print()
    print(f"comparisons {NCMP[0]}; mismatches {len(FAILS)}: {FAILS}")
    print("RESULT:", "CONSISTENT" if not FAILS else "INCONSISTENT")


if __name__ == "__main__":
    main()
