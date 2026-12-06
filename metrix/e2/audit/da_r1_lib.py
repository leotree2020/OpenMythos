"""data-auditor round 1 (METRIX-E2 draft, commit dc1cb9f9): independent helper library.

Written by data-auditor from the protocol texts (E2 draft, v1b / v1 / Pilot protocols and the frozen v1b JSON
files read with `git show cad9de8e...:<path>`). It does not import, call or copy any Executor code
(metrix/e2/audit/e2_*.py) and does not import anything from metrix/e1-v1b/src (the frozen v1b package is not
used at all: names, facts, candidates, anchor text, D1 windows and D2 items are re-implemented here).

CPU only. Tokenizer files only; no model weights. No network (HF offline variables are set before import).
TEST: nothing here reads a TEST row. eval_sets.jsonl test rows are only matched on the row prefix (v1 section 0
regex) and counted; the MMLU test parquet is never opened.
"""
import hashlib
import json
import os
import random
import re
import subprocess

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_DATASETS_OFFLINE", "1")

REPO = "/home/user/OpenMythos"
INPUTS = "/tmp/claude-0/s/640774189447/scratchpad/inputs"
V1B_FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
ANCHOR_PARQUET = INPUTS + "/anchor_source/data/sample-100BT/train/shard_00000.parquet"
D2_VALID_PARQUET = INPUTS + "/d2_source/all/validation-00000-of-00001.parquet"
QWEN_DIR = INPUTS + "/qwen_tokenizer"
PARCAE_JSON = INPUTS + "/parcae_tokenizer/tokenizer.json"
EVAL_SETS = REPO + "/research/mini_mythos/stage1/results/r1/eval_sets.jsonl"

RELATIONS = ["capital", "currency", "founder", "river"]
STRATA = ["natural", "random"]
ST_SHORT = {"natural": "nat", "random": "rnd"}
DOMAINS = ["books", "c4", "fineweb", "wikitext"]

PILOT_SEED = 20261110
V1_SEED = 20261128
E2_SEED = 20261206
CANDIDATE_SEED = 20261129

# ---------------------------------------------------------------------------------------------- basics


def rng_rule(seed, purpose):
    # v1 section 0 / DATA_MANIFEST seeds.rng_rule, written from the text
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha_text(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def canonical_sha_obj(obj):
    return sha_text(canon(obj))


def canonical_sha_jsonl(rows):
    return sha_text("".join(canon(r) + "\n" for r in rows))


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_show(commit, path):
    return subprocess.run(["git", "-C", REPO, "show", f"{commit}:{path}"], check=True, capture_output=True).stdout


def frozen_json(name):
    """One of the three copied v1b JSON files (or TARGET_SPACE.json) at the v1b freeze commit."""
    return json.loads(git_show(V1B_FREEZE, f"metrix/e1-v1b/{name}"))


def e2_json(name):
    with open(f"{REPO}/metrix/e2/{name}", encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------------------------- tokenizers

_QWEN = None
_PARCAE = None


def qwen():
    global _QWEN
    if _QWEN is None:
        from transformers import AutoTokenizer
        _QWEN = AutoTokenizer.from_pretrained(QWEN_DIR, local_files_only=True)
    return _QWEN


def parcae():
    global _PARCAE
    if _PARCAE is None:
        from tokenizers import Tokenizer
        _PARCAE = Tokenizer.from_file(PARCAE_JSON)
    return _PARCAE


def enc(s):
    return qwen().encode(s, add_special_tokens=False)


# ---------------------------------------------------------------------------------------------- anchor text


def build_anchor():
    """Pilot 2.7 / v1 2.6: first 512 documents (file order) with >= 600 characters; first <= 128 ids; decode."""
    import pyarrow.parquet as pq
    texts = pq.read_table(ANCHOR_PARQUET, columns=["text"]).column("text").to_pylist()
    tok = qwen()
    rows = []
    for i, t in enumerate(texts):
        if t is None or len(t) < 600:
            continue
        ids = tok.encode(t, add_special_tokens=False)[:128]
        rows.append({"doc": len(rows), "source_row": i, "ids": ids, "text": tok.decode(ids)})
        if len(rows) == 512:
            break
    return rows


# ---------------------------------------------------------------------------------------------- names


def within_one_edit(a, b):
    """Levenshtein distance <= 1 (independent O(n) implementation)."""
    if a == b:
        return True
    la, lb = len(a), len(b)
    if abs(la - lb) > 1:
        return False
    if la == lb:
        return sum(1 for x, y in zip(a, b) if x != y) <= 1
    if la > lb:
        a, b, la, lb = b, a, lb, la
    # b is longer by one: deleting one char of b gives a
    i = 0
    while i < la and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


ONSETS = ["b", "d", "f", "g", "k", "l", "m", "n", "p", "r", "s", "t", "v", "z", "br", "dr", "kr", "tr", "sh", "th"]
NUCLEI = ["a", "e", "i", "o", "u", "ae", "ia", "ou"]
CODAS = ["", "", "n", "r", "l", "s", "th", "nd"]
LETTERS = "BCDFGHJKLMNPQRSTVWXZ"
DIGITS = "23456789"


def draw_natural(r):
    n = 2 if r.random() < 0.5 else 3
    s = "".join(r.choice(ONSETS) + r.choice(NUCLEI) + r.choice(CODAS) for _ in range(n))
    return s[0].upper() + s[1:]


def draw_random(r):
    u = r.random()
    L = 3 if u < 0.25 else 4 if u < 0.75 else 5
    return "".join(r.choice(LETTERS) for _ in range(L)) + "-" + "".join(r.choice(DIGITS) for _ in range(2))


def letter_block(s):
    return s.split("-", 1)[0] if "-" in s else s


class Accepted:
    def __init__(self):
        self.items = []
        self.lower = set()
        self.exact = set()
        self.first4 = set()
        self.blocks = set()

    def add(self, s):
        self.items.append(s)
        self.lower.add(s.lower())
        self.exact.add(s)
        self.first4.add(s[:4])
        self.blocks.add(letter_block(s))


def reject_natural(s, acc_items):
    sl = s.lower()
    for a in acc_items:
        al = a.lower()
        if sl == al or s[:4] == a[:4] or within_one_edit(sl, al):
            return True
    return False


def reject_random(s, acc_items):
    b = letter_block(s)
    for a in acc_items:
        if s == a or b == letter_block(a):
            return True
        if len(a) == len(s) and sum(1 for x, y in zip(s, a) if x != y) <= 1:
            return True
    return False


def reject_if(stratum, s, acc_items):
    return reject_natural(s, acc_items) if stratum == "natural" else reject_random(s, acc_items)


def form_ok(stratum, s):
    if stratum == "natural":
        return 4 <= len(s) <= 10 and len(enc(" " + s)) > 1
    return 6 <= len(s) <= 8


class AnchorIndex:
    def __init__(self, anchor_rows):
        self.blob = "\x00".join(r["text"].lower() for r in anchor_rows)

    def contains(self, s):
        return s.lower() in self.blob


def generate_names(seed, per_role, preseed, anchor_idx, max_draws=20000):
    """Pilot 2.2 rules (v1 2.2 changes: per_role and preseed). Returns (cells, draws)."""
    acc = list(preseed)
    cells = {}
    draws = []
    for rel in RELATIONS:
        for st in STRATA:
            drawf = draw_natural if st == "natural" else draw_random
            # entities
            r = rng_rule(seed, f"names:{rel}:{st}:entity")
            ents, n = [], 0
            while len(ents) < per_role:
                n += 1
                if n > max_draws:
                    raise RuntimeError("exhausted")
                s = drawf(r)
                if not form_ok(st, s) or reject_if(st, s, acc) or anchor_idx.contains(s):
                    continue
                ents.append(s)
                acc.append(s)
            ent_draws = n
            # answers: survey
            r = rng_rule(seed, f"names:{rel}:{st}:answer")
            counts, k = {}, 0
            while k < 400:
                s = drawf(r)
                if not form_ok(st, s):
                    continue
                k += 1
                pair = (len(enc(" " + s)), len(enc(s)))
                counts[pair] = counts.get(pair, 0) + 1
            best = max(counts.values())
            target = min(p for p, c in counts.items() if c == best)
            # answers: restart and accept
            r = rng_rule(seed, f"names:{rel}:{st}:answer")
            ans, n = [], 0
            while len(ans) < per_role:
                n += 1
                if n > max_draws:
                    raise RuntimeError("exhausted")
                s = drawf(r)
                if not form_ok(st, s):
                    continue
                if (len(enc(" " + s)), len(enc(s))) != target:
                    continue
                if reject_if(st, s, acc) or anchor_idx.contains(s):
                    continue
                ans.append(s)
                acc.append(s)
            cells[(rel, st)] = (ents, ans)
            draws.append({"cell": f"{rel}/{st}", "entity_draws": ent_draws, "answer_draws": n,
                          "target_pair": list(target)})
    return cells, draws


def facts_from_cells(cells, prefix, n_learned, order="cell_learned_then_unread"):
    facts = []
    if order == "cell_learned_then_unread":
        for rel in RELATIONS:
            for st in STRATA:
                ents, ans = cells[(rel, st)]
                for i in range(len(ents)):
                    lu = "L" if i < n_learned else "U"
                    idx = i + 1 if i < n_learned else i - n_learned + 1
                    facts.append({"fact_id": f"{prefix}-{lu}-{rel}-{ST_SHORT[st]}-{idx:02d}",
                                  "exposure": "learned" if lu == "L" else "unread",
                                  "relation": rel, "stratum": st, "entity": ents[i], "answer": ans[i]})
    elif order == "all_learned_then_unread":
        for want in ("L", "U"):
            for rel in RELATIONS:
                for st in STRATA:
                    ents, ans = cells[(rel, st)]
                    for i in range(len(ents)):
                        lu = "L" if i < n_learned else "U"
                        if lu != want:
                            continue
                        idx = i + 1 if i < n_learned else i - n_learned + 1
                        facts.append({"fact_id": f"{prefix}-{lu}-{rel}-{ST_SHORT[st]}-{idx:02d}",
                                      "exposure": "learned" if lu == "L" else "unread",
                                      "relation": rel, "stratum": st, "entity": ents[i], "answer": ans[i]})
    return facts


def strings_of(facts):
    out = []
    for f in facts:
        out.append(f["entity"])
        out.append(f["answer"])
    return out


# ---------------------------------------------------------------------------------------------- texts, candidates


def templates():
    sm = frozen_json("SPLIT_MANIFEST.json")
    return sm["templates"], sm["template_freeze"]


def fill(text, f):
    return text.replace("{E}", f["entity"]).replace("{A}", f["answer"])


def build_train_F(facts, tmpls):
    by = {(t["relation"], t["set"]): [] for t in tmpls}
    for t in tmpls:
        by[(t["relation"], t["set"])].append(t)
    rows = []
    for f in facts:
        if f["exposure"] != "learned":
            continue
        (t,) = by[(f["relation"], "TRAIN")]
        rows.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "text": fill(t["text"], f)})
    return rows


def build_dev_qa(facts, tmpls):
    rows = []
    for f in facts:
        dev = [t for t in tmpls if t["relation"] == f["relation"] and t["set"] == "DEV"]
        for t in dev:
            rows.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "question": fill(t["text"], f)})
    return rows


def build_candidates(facts, seed=CANDIDATE_SEED):
    out = {}
    for f in facts:
        pool = [g["answer"] for g in facts if g["fact_id"] != f["fact_id"] and g["relation"] == f["relation"]
                and g["stratum"] == f["stratum"] and g["exposure"] == f["exposure"]]
        r = rng_rule(seed, f"cand:{f['fact_id']}")
        d = r.sample(pool, 3)
        c = [f["answer"]] + d
        r.shuffle(c)
        out[f["fact_id"]] = c
    return out


# ---------------------------------------------------------------------------------------------- L6 / L8


def word_13grams(text):
    w = text.split()
    return {tuple(w[i:i + 13]) for i in range(len(w) - 12)}


def anchor_13grams(anchor_rows):
    s = set()
    for r in anchor_rows:
        s |= word_13grams(r["text"])
    return s


def l8_hit(text, strings_lower):
    """True if one of the strings occurs case-insensitively with no ASCII letter/digit right before or after."""
    tl = text.lower()
    for s in strings_lower:
        start = 0
        while True:
            i = tl.find(s, start)
            if i < 0:
                break
            before = tl[i - 1] if i > 0 else ""
            after = tl[i + len(s)] if i + len(s) < len(tl) else ""
            if not (before and (before.isascii() and before.isalnum())) and \
               not (after and (after.isascii() and after.isalnum())):
                return True
            start = i + 1
    return False


def l8_hit_regex(text, strings):
    for s in strings:
        if re.search(r"(?<![A-Za-z0-9])" + re.escape(s) + r"(?![A-Za-z0-9])", text, flags=re.IGNORECASE):
            return True
    return False


# ---------------------------------------------------------------------------------------------- eval_sets.jsonl

PREFIX_RE = re.compile(rb'^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", ')


def eval_sets_index():
    """Row-prefix scan only (v1 section 0). Returns list of (line_no, domain, split, byte_offset).
    Test rows are never decoded or parsed here."""
    out = []
    off = 0
    with open(EVAL_SETS, "rb") as f:
        for n, line in enumerate(f):
            m = PREFIX_RE.match(line)
            if m is None:
                out.append((n, None, None, off))
            else:
                out.append((n, m.group(1).decode(), m.group(2).decode(), off))
            off += len(line)
    return out


def read_dev_rows():
    """Parse only rows whose prefix says split == 'dev'. Returns {domain: [row dicts in file order]}."""
    out = {d: [] for d in DOMAINS}
    with open(EVAL_SETS, "rb") as f:
        for line in f:
            m = PREFIX_RE.match(line)
            if m is None or m.group(2) != b"dev":
                continue
            row = json.loads(line)
            assert row["split"] == "dev"
            out[row["domain"]].append(row)
    return out


def d1_window(tokens):
    text = parcae().decode(tokens, skip_special_tokens=True)
    ids = enc(text)[:256]
    return ids, qwen().decode(ids)


def build_d1_dev_v1(anchor_rows, v1_strings):
    dev = read_dev_rows()
    a13 = anchor_13grams(anchor_rows)
    low = [s.lower() for s in v1_strings]
    rows, excl = [], {"L8": 0, "L6": 0}
    for d in DOMAINS:
        for row in dev[d]:
            ids, text = d1_window(row["tokens"])
            if l8_hit(text, low):
                excl["L8"] += 1
                continue
            if word_13grams(text) & a13:
                excl["L6"] += 1
                continue
            rows.append({"domain": d, "doc_id": row["doc_id"], "ids": ids, "text": text})
    return rows, excl


# ---------------------------------------------------------------------------------------------- D2

D2_I = "Answer the following multiple choice question with the letter of the correct option."


def d2_rows():
    import pyarrow.parquet as pq
    t = pq.read_table(D2_VALID_PARQUET)
    return t.to_pylist()


def d2_prompt(row):
    c = [str(x).strip() for x in row["choices"]]
    return (D2_I + "\n\n" + row["question"].strip() + "\n" + "A. " + c[0] + "\n" + "B. " + c[1] + "\n"
            + "C. " + c[2] + "\n" + "D. " + c[3])


def d2_valid_format(row):
    ch = row["choices"]
    return ch is not None and len(ch) == 4 and row["answer"] is not None and 0 <= int(row["answer"]) <= 3


def build_d2_dev_v1(anchor_rows, v1_strings, n_take=800):
    src = d2_rows()
    order = list(range(len(src)))
    rng_rule(V1_SEED, "d2:mmlu:validation:order").shuffle(order)
    a13 = anchor_13grams(anchor_rows)
    low = [s.lower() for s in v1_strings]
    items, excl, visited = [], {"format": 0, "L8": 0, "L6": 0}, 0
    for r in order:
        if len(items) == n_take:
            break
        visited += 1
        row = src[r]
        if not d2_valid_format(row):
            excl["format"] += 1
            continue
        p = d2_prompt(row)
        if l8_hit(p, low):
            excl["L8"] += 1
            continue
        if word_13grams(p) & a13:
            excl["L6"] += 1
            continue
        items.append({"item": len(items), "source_row": r, "subject": row["subject"], "prompt": p,
                      "answer": "ABCD"[int(row["answer"])]})
    return items, excl, visited


# ---------------------------------------------------------------------------------------------- all data


def build_all(verbose=print):
    anchor = build_anchor()
    aidx = AnchorIndex(anchor)
    pilot_cells, pilot_draws = generate_names(PILOT_SEED, 20, [], aidx)
    pilot = facts_from_cells(pilot_cells, "E1P", 15)
    pilot_strings = strings_of(pilot)
    v1_cells, v1_draws = generate_names(V1_SEED, 40, pilot_strings, aidx)
    v1 = facts_from_cells(v1_cells, "E1V1", 30)
    v1_strings = strings_of(v1)
    e2_cells, e2_draws = generate_names(E2_SEED, 40, pilot_strings + v1_strings, aidx)
    e2 = facts_from_cells(e2_cells, "E2", 30)
    return {"anchor": anchor, "pilot": pilot, "pilot_cells": pilot_cells, "pilot_draws": pilot_draws,
            "v1": v1, "v1_cells": v1_cells, "v1_draws": v1_draws,
            "e2": e2, "e2_cells": e2_cells, "e2_draws": e2_draws}


CACHE = "/tmp/claude-0/s/640774189447/scratchpad/da_r1_cache.json"


def load_cache():
    """Load the data written by da_r1_a_hashes.py (my own regeneration) and re-check its hashes against the
    reference values, so that a stale or altered cache cannot pass silently."""
    with open(CACHE, encoding="utf-8") as f:
        d = json.load(f)
    fdm = frozen_json("DATA_MANIFEST.json")
    dm = e2_json("DATA_MANIFEST.json")
    assert canonical_sha_obj(d["pilot"]) == fdm["name_generation"]["preseed"]["pilot_facts_canonical_sha256"]
    assert canonical_sha_obj(d["v1"]) == fdm["name_generation"]["expected_facts_canonical_sha256"]
    assert canonical_sha_obj(d["e2"]) == dm["facts_canonical_sha256"]
    assert canonical_sha_jsonl(d["anchor"]) == fdm["files"]["anchor_text.jsonl"]["reference_canonical_sha256"]
    assert canonical_sha_jsonl(d["v1_d2_dev"]) == fdm["files"]["d2_dev.jsonl"]["reference_canonical_sha256"]
    return d


def batches(facts):
    """E2 protocol 2.3 rule, written from the text."""
    b1, b2 = [], []
    k = {"natural": 0, "random": 0}
    for f in facts:
        if f["exposure"] != "learned":
            continue
        (b1 if k[f["stratum"]] % 2 == 0 else b2).append(f["fact_id"])
        k[f["stratum"]] += 1
    return b1, b2
