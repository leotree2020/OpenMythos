#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2, item 4: the step 1 data hashes of the round-2 smoke against the
frozen reference hashes.

Four sources per file, all compared: (1) the canonical SHA-256 the auditor computed from the files of --work/data
before the clone was made (ic_w2r2_1_precheck (b), values in <precheck json>); (2) step1_record.json of the drill clone
(files[*].canonical_sha256, environment.data_hashes, content_hashes); (3) the PROTOCOL_FROZEN table "生成的非 TEST 数据
文件" of the clone, which must be byte-identical to the review repository's; (4) DATA_MANIFEST.json
reference_canonical_sha256 of the clone. Also the three content hashes, the 9 input files, the five frozen files.
Nothing of the Executor's code is used.
Usage: ic_w2r2_4_data.py <repo root> <clone root> <precheck json>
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
    ends = [x for x in (text.find("\n### ", i + len(title)), text.find("\n## ", i + len(title))) if x != -1]
    return text[i:min(ends) if ends else len(text)]


def main(repo, clone, pre_json):
    bad, n = [], 0
    pre = json.load(open(pre_json, encoding="utf-8"))["hashes"]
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

    print("\n(1) the protocol and the four JSON files: PROTOCOL_FROZEN list vs the clone's bytes vs step1 environment vs "
          "the review repository's bytes")
    for h, p in re.findall(r"^([0-9a-f]{64})  (metrix/e1-v1/\S+)$", text, re.M):
        got = sha(os.path.join(clone, p))
        rr = sha(os.path.join(repo, p))
        rec = st1["environment"]["protocol_frozen"]["file_sha256"].get(p)
        ok = got == h == rec == rr
        n += 1
        print("  %-28s frozen %s clone %s step1 %s repo %s %s" % (p.split("/")[-1], h[:16], got[:16], (rec or "-")[:16],
                                                               rr[:16], "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(p)

    print("\n(2) the nine generated non-TEST files: auditor (from --work/data) vs step1_record files vs step1 environment "
          "vs PROTOCOL_FROZEN vs DATA_MANIFEST reference_canonical_sha256")
    tab = section(text, "### 生成的非 TEST 数据文件")
    ref = {}
    for f, h, kind in re.findall(r"^\| `([^`]+)`(?:\(ARC,未采用的备选\))? \| `([0-9a-f]{64})` \| ([^|]+) \|", tab, re.M):
        if "只作记录" not in kind:
            ref[f] = h
    n += 1
    if sorted(ref) != sorted(NINE):
        bad.append("PROTOCOL_FROZEN rows %s" % sorted(ref))
    for f in NINE:
        mine = pre[f]["canonical_sha256"]
        got = st1["files"][f]["canonical_sha256"]
        env = st1["environment"]["data_hashes"][f]["canonical_sha256"]
        man = dm["files"][f].get("reference_canonical_sha256")
        byte_rec = st1["files"][f].get("byte_sha256")
        ok = mine == got == env == ref.get(f) == man
        ok_b = byte_rec in (None, pre[f]["byte_sha256"])
        n += 2
        print("  %-18s auditor %s step1 %s env %s frozen %s manifest %s %s; byte sha256 step1 %s auditor %s %s" % (
            f, mine[:16], got[:16], env[:16], ref.get(f, "-")[:16], (man or "-")[:16], "OK" if ok else "MISMATCH",
            (byte_rec or "-")[:16], pre[f]["byte_sha256"][:16], "OK" if ok_b else "MISMATCH"))
        if not ok:
            bad.append(f)
        if not ok_b:
            bad.append("byte " + f)
    extra = sorted(set(st1["files"]) - set(NINE))
    print("  other files in step1_record files: %s" % extra)
    for f in extra:
        if f in pre:
            ok = st1["files"][f]["canonical_sha256"] == pre[f]["canonical_sha256"]
            n += 1
            print("  %-18s auditor %s step1 %s %s" % (f, pre[f]["canonical_sha256"][:16],
                                                    st1["files"][f]["canonical_sha256"][:16], "OK" if ok else "MISMATCH"))
            if not ok:
                bad.append(f)

    print("\n(3) content hashes: auditor vs step1_record content_hashes vs PROTOCOL_FROZEN 其它内容哈希")
    oth = section(text, "### 其它内容哈希")
    want = {"facts": "V1 的 320 条 fact", "pilot_facts": "Pilot 的 160 条 fact", "anchor_texts": "锚文本 512 篇解码文本"}
    for k, label in want.items():
        m = re.search(r"^\| %s[^|]*\| `([0-9a-f]{64})`" % re.escape(label), oth, re.M)
        h = m.group(1) if m else None
        got = st1["content_hashes"].get(k)
        ok = h is not None and got == h == pre["content:" + k]
        n += 1
        print("  %-12s auditor %s step1 %s frozen %s %s" % (k, pre["content:" + k][:16], (got or "-")[:16], (h or "-")[:16],
                                                          "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(k)
    for f in NINE:
        n += 1
        if st1["content_hashes"].get("file:" + f) != ref.get(f):
            bad.append("content_hashes file:" + f)
    print("  content_hashes file:<name> equal to the reference for the nine files: %s" % all(
        st1["content_hashes"].get("file:" + f) == ref.get(f) for f in NINE))

    print("\n(4) input files: step1_record data_generation.input_sha256 vs PROTOCOL_FROZEN 输入文件")
    hashes = set(re.findall(r"`([0-9a-f]{64})`", section(text, "### 输入文件")))
    for k, v in sorted(st1["data_generation"]["input_sha256"].items()):
        ok = v in hashes
        n += 1
        print("  %-28s %s %s" % (k, v[:16], "in PROTOCOL_FROZEN" if ok else "NOT IN PROTOCOL_FROZEN"))
        if not ok:
            bad.append("input " + k)
    print("\n  rows of step1_record data_generation.rows:", st1["data_generation"]["rows"])
    print("  rows counted by the auditor in --work/data:", {f: pre[f]["rows"] for f in NINE})
    rows_ok = all(st1["data_generation"]["rows"].get(f) in (None, pre[f]["rows"]) for f in NINE)
    n += 1
    if not rows_ok:
        bad.append("rows")
    print("\nRESULT data hashes: %d comparisons, %d mismatches %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
