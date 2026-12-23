# data-auditor round 2 (METRIX-E1-V1B draft, staged tree 2ceb37be), item A.
# Written by the data-auditor for this round. Uses only git (subprocess) and hashlib; no Executor code is imported,
# called or copied. Reads no TEST data, loads no tokenizer and no model.
#
# Checks:
#  A1. HEAD, index tree and the trees named in the call; the round-1 tree vs the ef10465 tree.
#  A2. every staged change (index vs HEAD) is under metrix/e1-v1b/; nothing outside metrix/e1-v1b/ differs from the
#      start commit a8de7a43 in the index (draft section 0 "改动范围").
#  A3. the three copied JSON: working tree bytes == index bytes == freeze-commit blob of metrix/e1-v1/<f>
#      == HEAD blobs; sha256 == metrix/e1-v1/PROTOCOL_FROZEN == draft section 0 table (index blob).
#  A4. the v1 protocol and the four v1 JSON: no commit after the freeze touches them; freeze blob == HEAD blob
#      == index blob == working tree bytes; sha256 == PROTOCOL_FROZEN; draft header's v1 sha256 == PROTOCOL_FROZEN.
#  A5. the whole metrix/e1-v1/ directory: no staged or unstaged change, no untracked file.
#  A6. the review input patch file equals `git diff --cached ef10465` (byte comparison).
import hashlib
import re
import subprocess
import sys

REPO = "/home/user/OpenMythos"
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
START = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
DRAFT_COMMIT = "ef10465b9631c6b650c88dd80c8bf96828373578"
TREE_R1 = "15a3ed20a498a3a086315547a836dc5bff70beb2"
TREE_R2 = "2ceb37be1ae0b31dcc114ec708ecc6c6bc551956"
COPIED = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
V1_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
            "DAMAGE_MANIFEST.json"]
PATCH = "metrix/e1-v1b/reviews/tree-2ceb37be1ae0/input_diff_ef10465_to_tree-2ceb37be.patch"

problems = []


def git(*args, binary=False):
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.decode()))
    return r.stdout if binary else r.stdout.decode()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(ok, msg):
    print("   %s  %s" % ("OK  " if ok else "FAIL", msg))
    if not ok:
        problems.append(msg)


print("# data-auditor round 2, item A: copied JSON bytes, v1 files unchanged, staged changes only under metrix/e1-v1b/")
print("$ git rev-parse HEAD ->", git("rev-parse", "HEAD").strip())
head = git("rev-parse", "HEAD").strip()
index_tree = git("write-tree").strip()
print("$ git write-tree ->", index_tree)

print("\n## A1. commits and trees")
check(head == DRAFT_COMMIT, "HEAD == ef10465b9631c6b650c88dd80c8bf96828373578 (draft commit named in the call)")
check(index_tree == TREE_R2, "index tree == %s (tree named in the call)" % TREE_R2)
draft_tree = git("rev-parse", DRAFT_COMMIT + "^{tree}").strip()
print("   ef10465 tree:", draft_tree)
ds = git("diff-tree", "-r", "--name-status", TREE_R1, draft_tree).splitlines()
print("   $ git diff-tree -r --name-status %s %s  (round-1 tree -> ef10465 tree): %d lines" % (TREE_R1[:12], draft_tree[:12], len(ds)))
for line in ds:
    print("     " + line)
only_review_records = all(
    l.startswith("A\t") and (l.split("\t")[1].startswith("metrix/e1-v1b/audit/da_r1_")
                             or l.startswith("A\tmetrix/e1-v1b/reviews/tree-15a3ed20a498/")) for l in ds)
check(only_review_records, "ef10465 = round-1 tree 15a3ed20 plus added review records only (audit/da_r1_*, reviews/tree-15a3ed20a498/*)")
anc = subprocess.run(["git", "-C", REPO, "merge-base", "--is-ancestor", FREEZE, head]).returncode == 0
check(anc, "freeze commit %s is an ancestor of HEAD" % FREEZE)

print("\n## A2. scope of the staged changes")
staged = git("diff", "--cached", "--name-status", "HEAD").splitlines()
print("   $ git diff --cached --name-status HEAD")
for line in staged:
    print("     " + line)
check(len(staged) > 0 and all(l.split("\t")[-1].startswith("metrix/e1-v1b/") for l in staged),
      "every staged change (%d) is under metrix/e1-v1b/" % len(staged))
outside = git("diff", "--cached", "--name-only", START, "--", ".", ":(exclude)metrix/e1-v1b").splitlines()
print("   $ git diff --cached --name-only %s -- . ':(exclude)metrix/e1-v1b' -> %d lines %s" % (START[:8], len(outside), outside))
check(outside == [], "index vs start commit a8de7a43: no difference outside metrix/e1-v1b/")
outside_head = git("diff", "--name-only", START, head, "--", ".", ":(exclude)metrix/e1-v1b").splitlines()
print("   $ git diff --name-only %s HEAD -- . ':(exclude)metrix/e1-v1b' -> %d lines %s" % (START[:8], len(outside_head), outside_head))
check(outside_head == [], "HEAD vs start commit a8de7a43: no difference outside metrix/e1-v1b/")

# PROTOCOL_FROZEN values (HEAD blob and working tree must agree)
pf_head = git("cat-file", "blob", "HEAD:metrix/e1-v1/PROTOCOL_FROZEN", binary=True)
pf_wt = open(REPO + "/metrix/e1-v1/PROTOCOL_FROZEN", "rb").read()
check(pf_head == pf_wt, "metrix/e1-v1/PROTOCOL_FROZEN: working tree bytes == HEAD blob")
frozen = {}
for m in re.finditer(r"^([0-9a-f]{64})  (metrix/e1-v1/[A-Za-z_0-9.]+)$", pf_head.decode(), re.M):
    frozen[m.group(2)] = m.group(1)
print("   PROTOCOL_FROZEN sha256 lines parsed: %d" % len(frozen))
for k, v in sorted(frozen.items()):
    print("     %s  %s" % (v, k))

draft_idx = git("cat-file", "blob", ":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md", binary=True).decode()

print("\n## A3. the three copied JSON")
for f in COPIED:
    wt = open(REPO + "/metrix/e1-v1b/" + f, "rb").read()
    idx = git("cat-file", "blob", ":metrix/e1-v1b/" + f, binary=True)
    hb = git("cat-file", "blob", "HEAD:metrix/e1-v1b/" + f, binary=True)
    fz = git("cat-file", "blob", "%s:metrix/e1-v1/%s" % (FREEZE, f), binary=True)
    v1h = git("cat-file", "blob", "HEAD:metrix/e1-v1/" + f, binary=True)
    pf = frozen.get("metrix/e1-v1/" + f)
    m = re.search(r"\| `%s` \| `([0-9a-f]{64})` \|" % re.escape(f), draft_idx)
    dv = m.group(1) if m else None
    print("   %s: e1-v1b worktree %s | index %s | e1-v1b HEAD %s | v1 freeze blob %s | v1 HEAD %s | PROTOCOL_FROZEN %s | draft table %s | bytes %d"
          % (f, sha(wt), sha(idx), sha(hb), sha(fz), sha(v1h), pf, dv, len(wt)))
    check(wt == idx == hb == fz == v1h, "%s: worktree bytes == index bytes == e1-v1b HEAD == v1 freeze blob == v1 HEAD blob" % f)
    check(sha(fz) == pf == dv, "%s: sha256 == PROTOCOL_FROZEN value == draft section 0 table value" % f)
    idx_blob = git("rev-parse", ":metrix/e1-v1b/" + f).strip()
    fz_blob = git("rev-parse", "%s:metrix/e1-v1/%s" % (FREEZE, f)).strip()
    check(idx_blob == fz_blob, "%s: git blob id index %s == freeze %s" % (f, idx_blob[:12], fz_blob[:12]))

print("\n## A4. v1 protocol and the four v1 JSON between the freeze commit and HEAD (and index, working tree)")
for f in V1_FILES:
    p = "metrix/e1-v1/" + f
    log = git("log", "--oneline", "%s..HEAD" % FREEZE, "--", p).strip()
    dif = git("diff", "--stat", FREEZE, "HEAD", "--", p).strip()
    dif_idx = git("diff", "--cached", "--stat", FREEZE, "--", p).strip()
    fz = git("cat-file", "blob", "%s:%s" % (FREEZE, p), binary=True)
    hb = git("cat-file", "blob", "HEAD:" + p, binary=True)
    idx = git("cat-file", "blob", ":" + p, binary=True)
    wt = open(REPO + "/" + p, "rb").read()
    print("   %s: freeze %s HEAD %s index %s worktree %s PROTOCOL_FROZEN %s" % (p, sha(fz), sha(hb), sha(idx), sha(wt), frozen.get(p)))
    print("     git log --oneline %s..HEAD -- %s: %r" % (FREEZE[:8], p, log))
    print("     git diff --stat %s HEAD -- %s: %r" % (FREEZE[:8], p, dif))
    print("     git diff --cached --stat %s -- %s: %r" % (FREEZE[:8], p, dif_idx))
    check(log == "" and dif == "" and dif_idx == "", "%s: no commit after the freeze touches it; freeze vs HEAD and freeze vs index: no diff" % p)
    check(fz == hb == idx == wt and sha(fz) == frozen.get(p), "%s: freeze == HEAD == index == worktree bytes; sha256 == PROTOCOL_FROZEN" % p)
m = re.search(r"文件字节 SHA-256 `([0-9a-f]{64})`", draft_idx)
check(m is not None and m.group(1) == frozen["metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"],
      "draft header's v1 protocol sha256 %s == PROTOCOL_FROZEN value" % (m.group(1) if m else None))
check("DOSE_SPACE.json" not in git("ls-files", "metrix/e1-v1b/"), "metrix/e1-v1b/ in the index does not contain DOSE_SPACE.json")

print("\n## A5. metrix/e1-v1/ as a whole")
st = git("status", "--porcelain", "--untracked-files=all", "--", "metrix/e1-v1/")
print("   $ git status --porcelain --untracked-files=all -- metrix/e1-v1/ -> %r" % st)
check(st == "", "metrix/e1-v1/: no staged, unstaged or untracked change")
dfz = git("diff", "--cached", "--name-only", FREEZE, "--", "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md",
          "metrix/e1-v1/DATA_MANIFEST.json", "metrix/e1-v1/SPLIT_MANIFEST.json", "metrix/e1-v1/DOSE_SPACE.json",
          "metrix/e1-v1/DAMAGE_MANIFEST.json").strip()
check(dfz == "", "index vs freeze commit for the five frozen v1 files: no difference (%r)" % dfz)

print("\n## A6. the review input patch")
patch = open(REPO + "/" + PATCH, "rb").read()
regen = git("diff", "--cached", DRAFT_COMMIT, binary=True)
print("   %s: %d bytes sha256 %s" % (PATCH, len(patch), sha(patch)))
print("   git diff --cached ef10465: %d bytes sha256 %s" % (len(regen), sha(regen)))
check(patch == regen, "input patch == `git diff --cached ef10465` byte for byte")
files_in_patch = re.findall(r"^diff --git a/(\S+) b/", patch.decode(), re.M)
print("   files in the patch:", files_in_patch)
check(sorted(files_in_patch) == sorted(l.split("\t")[-1] for l in staged), "files in the patch == staged changes")

print("\nPROBLEMS: %d" % len(problems))
for p in problems:
    print("   " + p)
print("RESULT: %s" % ("OK" if not problems else "NOT OK"))
sys.exit(0 if not problems else 1)
