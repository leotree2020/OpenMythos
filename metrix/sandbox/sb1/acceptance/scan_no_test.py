"""SANDBOX：不是证据

SB1 acceptance item 3 (OWNER_MESSAGE.md part 三), static part: no call of SB1 reads or generates TEST. Standard
library only; reads source files, imports nothing of SB1 or v1b.

  python3 metrix/sandbox/sb1/acceptance/scan_no_test.py

A. Every line of the SB1 Python files (metrix/sandbox/sb1/**/*.py, this file excluded) that matches the TEST pattern.
B. Every v1b name SB1 uses (`<alias>.<name>` with the aliases of SB1's `from metrix_e1v1b import <module> as <alias>`
   lines, and the names imported directly): for a function or class, its source in metrix/e1-v1b/src/metrix_e1v1b
   (ast) and every line of it that matches the TEST pattern; for a constant, its value line. One level: the bodies
   of the v1b functions SB1 calls, not the functions they call (the runtime trace, trace_data_prep.txt, covers the
   data path as a whole).
"""
import ast
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB1 = HERE.parent
V1B = SB1.parents[1] / "e1-v1b" / "src" / "metrix_e1v1b"
PATTERN = re.compile(r"test|TEST|Test")


def sb1_files():
    return sorted(p for p in SB1.rglob("*.py") if p.resolve() != Path(__file__).resolve() and "__pycache__" not in p.parts)


def main():
    print("SANDBOX：不是证据")
    print("TEST pattern (regular expression): %s" % PATTERN.pattern)
    files = sb1_files()
    print("\nA. SB1 Python files (%d): %s" % (len(files), ", ".join(str(p.relative_to(SB1)) for p in files)))
    n = 0
    for p in files:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if PATTERN.search(line):
                n += 1
                print("  %s:%d: %s" % (p.relative_to(SB1), i, line.strip()))
    print("  (%d matching lines)" % n)

    alias = {}
    direct = {}
    imp = re.compile(r"^\s*from metrix_e1v1b(?:\.(\w+))? import (\w+)(?: as (\w+))?")
    for p in files:
        for line in p.read_text(encoding="utf-8").splitlines():
            m = imp.match(line)
            if not m:
                continue
            pkg_mod, name, al = m.groups()
            if pkg_mod is None:                        # from metrix_e1v1b import <module> as <alias>
                alias[al or name] = name
            else:                                      # from metrix_e1v1b.<module> import <name>
                direct.setdefault(pkg_mod, set()).add(name)
    used = {}
    for p in files:
        text = p.read_text(encoding="utf-8")
        for al, mod in alias.items():
            for name in re.findall(r"\b%s\.([A-Za-z_]\w*)" % re.escape(al), text):
                used.setdefault(mod, set()).add(name)
    for mod, names in direct.items():
        used.setdefault(mod, set()).update(names)
    print("\nB. v1b names used by SB1: %d in %d modules (aliases %s)" % (
        sum(len(v) for v in used.values()), len(used), ", ".join("%s=%s" % kv for kv in sorted(alias.items()))))
    flagged = 0
    for mod in sorted(used):
        src_path = V1B / ("%s.py" % mod)
        src = src_path.read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src)
        defs = {}
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                defs[node.name] = node
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                for t in targets:
                    if isinstance(t, ast.Name):
                        defs.setdefault(t.id, node)
        for name in sorted(used[mod]):
            node = defs.get(name)
            if node is None:
                print("  %s.%s: not defined at module level of %s.py (imported there)" % (mod, name, mod))
                continue
            body = lines[node.lineno - 1:node.end_lineno]
            hits = [(node.lineno + k, l.strip()) for k, l in enumerate(body) if PATTERN.search(l)]
            kind = "def" if isinstance(node, ast.FunctionDef) else "class" if isinstance(node, ast.ClassDef) else "="
            if hits:
                flagged += 1
                print("  %s.%s (%s, %s.py:%d-%d): %d matching lines" % (mod, name, kind, mod, node.lineno,
                                                                      node.end_lineno, len(hits)))
                for ln, l in hits:
                    print("      %d: %s" % (ln, l))
            else:
                print("  %s.%s (%s, %s.py:%d-%d): none" % (mod, name, kind, mod, node.lineno, node.end_lineno))
    print("\n%d of the v1b names used by SB1 have matching lines in their own source (listed above)" % flagged)
    return 0


if __name__ == "__main__":
    sys.exit(main())
