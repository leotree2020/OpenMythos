# Data-auditor helpers for E1-V1 IMPLEMENTATION stage A (round 1).
# Written by the data-auditor; independent of the Executor's code (no import of
# metrix/e1-v1/src, metrix/e1-v1/reports/authoring, metrix/e1-pilot).
# Protocol: metrix/e1-v1/METRIX_E1V1_PROTOCOL.md (section 0 hashing, rng_rule).
import hashlib
import json
import os
import random
import re

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
AUDIT = os.path.join(V1, "audit")
TMP = os.path.join(AUDIT, "tmp_impl_a")
INPUTS = os.path.join(TMP, "inputs")
GEN = os.path.join(TMP, "gen")
EXEC_GEN = "/tmp/claude-0/-home-user-OpenMythos/f18fe690-a61b-5ff9-ae8e-2ef1e980ae8e/scratchpad/gen1"
EVAL_SETS = os.path.join(REPO, "research", "mini_mythos", "stage1", "results", "r1", "eval_sets.jsonl")

# protocol section 0: row-prefix byte regex for eval_sets.jsonl (test rows are never decoded)
ROW_PREFIX = re.compile(rb'^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", ')


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def canon_obj_sha(obj):
    return sha_bytes(canon(obj).encode("utf-8"))


def jsonl_bytes(rows):
    return ("\n".join(canon(r) for r in rows) + "\n").encode("utf-8")


def jsonl_canon_sha(rows):
    return sha_bytes(jsonl_bytes(rows))


def read_jsonl(path):
    out = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def file_canon_sha(path):
    """canonical_sha256 of a .jsonl (one object per line) or .json (one object) file."""
    if path.endswith(".jsonl"):
        return jsonl_canon_sha(read_jsonl(path))
    with open(path, "r", encoding="utf-8") as f:
        return canon_obj_sha(json.load(f))


def rng_rule(seed, purpose):
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def qwen_tokenizer():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(os.path.join(INPUTS, "qwen"), local_files_only=True)


def parcae_tokenizer():
    from tokenizers import Tokenizer
    return Tokenizer.from_file(os.path.join(INPUTS, "parcae", "tokenizer.json"))


def word_ngrams(text, n):
    w = text.split()
    return {tuple(w[i:i + n]) for i in range(len(w) - n + 1)}


def id_ngrams(ids, n):
    return {tuple(ids[i:i + n]) for i in range(len(ids) - n + 1)}


ALNUM = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


def whole_word_hits_lower(text, strings):
    """L8 variant 1: lowercase text and string, find every occurrence, require that the
    neighbouring characters of the ORIGINAL positions are not ASCII letters/digits.
    Only valid when len(text.lower()) == len(text) (checked by the caller)."""
    low = text.lower()
    hits = []
    for s in strings:
        sl = s.lower()
        start = 0
        while True:
            i = low.find(sl, start)
            if i < 0:
                break
            j = i + len(sl)
            before_ok = i == 0 or text[i - 1] not in ALNUM
            after_ok = j == len(text) or text[j] not in ALNUM
            if before_ok and after_ok:
                hits.append(s)
                break
            start = i + 1
    return hits


def whole_word_hits_regex(text, patterns):
    """L8 variant 2: Python re with IGNORECASE and ASCII-alnum look-arounds."""
    return [s for s, p in patterns if p.search(text)]


def l8_patterns(strings):
    return [(s, re.compile(r"(?<![A-Za-z0-9])" + re.escape(s) + r"(?![A-Za-z0-9])", re.IGNORECASE)) for s in strings]
