# ib_0: review-object state, frozen files, tokenizer files, the Executor's generated non-TEST data and the case files,
# checked before anything is used (data-auditor, E1-V1 IMPLEMENTATION stage B, first work commit, round 1).
# Only whole-file sha256 of input files; the nine generated files are DEV / non-TEST and are parsed for their
# canonical sha256 (Pilot protocol section 0). No TEST file is opened (none is in the generation directory: listed by
# name only).
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_lib as L  # noqa: E402

ok = True


def check(cond, what):
    global ok
    L.out(("OK   " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


L.out("== 1. review object")
head = L.git("rev-parse", "HEAD").decode().strip()
branch = L.git("rev-parse", "--abbrev-ref", "HEAD").decode().strip()
L.out("HEAD", head, "branch", branch)
check(head == L.HEAD, "HEAD = %s" % L.HEAD)
tree_entries = sorted(" ".join(x.split()[2:]) for x in L.git("ls-tree", "-r", L.TREE).decode().splitlines())
index_entries = sorted(x.split()[1] + " " + x.split("\t", 1)[1] for x in L.git("ls-files", "-s").decode().splitlines())
check(tree_entries == index_entries, "index (git ls-files -s) equals tree %s entry by entry (%d entries)" % (L.TREE, len(tree_entries)))
unstaged = L.git("diff", "--name-only").decode().split()
check(not unstaged, "no unstaged change of a tracked file (git diff --name-only empty)")

L.out("== 2. frozen files (PROTOCOL_FROZEN, freeze commit %s)" % L.FREEZE)
pf = open(os.path.join(L.V1, "PROTOCOL_FROZEN"), encoding="utf-8").read()
check(("`%s`" % L.FREEZE) in pf, "PROTOCOL_FROZEN names the freeze commit")
for name in L.FROZEN_FILES:
    b = L.frozen_bytes(name)
    listed = re.search(r"([0-9a-f]{64})  metrix/e1-v1/%s" % re.escape(name), pf)
    wt = open(os.path.join(L.V1, name), "rb").read()
    check(listed and listed.group(1) == L.sha(b), "%-24s freeze blob sha256 %s = PROTOCOL_FROZEN" % (name, L.sha(b)))
    check(wt == b, "%-24s working tree bytes = freeze blob" % name)

L.out("== 3. tokenizer files (Qwen/Qwen3-1.7B @ 70d244cc86ccca08cf5af4e1e306ecf908b1ad5e)")
dm = L.frozen_json("DATA_MANIFEST.json")
check(dm["model"]["revision"] == "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e", "DATA_MANIFEST model.revision")
want = dm["model"]["tokenizer"]["files_sha256"]
check(sorted(want) == sorted(L.TOKENIZER_FILES), "manifest lists exactly the 4 tokenizer files %s" % sorted(want))
src = os.path.join(L.EXEC_INPUTS, "qwen_tokenizer")
L.out("files in %s: %s" % (src, sorted(os.listdir(src))))
if os.path.isdir(L.TOKDIR):
    shutil.rmtree(L.TOKDIR)
os.makedirs(L.TOKDIR)
for name in L.TOKENIZER_FILES:
    s = L.file_sha(os.path.join(src, name))
    row = re.search(r"\| `([0-9a-f]{64})` \| 文件 SHA-256 \| `DATA_MANIFEST.json: model.tokenizer.files_sha256.%s` \|"
                    % re.escape(name), pf)
    check(s == want[name] and row and row.group(1) == s, "%-22s sha256 %s = DATA_MANIFEST = PROTOCOL_FROZEN" % (name, s))
    shutil.copyfile(os.path.join(src, name), os.path.join(L.TOKDIR, name))
    check(L.file_sha(os.path.join(L.TOKDIR, name)) == s, "%-22s auditor copy in %s has the same sha256" % (name, os.path.relpath(L.TOKDIR, L.REPO)))
L.out("auditor tokenizer directory holds only:", sorted(os.listdir(L.TOKDIR)))

L.out("== 4. the Executor's generated non-TEST data (%s)" % L.EXEC_GEN)
names = sorted(os.listdir(L.EXEC_GEN))
L.out("file names:", names)
check(not [n for n in names if n in L.TEST_FILE_NAMES], "no TEST file name in the generation directory")
for name in L.NINE:
    ref = dm["files"][name]["reference_canonical_sha256"]
    got, _ = L.canonical_sha_of_file(os.path.join(L.EXEC_GEN, name))
    check(got == ref, "%-18s canonical sha256 %s = DATA_MANIFEST files[%s].reference_canonical_sha256" % (name, got, name))

L.out("== 5. case files: working tree = review tree %s" % L.TREE)
for name in ("d2_contexts.json", "iso_cases.json", "bootstrap_cases.json"):
    b = L.blob(L.TREE, L.CASES + name)
    wt = open(os.path.join(L.REPO, L.CASES + name), "rb").read()
    check(wt == b, "%-22s sha256 %s (tree blob = working tree)" % (name, L.sha(b)))
for name in ("src/metrix_e1v1/evaluate.py", "src/metrix_e1v1/iso.py", "src/metrix_e1v1/stats.py",
             "src/metrix_e1v1/gate_d.py", "tests/test_st12.py", "reports/impl/b/cases.py"):
    b = L.blob(L.TREE, "metrix/e1-v1/" + name)
    wt = open(os.path.join(L.V1, name), "rb").read()
    check(wt == b, "%-32s sha256 %s (tree blob = working tree; read, not imported)" % (name, L.sha(b)))

L.out("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
