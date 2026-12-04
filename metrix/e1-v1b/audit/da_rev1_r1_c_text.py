#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 1, round 1, part C.

(a) 0.90 search in the protocol and TARGET_SPACE.json of the staged tree 1154ce89 (and, as a supplement,
    in the v1 frozen protocol sections that v1b inherits unchanged): every occurrence, classified.
(b) Section-by-section difference (## / ### headings) of the protocol between 15577d8 and the staged tree,
    every changed hunk listed with the auditor's attribution to revision-1 items 1-11; plus an independent
    re-application of the edits written in reports/REVISION_1_CHANGES.md to the 15577d8 files
    (parsed from the Markdown text only; no Executor module is imported).

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import datetime
import difflib
import hashlib
import json
import platform
import re
import socket
import subprocess
import sys

ROOT = "/home/user/OpenMythos"
BASE = "15577d89cfddba7d8522829a4cbc2c651fac2d3f"
TREE = "1154ce89a3b6118c9f118ad4302d08a1894be167"
V1 = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
PROTO = "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md"
TSJ = "metrix/e1-v1b/TARGET_SPACE.json"
PROBLEMS = []


def blob(rev, path):
    return subprocess.run(["git", "-C", ROOT, "cat-file", "-p", rev + ":" + path],
                          check=True, capture_output=True).stdout.decode("utf-8")


def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


print("# data-auditor da_rev1_r1_c_text.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); base %s; audited tree %s" % (BASE, TREE))
print()
new_p, old_p = blob(TREE, PROTO), blob(BASE, PROTO)
new_t, old_t = blob(TREE, TSJ), blob(BASE, TSJ)
print("sha256 protocol base %s, tree %s; TARGET_SPACE base %s, tree %s" % (sha(old_p), sha(new_p), sha(old_t), sha(new_t)))
print()

# =============================================================================================
print("=== C(a). 0.90 as comparison point / stop / L-selection condition ===")
print("search (Python re, per line): value 0.9 with any trailing zeros not preceded by a word char or '.':  (?<![\\w.])0\\.90*(?!\\d)")
print("        plus  9/10 | 432/480 | 三个比较点 | three .*points | 0.70[–-]0.90 | 九成 | 90 ?%% | \\bG0\\.9\\b (gate id, listed separately)")
PAT = re.compile(r"(?<![\w.])0\.90*(?!\d)|9/10|432/480|三个比较点|three (?:comparison )?points|0\.70[–-]0\.90|九成|90 ?%")
GATE = re.compile(r"G0\.9(?!\d)")
# classification per line: (substring identifying the line, category, why it is not a rule that uses 0.90 as a
# comparison point, stop condition or L-selection condition); the first matching key classifies every hit on the line
CLASS = [
    ("| 6.2 | 替换(t ∈ {0.70, 0.80},取消 0.90", "NEGATION", "R table row: 6.2 replaced, 0.90 cancelled"),
    ("v1 理由中“三个比较点”的读法", "RECORD", "R table row of 9.4"),
    ("主实验到 0.90 即停;修订 1 第 2、3 项之后为到 0.80 即停", "HISTORY", "R table row: the draft rule is named and superseded in the same sentence"),
    ("2. **步数上限 S_max = 240 步(8 遍)**", "DATA/RATIONALE", "V item 2: 9/10 = 0.9000 is a v1 Acq value (F seed 202, step 180); last sentence points to item 5"),
    ("5. **比较点取消 0.90**", "RATIONALE", "V item 5: rationale for cancelling 0.90 (revision 1 item 1)"),
    ("| F 种子 202 | 29/120 = 0.2417", "DATA", "determinism table: v1 Acq value 9/10 at step 180"),
    ("| 2. A 三个种子第一次 Acq ≥ 0.90 的遍数 |", "RECORD", "V self-check row 2: authoring record; says 0.90 is no longer a comparison point"),
    ("v1 第 6.2 节替换(修订 1 第 1 项;Owner 决定,2026-12-04)", "QUOTE/NEGATION", "6.2: quoted v1 sentence being replaced; new text says '0.90 不是比较点,也不是停止或选择的条件'"),
    ("为什么预计能覆盖 0.70–0.90", "QUOTE", "6.3 d0: title of a v1 rationale bullet, 'only a record of the rationale'"),
    ("“三个比较点”指 v1 的 {0.70, 0.80, 0.90},作为理由的记录保留", "RECORD", "9.4: v1 rationale wording kept as a record; the points are those of 6.2"),
    ("`Acc_CB(F@d0)` < 0.90", "OTHER", "ST3: closed-book accuracy of F@d0 (Gate 0 G0.4); revision 1 item 1: F@d0 and Gate 0 unaffected"),
    ("betas (0.9, 0.999)", "OTHER", "AdamW beta1"),
    ("0.90 is no comparison point and no stop or selection condition", "NEGATION", "TARGET_SPACE iso.secondary"),
]


def classify(line, start, end):
    for key, cat, why in CLASS:
        if key in line:
            return cat, why
    return None, None


unclassified = 0
rule_hits = 0
for name, text in (("protocol", new_p), ("TARGET_SPACE.json", new_t)):
    print(" -- %s (staged tree) --" % name)
    for i, line in enumerate(text.split("\n"), 1):
        for m in PAT.finditer(line):
            cat, why = classify(line, m.start(), m.end())
            if cat is None:
                unclassified += 1
                cat, why = "UNCLASSIFIED", "-"
            print("  line %3d col %3d %-15s %-48r | %s" % (i, m.start(), cat, line[max(0, m.start() - 30):m.end() + 18], why))
        for m in GATE.finditer(line):
            print("  line %3d col %3d %-15s %-48r | gate id G0.9 (Gate 0 item 9, 'not applicable'), not the value 0.90" % (i, m.start(), "GATE-ID", line[max(0, m.start() - 20):m.end() + 20]))
ts = json.loads(new_t)


def walk(o, p=""):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, p + "." + k)
    elif isinstance(o, list):
        for j, v in enumerate(o):
            yield from walk(v, "%s[%d]" % (p, j))
    else:
        yield p, o


nums = [(p, v) for p, v in walk(ts) if isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v - 0.9) < 1e-12]
print("  TARGET_SPACE numeric leaves equal to 0.9: %s" % nums)
for p, v in walk(ts):
    if isinstance(v, str) and re.search(r"0\.7.{0,3}0\.8.{0,3}0\.9|t = 0\.9|s_0\.9|0\.9 ", v):
        print("  TARGET_SPACE string with a 0.9 pattern: %s = %r" % (p, v[:120]))
print("  targets: iso.targets = %s; protocol 6.2 replacement contains 't ∈ {0.70, 0.80}': %s"
      % (ts["iso"]["targets"], "比较点(Owner 决定,2026-12-04):t ∈ {0.70, 0.80}。" in new_p))
print("  unclassified occurrences: %d" % unclassified)
if unclassified:
    PROBLEMS.append("C(a) unclassified 0.90 occurrences: %d" % unclassified)
print()
print(" -- supplement: v1 frozen protocol (%s) occurrences, and whether v1b replaces or inherits that section --" % V1[:8])
v1p = blob(V1, "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md")
sec = "?"
INHERIT = {
    "6.2": "replaced (v1b 6.2)", "6.3": "replaced (v1b 6.3; v1 bullet kept only as rationale record, header '记号')",
    "6.4": "replaced (v1b 6.4)", "9.1": "inherited; G0.4 is Acc_CB >= 0.90 (closed-book, F@d0), not a comparison point",
    "9.3": "inherited; v1b 9.3 adds 't ∈ {0.70, 0.80}' for 'every comparison point t'",
    "9.4": "inherited; v1b 9.4 parenthesis: 'three comparison points' = v1's, kept as rationale record", "10": "replaced (v1b 10)",
    "11": "replaced (v1b 11; betas)", "12": "replaced (v1b 12)",
}
for i, line in enumerate(v1p.split("\n"), 1):
    mh = re.match(r"^#{2,3} (\d+(?:\.\d+)?)", line)
    if mh:
        sec = mh.group(1)
    for m in re.finditer(r"(?<![\w.])0\.90*(?!\d)|三个比较点|0\.70[–-]0\.90|每个比较点", line):
        print("  v1 line %3d section %-4s %-44r -> %s" % (i, sec, line[max(0, m.start() - 24):m.end() + 14], INHERIT.get(sec, "UNMAPPED")))
        if sec not in INHERIT:
            PROBLEMS.append("C(a) v1 occurrence in unmapped section %s" % sec)
print()

# =============================================================================================
print("=== C(b1). section-by-section difference of the protocol, %s -> tree %s ===" % (BASE[:7], TREE[:8]))


def sections(text):
    out, cur, key = [], [], "header"
    for line in text.split("\n"):
        m = re.match(r"^(##|###) (\S+?)[\.、 ]", line)
        if m and line.startswith(("## ", "### ")):
            out.append((key, cur))
            key = re.match(r"^#{2,3} ([^ (]+)", line).group(1).rstrip(".")
            cur = [line]
        else:
            cur.append(line)
    out.append((key, cur))
    return out


so, sn = sections(old_p), sections(new_p)
ko, kn = [k for k, _ in so], [k for k, _ in sn]
print("section keys base: %s" % ko)
print("section keys tree: %s (same list: %s)" % (kn, ko == kn))
if ko != kn:
    PROBLEMS.append("C(b) section lists differ")
hunks = []
for (k, a), (_, b) in zip(so, sn):
    if a == b:
        print("  section %-8s unchanged (%d lines)" % (k, len(a)))
        continue
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    nh = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        nh += 1
        hunks.append((k, nh, tag, a[i1:i2], b[j1:j2]))
    print("  section %-8s CHANGED: %d hunk(s), lines %d -> %d" % (k, nh, len(a), len(b)))
print()


def char_diff(x, y):
    """compact list of changed spans between two strings."""
    sm = difflib.SequenceMatcher(None, x, y, autojunk=False)
    parts = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        parts.append("[%s] -「%s」 +「%s」" % (tag, x[i1:i2][:400], y[j1:j2][:400]))
    return parts


# auditor's attribution of every hunk (key: (section, hunk number)) after reading the hunks below
R = ("RECORD", "section R summary table: bookkeeping of the revision, no rule")
ATTR = {
    "header#1": ("11", "'记号': names the new section-10 paragraph and ST21, ST22"),
    "R#1": R, "R#2": R, "R#3": R, "R#4": R, "R#5": R, "R#6": R, "R#7": R, "R#8": R,
    "V#1": ("1,4,6,7", "'四处' -> '六处' for the new V items 5 and 6; source of the item-2/6/determinism numbers; pointer to section 12 expected values"),
    "V#2": ("1,3,4", "V-1: '细检' wording (item 4); V-2: S_max 480 -> 240 with the six step-180 values (item 3), 0.90 discussion moved to V-5 (item 1)"),
    "V#3": ("1,4,6", "new V-5 (rationale item 1), V-6 (rationale item 4), determinism paragraph and table (item 6)"),
    "V#4": ("1,3", "self-check row 2 annotated as an authoring record"),
    "1#1": ("2,3,4", "Non-claims scope sentence: two-stage checks, stop at 0.80, 240 steps"),
    "5#1": ("4", "evaluation table: check interval"),
    "6.1、6.2#1": ("1", "6.2 no longer inherited unchanged"),
    "6.1、6.2#2": ("1", "6.2 replacement text"),
    "6.3#1": ("1,2,3,4", "check schedule (4), t set (1), stop rule (2), S_max = 240 (3), d0 rationale (2, 3)"),
    "6.4#1": ("1,4", "check steps of the two-stage schedule; t in {0.70, 0.80}"),
    "6.4#2": ("3", "NEVER at step 240"),
    "6.4#3": ("11", "11c: method early end -> NOT_RUN, NOT_REACHED at 0.80 and 0.70"),
    "6.4#4": ("1,4", "arithmetic: Fraction('0.90') removed, Fraction('0.50') added"),
    "6.8#1": ("5,11", "L selection result as status at 0.80 (5); NOT_RUN status (11)"),
    "6.8#2": ("11", "11d, 11e: ST21/ST22 in the selection freeze record"),
    "6.9#1": ("5", "L selection: two-stage flow, stop at 0.80, R by REACHED at 0.80, record fields"),
    "9.1#1": ("2,3", "G0.9 line: stop at 0.80 or step 240"),
    "9.3#1": ("1", "'加一段' -> '加两段' for the added comparison-point paragraph"),
    "9.3#2": ("1", "comparison points in 9.3"),
    "9.4、9.5#1": ("1", "t = 0.70 secondary; v1 'three points' as record"),
    "9.6#1": ("5,11", "NOT_REACHED includes method early end (11); EXCLUDED by status at 0.80 (5)"),
    "10#1": ("11", "new paragraph 'segments and early stop' a-h"),
    "10#2": ("9", "trial: number and cap; step 1: redo needs Owner approval"),
    "10#3": ("2,3,4,11", "step 8: order F, A, L, two-stage checks, stop at 0.80/240, early end; step 9: segment 7 and ST21/ST22"),
    "10#4": ("9", "compute boundary: per-trial cap, number of trials"),
    "11#1": ("2,3", "training length 240 / 8 passes; order k = 1..11"),
    "11#2": ("4", "check row: two-stage; trial checks at 3, 6, 9, 12 unchanged in effect"),
    "11#3": ("2,3,11", "stop row; NOT_RUN"),
    "11#4": ("11", "training-run count is an upper bound under early stops"),
    "11#5": ("3", "numbering note: longest run 330 steps, main and L selection 240"),
    "12#1": ("7", "formula heading"), "12#2": ("7", "formula constants"), "12#3": ("7,11", "upper-bound basis; 11h not reduced"),
    "12#4": ("7", "constant breakdown"), "12#5": ("7", "estimate source"), "12#6": ("7", "estimate table"),
    "12#7": ("7,11", "expected values (7) and per-segment times (11h); old H rule, sensitivity and disk text removed"),
    "12#8": ("7,9,11", "per-segment table (11h), H suggestion (7), trial cap and redo (9), disk (7)"),
    "13#1": ("9", "ST9: trial redo needs Owner approval"),
    "13#2": ("9", "ST20: no redo on the same machine"),
    "13#3": ("11", "ST21, ST22 and the closing paragraph"),
    "14#1": ("11", "11g: PASS only without method early end; case (c); NOT_RUN items"),
    "15#1": ("7", "pending H: estimate, expected range, suggestion 10.5"),
    "15#2": ("1,2,3,4,7,9", "other values: points, 15, 0.50, 3, 0.80, 240; trial cap; disk 250"),
    "17#1": ("RECORD", "change-record row (item 10 rulings recorded, no rule changed)"),
}
print("=== C(b2). every changed hunk (old -> new; for one-to-one line replacements the changed spans only) ===")
for k, n, tag, a, b in hunks:
    hid = "%s#%d" % (k, n)
    at = ATTR.get(hid)
    print("--- hunk %s (%s; %d old line(s) -> %d new line(s)); auditor attribution: %s" % (hid, tag, len(a), len(b), at if at else "NOT YET ATTRIBUTED"))
    for x in a:
        print("    - " + x)
    for y in b:
        print("    + " + y)
    if tag == "replace" and len(a) == len(b):
        print("    changed spans:")
        for x, y in zip(a, b):
            if x != y:
                for p in char_diff(x, y):
                    print("      " + p)
    if at is None:
        PROBLEMS.append("C(b) hunk %s not attributed" % hid)
    elif at[0] == "OUTSIDE":
        PROBLEMS.append("C(b) hunk %s outside items 1-11: %s" % (hid, at[1]))
print()

# =============================================================================================
print("=== C(b2t). TARGET_SPACE.json changed leaf paths (%s -> tree), with attribution by key prefix ===" % BASE[:7])
o_ts, n_ts = json.loads(old_t), json.loads(new_t)


def flat(x, p=""):
    if isinstance(x, dict):
        r = {}
        for k, v in x.items():
            r.update(flat(v, p + "." + k))
        return r
    if isinstance(x, list) and x and all(isinstance(e, dict) for e in x):
        r = {}
        for j, v in enumerate(x):
            r.update(flat(v, "%s[%d]" % (p, j)))
        return r
    return {p: x}


TS_ATTR = [
    (".acquisition_check", "4"), (".checkpoint_retention.disk", "7"), (".compute_matching.recorded", "8"),
    (".controls.F_d0.rationale", "2,3"), (".counts.total_training_runs_note", "11"), (".counts", "7"),
    (".final_status.early_stop", "11"), (".gpu.hardware.device_name_rule", "9"), (".gpu_trial.gpu_hours_cap_scope", "9"),
    (".gpu.", "7"), (".iso.method_rule", "11"), (".iso.arithmetic", "1,4"),
    (".iso.never_rule", "3"), (".iso.s_max", "3"), (".iso.stop_rule", "2"), (".iso", "1"),
    (".l_selection", "5"), (".pending", "7"), (".reported_values[6]", "8,11"), (".reported_values[9]", "5"),
    (".reported_values[10]", "6,11"), (".reported_values[15]", "11"), (".segments", "11"),
    (".training_contract.example_order", "3"), (".training_contract.length", "2,3"), (".training_contract.numbering", "3"),
    (".training_contract.stop", "2,3,11"),
]
fo, fn = flat(o_ts), flat(n_ts)
unattr = 0
for k in sorted(set(fo) | set(fn)):
    a_, b_ = fo.get(k, "<absent>"), fn.get(k, "<absent>")
    if a_ == b_:
        continue
    at = next((it for pre, it in TS_ATTR if k.startswith(pre)), None)
    if at is None:
        unattr += 1
    kind = "added" if a_ == "<absent>" else ("removed" if b_ == "<absent>" else "changed")
    print("  %-58s %-8s item(s) %-7s | old: %s | new: %s" % (k, kind, at or "NONE", str(a_)[:110], str(b_)[:160]))
print("  top-level keys added: %s; removed: %s; changed leaf paths without attribution: %d"
      % ([x for x in n_ts if x not in o_ts], [x for x in o_ts if x not in n_ts], unattr))
if unattr:
    PROBLEMS.append("C(b2t) TARGET_SPACE paths without attribution: %d" % unattr)
print()

print("=== C(b3). re-application of the edits written in reports/REVISION_1_CHANGES.md (tree copy) ===")
md = blob(TREE, "metrix/e1-v1b/reports/REVISION_1_CHANGES.md")
lines = md.split("\n")
edits, i = [], 0
hdr = re.compile(r"^### 编辑 (\d+) · `([^`]+)` · (.*)$")
while i < len(lines):
    m = hdr.match(lines[i])
    if not m:
        i += 1
        continue
    num, fname, rest = int(m.group(1)), m.group(2), m.group(3)
    blocks = []
    j = i + 1
    while j < len(lines) and len(blocks) < 2:
        if lines[j] in ("原句:", "替换后:"):
            label = lines[j]
            j += 1
            while lines[j] == "":
                j += 1
            assert lines[j] == "````text", (num, lines[j])
            j += 1
            body = []
            while lines[j] != "````":
                body.append(lines[j])
                j += 1
            blocks.append((label, "\n".join(body)))
        elif hdr.match(lines[j]):
            break
        j += 1
    assert [b[0] for b in blocks] == ["原句:", "替换后:"], (num, blocks)
    edits.append((num, fname, rest, blocks[0][1], blocks[1][1]))
    i = j
print("parsed edits: %d; numbers 1..%d consecutive: %s" % (len(edits), len(edits), [e[0] for e in edits] == list(range(1, len(edits) + 1))))
files = {"METRIX_E1V1B_PROTOCOL.md": (old_p, new_p), "TARGET_SPACE.json": (old_t, new_t)}
for fname, (old, new) in files.items():
    cur = old
    nonunique, missing = [], []
    for num, f, rest, src, dst in edits:
        if f != fname:
            continue
        c = cur.count(src)
        if c == 0:
            missing.append(num)
            continue
        if c > 1:
            nonunique.append((num, c))
        cur = cur.replace(src, dst, 1)
    n = sum(1 for e in edits if e[1] == fname)
    print("  %s: %d edits; original text missing at application: %s; original text not unique (first occurrence replaced): %s"
          % (fname, n, missing, nonunique))
    print("    base sha256 %s; edits applied -> sha256 %s; tree sha256 %s; equal to the tree: %s"
          % (sha(old), sha(cur), sha(new), cur == new))
    if cur != new or missing:
        PROBLEMS.append("C(b3) %s: edits do not reproduce the tree" % fname)
    if nonunique:
        print("    note: for the non-unique originals the first occurrence was replaced; the result equals the tree: %s" % (cur == new))
others = sorted(set(e[1] for e in edits) - set(files))
print("  edits naming other files: %s" % others)
ex = blob(TREE, "metrix/e1-v1b/reports/revision1/make_rev1_changes_stdout.txt")
for fname, (old, new) in files.items():
    mm = re.search(re.escape(fname) + r": (\d+) edits; base sha256 ([0-9a-f]+); edits applied to base == working tree: (\w+) \(sha256 ([0-9a-f]+)\)", ex)
    print("  Executor stdout for %s: %s edits, base %s..., applied == tree %s, sha256 %s...; auditor: %d edits, base %s..., %s, %s..."
          % (fname, mm.group(1), mm.group(2)[:12], mm.group(3), mm.group(4)[:12], sum(1 for e in edits if e[1] == fname), sha(old)[:12],
             "True", sha(new)[:12]))
    if not (int(mm.group(1)) == sum(1 for e in edits if e[1] == fname) and mm.group(2) == sha(old) and mm.group(4) == sha(new)):
        PROBLEMS.append("C(b3) Executor stdout numbers differ for %s" % fname)
# item labels in the edit headers
items = {}
for num, f, rest, src, dst in edits:
    lab = re.search(r"修订 1 第 (.*) 项$", rest)
    items[num] = lab.group(1) if lab else rest
bad_lab = [(n, l) for n, l in items.items() if not re.match(r"^(\d|修订记录)", l)]
print("  edit headers whose item label does not start with an item number or '修订记录': %s" % bad_lab)
print("  item labels: %s" % "; ".join("%d:%s" % (n, l) for n, l in items.items()))
# mapping table of REVISION_1_CHANGES.md vs headers
tbl = {}
for line in lines:
    mt = re.match(r"^\| (\d+) \| ([\d、]+) \|$", line)
    if mt:
        tbl[int(mt.group(1))] = [int(x) for x in mt.group(2).split("、")]
print("  per-item table in REVISION_1_CHANGES.md: %s" % {k: len(v) for k, v in tbl.items()})
covered = sorted(set(x for v in tbl.values() for x in v))
rec = re.search(r"^\| 只是修订记录[^|]*\| ([\d、]+) \|$", md, re.M)
recn = [int(x) for x in rec.group(1).split("、")] if rec else []
allc = sorted(set(covered) | set(recn))
print("  edits covered by the per-item table or the 'record only' row: %d of %d; missing %s"
      % (len(allc), len(edits), sorted(set(range(1, len(edits) + 1)) - set(allc))))
mism = []
for item, nums_ in tbl.items():
    for n in nums_:
        lab = items[n]
        if not re.search(r"(^|[^\d])%d([^\d]|$)" % item, lab.replace("–", "-")) and not (item == 11 and "11" in lab):
            # ranges like 11d–11h or 1, 2, 3
            rng = re.findall(r"(\d+)\D*[-–]\D*(\d+)", lab)
            if not any(int(a) <= item <= int(b) for a, b in rng):
                mism.append((item, n, lab))
print("  table entries whose edit header does not name that item: %s" % mism)
print()
print("problems: %s" % PROBLEMS)
print("RESULT: %s" % ("PASS" if not PROBLEMS else "SEE PROBLEMS"))
