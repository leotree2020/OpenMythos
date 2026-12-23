#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 1, round 1, part D.

(1) The three copied JSON files in the staged tree 1154ce89 are byte-identical to the v1 frozen commit
    9a19e70e (metrix/e1-v1/<same name>), and their sha256 equal the values written in the protocol section 0.
(2) The staged changes relative to 15577d8 are only under metrix/e1-v1b/; nothing outside metrix/e1-v1b/
    differs from the start commit a8de7a43 (protocol section 0 'change scope').
(3) Revision-1 item 8: TARGET_SPACE.json reported_values contain the compute accounting at the end of F@d0, S,
    Y, Z0, P+, consistent with protocol section 11.

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import datetime
import hashlib
import json
import platform
import socket
import subprocess

ROOT = "/home/user/OpenMythos"
BASE = "15577d89cfddba7d8522829a4cbc2c651fac2d3f"
TREE = "1154ce89a3b6118c9f118ad4302d08a1894be167"
V1 = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
START = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
PROBLEMS = []


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), check=True, capture_output=True).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


print("# data-auditor da_rev1_r1_d_files.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s" % TREE)
print("$ git write-tree  ->  %s" % git("write-tree").decode().strip())
print()

print("=== D1. three copied JSON files: staged tree vs v1 frozen commit %s ===" % V1[:8])
proto = git("cat-file", "-p", TREE + ":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md").decode()
for name in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    t = git("cat-file", "-p", "%s:metrix/e1-v1b/%s" % (TREE, name))
    v = git("cat-file", "-p", "%s:metrix/e1-v1/%s" % (V1, name))
    w = open("%s/metrix/e1-v1b/%s" % (ROOT, name), "rb").read()
    b = git("cat-file", "-p", "%s:metrix/e1-v1b/%s" % (BASE, name))
    stated = "| `%s` | `%s` |" % (name, sha(v)) in proto
    print("  %-21s tree %s  v1-frozen %s  bytes-equal %s  working-tree equal %s  15577d8 equal %s  sha256 in protocol section 0 %s"
          % (name, sha(t), sha(v), t == v, w == t, b == t, stated))
    if not (t == v and w == t and stated):
        PROBLEMS.append("D1 %s" % name)
print()

print("=== D2. scope of the staged changes ===")
cached = git("diff", "--cached", "--name-status", BASE).decode().strip().split("\n")
print("$ git diff --cached --name-status %s" % BASE)
for l in cached:
    print("  " + l)
outside = [l for l in cached if not l.split("\t")[-1].startswith("metrix/e1-v1b/")]
print("  paths outside metrix/e1-v1b/: %s" % outside)
tree_diff = git("diff-tree", "-r", "--name-status", BASE, TREE).decode().strip().split("\n")
print("$ git diff-tree -r --name-status %s %s  (identical list: %s)" % (BASE[:7], TREE[:8], [x for x in tree_diff] == cached))
unstaged = git("diff", "--name-only").decode().strip()
print("$ git diff --name-only (unstaged changes to tracked files): %r" % unstaged)
scope = git("diff", "--name-only", START, TREE, "--", ".", ":(exclude)metrix/e1-v1b").decode().strip()
print("$ git diff --name-only %s %s -- . ':(exclude)metrix/e1-v1b'  -> %r (protocol section 0 change-scope check)" % (START[:8], TREE[:8], scope))
if outside or scope or unstaged:
    PROBLEMS.append("D2 scope")
print()

print("=== D3. revision-1 item 8: compute accounting at the end of F@d0, S, Y, Z0, P+ in the report list ===")
ts = json.loads(git("cat-file", "-p", TREE + ":metrix/e1-v1b/TARGET_SPACE.json"))
ts_old = json.loads(git("cat-file", "-p", BASE + ":metrix/e1-v1b/TARGET_SPACE.json"))
runs_new = [r for r in ts["reported_values"] if r["file"] == "metrix/e1-v1b/results/runs/<run>.json"][0]
runs_old = [r for r in ts_old["reported_values"] if r["file"] == "metrix/e1-v1b/results/runs/<run>.json"][0]
print("  15577d8 reported_values[runs].value: %s" % runs_old["value"])
print("  tree    reported_values[runs].value: %s" % runs_new["value"])
print("  tree    reported_values[runs].field: %s" % runs_new["field"])
print("  tree    compute_matching.recorded:   %s" % ts["compute_matching"]["recorded"])
sec11 = [l for l in proto.split("\n") if l.startswith("算力记录的算法沿用 Pilot 第 10 节与解释 B18")][0]
print("  protocol section 11 (after the table): %s" % sec11)
checks = [
    ("section 11 requires accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+",
     "每次学习量检查、每个 s_t,以及 F@d0、S、Y、Z0、P+ 的训练结束时,记录累计的事实 token、锚文本 token、步数、FLOPs 与 wall-clock" in sec11),
    ("reported_values[runs] lists that accounting (every check, every s_t, end of F@d0, S, Y, Z0, P+)",
     "compute accounting at every check, every s_t and at the end of F@d0, S, Y, Z0, P+" in runs_new["value"]),
    ("reported_values[runs] field list contains 'accounting'", "accounting" in runs_new["field"]),
    ("compute_matching.recorded names the five quantities and the end of F@d0, S, Y, Z0, P+",
     "cumulative fact tokens, anchor tokens, steps, FLOPs and wall-clock at every check, every s_t and at the end of F@d0, S, Y, Z0, P+" in ts["compute_matching"]["recorded"]),
    ("the 15577d8 list lacked it (the B2-1 finding)", "at the end of F@d0, S, Y, Z0, P+" not in runs_old["value"].split("compute accounting")[-1][:80]),
    ("L selection record lists compute accounting (protocol 6.9 '算力记录')",
     "compute accounting" in [r for r in ts["reported_values"] if r["file"] == "metrix/e1-v1b/results/l_selection_record.json"][0]["value"]),
    ("'every training run' covers F@d0, S, Y, Z0, P+ (all write results/runs/<run>.json; runs entry 'every training run')",
     runs_new["value"].startswith("every training run")),
]
for lab, ok in checks:
    print("  %-100s %s" % (lab, ok))
    if not ok:
        PROBLEMS.append("D3 " + lab)
print()
print("problems: %s" % PROBLEMS)
print("RESULT: %s" % ("PASS" if not PROBLEMS else "SEE PROBLEMS"))
