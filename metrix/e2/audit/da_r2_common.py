"""data-auditor round 2 (METRIX-E2 draft, staged tree 6c0c9402 on top of HEAD dc1cb9f9): shared helpers.

My own code only. It reuses my round-1 library metrix/e2/audit/da_r1_lib.py (written by data-auditor in round 1);
it does not import, call or copy any Executor code (e2_selfcheck.py, e2_compute_estimate.py, the v1b package,
the v1 / v1b audit scripts). CPU only, tokenizer files only, no model weights, no network, no TEST row read.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402  (my own round-1 library)

REPO = L.REPO
OLD = "dc1cb9f95cdf222e900434833bf0b41497fdf616"   # HEAD, the round-1 commit
NEW = "6c0c94020f942348e77196d8808a991c440995a8"   # staged tree under review (git write-tree by the Executor)
DOC_FILES = ["metrix/e2/DATA_MANIFEST.json", "metrix/e2/SPLIT_MANIFEST.json", "metrix/e2/DAMAGE_MANIFEST.json",
             "metrix/e2/ARM_SPACE.json", "metrix/e2/METRIX_E2_PROTOCOL.md"]
HEX64 = re.compile(r"(?<![0-9a-f])[0-9a-f]{64}(?![0-9a-f])")
HEX40 = re.compile(r"(?<![0-9a-f])[0-9a-f]{40}(?![0-9a-f])")
TRUNC = re.compile(r"(?<![0-9a-f])([0-9a-f]{6,63})…")


class Checker:
    def __init__(self, tag):
        self.tag = tag
        self.fails = []

    def cmp(self, label, got, want, width=66):
        ok = got == want
        if not ok:
            self.fails.append(label)
        print(f"  {label:<{width}} {got}  {'== ' + self.tag if ok else 'MISMATCH; ' + self.tag + ': ' + str(want)}")
        return ok

    def result(self, item):
        print(f"\nITEM {item} RESULT:", "ALL EQUAL" if not self.fails else "MISMATCHES: " + "; ".join(self.fails))


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def blob(rev, path):
    return git("show", f"{rev}:{path}")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def walk(o, p=""):
    """Flatten a JSON value into (path, leaf) pairs."""
    if isinstance(o, dict):
        if not o:
            yield p, {}
        for k, v in o.items():
            yield from walk(v, f"{p}.{k}")
    elif isinstance(o, list):
        if not o:
            yield p, []
        for i, v in enumerate(o):
            yield from walk(v, f"{p}[{i}]")
    else:
        yield p, o


def hash_tokens(text):
    return Counter(HEX64.findall(text)), Counter(HEX40.findall(text)), Counter(TRUNC.findall(text))


def build_e2_d2_dev(e2, anchor, v1_d2_dev):
    """E2 D2 DEV (protocol 4.2 table, D2 DEV row), written from the text (same reading as my round-1 item E)."""
    src = L.d2_rows()
    v1rows = {x["source_row"] for x in v1_d2_dev}
    v1prompts = {x["prompt"] for x in v1_d2_dev}
    order = list(range(len(src)))
    L.rng_rule(L.E2_SEED, "d2:mmlu:validation:order").shuffle(order)
    a13 = L.anchor_13grams(anchor)
    low = [s.lower() for s in L.strings_of(e2)]
    excl = Counter()
    eligible = []
    for p, r in enumerate(order):
        if r in v1rows:
            excl["skip_v1_dev_row"] += 1
            continue
        row = src[r]
        if not L.d2_valid_format(row):
            excl["not_4_options_or_bad_answer"] += 1
            continue
        prompt = L.d2_prompt(row)
        if L.l8_hit(prompt, low):
            excl["L8_E2_string"] += 1
        elif L.word_13grams(prompt) & a13:
            excl["L6"] += 1
        elif prompt in v1prompts:
            excl["prompt_equal_to_v1_dev_prompt"] += 1
        else:
            eligible.append((p, r, row, prompt))
    take = eligible[:700]
    items = [{"item": i, "source_row": r, "subject": row["subject"], "prompt": prompt, "answer": "ABCD"[int(row["answer"])]}
             for i, (p, r, row, prompt) in enumerate(take)]
    return {"validation_rows": len(src), "v1_dev_rows": len(v1rows), "free_rows": len(src) - len(v1rows),
            "exclusions": dict(excl), "eligible": len(eligible), "items": items, "last_position_1based": take[-1][0] + 1}
