"""data-auditor, METRIX-E2B confirmation round after round 2: shared helpers (my own code; parts copied from my round-2
files da_e2b_r2_lib.py, da_e2b_r2_e_sync.py and da_e2b_r2_g_scope.py, with the trees changed).

Reads only (git cat-file / the worktree): the staged tree under review ccc5f216ca0f..., the round-2 staged tree
27a3cc421759..., the round-1 staged tree 2195256d94df..., the METRIX-E2 frozen files at 5d9cd85c..., and the review
inputs under metrix/e2b/reviews/. No TEST file, no record file, no tokenizer, no model weights, no network.
It does not import, call or copy any Executor code (metrix/e2b/audit/e2b_*.py, metrix/e2/audit/e2_*.py, src/);
e2b_protocol_apply.py is only read as the text of its git diff.

Run as a script it prints the environment header and the tree identities only:
  python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_confirm_lib.py
"""
import json
import platform
import re
import socket
import subprocess
import sys

REPO = "/home/user/OpenMythos"
TREE = "ccc5f216ca0f77af87718e2b573d3200c637f737"      # staged tree under review (confirmation round)
TREE_R2 = "27a3cc4217594ccb4dfd0d84d82f2253628ce167"   # staged tree of round 2
TREE_R1 = "2195256d94dffb21c00416ec86879463ff176411"   # staged tree of round 1
E2_FROZEN = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"  # METRIX-E2 freeze commit
REVDIR = f"{REPO}/metrix/e2b/reviews/tree-ccc5f216ca0f"
REVDIR_R2 = f"{REPO}/metrix/e2b/reviews/tree-27a3cc421759"
PROT = "metrix/e2b/METRIX_E2B_PROTOCOL.md"
CH = "metrix/e2b/reports/E2B_CHANGES.md"
GEN = "metrix/e2b/audit/e2b_protocol_apply.py"
GEN_STDOUT = "metrix/e2b/audit/e2b_protocol_apply_stdout.txt"
FILES = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"]
FIVE = ["metrix/e2b/METRIX_E2B_PROTOCOL.md"] + [f"metrix/e2b/{f}" for f in FILES]
FAILS = []
NOTES = []


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, check=True).stdout


def header(title):
    print(title)
    print(f"host {socket.gethostname()} (Claude Code remote cloud container, CPU only); python {platform.python_version()}")
    print(f"HEAD {git('rev-parse', 'HEAD').decode().strip()}; staged tree under review {TREE}; round-2 tree {TREE_R2}")
    wt = git("write-tree").decode().strip()
    r1 = subprocess.run(["git", "-C", REPO, "diff-index", "--cached", "--quiet", TREE]).returncode
    r2 = subprocess.run(["git", "-C", REPO, "diff-files", "--quiet"]).returncode
    print(f"$ git write-tree -> {wt}")
    print(f"$ git diff-index --cached --quiet {TREE[:12]} -> rc {r1} (index == tree); $ git diff-files --quiet -> rc {r2} (tracked worktree == index)")
    if wt != TREE or r1 or r2:
        FAILS.append("staged tree / index / worktree differ from the tree under review")
    print()


def blob(tree, path):
    return git("cat-file", "-p", f"{tree}:{path}")


def tree_text(path):
    """Bytes of a file in the tree under review, also checked against the worktree."""
    b = blob(TREE, path)
    with open(f"{REPO}/{path}", "rb") as f:
        if f.read() != b:
            FAILS.append(f"worktree != tree: {path}")
    return b


def r2_text(path):
    return blob(TREE_R2, path)


def e2_text(path):
    return blob(E2_FROZEN, path)


def cmp(label, got, want, tag="file", width=78):
    ok = got == want
    if not ok:
        FAILS.append(f"{label}: mine {got!r} vs {tag} {want!r}")
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def footer():
    print()
    if NOTES:
        print("NOTES (not mismatches):")
        for n in NOTES:
            print("  - " + n)
    print(f"MISMATCHES: {len(FAILS)}")
    for f in FAILS:
        print("  - " + f)
    print("RESULT: " + ("PASS" if not FAILS else "FAIL"))


def run_main(main):
    try:
        main()
    except Exception as e:  # any failure to recompute is a mismatch (not recomputable)
        import traceback
        traceback.print_exc(file=sys.stdout)
        FAILS.append(f"exception: {e!r}")
    footer()


# ---------------------------------------------------------------- E2B_CHANGES.md parsing (copied from my round 2)

def blocks(md):
    """Fenced ```text blocks after a label line, returned as (label, text) in order."""
    return [(m.group(1), m.group(2)) for m in
            re.finditer(r"(被替换的原句|替换后的条文|原值|新值):\n\n```text\n(.*?)\n```", md, re.S)]


def parts(ch):
    return (ch[ch.index("## 1. 协议的内容改动"):ch.index("## 2. 协议的改名")],
            ch[ch.index("## 2. 协议的改名"):ch.index("## 3. 四个 JSON")],
            ch[ch.index("## 3. 四个 JSON"):ch.index("## 4. `metrix/CLAUDE.md`")],
            ch[ch.index("## 4. `metrix/CLAUDE.md`"):])


def part1_items(p1):
    """[(number, heading title, original, new)] in order."""
    heads = re.findall(r"^### (1\.\d+) (.*)$", p1, re.M)
    bl = blocks(p1)
    pairs = [(bl[i][1], bl[i + 1][1]) for i in range(0, len(bl), 2)]
    return [(n, t, o, nw) for (n, t), (o, nw) in zip(heads, pairs)]


def part3_items(p3):
    items = re.findall(r"^### (\S+\.json) `([^`]+)`", p3, re.M)
    bl = blocks(p3)
    return [(f, p, o, n) for (f, p), (_, o), (_, n) in zip(items, bl[0::2], bl[1::2])]


def part2_rows(p2):
    rows = []
    for line in p2.splitlines():
        m = re.match(r"^\| (\d+) \| (.*) \|$", line)
        if m:
            cl = re.split(r"(?<!\\) \| ", m.group(2))
            rows.append((int(m.group(1)), cl[0].replace("\\|", "|"), cl[1].replace("\\|", "|")))
    return rows


def cells(line):
    s = line.strip()
    s = s[2:-2] if s.endswith(" |") else s[2:]
    return [c.replace("\\|", "|") for c in re.split(r"(?<!\\) \| ", s)]


def rows41(p4):
    t = p4[p4.index("### 4.1"):p4.index("### 4.2")]
    return [x for x in t.splitlines() if re.match(r"^\| \d+ \| ", x)]


def rows42(p4):
    t = p4[p4.index("### 4.2"):]
    return [x for x in t.splitlines() if re.match(r"^\| \S+\.json \| `", x)]


def section_of(lines, ln):
    """Section number of line ln (1-based): the nearest heading at or above it."""
    for i in range(ln - 1, -1, -1):
        m = re.match(r"^(#{2,3}) (\S+?)\.? ", lines[i])
        if m:
            return m.group(2).rstrip(".")
    return "head"


def resolve(obj, path):
    """Value at a dotted path whose keys may themselves contain dots; KeyError if absent."""
    if path == "":
        return obj
    if isinstance(obj, list):
        head, _, rest = path.partition(".")
        if not head.isdigit() or int(head) >= len(obj):
            raise KeyError(path)
        return resolve(obj[int(head)], rest)
    if isinstance(obj, dict):
        for k in sorted(obj, key=len, reverse=True):
            if path == k:
                return obj[k]
            if path.startswith(k + "."):
                try:
                    return resolve(obj[k], path[len(k) + 1:])
                except KeyError:
                    continue
    raise KeyError(path)


def diffs(a, b, p=""):
    """Paths (dotted) of the smallest differing sub-trees between a and b."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in list(a) + [k for k in b if k not in a]:
            q = f"{p}.{k}" if p else k
            if k not in a or k not in b:
                out.append(q)
            else:
                out += diffs(a[k], b[k], q)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diffs(x, y, f"{p}.{i}" if p else str(i))
        return out
    return [] if a == b and type(a) is type(b) else [p]


def covered_lines(e2p, items):
    """E2 line number -> [(item number, title)] of the part-1 items whose replaced original spans that line."""
    cov = {}
    for n, t, o, nw in items:
        a = e2p.index(o)
        first = e2p.count("\n", 0, a) + 1
        for ln in range(first, first + o.count("\n") + 1):
            cov.setdefault(ln, []).append((n, t))
    return cov


def jload(raw):
    return json.loads(raw)


if __name__ == "__main__":
    def _main():
        header("da_e2b_confirm_lib (data-auditor, E2B confirmation round): environment header only")
        for t, name in ((TREE, "under review"), (TREE_R2, "round 2"), (TREE_R1, "round 1"), (E2_FROZEN, "E2 freeze commit")):
            kind = git("cat-file", "-t", t).decode().strip()
            print(f"  {name:<16} {t}: git cat-file -t -> {kind}")
    run_main(_main)
