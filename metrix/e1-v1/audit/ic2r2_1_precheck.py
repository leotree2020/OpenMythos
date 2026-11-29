#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2: the checks that read the smoke's --work, the smoke's bare
repository, the repository's results/ and the earlier smoke evidence committed in the review tree. They run BEFORE the
drill clone is made, so that after the clone only the clone is read (the request's item 1). Copied from
ic2_1_precheck.py (round 1); changed: (d) extracts the designed run of the round-1 smoke (committed bundle
reports/impl/c2/smoke/smoke_repo.bundle) and of the last stage C smoke (reports/impl/c/smoke_r2/smoke_repo.bundle) for
the comparison of item 2; output file names ic2r2_*.

Written by the data-auditor; nothing of the Executor's code is imported, called or copied.
 (a) --work, names only (os.walk; no file is opened): no file named test_qa.jsonl / general_test.jsonl / d2_test.jsonl;
     the names under --work/data.
 (b) the nine generated non-TEST files of --work/data (they are not TEST): byte SHA-256 and canonical SHA-256 by the
     hashing rule of DATA_MANIFEST.json ("hashing": json.dumps(sort_keys=True, ensure_ascii=False, separators=(',',
     ':'), allow_nan=False); jsonl: one canonical object per line joined by '\\n' plus a final '\\n'; UTF-8; SHA-256),
     compared with the rows of PROTOCOL_FROZEN "生成的非 TEST 数据文件" and DATA_MANIFEST files[*].
     reference_canonical_sha256 of this repository; the three content hashes (facts, pilot_facts, anchor_texts) by the
     rules of the stage A audit (ia_r2_1_bytes_hashes.py). The values are written to <out json> for item 6.
 (c) the repository's metrix/e1-v1/results: git status (with ignored files), git ls-files, existence (names only).
 (d) the designed runs committed in the review tree as bundles: the round-1 smoke of this patch
     (reports/impl/c2/smoke/smoke_repo.bundle) and the last smoke of stage C (reports/impl/c/smoke_r2/smoke_repo.bundle):
     each bundle's smoke/synthetic_gate_m.json is extracted (git clone of the bundle into the scratch directory; only
     that file is read) for the comparison of item 2.
 (e) the run records of the smoke's bare repository (git --git-dir <bare> show <branch>:<path>; the bare repository is
     read before the clone only): every run's checkpoint entries (path, pass, bytes, state_sha256) and the N
     state_sha256 of n_dev_record.json, written to <scratch>/ic2r2_run_checkpoints.json for item 5.
Usage: ic2r2_1_precheck.py <repo root> <work dir> <scratch dir> <out json>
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

    # ---------------------------------------------------------------- (d) earlier designed runs (committed bundles)
    print("\n(d) the designed runs of the round-1 smoke and of the last stage C smoke, from the bundles committed in the "
          "review tree (only smoke/synthetic_gate_m.json is read from each)")
    for key, rel, tag in (("round1_synthetic", "metrix/e1-v1/reports/impl/c2/smoke/smoke_repo.bundle", "round1"),
                          ("stageC_synthetic", "metrix/e1-v1/reports/impl/c/smoke_r2/smoke_repo.bundle", "stageC")):
        bundle = os.path.join(repo, rel)
        rc, so, _ = git(repo, "ls-files", "-s", "--", rel)
        print("  index entry:", so.strip())
        dest = os.path.join(scratch, "ic2r2_%s_bundle_clone" % tag)
        shutil.rmtree(dest, ignore_errors=True)
        r = subprocess.run(["git", "clone", "-q", bundle, dest], capture_output=True, text=True)
        print("  git clone -q <bundle> %s -> rc %d %s" % (dest, r.returncode, r.stderr.strip()))
        rc, head, _ = git(dest, "rev-parse", "HEAD")
        rc2, blob, _ = git(dest, "show", "HEAD:metrix/e1-v1/smoke/synthetic_gate_m.json")
        r1 = os.path.join(scratch, "ic2r2_%s_synthetic_gate_m.json" % tag)
        with open(r1, "w", encoding="utf-8") as f:
            f.write(blob)
        print("  %s bundle HEAD %s; smoke/synthetic_gate_m.json sha256 %s (%d bytes) -> %s" % (
            tag, head.strip(), sha_b(blob.encode("utf-8")), len(blob.encode("utf-8")), r1))
        n += 1
        if rc2 != 0 or not blob:
            bad.append("%s synthetic_gate_m.json not extracted" % tag)
        out[key] = r1
        out[key + "_bundle_head"] = head.strip()

    # ---------------------------------------------------------------- (e) run records of the bare repository
    bare = os.path.join(work, "smoke_remote", "leotree2020", "OpenMythos.git")
    print("\n(e) the run records of the smoke's bare repository (before the clone):", bare)
    br = "metrix-e1-v1-protocol-v1"
    r = subprocess.run(["git", "--git-dir", bare, "rev-parse", br], capture_output=True, text=True)
    print("  %s = %s" % (br, r.stdout.strip()))
    dose = json.load(open(os.path.join(repo, "metrix/e1-v1/DOSE_SPACE.json"), encoding="utf-8"))
    names = []
    for m in ("Z0", "P+", "F", "S", "Y", "L", "A"):
        seeds = dose["controls"][m]["seeds"] if m in ("Z0", "P+") else dose["seeds"]["training_seeds"]
        names += ["%s-seed%d" % (m, s_) for s_ in seeds]
    runs = {}
    for rn in names:
        rel = "metrix/e1-v1/results/runs/%s.json" % rn
        r = subprocess.run(["git", "--git-dir", bare, "show", "%s:%s" % (br, rel)], capture_output=True)
        n += 1
        if r.returncode != 0:
            bad.append("run record %s not in the bare repository" % rn)
            continue
        rec = json.loads(r.stdout.decode("utf-8"))
        runs[rn] = {"method": rec["method"], "seed": rec["seed"], "checkpoints": rec["checkpoints"],
                    "dose_points": [{"pass": dp["pass"], "dose_index": dp["dose_index"], "checkpoint": dp["checkpoint"]}
                                    for dp in rec["dose_points"]], "base_state_sha256": rec.get("base_state_sha256")}
        print("  %-11s %d checkpoint(s): %s" % (rn, len(rec["checkpoints"]), ", ".join(
            "pass %s %s" % (c.get("pass"), os.path.basename(c.get("path", "?"))) for c in rec["checkpoints"]) or "-"))
    r = subprocess.run(["git", "--git-dir", bare, "show", "%s:metrix/e1-v1/results/n_dev_record.json" % br],
                       capture_output=True)
    nsha = json.loads(r.stdout.decode("utf-8"))["state_sha256"] if r.returncode == 0 else None
    print("  n_dev_record.json state_sha256 (N):", nsha)
    r = subprocess.run(["git", "--git-dir", bare, "show", "%s:metrix/e1-v1/results/preflight_record.json" % br],
                       capture_output=True)
    pre_ck = json.loads(r.stdout.decode("utf-8")).get("preflight", {}).get("checkpoint") if r.returncode == 0 else None
    print("  preflight_record.json preflight.checkpoint:", {k: v for k, v in (pre_ck or {}).items()
                                                            if k in ("path", "state_sha256", "bytes", "pass")})
    ck_json = os.path.join(scratch, "ic2r2_run_checkpoints.json")
    with open(ck_json, "w", encoding="utf-8") as f:
        json.dump({"branch_head": subprocess.run(["git", "--git-dir", bare, "rev-parse", br], capture_output=True,
                                                 text=True).stdout.strip(),
                   "runs": runs, "n_state_sha256": nsha, "preflight_checkpoint": pre_ck}, f, indent=1, sort_keys=True)
    print("  written:", ck_json)
    out["run_checkpoints"] = ck_json
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1, sort_keys=True)
    print("\nvalues for items 2, 4 and 6 written to", out_json)
    print("RESULT precheck: %d checks, %d mismatches %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
