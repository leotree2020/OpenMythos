#!/usr/bin/env python3
"""Function-level comparison of the E2B code with the METRIX-E2 code it was copied from (Owner message
tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md part C2: "改动之外的函数与 E2 的对应函数逐字相同（用测试或 diff 输出证明）").

For every .py file of the E2 package at commit 45a0c52 (git cat-file) and of the E2B package in the working tree, every
function and method (qualified name, nested ones included), every class body without its methods, and the module level
without its functions and classes is taken as source text (ast.get_source_segment; the module level line by line) and
compared byte for byte. The E2B run_e2b.py is compared with the E2 run_e2.py; the tests directory likewise.
Prints one line per unit: SAME / CHANGED / NEW / REMOVED, then a unified diff of every CHANGED unit, then the counts.
Usage (repository root): python3 -I metrix/e2b/reports/impl/func_identity.py [--no-diff]
"""
import ast
import difflib
import subprocess
import sys
from pathlib import Path

SRC_COMMIT = "45a0c52976aaa5ebb85e4253b555c6af866fc104"
PAIRS = [("metrix/e2/src/metrix_e2", "metrix/e2b/src/metrix_e2b"), ("metrix/e2/tests", "metrix/e2b/tests")]
FILES = [("metrix/e2/run_e2.py", "metrix/e2b/run_e2b.py")]


def git_ls(commit, d):
    out = subprocess.run(["git", "ls-tree", "--name-only", commit, d + "/"], capture_output=True, check=True, text=True)
    return [Path(x).name for x in out.stdout.split() if x.endswith(".py")]


def git_blob(commit, path):
    return subprocess.run(["git", "cat-file", "blob", "%s:%s" % (commit, path)], capture_output=True,
                          check=True).stdout.decode("utf-8")


def units(text):
    """{qualified name: source text}. Functions and methods (nested too) by their own segment; a class by its segment
    with its methods' lines removed; '<module>' = the lines that belong to no top-level function or class."""
    tree = ast.parse(text)
    lines = text.splitlines(keepends=True)
    out = {}

    def span(node):
        start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
        return start, node.end_lineno

    def visit(node, prefix):
        for ch in ast.iter_child_nodes(node):
            if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef)):
                q = prefix + ch.name
                a, b = span(ch)
                out[q] = "".join(lines[a - 1:b])
                visit(ch, q + ".")
            elif isinstance(ch, ast.ClassDef):
                q = prefix + ch.name
                a, b = span(ch)
                body = set(range(a, b + 1))
                for m in ast.walk(ch):
                    if m is not ch and isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                        ma, mb = span(m)
                        body -= set(range(ma, mb + 1))
                out[q + " <class body>"] = "".join(lines[i - 1] for i in sorted(body))
                visit(ch, q + ".")

    visit(tree, "")
    taken = set()
    for ch in tree.body:
        if isinstance(ch, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            a, b = span(ch)
            taken |= set(range(a, b + 1))
    out["<module>"] = "".join(l for i, l in enumerate(lines, 1) if i not in taken)
    return out


def compare(old_text, new_text, label, show_diff, counts, changed):
    """old_text None: a new file, every unit (its module level too) is NEW."""
    uo, un = ({} if old_text is None else units(old_text)), units(new_text)
    for q in list(uo) + [q for q in un if q not in uo]:
        if q not in un:
            st = "REMOVED"
        elif q not in uo:
            st = "NEW"
        else:
            st = "SAME" if uo[q] == un[q] else "CHANGED"
        counts[st] = counts.get(st, 0) + 1
        print("%-8s %s :: %s" % (st, label, q))
        if st == "CHANGED" and show_diff:
            changed.append((label, q, uo[q], un[q]))


def main():
    show_diff = "--no-diff" not in sys.argv
    counts, changed = {}, []
    print("E2 code at %s (git cat-file) vs the E2B working tree; unit = function / method / class body / module level"
          % SRC_COMMIT)
    for old_d, new_d in PAIRS:
        old_files = git_ls(SRC_COMMIT, old_d)
        new_files = sorted(p.name for p in Path(new_d).glob("*.py"))
        for f in sorted(set(old_files) | set(new_files)):
            if f not in new_files:
                print("REMOVED  file %s/%s" % (old_d, f))
                counts["REMOVED file"] = counts.get("REMOVED file", 0) + 1
                continue
            new_text = (Path(new_d) / f).read_text(encoding="utf-8")
            if f not in old_files:
                print("NEW      file %s/%s" % (new_d, f))
                counts["NEW file"] = counts.get("NEW file", 0) + 1
                compare(None, new_text, "%s/%s" % (new_d, f), False, counts, changed)
                continue
            compare(git_blob(SRC_COMMIT, "%s/%s" % (old_d, f)), new_text, "%s/%s" % (new_d, f), show_diff, counts,
                    changed)
    for old_f, new_f in FILES:
        compare(git_blob(SRC_COMMIT, old_f), Path(new_f).read_text(encoding="utf-8"), new_f, show_diff, counts,
                changed)
    if changed:
        print("\n# unified diff of every CHANGED unit (E2 left, E2B right)")
        for label, q, a, b in changed:
            sys.stdout.writelines(difflib.unified_diff(a.splitlines(keepends=True), b.splitlines(keepends=True),
                                                       "e2:%s::%s" % (label, q), "e2b:%s::%s" % (label, q)))
            print()
    print("\nCOUNTS:", ", ".join("%s %d" % kv for kv in sorted(counts.items())))


if __name__ == "__main__":
    main()
