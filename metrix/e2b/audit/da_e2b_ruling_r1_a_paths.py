"""data-auditor, E2B implementation-ruling patch, round 1, item R1: the changed paths of the staged tree (whole
repository) relative to work commit 1 (45b50f6) and to HEAD (dd23a4e), and whether every one of them is allowed.

Allowed (invocation R1; Owner message part A item 4): nothing outside metrix/e2b/; in src, run_e2b.py and tests only
src/metrix_e2b/interpretations.py and tests/test_testgate.py; the other metrix/e2b/ paths only the files of the pushed
docs commit 48776e1 and report commit 7c697d6 (RUNBOOK_A100_E2B.md, reports/IMPL_REPORT.md, reports/impl/,
reports/pushes/, SUBMISSION_NOTE.md), the evidence commit dd23a4e (tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md), and the
staged SUBMISSION_NOTE.md, reports/impl/make_submission_note.py (their descriptive text) and the new reports/ruling/.
Also: make_submission_note.py differs only in the NOTES texts of the two changed files (ast), and SUBMISSION_NOTE.md
only in the rows of those two files and the unit total, the rows' sha256 equal to the staged blobs' sha256.
"""
import ast
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T = L.REVIEWED_TREE
DOCS, REPORT, EVID = ("48776e1011c72f51b084b3d34db8a03429959ad4", "7c697d660dba0c1f9b090220a77802ec235f2cde",
                      "dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35")


def name_status(a, b, show=True):
    out = L.sh(["git", "diff", "--no-renames", "--name-status", a, b], show=show)
    rows = []
    for line in out.splitlines():
        st, path = line.split("\t", 1)
        rows.append((st, path))
    return rows


print("# R1 -- changed paths. Host vm (Claude Code cloud container, CPU only). Reviewed tree", T)
print()
print("## 0. the state under review")
head = L.sh(["git", "rev-parse", "HEAD"]).strip()
wt = L.sh(["git", "write-tree"]).strip()
remote = L.sh(["git", "ls-remote", "origin", "refs/heads/metrix-e2"]).split()[0]
V.add("HEAD = dd23a4e (invocation)", head == L.HEAD_EXPECTED, head)
V.add("git write-tree = the reviewed tree 604bb9a", wt == T, wt)
V.add("origin/metrix-e2 on the remote (ls-remote) = HEAD", remote == head, remote)
L.sh(["git", "rev-list", "--parents", "%s..%s" % (L.BASE, head)])
chain = L.sh(["git", "rev-list", "--reverse", "%s..%s" % (L.BASE, head)], show=False).split()
V.add("commits after 45b50f6 up to HEAD are exactly 48776e1, 7c697d6, dd23a4e (in this order)",
      chain == [DOCS, REPORT, EVID], " ".join(c[:7] for c in chain))

print()
print("## 1. staged tree vs 45b50f6 (whole repository)")
vs_base = name_status(L.BASE, T)
print()
print("## 2. staged tree vs HEAD (whole repository)")
vs_head = name_status(head, T)
print()
outside = [p for _, p in vs_base + vs_head if not p.startswith(L.E2B + "/")]
V.add("no changed path outside metrix/e2b/ (vs 45b50f6 and vs HEAD)", not outside, repr(outside))

CODE = (L.E2B + "/src/", L.E2B + "/tests/", L.E2B + "/run_e2b.py")
code_base = sorted(p for _, p in vs_base if p.startswith(CODE))
code_head = sorted(p for _, p in vs_head if p.startswith(CODE))
want_code = [L.INTERP, L.TESTGATE]
print("code paths changed vs 45b50f6:", code_base)
print("code paths changed vs HEAD:   ", code_head)
V.add("src, run_e2b.py, tests: only interpretations.py and test_testgate.py changed vs 45b50f6",
      code_base == sorted(want_code))
V.add("src, run_e2b.py, tests: only interpretations.py and test_testgate.py changed vs HEAD", code_head == sorted(want_code))
st_code = {p: s for s, p in vs_base if p in want_code}
V.add("both code files modified (M), none added or deleted", all(s == "M" for s in st_code.values()), repr(st_code))

print()
print("## 3. files of the three commits after 45b50f6")
commit_files = {}
for c, label in ((DOCS, "docs commit 48776e1"), (REPORT, "report commit 7c697d6"), (EVID, "evidence commit dd23a4e")):
    out = L.sh(["git", "diff-tree", "--no-commit-id", "--no-renames", "--name-status", "-r", c])
    commit_files[c] = [line.split("\t", 1) for line in out.splitlines()]


def docs_allowed(p):
    r = p[len(L.E2B) + 1:]
    return (r in ("RUNBOOK_A100_E2B.md", "reports/IMPL_REPORT.md", "SUBMISSION_NOTE.md")
            or r.startswith("reports/impl/") or r.startswith("reports/pushes/"))


for c in (DOCS, REPORT):
    bad = [p for _, p in commit_files[c] if not docs_allowed(p)]
    V.add("commit %s touches only RUNBOOK_A100_E2B.md, reports/IMPL_REPORT.md, reports/impl/, reports/pushes/, "
          "SUBMISSION_NOTE.md" % c[:7], not bad, repr(bad))
V.add("evidence commit dd23a4e adds only tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md",
      commit_files[EVID] == [["A", L.RULING_MSG]], repr(commit_files[EVID]))

print()
print("## 4. the staged changes vs HEAD, path by path")
STAGED_ALLOWED = {L.E2B + "/SUBMISSION_NOTE.md", L.E2B + "/reports/impl/make_submission_note.py", L.INTERP, L.TESTGATE}
for s, p in vs_head:
    kind = ("code (part A)" if p in (L.INTERP, L.TESTGATE) else
            "regenerated note / its generator" if p in STAGED_ALLOWED else
            "new evidence under reports/ruling/" if p.startswith(L.E2B + "/reports/ruling/") and s == "A" else
            "NOT ALLOWED")
    print("  %s  %-70s %s" % (s, p, kind))
bad_head = [p for s, p in vs_head if not (p in STAGED_ALLOWED or (p.startswith(L.E2B + "/reports/ruling/") and s == "A"))]
V.add("every staged change vs HEAD is one of: SUBMISSION_NOTE.md, reports/impl/make_submission_note.py, the two code "
      "files, a new file under reports/ruling/", not bad_head, repr(bad_head))
ruling_new = sorted(p for s, p in vs_head if p.startswith(L.E2B + "/reports/ruling/"))
print("new files under reports/ruling/ (%d):" % len(ruling_new))
for p in ruling_new:
    print("   ", p)
V.add("reports/ruling/ did not exist at HEAD (all its files are new)",
      L.blob_id(head, L.E2B + "/reports/ruling") is None and all(s == "A" for s, p in vs_head if p in ruling_new))

print()
print("## 5. every change vs 45b50f6 is explained by the three commits or the staged changes")
by_commit = {}
for c in (DOCS, REPORT, EVID):
    for _, p in commit_files[c]:
        by_commit.setdefault(p, []).append(c[:7])
head_paths = {p for _, p in vs_head}
unexplained = []
for s, p in vs_base:
    src = []
    if p in by_commit:
        src.append("commit " + "+".join(by_commit[p]))
    if p in head_paths:
        src.append("staged")
    if not src:
        unexplained.append(p)
    # a path changed by a commit but not staged must hold HEAD's blob in the staged tree
    same_as_head = L.blob_id(T, p) == L.blob_id(head, p)
    print("  %s  %-75s %-32s staged blob %s HEAD's" % (s, p, ", ".join(src) or "UNEXPLAINED",
                                                      "=" if same_as_head else "!="))
V.add("no change vs 45b50f6 outside the three commits and the staged changes", not unexplained, repr(unexplained))
union = set(by_commit) | head_paths
V.add("the set of changes vs 45b50f6 = (files of 48776e1, 7c697d6, dd23a4e) U (staged changes vs HEAD)",
      {p for _, p in vs_base} == {p for p in union if L.blob_id(T, p) != L.blob_id(L.BASE, p)},
      "%d paths" % len(vs_base))
for p in sorted(set(by_commit) - head_paths):
    if L.blob_id(T, p) != L.blob_id(head, p):
        V.add("%s: staged blob = HEAD blob" % p, False)
V.add("every path of the three commits that is not staged again has HEAD's blob in the staged tree",
      all(L.blob_id(T, p) == L.blob_id(head, p) for p in set(by_commit) - head_paths))

print()
print("## 6. reports/impl/make_submission_note.py: only the NOTES texts of the two changed files (ast)")
MSN = L.E2B + "/reports/impl/make_submission_note.py"
L.sh(["git", "diff", "--stat", head, T, "--", MSN])
old_src, new_src = L.blob_bytes(head, MSN).decode(), L.blob_bytes(T, MSN).decode()
old_t, new_t = ast.parse(old_src), ast.parse(new_src)


def notes_node(tree):
    for n in tree.body:
        tgt = n.targets[0].id if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) else None
        if tgt == "NOTES" and isinstance(n.value, ast.Dict):
            return n.value
    return None


on, nn = notes_node(old_t), notes_node(new_t)
okeys = [ast.literal_eval(k) for k in on.keys]
nkeys = [ast.literal_eval(k) for k in nn.keys]
V.add("NOTES has the same keys in the same order", okeys == nkeys, "%d keys" % len(okeys))
changed_keys = [k for k, a, b in zip(okeys, on.values, nn.values) if ast.dump(a) != ast.dump(b)]
print("NOTES values changed:", changed_keys)
V.add("NOTES values changed only for src/metrix_e2b/interpretations.py and tests/test_testgate.py",
      sorted(changed_keys) == ["src/metrix_e2b/interpretations.py", "tests/test_testgate.py"])
new_notes = {}
for k, a, b in zip(okeys, on.values, nn.values):
    if k in changed_keys:
        print("  %s" % k)
        print("    old: %s" % ast.literal_eval(a))
        print("    new: %s" % ast.literal_eval(b))
        new_notes[k] = ast.literal_eval(b)
# neutralise the two values and compare the whole module
for k, b in zip(nkeys, nn.values):
    if k in changed_keys:
        b.value = "X"
for k, a in zip(okeys, on.values):
    if k in changed_keys:
        a.value = "X"
V.add("make_submission_note.py: with those two NOTES values neutralised the two ASTs are identical",
      ast.dump(old_t) == ast.dump(new_t))
V.add("make_submission_note.py: comments unchanged", L.comments(old_src) == L.comments(new_src))

print()
print("## 7. SUBMISSION_NOTE.md: changed lines, and the rows' sha256 / reasons against the staged files")
SN = L.E2B + "/SUBMISSION_NOTE.md"
L.sh(["git", "diff", "--stat", head, T, "--", SN])
ol, nl = L.blob_bytes(head, SN).decode().splitlines(), L.blob_bytes(T, SN).decode().splitlines()
V.add("SUBMISSION_NOTE.md has the same number of lines", len(ol) == len(nl), "%d / %d" % (len(ol), len(nl)))
diff_idx = [i for i, (a, b) in enumerate(zip(ol, nl)) if a != b]
print("changed line numbers:", [i + 1 for i in diff_idx])
for i in diff_idx:
    print("  - %s" % ol[i])
    print("  + %s" % nl[i])
kinds = []
for i in diff_idx:
    if nl[i].startswith("合计:"):
        kinds.append("total")
    elif nl[i].startswith("| `src/metrix_e2b/interpretations.py`"):
        kinds.append("interp")
    elif nl[i].startswith("| `tests/test_testgate.py`"):
        kinds.append("testgate")
    else:
        kinds.append("other")
V.add("SUBMISSION_NOTE.md: changed lines are only the unit total and the rows of interpretations.py and "
      "test_testgate.py", sorted(kinds) == ["interp", "testgate", "total"], repr(kinds))
tot_o = [x for x in ol if x.startswith("合计:")][0]
tot_n = [x for x in nl if x.startswith("合计:")][0]
mo = re.findall(r"\d+", tot_o)
mn = re.findall(r"\d+", tot_n)
delta = [int(b) - int(a) for a, b in zip(mo, mn)]
print("total line numbers old", mo, "new", mn, "delta", delta)
V.add("unit total: only 'new' +1 (33 -> 34), every other number unchanged",
      "新 33" in tot_o and "新 34" in tot_n and sum(1 for d in delta if d) == 1 and 1 in delta)

for rel, key in ((L.INTERP, "src/metrix_e2b/interpretations.py"), (L.TESTGATE, "tests/test_testgate.py")):
    row = [x for x in nl if x.startswith("| `%s`" % key)][0]
    cells = [c.strip() for c in row.strip().strip("|").split("|")]
    src_path = cells[2].strip("`")
    src_sha, own_sha, reason, extent = cells[3].strip("`"), cells[4].strip("`"), cells[5], cells[6]
    staged_sha = L.sha256(L.blob_bytes(T, rel))
    print("row %s: source %s, source sha %s, file sha %s" % (key, src_path, src_sha, own_sha))
    print("  extent: %s" % extent)
    V.add("%s: the row's file sha256 = sha256 of the staged blob" % key, own_sha == staged_sha, staged_sha)
    src_blob_sha = L.sha256(L.blob_bytes(head, src_path))
    V.add("%s: the row's source sha256 = sha256 of %s at HEAD" % (key, src_path), src_sha == src_blob_sha, src_blob_sha)
    V.add("%s: the row's reason = NOTES value in the staged make_submission_note.py" % key, reason == new_notes[key])
    # line counts relative to the E2 source, computed by git on the two blobs
    numstat = L.sh(["git", "diff", "--numstat", L.blob_id(head, src_path), L.blob_id(T, rel)]).split()
    m = re.search(r"行数 \+(\d+) −(\d+)", extent)
    V.add("%s: the row's line counts (+%s -%s) = git diff --numstat of the E2 source blob and the staged blob"
          % (key, m.group(1), m.group(2)), [m.group(1), m.group(2)] == numstat[:2], repr(numstat[:2]))
    # the unit lists relative to the E2 source: every function by ast, nested functions and class methods under
    # their qualified name (outer.inner), as the note names them (e.g. replay_train_stage.event); a unit is 'same'
    # when its whole definition (with what is nested in it) is the same AST
    def units(src):
        u = {}

        def walk(node, prefix):
            for c in ast.iter_child_nodes(node):
                if isinstance(c, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    u[prefix + c.name] = ast.dump(c)
                    walk(c, prefix + c.name + ".")
                elif isinstance(c, ast.ClassDef):
                    walk(c, prefix + c.name + ".")
                else:
                    walk(c, prefix)
        walk(ast.parse(src), "")
        return u
    ua = units(L.blob_bytes(head, src_path).decode())
    ub = units(L.blob_bytes(T, rel).decode())
    same = sorted(k for k in ua if k in ub and ua[k] == ub[k])
    chg = sorted(k for k in ua if k in ub and ua[k] != ub[k])
    new = sorted(k for k in ub if k not in ua)
    gone = sorted(k for k in ua if k not in ub)
    print("  auditor's units vs the E2 source: same %d %s; changed %s; new %s; removed %s"
          % (len(same), same if len(same) < 8 else "", chg, new, gone))
    m_same = re.search(r"相同 (\d+)", extent)
    named_chg = re.findall(r"`([^`]+)`", extent.split("改:")[1].split(";")[0]) if "改:" in extent else []
    named_new = re.findall(r"`([^`]+)`", extent.split("新:")[1]) if "新:" in extent else []
    V.add("%s: the row's unit lists (same %s, changed %s, new %s) = the auditor's (every function, nested "
          "ones by qualified name; '<module>' not counted here)" % (key, m_same.group(1), [x for x in named_chg if x != "<module>"], named_new),
          int(m_same.group(1)) == len(same) and sorted(x for x in named_chg if x != "<module>") == chg
          and named_new == new and not gone)

print()
ok = V.summary("R1")
