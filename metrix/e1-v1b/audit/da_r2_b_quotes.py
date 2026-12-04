# data-auditor round 2 (METRIX-E1-V1B draft, staged tree 2ceb37be), item B.
# Written by the data-auditor for this round; no Executor code is imported, called or copied (the Executor's
# reports/authoring/v1_quote_check.txt is only parsed for its summary line).
#
# Every sentence introduced in the staged draft by 'v1 原句:「' (bracket matched with nesting) must occur verbatim and
# exactly once in the v1 protocol bytes of the freeze commit 9a19e70e. Also reported: the section of the draft that
# contains the quote and the section of v1 that contains the occurrence (by the '## n.' / '### n.m' heading number),
# the count of '替换为:「' markers, and the same count in the v1 working tree file.
import re
import subprocess
import sys

REPO = "/home/user/OpenMythos"
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
MARK = "v1 原句:「"
REPL = "替换为:「"


def git_blob(spec):
    return subprocess.run(["git", "-C", REPO, "cat-file", "blob", spec], capture_output=True, check=True).stdout.decode("utf-8")


def bracket_end(text, start):
    """start = index just after an opening 「; return index of the matching 」 (nesting counted)."""
    depth = 1
    i = start
    while i < len(text):
        c = text[i]
        if c == "「":
            depth += 1
        elif c == "」":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unbalanced bracket from offset %d" % start)


def line_of(text, off):
    return text.count("\n", 0, off) + 1


def section_at(text, off):
    """Number of the last '#'-heading before off: '## 13. ...' -> '13'; '### 9.1 ...' -> '9.1'; '## V. ...' -> 'V';
    no heading other than the title -> 'header'."""
    num = "header"
    for m in re.finditer(r"^(#{2,3}) ([0-9]+(?:\.[0-9]+)?|[A-Z])[.\s、]", text[:off], re.M):
        num = m.group(2)
    return num


draft = git_blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
v1 = git_blob("%s:metrix/e1-v1/METRIX_E1V1_PROTOCOL.md" % FREEZE)
v1_wt = open(REPO + "/metrix/e1-v1/METRIX_E1V1_PROTOCOL.md", encoding="utf-8").read()
print("# data-auditor round 2, item B: v1 quotes in the staged draft vs the v1 protocol at the freeze commit")
print("draft: index blob of metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md (%d chars, %d lines)" % (len(draft), draft.count("\n")))
print("v1:    %s:metrix/e1-v1/METRIX_E1V1_PROTOCOL.md (%d chars); working tree identical: %s" % (FREEZE[:8], len(v1), v1 == v1_wt))
print("markers %r: %d; markers %r: %d" % (MARK, draft.count(MARK), REPL, draft.count(REPL)))

bad = []
real = 0
pos = 0
rows = []
while True:
    i = draft.find(MARK, pos)
    if i < 0:
        break
    s = i + len(MARK)
    e = bracket_end(draft, s)
    q = draft[s:e]
    pos = e + 1
    ln = line_of(draft, i)
    if q == "…":
        print("draft line %4d: placeholder '…' in the header row (description of the notation, not a quote; skipped)" % ln)
        continue
    real += 1
    n = v1.count(q)
    n_wt = v1_wt.count(q)
    occ = [m.start() for m in re.finditer(re.escape(q), v1)]
    v1_lines = [line_of(v1, o) for o in occ]
    v1_secs = [section_at(v1, o) for o in occ]
    d_sec = section_at(draft, i)
    after = draft[pos:pos + 12]
    repl_follows = after.startswith(REPL) or after.lstrip(" ").startswith(REPL) or draft[pos:pos + 40].find(REPL) >= 0
    ok = (n == 1 and n_wt == 1)
    sec_ok = (len(v1_secs) == 1 and (v1_secs[0] == d_sec or d_sec in ("V",)))
    tag = "OK" if ok else "BAD"
    if not ok:
        bad.append((ln, q[:60], n))
    short = q if len(q) <= 70 else q[:70] + "…"
    print("draft line %4d (draft section %-6s) -> v1 occurrences %d (worktree %d) at v1 line(s) %s (v1 section %s) %s%s; replacement marker follows: %s :: %s"
          % (ln, d_sec, n, n_wt, v1_lines, ",".join(v1_secs), tag, "" if sec_ok else " [section differs]", repl_follows, short))
    rows.append((ln, q))

print("real quotes %d; bad %d" % (real, len(bad)))
st9 = [q for ln, q in rows if q.startswith("- ST9:")]
print("ST9 quote present: %s; v1 occurrences %s" % (bool(st9), [v1.count(q) for q in st9]))
if st9:
    print("   ST9 quote text: %s" % st9[0])

# The Executor's summary line, for comparison only.
ex = open(REPO + "/metrix/e1-v1b/reports/authoring/v1_quote_check.txt", encoding="utf-8").read()
ex_idx = git_blob(":metrix/e1-v1b/reports/authoring/v1_quote_check.txt")
m = re.search(r"^quotes (\d+) bad (\d+)$", ex_idx, re.M)
print("Executor reports/authoring/v1_quote_check.txt (index blob; worktree identical: %s): %s" % (ex == ex_idx, m.group(0) if m else None))
ex_lines = [int(x) for x in re.findall(r"^line\s+(\d+) occurrences in v1 1 OK", ex_idx, re.M)]
mine = [ln for ln, q in rows]
print("Executor quote lines: %s" % ex_lines)
print("auditor  quote lines: %s" % mine)
same = (m is not None and int(m.group(1)) == real and int(m.group(2)) == len(bad) and ex_lines == mine)
print("agreement with the Executor (count, bad count, line list): %s" % same)
ok_all = (not bad) and same and bool(st9)
print("RESULT: %s" % ("OK" if ok_all else "NOT OK"))
sys.exit(0 if ok_all else 1)
