#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2 (staged tree 036691bc): the checks that read the smoke's --work,
the repository's results/ and the round-1 smoke evidence. They run BEFORE the drill clone is made, so that after the
clone only the clone is read (the request's item 1).

Written by the data-auditor; nothing of the Executor's code is imported, called or copied.
 (a) --work, names only (os.walk; no file is opened): no file named test_qa.jsonl / general_test.jsonl / d2_test.jsonl;
     the names under --work/data.
 (b) the nine generated non-TEST files of --work/data (they are not TEST): byte SHA-256 and canonical SHA-256 by the
     hashing rule of DATA_MANIFEST.json ("hashing": json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',
     ':'), allow_nan=False); jsonl: one canonical object per line joined by '\\n' plus a final '\\n'; UTF-8; SHA-256),
     compared with the rows of PROTOCOL_FROZEN "生成的非 TEST 数据文件" and DATA_MANIFEST files[*].
     reference_canonical_sha256 of this repository; the three content hashes (facts, pilot_facts, anchor_texts) by the
     rules of the stage A audit (ia_r2_1_bytes_hashes.py). The values are written to <out json> for item 4.
 (c) the repository's metrix/e1-v1/results: git status (with ignored files), git ls-files, existence (names only).
 (d) the round-1 smoke evidence committed in the review tree (reports/impl/c/smoke/smoke_repo.bundle): its
     smoke/synthetic_gate_m.json is extracted (git clone of the bundle into the scratch directory; only that file is
     read) for the comparison of item 2.
Usage: ic_w2r2_1_precheck.py <repo root> <work dir> <scratch dir> <out json>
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
    out["work_files"], out["work_test_named"], out["data_names"] = nfiles, found, names

    # ---------------------------------------------------------------- (b) the nine files of --work/data
    pf = open(os.path.join(repo, "metrix/e1-v1/PROTOCOL_FROZEN"), encoding="utf-8").read()
    dm = json.load(open(os.path.join(repo, "metrix/e1-v1/DATA_MANIFEST.json"), encoding="utf-8"))
    tab = section(pf, "### 生成的非 TEST 数据文件")
    ref = {}
    for f, h, kind in re.findall(r"^\| `([^`]+)`(?:\(ARC,未采用的备选\))? \| `([0-9a-f]{64})` \| ([^|]+) \|", tab, re.M):
        if "只作记录" not in kind:
            ref[f] = h
    print("\n(b) the nine generated non-TEST files of --work/data: canonical SHA-256 (DATA_MANIFEST hashing rule) vs "
          "PROTOCOL_FROZEN and DATA_MANIFEST reference_canonical_sha256 (review repository)")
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
            print("  %-18s rows %4d canonical %s (auxiliary V1-I3; checked through the pilot_facts content hash)" % (f, len(obj), c))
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
            ("anchor_texts", "锚文本 512 篇解码文本", sha_b(canon([d["text"] for d in content["anchor_text.jsonl"]]).encode("utf-8")),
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
                 ("log", "--all", "--oneline", "--", "metrix/e1-v1/results")):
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

    # ---------------------------------------------------------------- (d) round-1 designed run (committed bundle)
    print("\n(d) the round-1 designed run, from the round-1 bundle committed in the review tree")
    bundle = os.path.join(repo, "metrix/e1-v1/reports/impl/c/smoke/smoke_repo.bundle")
    rc, so, _ = git(repo, "ls-files", "-s", "--", "metrix/e1-v1/reports/impl/c/smoke/smoke_repo.bundle")
    print("  index entry:", so.strip())
    dest = os.path.join(scratch, "w2r2_round1_bundle_clone")
    shutil.rmtree(dest, ignore_errors=True)
    r = subprocess.run(["git", "clone", "-q", bundle, dest], capture_output=True, text=True)
    print("  git clone -q <bundle> %s -> rc %d %s" % (dest, r.returncode, r.stderr.strip()))
    rc, head, _ = git(dest, "rev-parse", "HEAD")
    rc2, blob, _ = git(dest, "show", "HEAD:metrix/e1-v1/smoke/synthetic_gate_m.json")
    r1 = os.path.join(scratch, "w2r2_round1_synthetic_gate_m.json")
    with open(r1, "w", encoding="utf-8") as f:
        f.write(blob)
    print("  round-1 bundle HEAD %s; smoke/synthetic_gate_m.json sha256 %s (%d bytes) -> %s" % (
        head.strip(), sha_b(blob.encode("utf-8")), len(blob.encode("utf-8")), r1))
    n += 1
    if rc2 != 0 or not blob:
        bad.append("round-1 synthetic_gate_m.json not extracted")
    out["round1_synthetic"] = r1
    out["round1_bundle_head"] = head.strip()
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("\nvalues for items 2-4 written to", out_json)
    print("RESULT precheck: %d checks, %d mismatches %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
