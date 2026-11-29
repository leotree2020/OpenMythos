#!/usr/bin/env python3
"""Stage C patch (copy of reports/impl/a/provenance_check.py; only the output path and this line differ): check reports/impl/PROVENANCE.md against the repository (Implementation Task Order V1.0 section 2).

For every row of the PROVENANCE table: the listed source blob equals `git rev-parse <START>:<source>`; a file of state
逐字节相同 is byte-identical to that blob; a file of state 依赖行相同 has exactly the non-comment lines of the source;
for 修改 / 部分移植 the numbers of added and removed lines against the source are printed and the unified diffs written
to reports/impl/c2/provenance_diffs.txt. Also: every file under src/ and tests/ (no __pycache__) is a row of the table;
metrix/e1-pilot/ has no change against START (commits and working tree); outside metrix/ only the two agent
definitions differ from START, and their frontmatter name and tools lines are unchanged (their diff is printed).
Prints RESULT: PASS or RESULT: FAIL (exit 1). Run from the repository root:
  python3 metrix/e1-v1/reports/impl/c2/provenance_check.py
"""
import difflib
import re
import subprocess
import sys
from pathlib import Path

START = "e3ea4fe16b6e422a4826829bde53845a74184635"
V1 = Path("metrix/e1-v1")
FAIL = []


def check(name, ok, detail=""):
    print("CHECK %-74s %s %s" % (name, "ok" if ok else "FAIL", detail))
    if not ok:
        FAIL.append(name)


def git(*args, binary=False):
    r = subprocess.run(["git", *args], capture_output=True, check=True)
    return r.stdout if binary else r.stdout.decode("utf-8")


def rows():
    out = []
    for ln in (V1 / "reports/impl/PROVENANCE.md").read_text(encoding="utf-8").split("\n"):
        m = re.fullmatch(r"\| `([^`]+)` \| (?:`([^`]+)`|—) \| (?:`([0-9a-f]{40})`|—) \| (\S+) \| .* \|", ln)
        if m:
            out.append(m.groups())
    return out


def main():
    print("START %s; HEAD %s" % (START, git("rev-parse", "HEAD").strip()))
    table = rows()
    diffs = []
    for target, source, blob, state in table:
        tpath = V1 / target
        check("exists %s" % target, tpath.is_file())
        if state == "新写":
            check("new file has no source: %s" % target, source is None and blob is None)
            continue
        got = git("rev-parse", "%s:%s" % (START, source)).strip()
        check("source blob %s" % source, got == blob, got)
        src = git("cat-file", "blob", got, binary=True)
        ours = tpath.read_bytes()
        if state == "逐字节相同":
            check("byte-identical %s == %s" % (target, source), ours == src)
        elif state == "依赖行相同":
            a = [ln for ln in src.decode("utf-8").split("\n") if not ln.startswith("#")]
            b = [ln for ln in ours.decode("utf-8").split("\n") if not ln.startswith("#")]
            check("non-comment lines identical %s == %s" % (target, source), a == b, "%d lines" % len(a))
        elif state in ("修改", "部分移植"):
            d = list(difflib.unified_diff(src.decode("utf-8").splitlines(), ours.decode("utf-8").splitlines(),
                                          "a/" + source, "b/metrix/e1-v1/" + target, lineterm="", n=3))
            plus = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
            minus = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
            print("      %s (%s): +%d -%d lines against %s" % (target, state, plus, minus, source))
            diffs.append("\n".join(d))
        else:
            check("known state %r for %s" % (state, target), False)
    (V1 / "reports/impl/c2/provenance_diffs.txt").write_text(
        "# unified diffs of the 修改 / 部分移植 files of PROVENANCE.md against their Pilot sources at %s\n%s\n"
        % (START, "\n".join(diffs)), encoding="utf-8")
    listed = {t for t, _, _, _ in table}
    present = {p.relative_to(V1).as_posix() for d in ("src", "tests") for p in (V1 / d).rglob("*")
               if p.is_file() and "__pycache__" not in p.parts}
    check("every file under src/ and tests/ is in PROVENANCE.md", present <= listed, sorted(present - listed))
    pilot = git("diff", "--name-only", START, "--", "metrix/e1-pilot").strip()
    pilot_wt = git("status", "--porcelain", "--", "metrix/e1-pilot").strip()
    check("metrix/e1-pilot unchanged against START (commits)", pilot == "", pilot)
    check("metrix/e1-pilot unchanged (working tree and index)", pilot_wt == "", pilot_wt)
    outside = set(git("diff", "--name-only", START, "--", ".", ":(exclude)metrix").split())
    outside |= {ln[3:] for ln in git("status", "--porcelain", "--", ".", ":(exclude)metrix").split("\n") if ln}
    allowed = {".claude/agents/code-reviewer.md", ".claude/agents/data-auditor.md"}
    check("outside metrix/ only the two agent definitions differ", outside <= allowed, sorted(outside))
    for rel in sorted(allowed):
        old = git("cat-file", "blob", "%s:%s" % (START, rel)).split("\n")
        new = Path(rel).read_text(encoding="utf-8").split("\n")
        head = lambda lines: [ln for ln in lines[:6] if re.match(r"(name|tools):", ln)]
        check("frontmatter name and tools lines unchanged: %s" % rel, head(old) == head(new) and len(head(new)) == 2,
              head(new))
        print("\n".join(difflib.unified_diff(old, new, "a/" + rel, "b/" + rel, lineterm="", n=0)))
    print("RESULT: %s" % ("PASS" if not FAIL else "FAIL " + ", ".join(FAIL)))
    return 0 if not FAIL else 1


if __name__ == "__main__":
    sys.exit(main())
