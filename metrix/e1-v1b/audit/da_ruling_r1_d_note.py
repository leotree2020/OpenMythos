"""data-auditor, implementation ruling patch, round 1, item D: SUBMISSION_NOTE.md of TREE.

D(1) every table row: 「本文件 sha256」 == sha256 of the TREE blob metrix/e1-v1b/<path>; also (auditor's addition) the
     source sha256 == the blob at the v1 source commit a8de7a43, 「原样复制」 iff the two are byte-equal, the 「行数 +a −b」
     column == git diff --numstat <source blob> <TREE blob>, the totals line, and the note's file set == the TREE files
     under metrix/e1-v1b/ other than the frozen files, PROTOCOL_FROZEN, SUBMISSION_NOTE.md and the directories
     reports/, reviews/, audit/, tasks/, approvals/.
D(2) the rows that differ between HEAD's and TREE's SUBMISSION_NOTE.md: only interpretations.py and the three test
     files, and in them only the 「本文件 sha256」 and 「行数」 columns.
Read-only (git cat-file / ls-tree / diff of blobs). data-auditor; independent; standard library only; no TEST."""
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, run, git_blob, git_exists, sha, Tally, TREE, HEAD_COMMIT, E,  # noqa: E402
                              V1_SOURCE_COMMIT)

header("da_ruling_r1_d_note.py")
T = Tally()
NOTE = E + "SUBMISSION_NOTE.md"
ROW = re.compile(r"^\| `([^`]+)` \| (原样复制|改写|新写) \| (?:`([^`]+)`|—) \| (?:`([0-9a-f]{64})`|—) \| `([0-9a-f]{64})` \| (.*) \|$")


def rows(rev):
    txt = git_blob(rev, NOTE).decode("utf-8")
    out, raw = {}, {}
    for ln in txt.split("\n"):
        if ln.startswith("| `"):
            m = ROW.fullmatch(ln)
            assert m, ln
            out[m.group(1)] = m.groups()
            raw[m.group(1)] = ln
    return txt, out, raw


txt_t, rt, raw_t = rows(TREE)
txt_h, rh, raw_h = rows(HEAD_COMMIT)
print("  TREE %s: sha256 %s, %d table rows; HEAD: sha256 %s, %d rows" % (
    NOTE, sha(txt_t.encode()), len(rt), sha(txt_h.encode()), len(rh)))

# ============================================================================================ D(1)
print()
print("== D(1): every row of TREE's note against TREE ==")
bad, counts = [], {"原样复制": 0, "改写": 0, "新写": 0}
for p, (path, how, src, src_sha, own_sha, remark) in sorted(rt.items()):
    blob = git_blob(TREE, E + path) if git_exists(TREE, E + path) else None
    got = sha(blob) if blob is not None else None
    eq = got == own_sha
    counts[how] += 1
    extra = []
    if how == "新写":
        extra_ok = src is None and src_sha is None
    else:
        sb = git_blob(V1_SOURCE_COMMIT, src)
        extra_ok = sha(sb) == src_sha and ((how == "原样复制") == (sb == blob))
        if how == "改写":
            ns = run(["git", "diff", "--numstat", "%s:%s" % (V1_SOURCE_COMMIT, src), "%s:%s%s" % (TREE, E, path)]).stdout.decode().split()
            want = "行数 +%s −%s" % (ns[0], ns[1]) if ns else None
            extra_ok = extra_ok and remark == want
            extra.append("numstat +%s -%s" % (ns[0], ns[1]) if ns else "numstat ?")
        else:
            extra_ok = extra_ok and remark == ""
    print("  %-7s note %s  tree %s  %-44s %s %s" % ("EQUAL" if eq else "DIFF", own_sha[:16], (got or "-" * 16)[:16], path, how,
                                                   ("source ok" if extra_ok else "SOURCE/REMARK MISMATCH") + (" " + " ".join(extra) if extra else "")))
    if not (eq and extra_ok):
        bad.append(path)
T.ok(not bad, "%d rows: 本文件 sha256 == TREE blob, source sha256 == v1 source blob, 方式 and 行数 consistent; mismatches %s" % (
    len(rt), bad))
tot = re.findall(r"合计:原样复制 (\d+)、改写 (\d+)、新写 (\d+),共 (\d+) 个文件。", txt_t)
print("  totals line: %s; counted %s" % (tot, counts))
T.ok(tot == [(str(counts["原样复制"]), str(counts["改写"]), str(counts["新写"]), str(len(rt)))], "the totals line matches the rows")
files = run(["git", "ls-tree", "-r", "--name-only", TREE, E]).stdout.decode().split()
EXCL_DIR = ("reports/", "reviews/", "audit/", "tasks/", "approvals/")
EXCL = {"METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json",
        "PROTOCOL_FROZEN", "SUBMISSION_NOTE.md"}
mine = sorted(f[len(E):] for f in files if not f[len(E):].startswith(EXCL_DIR) and f[len(E):] not in EXCL)
print("  TREE files under %s outside %s and the frozen files / PROTOCOL_FROZEN / the note: %d" % (E, EXCL_DIR, len(mine)))
T.ok(mine == sorted(rt), "the note's file set == those files (in TREE not in the note: %s; in the note not in TREE: %s)" % (
    sorted(set(mine) - set(rt)), sorted(set(rt) - set(mine))))

# ============================================================================================ D(2)
print()
print("== D(2): rows changed between HEAD's and TREE's note ==")
chg = sorted(p for p in set(rt) | set(rh) if raw_t.get(p) != raw_h.get(p))
for p in chg:
    print("  - HEAD: %s" % raw_h.get(p))
    print("  + TREE: %s" % raw_t.get(p))
T.ok(chg == ["src/metrix_e1v1b/interpretations.py", "tests/test_damage_data.py", "tests/test_run_v1b.py", "tests/test_testgate.py"],
     "changed rows: exactly interpretations.py and the three test files: %s" % chg)
for p in chg:
    a, b = rh[p], rt[p]
    T.ok(a[:4] == b[:4] and a[4] != b[4] and b[4] == sha(git_blob(TREE, E + p)) and a[4] == sha(git_blob(HEAD_COMMIT, E + p)),
         "%s: path, 方式, source, source sha256 unchanged; 本文件 sha256 HEAD %s == HEAD blob -> TREE %s == TREE blob; "
         "行数 '%s' -> '%s'" % (p, a[4][:12], b[4][:12], a[5], b[5]))
other_h = [ln for ln in txt_h.split("\n") if not ln.startswith("| `")]
other_t = [ln for ln in txt_t.split("\n") if not ln.startswith("| `")]
T.ok(other_h == other_t, "every line outside the table rows identical in HEAD and TREE (%d lines)" % len(other_t))
T.summary()
