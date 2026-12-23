#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 2, round 1, part D (scope of the change and data hashes).

(1) Between c7ef183 and the audited tree 93958045 nothing outside metrix/e1-v1b/ changed; the protocol's own
    change-scope check (start commit a8de7a43) still gives an empty list; the index equals the audited tree.
(2) Every 64-hex string (data hashes, sha256) in the protocol and the three manifests (and, as an extra, in
    TARGET_SPACE.json) is the same multiset as at c7ef183. 40-hex strings (git object names) are listed separately.

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import collections
import datetime
import os
import platform
import re
import socket
import subprocess

ROOT = "/home/user/OpenMythos"
TREE = "939580450907214d3410f4102ea0b4aedae53ab2"
BASE = "c7ef183d459115f63b9abfd068cd7cb4e3d5ef33"
START = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
PROBLEMS = []
D = "metrix/e1-v1b/"


def git(*args):
    env = dict(os.environ, TZ="UTC")      # commit times printed in UTC
    return subprocess.run(["git", "-C", ROOT] + list(args), check=True, capture_output=True, env=env).stdout.decode("utf-8")


print("# data-auditor da_rev2_r1_d_scope.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s; base %s" % (TREE, BASE))
print()

print("=== D1. scope of the change ===")
ns = git("diff-tree", "-r", "--name-status", BASE, TREE).strip().split("\n")
print("$ git diff-tree -r --name-status %s %s" % (BASE, TREE))
for l in ns:
    print("  " + l)
outside = [l for l in ns if not l.split("\t")[-1].startswith(D)]
print("  paths outside %s: %s" % (D, outside))
ex1 = git("diff", "--name-only", BASE, TREE, "--", ".", ":(exclude)metrix/e1-v1b").strip()
print("$ git diff --name-only %s %s -- . ':(exclude)metrix/e1-v1b'  ->  %r" % (BASE[:7], TREE[:8], ex1))
ex2 = git("diff", "--name-only", START, TREE, "--", ".", ":(exclude)metrix/e1-v1b").strip()
print("$ git diff --name-only %s %s -- . ':(exclude)metrix/e1-v1b'  ->  %r (protocol section 0 change-scope check)" % (START[:8], TREE[:8], ex2))
idx = git("diff", "--cached", "--name-only", TREE).strip()
print("$ git diff --cached --name-only %s  ->  %r (index equals the audited tree)" % (TREE[:8], idx))
head = git("rev-parse", "HEAD").strip()
parent = git("rev-parse", "HEAD^").strip()
print("$ git rev-parse HEAD HEAD^  ->  %s %s (HEAD = evidence commit; its parent must be c7ef183: %s)" % (head, parent, parent == BASE))
ev = git("diff-tree", "-r", "--name-status", BASE, head).strip()
print("$ git diff-tree -r --name-status %s HEAD  ->  %r (evidence commit adds only the order record)" % (BASE[:7], ev))
inside = [l.split("\t")[-1] for l in ns]
print("  changed paths inside %s: protocol %s, TARGET_SPACE %s, three manifests %s" % (
    D, D + "METRIX_E1V1B_PROTOCOL.md" in inside, D + "TARGET_SPACE.json" in inside,
    [f for f in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json") if D + f in inside] or "none"))
if outside or ex1 or ex2 or idx or parent != BASE or ev != "A\t" + D + "tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md":
    PROBLEMS.append("D1 scope")
print()

print("=== D2. 64-hex strings (data hashes) at c7ef183 vs the audited tree ===")
H64 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{64}(?![0-9a-fA-F])")
H40 = re.compile(r"(?<![0-9a-fA-F])[0-9a-f]{40}(?![0-9a-fA-F])")
for f in ("METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json"):
    a = git("cat-file", "-p", "%s:%s%s" % (BASE, D, f))
    b = git("cat-file", "-p", "%s:%s%s" % (TREE, D, f))
    ca, cb = collections.Counter(H64.findall(a)), collections.Counter(H64.findall(b))
    same = ca == cb
    print("  %-26s 64-hex: c7ef183 %3d (%3d distinct)  tree %3d (%3d distinct)  identical multiset %s%s" % (
        f, sum(ca.values()), len(ca), sum(cb.values()), len(cb), same, "" if f != "TARGET_SPACE.json" else "   (extra)"))
    if not same:
        print("    only in c7ef183: %s" % sorted((ca - cb).elements()))
        print("    only in tree:    %s" % sorted((cb - ca).elements()))
        PROBLEMS.append("D2 64-hex " + f)
    ga, gb = collections.Counter(H40.findall(a)), collections.Counter(H40.findall(b))
    if ga != gb:
        print("    40-hex (git object names), added in the tree: %s; removed: %s" % (sorted(set(gb) - set(ga)), sorted(set(ga) - set(gb))))
print()

print("=== D3. the git object names added to section 17 (revision-1 row) ===")
import hashlib  # noqa: E402
r1c, r1t, rep = "31bee3f3de0f23431a0e349c7b813e38334d3ecb", "1154ce89a3b6118c9f118ad4302d08a1894be167", BASE
ct = git("log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%d %H:%M:%S", r1c).strip()
tree_of = git("rev-parse", r1c + "^{tree}").strip()
has_obj = subprocess.run(["git", "-C", ROOT, "cat-file", "-e", r1t], capture_output=True).returncode == 0
print("  %s: type %s; commit time (UTC) %s; its tree %s; object %s present in this clone: %s" % (
    r1c[:8], git("cat-file", "-t", r1c).strip(), ct, tree_of[:8], r1t[:8], has_obj))
print("  commit subject: %s" % git("log", "-1", "--format=%s", r1c).strip())


def tree_hash_without(commit, drop):
    """git tree hash of <commit>^{tree} with the paths matched by drop() removed, computed in Python (no object written)."""
    ents = []
    for l in git("ls-tree", "-r", "--full-tree", commit).strip().split("\n"):
        meta, path = l.split("\t", 1)
        mode, typ, oid = meta.split()
        if not drop(path):
            ents.append((path, mode, oid))
    root = {}
    for path, mode, oid in ents:
        parts = path.split("/")
        d = root
        for x in parts[:-1]:
            d = d.setdefault(x, {})
        d[parts[-1]] = (mode, oid)

    def h(d):
        items = []
        for name, v in d.items():
            if isinstance(v, dict):
                items.append((name + "/", b"40000 " + name.encode() + b"\0" + bytes.fromhex(h(v))))
            else:
                items.append((name, v[0].encode() + b" " + name.encode() + b"\0" + bytes.fromhex(v[1])))
        body = b"".join(x[1] for x in sorted(items, key=lambda x: x[0].encode()))
        return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()
    return h(root)


self_test = tree_hash_without(r1c, lambda p: False)
print("  self-test: recomputed tree hash of %s with nothing removed = %s (equals git: %s)" % (r1c[:8], self_test, self_test == tree_of))
dropped = [l.split("\t", 1)[1] for l in git("diff-tree", "-r", "--name-status", r1c + "^", r1c).strip().split("\n")
           if l.split("\t", 1)[1].startswith((D + "reviews/tree-1154ce89a3b6/", D + "audit/da_rev1_r1_"))]
print("  %s adds %d review records (reviews/tree-1154ce89a3b6/*, audit/da_rev1_r1_*)" % (r1c[:8], len(dropped)))
rebuilt = tree_hash_without(r1c, lambda p: p in dropped)
print("  tree of %s without those review records = %s (= reviewed tree %s: %s)" % (r1c[:8], rebuilt, r1t[:8], rebuilt == r1t))
print("  %s: type %s; parent of HEAD: %s" % (rep[:8], git("cat-file", "-t", rep).strip(), git("rev-parse", "HEAD^").strip() == rep))
proto = git("cat-file", "-p", "%s:%sMETRIX_E1V1B_PROTOCOL.md" % (TREE, D))
row = [l for l in proto.split("\n") if l.startswith("| v1b(草案,修订 1) |")][0]
ok3 = ("| %s(修订提交的提交时间) | `%s`(被审查的树 `%s`" % (ct, r1c, r1t)) in row and ("报告提交 `%s`" % rep) in row
print("  section 17 revision-1 row states this commit time, commit, reviewed tree and report commit: %s" % ok3)
if not (ok3 and self_test == tree_of and rebuilt == r1t):
    PROBLEMS.append("D3 section 17 revision-1 row")
print()
print("problems: %d %s" % (len(PROBLEMS), PROBLEMS))
print("RESULT: %s" % ("PASS" if not PROBLEMS else "MISMATCH"))
