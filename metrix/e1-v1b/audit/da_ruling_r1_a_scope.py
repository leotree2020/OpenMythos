"""data-auditor, implementation ruling patch, round 1, item A(1) and A(2): the scope of the patch.

A(1) git diff --name-status HEAD TREE and 62f80ab..TREE (and, for reference, PARENT..HEAD = the evidence commit):
     every changed path is under metrix/e1-v1b/; the protocol file, the four JSON, PROTOCOL_FROZEN, metrix/e1-pilot/,
     metrix/e1-v1/ and the two files under .claude/agents/ are byte-equal (sha256 of git cat-file blobs, every file of
     the directories) at 62f80ab, HEAD and TREE; the five frozen files equal the freeze commit cad9de8 and the sha256
     lines of PROTOCOL_FROZEN.
A(2) in src/ and run_v1b.py only src/metrix_e1v1b/interpretations.py changed (HEAD -> TREE and PARENT -> TREE); the
     changed paths overall are exactly those the invocation names.
Read-only git object reads of this repository. data-auditor; independent; standard library only; no TEST."""
import os
import re
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, run, show, git_blob, rev_parse, sha, Tally, ROOT, TREE, HEAD_COMMIT, PARENT,  # noqa: E402
                              BASE62, FREEZE, E, REC)

header("da_ruling_r1_a_scope.py")
T = Tally()
REVS = (("62f80ab", BASE62), ("HEAD", HEAD_COMMIT), ("TREE", TREE))


def name_status(a, b, *paths):
    args = ["git", "diff", "--name-status", "--no-renames", a, b] + (["--"] + list(paths) if paths else [])
    r = run(args)
    show(" ".join(args), r.stdout)
    out = {}
    for ln in r.stdout.decode().splitlines():
        st, p = ln.split("\t", 1)
        out[p] = st
    return out


def blob_manifest(rev, path):
    """{path: sha256 of the blob} for every blob under `path` at `rev` (git ls-tree -r + git cat-file --batch)."""
    ls = run(["git", "ls-tree", "-r", "-z", rev, "--", path]).stdout.decode().split("\0")
    ents = []
    for e in ls:
        if not e:
            continue
        meta, p = e.split("\t", 1)
        mode, typ, oid = meta.split()
        ents.append((p, typ, oid, mode))
    blobs = [e for e in ents if e[1] == "blob"]
    others = [e for e in ents if e[1] != "blob"]
    proc = subprocess.run(["git", "cat-file", "--batch"], cwd=ROOT, input=("\n".join(o for _, _, o, _ in blobs) + "\n").encode(),
                          capture_output=True, check=True)
    data, pos, man = proc.stdout, 0, {}
    for p, _, oid, mode in blobs:
        nl = data.index(b"\n", pos)
        hdr = data[pos:nl].decode().split()
        assert hdr[0] == oid and hdr[1] == "blob", hdr
        size = int(hdr[2])
        body = data[nl + 1: nl + 1 + size]
        pos = nl + 1 + size + 1
        man[p] = (mode, sha(body))
    for p, typ, oid, mode in others:
        man[p] = (mode, typ + ":" + oid)
    return man


# ============================================================================================ A(1)
print("== A(1): changed paths ==")
d_head = name_status(HEAD_COMMIT, TREE)
print()
d_base = name_status(BASE62, TREE)
print()
d_evid = name_status(PARENT, HEAD_COMMIT)
print()
T.ok(sorted(d_evid) == [E + "tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md"] and d_evid[E + "tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md"] == "A",
     "the evidence commit HEAD (parent %s) adds only %stasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md" % (PARENT[:8], E))
T.ok(rev_parse(HEAD_COMMIT + "^") == PARENT, "HEAD^ == %s" % PARENT)
for label, d in (("HEAD..TREE", d_head), ("62f80ab..TREE", d_base)):
    outside = sorted(p for p in d if not p.startswith(E))
    T.ok(not outside, "%s: %d changed paths, none outside %s (outside: %s)" % (label, len(d), E, outside))
r = run(["git", "diff", "--name-only", BASE62, TREE, "--", ".", ":(exclude)" + E.rstrip("/")])
show("git diff --name-only %s %s -- . ':(exclude)%s'" % (BASE62, TREE, E.rstrip("/")), r.stdout)
T.ok(not r.stdout.strip(), "nothing outside %s differs between 62f80ab and TREE (pathspec exclude)" % E)
print()

print("== A(1): protected files, sha256 of git cat-file blobs at 62f80ab, HEAD, TREE ==")
pf = git_blob(TREE, E + "PROTOCOL_FROZEN").decode("utf-8")
frozen = re.findall(r"^([0-9a-f]{64})  (metrix/\S+)$", pf, flags=re.M)
print("  PROTOCOL_FROZEN sha256 lines: %s" % [(h[:16], p) for h, p in frozen])
FROZEN5 = [E + n for n in ("METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json",
                           "TARGET_SPACE.json")]
T.ok(sorted(p for _, p in frozen if p.startswith(E)) == sorted(FROZEN5),
     "PROTOCOL_FROZEN lists exactly the protocol file and the four JSON of v1b")
FILES = FROZEN5 + [E + "PROTOCOL_FROZEN", ".claude/agents/code-reviewer.md", ".claude/agents/data-auditor.md"]
for p in FILES:
    hs = [sha(git_blob(rev, p)) for _, rev in REVS]
    print("  %-48s 62f80ab %s  HEAD %s  TREE %s" % (p, hs[0][:16], hs[1][:16], hs[2][:16]))
    T.ok(len(set(hs)) == 1, "%s byte-equal at 62f80ab, HEAD, TREE (sha256 %s)" % (p, hs[0]))
for p in FROZEN5:
    hf = sha(git_blob(FREEZE, p))
    listed = [h for h, q in frozen if q == p]
    T.ok(hf == sha(git_blob(TREE, p)) and listed == [hf],
         "%s: TREE == freeze commit %s (sha256 %s) == PROTOCOL_FROZEN line" % (p, FREEZE[:8], hf))
V1P = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
hv = [sha(git_blob(rev, V1P)) for _, rev in REVS]
T.ok(len(set(hv)) == 1 and [h for h, q in frozen if q == V1P] == [hv[0]],
     "%s (the v1 protocol line of PROTOCOL_FROZEN): 62f80ab, HEAD, TREE sha256 %s == PROTOCOL_FROZEN line" % (V1P, hv[0]))
for d in ("metrix/e1-pilot", "metrix/e1-v1", ".claude/agents"):
    mans = [blob_manifest(rev, d) for _, rev in REVS]
    tids = [rev_parse("%s:%s" % (rev, d)) for _, rev in REVS]
    agg = [sha("".join("%s %s %s\n" % (p, m[p][0], m[p][1]) for p in sorted(m)).encode()) for m in mans]
    print("  %-16s files %s; aggregate sha256 of (path, mode, blob sha256) 62f80ab %s HEAD %s TREE %s; tree ids %s" % (
        d, [len(m) for m in mans], agg[0][:16], agg[1][:16], agg[2][:16], [t[:12] for t in tids]))
    diff = sorted(p for p in set(mans[0]) | set(mans[1]) | set(mans[2]) if not (mans[0].get(p) == mans[1].get(p) == mans[2].get(p)))
    T.ok(not diff and len(set(agg)) == 1 and len(set(tids)) == 1,
         "%s/: every file byte-equal at 62f80ab, HEAD, TREE (%d files; differing: %s)" % (d, len(mans[2]), diff[:10]))
print()

# ============================================================================================ A(2)
print("== A(2): code paths ==")
code_head = name_status(HEAD_COMMIT, TREE, E + "src", E + "run_v1b.py")
code_par = name_status(PARENT, TREE, E + "src", E + "run_v1b.py")
T.ok(code_head == {E + "src/metrix_e1v1b/interpretations.py": "M"} and code_par == code_head,
     "src/ and run_v1b.py: only src/metrix_e1v1b/interpretations.py modified (HEAD..TREE and PARENT..TREE)")
EXPECTED = {
    E + "src/metrix_e1v1b/interpretations.py": "M",
    E + "tests/test_damage_data.py": "M",
    E + "tests/test_testgate.py": "M",
    E + "tests/test_run_v1b.py": "M",
    E + "SUBMISSION_NOTE.md": "M",
    REC + "env_and_inputs.txt": "A",
    REC + "pytest.txt": "A",
    REC + "smoke.txt": "A",
    REC + "smoke/smoke_repo.bundle": "A",
    REC + "smoke/smoke_report.json": "A",
    REC + "old_tests_on_new_code.txt": "A",
    REC + "submission_note.txt": "A",
}
T.ok(d_head == EXPECTED, "HEAD..TREE changes exactly the 12 paths the invocation names (interpretations.py, three tests, "
     "SUBMISSION_NOTE.md, seven records); extra %s, missing %s" % (
         sorted(set(d_head) - set(EXPECTED)), sorted(set(EXPECTED) - set(d_head))))
T.ok(set(d_base) == set(d_head) | {E + "tasks/E1V1B_IMPL_RULING_OWNER_MESSAGE.md"} or
     set(d_head) <= set(d_base), "62f80ab..TREE contains the HEAD..TREE changes (plus the implementation stage)")
for p in (E + "requirements.lock", E + ".gitignore", E + "RUNBOOK_A100_V1B.md", E + "scripts/owner_setup_a100.sh",
          E + "approvals/TEMPLATE.md"):
    a, b = git_blob(HEAD_COMMIT, p), git_blob(TREE, p)
    T.ok(a == b, "%s byte-equal at HEAD and TREE" % p)
others = run(["git", "diff", "--name-only", HEAD_COMMIT, TREE, "--", E + "audit", E + "approvals", E + "tasks",
              E + "reviews"]).stdout.decode().split()
T.ok(not others, "nothing under audit/, approvals/, tasks/, reviews/ changed by the patch: %s" % others)
T.summary()
