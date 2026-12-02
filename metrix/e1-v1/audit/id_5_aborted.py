#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 5 (ruling items 1 and 2: the move of the
aborted run and no code reading aborted/). Runs BEFORE the drill clone (it reads aborted/ through git objects).

Written by the data-auditor; nothing of the Executor's code is imported or called (git and ast only).
 (a) git cat-file of every file under metrix/e1-v1/results/ in the evidence commit 59268421 (expected 28) and of the
     same relative path under metrix/e1-v1/aborted/run_20261202T062544Z/ in HEAD and in the staged review tree:
     sha256 and size equal, file by file; the aborted/ directory holds exactly these 28 files plus README.md; the
     results/ tree is unchanged between 59268421 and the move commit's parent 731195d5; the move commit (HEAD) against
     its parent: exactly 28 renames with 100 % similarity and one added README.md.
 (b) README.md's table, row by row, against (a): relative path, bytes, sha256 before, sha256 after, "相等".
     Also the README's numbers that can be read from the moved files: the GPU clock interval and its 2,270 seconds,
     the OOM figures of the formal log, the experiment record's status / stop code / step, the last formal commit.
 (c) HEAD, the index (review tree) and the working tree hold no file under metrix/e1-v1/results/.
 (d) no code of the review tree (metrix/e1-v1/src, metrix/e1-v1/run_v1.py) reads aborted/: every occurrence of
     "aborted" (ast: string constants -- docstring or not -- and identifiers; plus raw lines for comments) and every
     directory enumeration (glob, rglob, os.walk, listdir, iterdir, scandir) with its base expression.
Usage: id_5_aborted.py <repo root>
"""
import ast
import hashlib
import json
import re
import subprocess
import sys

EVIDENCE = "592684214ce89742a6b7c66a0992ca4643ea8033"
MOVE_PARENT = "731195d54f2532b903b029128f6ab37e31d152f0"
REVIEW_TREE = "fcd54380d458c996694a2fe3fc44205e7bb73230"
RES = "metrix/e1-v1/results/"
AB = "metrix/e1-v1/aborted/run_20261202T062544Z/"


def git(repo, *args, text=False):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=text)
    return r.returncode, r.stdout


def blob(repo, spec):
    rc, b = git(repo, "cat-file", "blob", spec)
    return b if rc == 0 else None


def ls(repo, rev, prefix):
    rc, out = git(repo, "ls-tree", "-r", "--name-only", rev, "--", prefix, text=True)
    return [x for x in out.splitlines() if x]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main(repo):
    bad, n = [], 0

    def check(cond, what):
        nonlocal n
        n += 1
        print(("  OK   " if cond else "  FAIL ") + what)
        if not cond:
            bad.append(what)

    rc, head = git(repo, "rev-parse", "HEAD", text=True)
    head = head.strip()
    print("HEAD %s; evidence commit %s; move parent %s; review tree %s" % (head, EVIDENCE, MOVE_PARENT, REVIEW_TREE))

    # ------------------------------------------------------------------------------------------------ (a)
    print("\n(a) results/ in %s against aborted/run_20261202T062544Z/ in HEAD and in the review tree" % EVIDENCE[:8])
    before = ls(repo, EVIDENCE, RES)
    rels = [p[len(RES):] for p in before]
    check(len(rels) == 28, "files under results/ in the evidence commit: %d (expected 28)" % len(rels))
    mine = {}
    for rel in rels:
        b0 = blob(repo, "%s:%s%s" % (EVIDENCE, RES, rel))
        b1 = blob(repo, "HEAD:%s%s" % (AB, rel))
        b2 = blob(repo, "%s:%s%s" % (REVIEW_TREE, AB, rel))
        s0, s1, s2 = sha(b0), (sha(b1) if b1 is not None else None), (sha(b2) if b2 is not None else None)
        mine[rel] = (len(b0), s0, s1)
        ok = s0 == s1 == s2 and len(b0) == len(b1)
        n += 1
        print("  %-52s %8d %s HEAD %s tree %s %s" % (rel, len(b0), s0, (s1 or "-")[:16], (s2 or "-")[:16],
                                                   "equal" if ok else "DIFFERENT"))
        if not ok:
            bad.append("sha256 of %s" % rel)
    equal = sum(1 for rel in rels if mine[rel][1] == mine[rel][2])
    print("  equal: %d / %d" % (equal, len(rels)))
    after_head = ls(repo, "HEAD", AB)
    after_tree = ls(repo, REVIEW_TREE, AB)
    check(sorted(p[len(AB):] for p in after_head) == sorted(rels + ["README.md"]),
          "HEAD aborted/run_20261202T062544Z/ holds exactly the 28 moved files and README.md (%d files)" % len(after_head))
    check(after_tree == after_head, "the review tree's aborted/ file list equals HEAD's")
    rc, t0 = git(repo, "rev-parse", "%s:%s" % (EVIDENCE, RES.rstrip("/")), text=True)
    rc, t1 = git(repo, "rev-parse", "%s:%s" % (MOVE_PARENT, RES.rstrip("/")), text=True)
    rc, t2 = git(repo, "rev-parse", "HEAD:%s" % AB.rstrip("/"), text=True)
    print("  tree of results/ at %s %s, at %s %s" % (EVIDENCE[:8], t0.strip(), MOVE_PARENT[:8], t1.strip()))
    check(t0.strip() == t1.strip(), "results/ tree unchanged between the evidence commit and the move commit's parent")
    rc, par = git(repo, "rev-parse", "HEAD^", text=True)
    check(par.strip() == MOVE_PARENT, "HEAD's parent is %s" % MOVE_PARENT[:8])
    rc, ns = git(repo, "diff", "--name-status", "-M100%", MOVE_PARENT, "HEAD", text=True)
    lines = [ln.split("\t") for ln in ns.splitlines() if ln]
    renames = [x for x in lines if x[0] == "R100" and x[1].startswith(RES) and x[2] == AB + x[1][len(RES):]]
    adds = [x for x in lines if x[0] == "A"]
    others = [x for x in lines if x not in renames and x not in adds]
    print("  git diff --name-status -M100%% %s HEAD: %d lines" % (MOVE_PARENT[:8], len(lines)))
    check(len(renames) == 28 and adds == [["A", AB + "README.md"]] and not others,
          "move commit: 28 renames R100 results/<rel> -> aborted/run_20261202T062544Z/<rel>, 1 added README.md, "
          "nothing else (renames %d, adds %s, others %s)" % (len(renames), adds, others))
    rc, ds = git(repo, "diff", "--name-status", EVIDENCE, MOVE_PARENT, text=True)
    print("  git diff --name-status %s %s: %s" % (EVIDENCE[:8], MOVE_PARENT[:8], ds.strip().replace("\n", "; ")))

    # ------------------------------------------------------------------------------------------------ (b)
    print("\n(b) README.md table, row by row")
    readme = blob(repo, "HEAD:%sREADME.md" % AB).decode("utf-8")
    rows = re.findall(r"^\| `([^`]+)` \| (\d+) \| `([0-9a-f]{64})` \| `([0-9a-f]{64})` \| (\S+) \|$", readme, re.M)
    check(len(rows) == 28, "README table rows: %d (expected 28)" % len(rows))
    check(sorted(r[0] for r in rows) == sorted(rels), "README rows name exactly the 28 moved files")
    for rel, nb, s0, s1, word in rows:
        exp = mine.get(rel)
        ok = exp is not None and (int(nb), s0, s1) == exp and word == "相等"
        n += 1
        print("  %-52s README %8s %s %s %s | auditor %s %s" % (rel, nb, s0[:12], s1[:12], word,
                                                           exp[0] if exp else "-", "equal" if ok else "DIFFERENT"))
        if not ok:
            bad.append("README row %s" % rel)
    listing = blob(repo, "HEAD:%scommand_output/r2_work_listing_20261202T070517Z.txt" % AB).decode("utf-8")
    m = re.search(r"\[\s*(1796192758\.6014717)\s*,\s*(1796195028\.576561)\s*\]", listing)
    check(m is not None, "the GPU clock interval [1796192758.6014717, 1796195028.576561] is in r2_work_listing")
    if m:
        d = float(m.group(2)) - float(m.group(1))
        check(round(d) == 2270 and "2,270" in readme and "2269.975" in readme,
              "GPU seconds %.3f -> %d; README states 2,270 and 2269.975" % (d, round(d)))
    log = blob(repo, "HEAD:%scommand_output/formal_20261202T062544Z.txt" % AB).decode("utf-8", "replace")
    oom = [x for x in ("OutOfMemoryError", "14.15 GiB", "47.34 GiB", "19.86 GiB", "11.49 GiB", "next_token_logprobs")
           if x in log]
    check(len(oom) == 6, "formal log names the OOM and its figures: %s" % oom)
    er = json.loads(blob(repo, "HEAD:%sexperiment_record_steps1-9_20261202T062546Z.json" % AB))
    st = er.get("template", {}).get("Stop Conditions", {}).get("stop")
    stat = er.get("template", {}).get("Status")
    print("  experiment record: Status %r; Stop Conditions.stop %s" % (
        stat, json.dumps(st, ensure_ascii=False)[:300]))
    check(stat == "NOT_TESTED" and isinstance(st, dict) and st.get("code") is None and st.get("step") == 6,
          "experiment record: Status NOT_TESTED, stop code null, step 6 (README)")
    rc, msg = git(repo, "log", "-1", "--format=%H %s", "8033fef36f5ae912174ae02eff01b73bc8488dd3", text=True)
    rc2, anc = git(repo, "merge-base", "--is-ancestor", "8033fef36f5ae912174ae02eff01b73bc8488dd3", EVIDENCE)
    print("  last formal commit:", msg.strip())
    check(rc == 0 and rc2 == 0 and "experiment record steps1-9" in msg,
          "8033fef3 is the formal experiment-record commit and an ancestor of the evidence commit")

    # ------------------------------------------------------------------------------------------------ (c)
    print("\n(c) no file under metrix/e1-v1/results/ in HEAD, the index, the review tree and the working tree")
    for label, args in (("HEAD", ("ls-tree", "-r", "--name-only", "HEAD", "--", RES)),
                        ("review tree", ("ls-tree", "-r", "--name-only", REVIEW_TREE, "--", RES)),
                        ("index", ("ls-files", "--", RES)),
                        ("working tree (status, untracked and ignored)",
                         ("status", "--porcelain", "--untracked-files=all", "--ignored", "--", RES))):
        rc, out = git(repo, *args, text=True)
        check(rc == 0 and not out.strip(), "%s: %r" % (label, out.strip()))

    # ------------------------------------------------------------------------------------------------ (d)
    print("\n(d) the review tree's code and 'aborted' / directory enumerations")
    files = [p for p in ls(repo, REVIEW_TREE, "metrix/e1-v1/src") if p.endswith(".py")] + ["metrix/e1-v1/run_v1.py"]
    print("  python files: %d" % len(files))
    code_hits, doc_hits, comment_hits, enum = [], [], [], []
    for p in files:
        src = blob(repo, "%s:%s" % (REVIEW_TREE, p)).decode("utf-8")
        tree = ast.parse(src)
        docs = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                    docs.add(id(first.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and "aborted" in node.value.lower():
                (doc_hits if id(node) in docs else code_hits).append("%s:%d string%s" % (
                    p, node.lineno, " (docstring)" if id(node) in docs else ": %r" % node.value[:120]))
            if isinstance(node, ast.Name) and "aborted" in node.id.lower():
                code_hits.append("%s:%d name %s" % (p, node.lineno, node.id))
            if isinstance(node, ast.Attribute) and "aborted" in node.attr.lower():
                code_hits.append("%s:%d attribute %s" % (p, node.lineno, node.attr))
            if isinstance(node, ast.Call):
                f = node.func
                nm = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
                if nm in ("glob", "rglob", "walk", "listdir", "iterdir", "scandir"):
                    enum.append("%s:%d %s" % (p, node.lineno, ast.unparse(node)[:150]))
        for i, line in enumerate(src.splitlines(), 1):
            if "#" in line and "aborted" in line.split("#", 1)[1].lower():
                comment_hits.append("%s:%d %s" % (p, i, line.strip()[:150]))
    print("  'aborted' in docstrings: %d" % len(doc_hits))
    for x in doc_hits:
        print("    " + x)
    print("  'aborted' in comments: %d" % len(comment_hits))
    for x in comment_hits:
        print("    " + x)
    check(not code_hits, "'aborted' in code (non-docstring string constants, names, attributes): %d %s" % (
        len(code_hits), code_hits))
    print("  directory enumerations (call, base expression) -- none may enumerate the e1-v1 root or the repository root:")
    for x in enum:
        print("    " + x)
    roots = [x for x in enum if re.search(r"\b(root|repo|V1|E1V1|r\.root|self\.root)\)?\.(r?glob|iterdir)\(", x)]
    check(not roots, "no enumeration directly on a repository or e1-v1 root: %s" % (roots or "none"))
    print("\nRESULT item 5: %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
