#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 1, item 4: the step 1 data hashes of the smoke run against the frozen
reference hashes.

Reads only the drill clone (results/step1_record.json, PROTOCOL_FROZEN, DATA_MANIFEST.json, DAMAGE_MANIFEST.json) and the
review repository's PROTOCOL_FROZEN (to show the clone's copy is the frozen one). The reference values are parsed from the
tables of PROTOCOL_FROZEN ("生成的非 TEST 数据文件", "其它内容哈希", "输入文件", the five frozen file hashes); nothing of
the Executor's code is used.
Usage: ic_w2_4_data.py <repo root> <clone root>
"""
import hashlib
import json
import os
import re
import sys

NINE = ["facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
        "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl"]


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def section(text, title):
    i = text.index(title)
    j = text.find("\n### ", i + len(title))
    k = text.find("\n## ", i + len(title))
    ends = [x for x in (j, k) if x != -1]
    return text[i:min(ends) if ends else len(text)]


def main(repo, clone):
    bad, n = [], 0
    pf_c = os.path.join(clone, "metrix/e1-v1/PROTOCOL_FROZEN")
    pf_r = os.path.join(repo, "metrix/e1-v1/PROTOCOL_FROZEN")
    print("PROTOCOL_FROZEN sha256: clone %s, review repository %s" % (sha(pf_c), sha(pf_r)))
    n += 1
    if sha(pf_c) != sha(pf_r):
        bad.append("PROTOCOL_FROZEN differs")
    text = open(pf_c, encoding="utf-8").read()
    st1 = json.load(open(os.path.join(clone, "metrix/e1-v1/results/step1_record.json"), encoding="utf-8"))
    dm = json.load(open(os.path.join(clone, "metrix/e1-v1/DATA_MANIFEST.json"), encoding="utf-8"))
    print("step1_record: mode %s, label %s, frozen_commit %s" % (st1["mode"], st1["label"], st1["frozen_commit"]))

    # the five frozen files
    print("\n(1) the protocol and the four JSON files: PROTOCOL_FROZEN list vs the clone's bytes vs step1 environment")
    for h, p in re.findall(r"^([0-9a-f]{64})  (metrix/e1-v1/\S+)$", text, re.M):
        got = sha(os.path.join(clone, p))
        rec = st1["environment"]["protocol_frozen"]["file_sha256"].get(p)
        ok = got == h and rec == h
        n += 1
        print("  %-36s frozen %s clone %s step1 %s %s" % (p.split("/")[-1], h[:16], got[:16], (rec or "-")[:16], "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(p)

    # nine generated non-TEST files
    print("\n(2) the nine generated non-TEST files: canonical sha256 in step1_record.json files vs PROTOCOL_FROZEN vs "
          "DATA_MANIFEST.json reference_canonical_sha256")
    tab = section(text, "### 生成的非 TEST 数据文件")
    ref = {}
    for f, h, kind in re.findall(r"^\| `([^`]+)`(?:\(ARC,未采用的备选\))? \| `([0-9a-f]{64})` \| ([^|]+) \|", tab, re.M):
        if "只作记录" in kind:
            continue
        ref[f] = h
    print("  reference rows parsed from PROTOCOL_FROZEN: %d (%s)" % (len(ref), ", ".join(sorted(ref))))
    if sorted(ref) != sorted(NINE):
        bad.append("PROTOCOL_FROZEN rows %s" % sorted(ref))
    for f in NINE:
        got = st1["files"][f]["canonical_sha256"]
        man = dm["files"][f].get("reference_canonical_sha256")
        env = st1["environment"]["data_hashes"][f]["canonical_sha256"]
        ok = got == ref.get(f) == man == env
        n += 1
        print("  %-18s step1 %s frozen %s manifest %s env %s %s" % (f, got[:16], ref.get(f, "-")[:16], (man or "-")[:16], env[:16],
                                                                 "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(f)
    extra = sorted(set(st1["files"]) - set(NINE))
    print("  other files in step1_record files: %s (auxiliary, V1-I3: pilot_facts.jsonl; checked through content_hashes)" % extra)

    # content hashes
    print("\n(3) content hashes (step1_record.json content_hashes) vs PROTOCOL_FROZEN 其它内容哈希")
    oth = section(text, "### 其它内容哈希")
    want = {"facts": r"V1 的 320 条 fact", "pilot_facts": r"Pilot 的 160 条 fact", "anchor_texts": r"锚文本 512 篇解码文本"}
    for k, label in want.items():
        m = re.search(r"^\| %s[^|]*\| `([0-9a-f]{64})`" % re.escape(label), oth, re.M)
        h = m.group(1) if m else None
        got = st1["content_hashes"].get(k)
        ok = h is not None and got == h
        n += 1
        print("  %-12s step1 %s frozen %s %s" % (k, (got or "-")[:16], (h or "-")[:16], "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(k)
    for f in NINE:
        got = st1["content_hashes"].get("file:" + f)
        n += 1
        ok = got == ref.get(f)
        if not ok:
            bad.append("content_hashes file:" + f)
    print("  content_hashes file:<name> equal to the reference for the nine files: %s" % all(
        st1["content_hashes"].get("file:" + f) == ref.get(f) for f in NINE))

    # inputs
    print("\n(4) input files: step1_record.json data_generation.input_sha256 vs PROTOCOL_FROZEN 输入文件")
    inp = section(text, "### 输入文件")
    hashes = set(re.findall(r"`([0-9a-f]{64})`", inp))
    for k, v in sorted(st1["data_generation"]["input_sha256"].items()):
        ok = v in hashes
        n += 1
        print("  %-28s %s %s" % (k, v[:16], "in PROTOCOL_FROZEN" if ok else "NOT IN PROTOCOL_FROZEN"))
        if not ok:
            bad.append("input " + k)
    print("\n  rows of step1_record data_generation.rows:", st1["data_generation"]["rows"])
    print("\nRESULT data hashes: %d comparisons, %d mismatches %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
