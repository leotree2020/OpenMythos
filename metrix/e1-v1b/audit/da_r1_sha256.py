#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft), item C: byte sha256 of the three
copied JSON vs the v1 freeze commit, PROTOCOL_FROZEN, the draft table and the
Executor's copied_json_sha256.txt; v1 protocol unchanged between the freeze
commit and HEAD. Written from scratch; uses only git plumbing and hashlib.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_sha256.py   (repo root)
"""
import hashlib
import os
import re
import subprocess

ROOT = os.getcwd()
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
START = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
EXPECTED_TREE = "15a3ed20a498a3a086315547a836dc5bff70beb2"
NAMES = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
V1_FILES = ["METRIX_E1V1_PROTOCOL.md"] + NAMES + ["DOSE_SPACE.json"]
problems = []


def git(*args, binary=False):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {r.stderr.decode()}")
    return r.stdout if binary else r.stdout.decode()


def h(b):
    return hashlib.sha256(b).hexdigest()


def check(label, cond):
    print(f"   {'OK ' if cond else 'BAD'} {label}")
    if not cond:
        problems.append(label)


print("# data-auditor round 1: item C (sha256 of copied JSON; v1 protocol unchanged)")
head = git("rev-parse", "HEAD").strip()
tree = git("write-tree").strip()
print(f"HEAD {head}")
print(f"git write-tree (index) {tree}")
check(f"index tree == {EXPECTED_TREE} (tree named in the call)", tree == EXPECTED_TREE)
anc = subprocess.run(["git", "merge-base", "--is-ancestor", FREEZE, "HEAD"], cwd=ROOT).returncode == 0
check(f"freeze commit {FREEZE} is an ancestor of HEAD", anc)
anc2 = subprocess.run(["git", "merge-base", "--is-ancestor", START, "HEAD"], cwd=ROOT).returncode == 0
check(f"start commit {START} is an ancestor of HEAD", anc2)
staged = git("diff", "--cached", "--name-status", "HEAD").splitlines()
print("staged changes vs HEAD:")
for ln in staged:
    print("   ", ln)
check("every staged change is an Added file under metrix/e1-v1b/",
      all(ln.split("\t")[0] == "A" and ln.split("\t")[1].startswith("metrix/e1-v1b/") for ln in staged))

# PROTOCOL_FROZEN values (working tree and HEAD blob must agree)
pf_wt = open(os.path.join(ROOT, "metrix/e1-v1/PROTOCOL_FROZEN"), "rb").read()
pf_head = git("cat-file", "blob", f"HEAD:metrix/e1-v1/PROTOCOL_FROZEN", binary=True)
check("metrix/e1-v1/PROTOCOL_FROZEN working tree == HEAD blob", pf_wt == pf_head)
pf = {}
for m in re.finditer(r"^([0-9a-f]{64})  metrix/e1-v1/(\S+)$", pf_wt.decode("utf-8"), re.M):
    pf[m.group(2)] = m.group(1)
print("PROTOCOL_FROZEN sha256 block:", pf)

# draft table values
draft = open(os.path.join(ROOT, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md"), encoding="utf-8").read()
draft_vals = {}
for n in NAMES:
    m = re.search(r"\|\s*`" + re.escape(n) + r"`\s*\|\s*`([0-9a-f]{64})`\s*\|", draft)
    draft_vals[n] = m.group(1) if m else None
m = re.search(r"文件字节 SHA-256 `([0-9a-f]{64})`", draft)
draft_v1proto = m.group(1) if m else None
print("draft table:", draft_vals, "; draft header v1 protocol sha256:", draft_v1proto)

# Executor's record
rec = open(os.path.join(ROOT, "metrix/e1-v1b/reports/authoring/copied_json_sha256.txt"), encoding="utf-8").read()
rec_vals = {}
for n in NAMES:
    m = re.search(re.escape(n) + r" v1b_copy=([0-9a-f]{64}) freeze_commit=([0-9a-f]{64}) PROTOCOL_FROZEN=([0-9a-f]{64})", rec)
    rec_vals[n] = m.groups() if m else None

print()
print("## C1. three copied JSON")
for n in NAMES:
    wt = open(os.path.join(ROOT, "metrix/e1-v1b", n), "rb").read()
    idx = git("cat-file", "blob", f":metrix/e1-v1b/{n}", binary=True)
    frz = git("cat-file", "blob", f"{FREEZE}:metrix/e1-v1/{n}", binary=True)
    v1head = git("cat-file", "blob", f"HEAD:metrix/e1-v1/{n}", binary=True)
    v1wt = open(os.path.join(ROOT, "metrix/e1-v1", n), "rb").read()
    print(f"{n}:")
    print(f"   e1-v1b working tree   {h(wt)} ({len(wt)} bytes)")
    print(f"   e1-v1b index (staged) {h(idx)} ({len(idx)} bytes)")
    print(f"   v1 freeze commit blob {h(frz)} ({len(frz)} bytes)")
    print(f"   v1 HEAD blob          {h(v1head)}")
    print(f"   v1 working tree       {h(v1wt)}")
    print(f"   PROTOCOL_FROZEN       {pf.get(n)}")
    print(f"   draft table           {draft_vals.get(n)}")
    print(f"   Executor record       {rec_vals.get(n)}")
    check(f"{n}: working tree bytes == index bytes == freeze-commit bytes", wt == idx == frz)
    check(f"{n}: all hashes equal PROTOCOL_FROZEN", len({h(wt), h(idx), h(frz), h(v1head), h(v1wt), pf.get(n)}) == 1)
    check(f"{n}: draft table value equals", draft_vals.get(n) == h(frz))
    check(f"{n}: Executor record (v1b_copy, freeze_commit, PROTOCOL_FROZEN) equals",
          rec_vals.get(n) == (h(frz), h(frz), h(frz)))

print()
print("## C2. v1 protocol (and the other v1 frozen files) between the freeze commit and HEAD")
for n in V1_FILES:
    p = f"metrix/e1-v1/{n}"
    frz = git("cat-file", "blob", f"{FREEZE}:{p}", binary=True)
    hd = git("cat-file", "blob", f"HEAD:{p}", binary=True)
    wt = open(os.path.join(ROOT, p), "rb").read()
    log = git("log", "--oneline", f"{FREEZE}..HEAD", "--", p).strip()
    diff = git("diff", "--stat", FREEZE, "HEAD", "--", p).strip()
    print(f"{p}: freeze {h(frz)} HEAD {h(hd)} worktree {h(wt)} PROTOCOL_FROZEN {pf.get(n)}")
    print(f"   git log {FREEZE[:8]}..HEAD -- {p}: {log!r}")
    print(f"   git diff --stat {FREEZE[:8]} HEAD -- {p}: {diff!r}")
    check(f"{p}: freeze == HEAD == worktree == PROTOCOL_FROZEN; no commit touches it after the freeze",
          frz == hd == wt and h(frz) == pf.get(n) and log == "" and diff == "")
check("draft header's v1 protocol sha256 == PROTOCOL_FROZEN value",
      draft_v1proto == pf.get("METRIX_E1V1_PROTOCOL.md"))
check("draft does not ship DOSE_SPACE.json in metrix/e1-v1b/",
      not os.path.exists(os.path.join(ROOT, "metrix/e1-v1b/DOSE_SPACE.json")))

print()
print(f"PROBLEMS: {len(problems)}")
for p in problems:
    print("   ", p)
print("RESULT:", "OK" if not problems else "PROBLEMS FOUND")
