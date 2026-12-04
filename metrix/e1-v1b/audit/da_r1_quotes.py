#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft), item E: every sentence the draft
introduces with  v1 原句:「…」  must occur verbatim, exactly once, in the v1
protocol (bytes of the freeze commit 9a19e70e; also the working tree).
Brackets are matched with nesting (「 opens, 」 closes). Written from scratch.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_quotes.py   (repo root)
"""
import os
import re
import subprocess

ROOT = os.getcwd()
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
DRAFT = os.path.join(ROOT, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
V1P = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
OPEN, CLOSE = "「", "」"
MARK = "v1 原句:" + OPEN
REPL = "替换为:" + OPEN

draft = open(DRAFT, encoding="utf-8").read()
v1_frozen = subprocess.run(["git", "cat-file", "blob", f"{FREEZE}:{V1P}"], cwd=ROOT,
                           capture_output=True, check=True).stdout.decode("utf-8")
v1_wt = open(os.path.join(ROOT, V1P), encoding="utf-8").read()
v1_lines = v1_frozen.split("\n")


def bracket_body(text, start):
    """text[start] is just after an opening bracket; return (body, end index after the closing bracket)."""
    depth = 1
    i = start
    while i < len(text):
        c = text[i]
        if c == OPEN:
            depth += 1
        elif c == CLOSE:
            depth -= 1
            if depth == 0:
                return text[start:i], i + 1
        i += 1
    return None, None


def line_of(text, idx):
    return text.count("\n", 0, idx) + 1


def heading_before(lines, lineno):
    for k in range(lineno - 1, -1, -1):
        if lines[k].startswith("#"):
            return lines[k].strip()
    return "(none)"


def all_occurrences(hay, needle):
    out, i = [], hay.find(needle)
    while i != -1:
        out.append(i)
        i = hay.find(needle, i + 1)
    return out


draft_lines = draft.split("\n")
quotes = []
for m in re.finditer(re.escape(MARK), draft):
    body, end = bracket_body(draft, m.end())
    quotes.append((m.start(), body, end))
repls = []
for m in re.finditer(re.escape(REPL), draft):
    body, end = bracket_body(draft, m.end())
    repls.append((m.start(), body, end))

print("# data-auditor round 1: item E (v1 quotes in the draft)")
print(f"v1 protocol: git cat-file blob {FREEZE[:8]}:{V1P} ({len(v1_frozen.encode())} bytes); working tree identical: {v1_frozen == v1_wt}")
print(f"draft markers '{MARK}': {len(quotes)}; '{REPL}': {len(repls)}")
bad = 0
real = 0
for pos, body, end in quotes:
    ln = line_of(draft, pos)
    if body is None:
        print(f"draft line {ln}: UNBALANCED brackets")
        bad += 1
        continue
    if body == "…":
        print(f"draft line {ln}: placeholder '…' in the header description (not a quote; skipped)")
        continue
    real += 1
    occ = all_occurrences(v1_frozen, body)
    occ_wt = all_occurrences(v1_wt, body)
    v1ln = [line_of(v1_frozen, o) for o in occ]
    status = "OK" if len(occ) == 1 and len(occ_wt) == 1 else "BAD"
    if status == "BAD":
        bad += 1
    # nearest replacement after the quote, on the same draft line
    rep = next((r for r in repls if r[0] > pos and line_of(draft, r[0]) == ln), None)
    rep_note = "replacement follows on same line" if rep else "NO replacement on same line"
    print(f"draft line {ln:>4} [{heading_before(draft_lines, ln)[:30]}] -> v1 occurrences {len(occ)} (worktree {len(occ_wt)}) "
          f"at v1 line(s) {v1ln} [{heading_before(v1_lines, v1ln[0])[:40] if v1ln else '-'}] {status}; {rep_note}; "
          f"len {len(body)} :: {body[:60]}")
    if rep and rep[1] is not None and rep[1] == body:
        print("      NOTE: replacement text identical to the quote")
print(f"real quotes {real}; bad {bad}")
# every replacement text must be absent from v1 (it is new text) -- informational
for pos, body, end in repls:
    if body is None:
        print(f"replacement at draft line {line_of(draft, pos)}: UNBALANCED")
        bad += 1
        continue
    n = len(all_occurrences(v1_frozen, body))
    if n:
        print(f"INFO replacement at draft line {line_of(draft, pos)} occurs {n} time(s) verbatim in v1 :: {body[:60]}")
print("RESULT:", "OK" if bad == 0 else "PROBLEMS FOUND")
