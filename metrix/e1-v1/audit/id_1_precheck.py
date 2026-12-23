#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1: the checks that read the smoke's --work and the
repository's results/ BEFORE the drill clone is made, so that after the clone only the clone is read (request item 1).
Adapted from the auditor's own ic2r2_1_precheck.py (stage C patch, round 2); parts (d) and (e) of that script (bundles
of earlier smokes, the bare repository's checkpoints) are not needed this round and are replaced by (d) below.

Written by the data-auditor; nothing of the Executor's code is imported, called or copied.
 (a) --work, names only (os.walk; no file is opened): no file named test_qa.jsonl / general_test.jsonl / d2_test.jsonl
     anywhere under --work (request item 7); the names under --work/data.
 (b) request item 6: the nine generated non-TEST files of --work/data: byte SHA-256 and canonical SHA-256 by the
     hashing rule of DATA_MANIFEST.json ("hashing": json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',
     ':'), allow_nan=False); jsonl: one canonical object per line joined by '\\n' plus a final '\\n'; UTF-8; SHA-256),
     compared with the rows of PROTOCOL_FROZEN "生成的非 TEST 数据文件" and DATA_MANIFEST files[*].
     reference_canonical_sha256; the three content hashes (facts, pilot_facts, anchor_texts).
 (c) the repository's metrix/e1-v1/results: git status (with ignored files), git ls-files, existence (names only).
 (d) a byte copy of the nine files and pilot_facts.jsonl of --work/data into <scratch>/id_data (for items 2, 3 and 4,
     which run on the copy); every copy's byte SHA-256 equals the source's (and so its canonical hash is the frozen
     reference by (b)).
 (e) the bare repository's branch head (git rev-parse only), for the object check after the clone.
Usage: id_1_precheck.py <repo root> <work dir> <scratch dir> <out json>
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
NINE = ("facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
        "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl")
AUX = "pilot_facts.jsonl"
BRANCH = "metrix-e1-v1-protocol-v1"


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha_b(b):
    return hashlib.sha256(b).hexdigest()


def read_rows(path):
    with open(path, encoding="utf-8") as f:
        if path.endswith(".jsonl"):
            return [json.loads(ln) for ln in f if ln.strip()]
        return json.load(f)


def canonical_sha(path, obj):
    if path.endswith(".jsonl"):
        return sha_b(("\n".join(canon(r) for r in obj) + "\n").encode("utf-8"))
    return sha_b(canon(obj).encode("utf-8"))


def section(text, title):
    i = text.index(title)
    ends = [x for x in (text.find("\n### ", i + len(title)), text.find("\n## ", i + len(title))) if x != -1]
    return text[i:min(ends) if ends else len(text)]


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def main(repo, work, scratch, out_json):
    bad, n = [], 0
    out = {}

    # ---------------------------------------------------------------- (a) --work, names only
    print("(a) --work (names only, os.walk; no file opened):", work)
    nfiles, found, top = 0, [], sorted(os.listdir(work))
    for dp, dn, fn in os.walk(work):
        for f in fn:
            nfiles += 1
            if f in TEST_NAMES:
                found.append(os.path.join(dp, f))
    print("  top-level entries:", top)
    print("  files under --work: %d; named like a TEST file (%s): %s" % (nfiles, ", ".join(TEST_NAMES), found or "none"))
    n += 1
    if found:
        bad.append("TEST-named files under --work: %s" % found)
    data_dir = os.path.join(work, "data")
    names = sorted(os.listdir(data_dir))
    print("  --work/data file names:", names)
    extra = sorted(set(names) - set(NINE) - {AUX, "LABEL.txt"})
    print("  --work/data names other than the nine, %s and LABEL.txt: %s" % (AUX, extra or "none"))
    n += 1
    if extra:
        bad.append("unexpected names in --work/data: %s" % extra)
    out["work_files"], out["work_test_named"], out["data_names"] = nfiles, found, names

    # ---------------------------------------------------------------- (b) the nine files of --work/data
    pf = open(os.path.join(repo, "metrix/e1-v1/PROTOCOL_FROZEN"), encoding="utf-8").read()
    dm = json.load(open(os.path.join(repo, "metrix/e1-v1/DATA_MANIFEST.json"), encoding="utf-8"))
    tab = section(pf, "### 生成的非 TEST 数据文件")
    ref = {}
    for f, h, kind in re.findall(r"^\| `([^`]+)`(?:\(ARC,未采用的备选\))? \| `([0-9a-f]{64})` \| ([^|]+) \|", tab, re.M):
        if "只作记录" not in kind:
            ref[f] = h
    print("\n(b) item 6: the nine generated non-TEST files of --work/data: canonical SHA-256 (DATA_MANIFEST hashing "
          "rule) vs PROTOCOL_FROZEN and DATA_MANIFEST reference_canonical_sha256 (review repository)")
    print("  DATA_MANIFEST hashing:", canon(dm["hashing"]))
    print("  PROTOCOL_FROZEN reference rows parsed: %d (%s)" % (len(ref), ", ".join(sorted(ref))))
    n += 1
    if sorted(ref) != sorted(NINE):
        bad.append("PROTOCOL_FROZEN rows %s" % sorted(ref))
    content, hashes = {}, {}
    for f in NINE + (AUX,):
        p = os.path.join(data_dir, f)
        raw = open(p, "rb").read()
        obj = read_rows(p)
        content[f] = obj
        c = canonical_sha(p, obj)
        hashes[f] = {"byte_sha256": sha_b(raw), "canonical_sha256": c, "rows": len(obj)}
        if f == AUX:
            print("  %-18s rows %4d canonical %s (auxiliary V1-I3; checked through the pilot_facts content hash)" % (
                f, len(obj), c))
            continue
        man = dm["files"][f].get("reference_canonical_sha256")
        ok = c == ref.get(f) == man
        n += 1
        print("  %-18s rows %4d byte %s canonical %s frozen %s manifest %s %s" % (
            f, len(obj), sha_b(raw)[:16], c, ref.get(f, "-")[:16], (man or "-")[:16], "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append(f)
    ng = dm["name_generation"]
    oth = section(pf, "### 其它内容哈希")
    cont = [("facts", "V1 的 320 条 fact", sha_b(canon(content["facts.jsonl"]).encode("utf-8")),
             ng["expected_facts_canonical_sha256"]),
            ("pilot_facts", "Pilot 的 160 条 fact", sha_b(canon(content[AUX]).encode("utf-8")),
             ng["preseed"]["pilot_facts_canonical_sha256"]),
            ("anchor_texts", "锚文本 512 篇解码文本",
             sha_b(canon([d["text"] for d in content["anchor_text.jsonl"]]).encode("utf-8")),
             dm["anchor_text"]["decoded_texts_canonical_sha256"])]
    print("  content hashes (list of the facts / Pilot facts in row order; list of the 512 anchor 'text' fields):")
    for key, label, got, man in cont:
        m = re.search(r"^\| %s[^|]*\| `([0-9a-f]{64})`" % re.escape(label), oth, re.M)
        fr = m.group(1) if m else None
        ok = got == man == fr
        n += 1
        print("  %-12s %s frozen %s manifest %s %s" % (key, got, (fr or "-")[:16], man[:16], "OK" if ok else "MISMATCH"))
        hashes["content:" + key] = got
        if not ok:
            bad.append("content " + key)
    out["hashes"] = hashes

    # ---------------------------------------------------------------- (c) the repository's results/
    print("\n(c) the repository's metrix/e1-v1/results (names only)")
    for args in (("status", "--porcelain", "--untracked-files=all", "--ignored", "--", "metrix/e1-v1/results"),
                 ("ls-files", "--", "metrix/e1-v1/results"),
                 ("ls-tree", "-r", "--name-only", "HEAD", "--", "metrix/e1-v1/results")):
        rc, so, se = git(repo, *args)
        print("  $ git %s -> rc %d, %r" % (" ".join(args), rc, so.strip()))
        n += 1
        if so.strip() or rc != 0:
            bad.append("results/: git %s" % args[0])
    ex = os.path.exists(os.path.join(repo, "metrix/e1-v1/results"))
    print("  metrix/e1-v1/results exists:", ex)
    n += 1
    if ex:
        bad.append("results/ exists")

    # ---------------------------------------------------------------- (d) byte copy of the data files
    dest = os.path.join(scratch, "id_data")
    print("\n(d) byte copy of the nine files and %s into %s (items 2, 3, 4 run on the copy)" % (AUX, dest))
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    for f in NINE + (AUX,):
        shutil.copyfile(os.path.join(data_dir, f), os.path.join(dest, f))
        got = sha_b(open(os.path.join(dest, f), "rb").read())
        ok = got == hashes[f]["byte_sha256"]
        n += 1
        print("  %-18s copy byte sha256 %s %s" % (f, got, "= source" if ok else "DIFFERS"))
        if not ok:
            bad.append("copy " + f)
    out["data_copy"] = dest

    # ---------------------------------------------------------------- (e) the bare repository's head
    bare = os.path.join(work, "smoke_remote", "leotree2020", "OpenMythos.git")
    r = subprocess.run(["git", "--git-dir", bare, "rev-parse", BRANCH], capture_output=True, text=True)
    print("\n(e) the bare repository %s: %s = %s" % (bare, BRANCH, r.stdout.strip()))
    out["bare_head"] = r.stdout.strip()
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("\nvalues for the later items written to", out_json)
    print("RESULT precheck: %d checks, %d mismatches %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
