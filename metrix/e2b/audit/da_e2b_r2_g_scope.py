"""data-auditor, METRIX-E2B staged tree round 2, R7: scope of the round-1 -> round-2 changes and the E2B_CHANGES.md
parts touched by them.

  a. review_input_r1_to_r2.diff == `git diff <round-1 tree> <round-2 tree>`; the changed files.
  b. every changed line of the five files and of E2B_CHANGES.md (and every changed block of the generator) belongs to
     an item of R1_HANDLING.md 「已修」 (data-auditor BLOCK 1, BLOCK 2; code-reviewer MAJOR-1, MAJOR-2).
  c. E2B_CHANGES.md parts 1-3, round 1 against round 2: which items changed; parts 1 and 2 applied in order to the
     E2 frozen protocol give the E2B protocol; part 3 原值 / 新值 equal the E2 frozen / E2B values (the full checks are
     in R5, da_e2b_r2_e_sync_stdout.txt sections a and b; here repeated compactly).
  d. part 4: the rows added in round 2 (4.1: E2 lines 242, 316, 380, 381; 4.2: evaluation.when, stop_codes.ST20,
     compute.disk.*, compute.kappa_rag, compute.test_ratio, compute.rag_test_ratio): the E2 line text, the section,
     改 / 不改 against part 1 and against the files, the part-1 item named in 改(...), the facts the reasons rely on,
     and the counts written in the part-4 intro sentences. In addition, for every 4.1 row marked 改: the part-1 item(s)
     named in the parentheses exist and their replaced original covers that line.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_g_scope.py
"""
import difflib
import json
import re
import subprocess
import sys

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402  (my own helper module)
import da_e2b_r2_e_sync as S  # noqa: E402  (my own R5 script: blocks, resolve, diffs; main() not run on import)

REVDIR = f"{L.REPO}/metrix/e2b/reviews/tree-27a3cc421759"
CH = "metrix/e2b/reports/E2B_CHANGES.md"
PROT = "metrix/e2b/METRIX_E2B_PROTOCOL.md"
NEW41 = [242, 316, 380, 381]
NEW42_ROOTS = ["evaluation.when", "stop_codes.ST20", "compute.disk", "compute.kappa_rag", "compute.test_ratio", "compute.rag_test_ratio"]


def parts(ch):
    return (ch[ch.index("## 1. 协议的内容改动"):ch.index("## 2. 协议的改名")],
            ch[ch.index("## 2. 协议的改名"):ch.index("## 3. 四个 JSON")],
            ch[ch.index("## 3. 四个 JSON"):ch.index("## 4. `metrix/CLAUDE.md`")],
            ch[ch.index("## 4. `metrix/CLAUDE.md`"):])


def part1_items(p1):
    """[(number, heading title, original, new)] in order."""
    heads = re.findall(r"^### (1\.\d+) (.*)$", p1, re.M)
    bl = S.blocks(p1)
    pairs = [(bl[i][1], bl[i + 1][1]) for i in range(0, len(bl), 2)]
    return [(n, t, o, nw) for (n, t), (o, nw) in zip(heads, pairs)]


def part3_items(p3):
    items = re.findall(r"^### (\S+\.json) `([^`]+)`", p3, re.M)
    bl = S.blocks(p3)
    return [(f, p, o, n) for (f, p), (_, o), (_, n) in zip(items, bl[0::2], bl[1::2])]


def cells(line):
    return [c.replace("\\|", "|") for c in re.split(r"(?<!\\) \| ", line.strip()[2:-2] if line.strip().endswith(" |") else line.strip()[2:])]


def rows41(p4):
    t = p4[p4.index("### 4.1"):p4.index("### 4.2")]
    return [l_ for l_ in t.splitlines() if re.match(r"^\| \d+ \| ", l_)]


def rows42(p4):
    t = p4[p4.index("### 4.2"):]
    return [l_ for l_ in t.splitlines() if re.match(r"^\| \S+\.json \| `", l_)]


def section_of(lines, ln):
    for i in range(ln - 1, -1, -1):
        m = re.match(r"^(#{2,3}) (\S+?)\.? ", lines[i])
        if m:
            return m.group(2).rstrip(".")
    return "head"


def main():
    L.header("R7 (data-auditor, E2B r2): scope of the round-1 -> round-2 changes; E2B_CHANGES.md parts 1-4")

    # ---------------------------------------------------------------- a. the review diff and the changed files
    print("== a. review_input_r1_to_r2.diff against git diff of the two trees ==")
    mine = L.git("diff", L.TREE_R1, L.TREE)
    with open(f"{REVDIR}/review_input_r1_to_r2.diff", "rb") as f:
        given = f.read()
    print(f"  git diff {L.TREE_R1[:12]} {L.TREE[:12]}: {len(mine)} bytes; review_input_r1_to_r2.diff: {len(given)} bytes; identical: {mine == given}")
    L.cmp("review diff == git diff of the trees", mine == given, True, "review_input_r1_to_r2.diff")
    ns = L.git("diff", "--name-status", L.TREE_R1, L.TREE).decode().split("\n")
    ns = [x for x in ns if x]
    print("  changed files: " + "; ".join(ns))
    L.cmp("changed files", ns, ["M\tmetrix/e2b/ARM_SPACE.json", "M\tmetrix/e2b/METRIX_E2B_PROTOCOL.md",
                                "M\tmetrix/e2b/audit/e2b_protocol_apply.py", "M\tmetrix/e2b/reports/E2B_CHANGES.md"], "R1_HANDLING 已修 (generator rewrites the files)")
    with open(f"{REVDIR}/review_input_e2_to_e2b.diff", encoding="utf-8") as f:
        e2d = f.read()
    idx = re.findall(r"^diff --git a/e2@5d9cd85:metrix/e2/(\S+) b/metrix/e2b/(\S+)\nindex ([0-9a-f]+)\.\.([0-9a-f]+)", e2d, re.M)
    print("  review_input_e2_to_e2b.diff (index lines) against the blobs of the E2 freeze commit and of the round-2 tree:")
    okb = []
    for src_, dst_, l_, r_ in idx:
        lb = L.git("rev-parse", f"{L.E2_FROZEN}:metrix/e2/{src_}").decode().strip()
        rb = L.git("rev-parse", f"{L.TREE}:metrix/e2b/{dst_}").decode().strip()
        okb.append(lb.startswith(l_) and rb.startswith(r_))
        print(f"    {src_} -> {dst_}: left {l_} (E2 blob {lb[:12]}), right {r_} (round-2 blob {rb[:12]}): {okb[-1]}")
    L.cmp("e2_to_e2b diff covers the 5 files at the round-2 blobs", (len(idx), all(okb)), (5, True), "review_input_e2_to_e2b.diff")
    for f in ("metrix/e2b/audit/e2b_protocol_apply_stdout.txt", "metrix/e2b/audit/e2b_ruling_numbers.py",
              "metrix/e2b/audit/e2b_ruling_numbers_stdout.txt"):
        same = L.r1_text(f) == L.tree_text(f)
        print(f"  {f}: identical in both trees: {same}")
        L.cmp(f"{f} unchanged", same, True, "R1_HANDLING (stdout 与第 1 轮相同)")

    # ---------------------------------------------------------------- b. every change belongs to an item of 已修
    print()
    print("== b. classification of every changed line against R1_HANDLING.md 已修 ==")
    with open(f"{REVDIR}/R1_HANDLING.md", encoding="utf-8") as f:
        handling = f.read()
    fixed = handling[handling.index("## 已修"):handling.index("## 登记")]
    srcs = re.findall(r"^\| (data-auditor BLOCK \d|code-reviewer MAJOR-\d) \|", fixed, re.M)
    print(f"  R1_HANDLING.md 已修 rows: {srcs}")
    L.cmp("已修 rows", srcs, ["data-auditor BLOCK 1", "data-auditor BLOCK 2", "code-reviewer MAJOR-1", "code-reviewer MAJOR-2"], "R1_HANDLING.md")
    p_r1 = L.r1_text(PROT).decode().split("\n")
    p_r2 = L.tree_text(PROT).decode().split("\n")
    st24_old = next(x for x in p_r1 if x.startswith("| ST24(Z 的条件不满足) |"))
    st24_new = next(x for x in p_r2 if x.startswith("| ST24(Z 的条件不满足) |"))
    a1 = json.loads(L.r1_text("metrix/e2b/ARM_SPACE.json"))["compute"]
    a2 = json.loads(L.tree_text("metrix/e2b/ARM_SPACE.json"))["compute"]

    def classify_pair(old, new):
        if old == st24_old and new == st24_new:
            return "MAJOR-2 (ST24 cell)"
        if old.count("0.420 小时") == 1 and old.replace("0.420 小时", "0.419 小时") == new:
            return "BLOCK 2 (margin text)"
        if old.strip() == '"checks_x_1_15": 0.42,' and new.strip() == '"checks_x_1_15": 0.419,':
            return "BLOCK 2 (margin JSON)"
        for k in ("t_F", "t_A", "t_coarse", "t_fine"):
            if old.strip() == f'"{k}": {a1["constants_seconds"][k]!r},' and new.strip() == f'"{k}": {a2["constants_seconds"][k]!r},':
                return f"BLOCK 1 (constant {k})"
        if "另加关键词没有匹配" in old and old.replace("的 10 行", "的 14 行") == new:
            return "MAJOR-1 (4.1 intro count 10 -> 14)"
        return None

    def classify_added(line):
        m = re.match(r"^\| (\d+) \| ", line)
        if m and int(m.group(1)) in NEW41:
            return f"MAJOR-1 (4.1 row {m.group(1)})"
        m = re.match(r"^\| ARM_SPACE\.json \| `([^`]+)` \| 检查\(其它\) \|", line)
        if m and any(m.group(1) == r or m.group(1).startswith(r + ".") for r in NEW42_ROOTS):
            return f"MAJOR-1 (4.2 row {m.group(1)})"
        if line.startswith("按同样的类别匹配字段路径与新旧值;另加关键词没有匹配") or line == "":
            return "MAJOR-1 (4.2 intro sentence)"
        return None

    unexpected = []
    for path, text_r1, text_r2 in ((PROT, L.r1_text(PROT).decode(), L.tree_text(PROT).decode()),
                                   ("metrix/e2b/ARM_SPACE.json", L.r1_text("metrix/e2b/ARM_SPACE.json").decode(), L.tree_text("metrix/e2b/ARM_SPACE.json").decode()),
                                   (CH, L.r1_text(CH).decode(), L.tree_text(CH).decode())):
        x, y = text_r1.split("\n"), text_r2.split("\n")
        cnt = {}
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, x, y, autojunk=False).get_opcodes():
            if op == "equal":
                continue
            olds, news = x[i1:i2], y[j1:j2]
            if op == "replace" and len(olds) == len(news):
                for o, n in zip(olds, news):
                    c = classify_pair(o, n)
                    cnt[c or "UNEXPECTED"] = cnt.get(c or "UNEXPECTED", 0) + 1
                    if c is None:
                        unexpected.append(f"{path}: «{o[:80]}» -> «{n[:80]}»")
            elif op == "insert":
                for n in news:
                    c = classify_added(n)
                    cnt[c or "UNEXPECTED"] = cnt.get(c or "UNEXPECTED", 0) + 1
                    if c is None:
                        unexpected.append(f"{path}: inserted «{n[:80]}»")
            else:
                cnt["UNEXPECTED"] = cnt.get("UNEXPECTED", 0) + max(len(olds), len(news))
                unexpected.append(f"{path}: {op} {i1}-{i2} / {j1}-{j2}")
        print(f"  {path}:")
        for k in sorted(cnt):
            print(f"    {cnt[k]:>3} x {k}")
    # the generator: each changed block classified by what it writes
    g1 = L.r1_text("metrix/e2b/audit/e2b_protocol_apply.py").decode().split("\n")
    g2 = L.tree_text("metrix/e2b/audit/e2b_protocol_apply.py").decode().split("\n")
    print("  metrix/e2b/audit/e2b_protocol_apply.py (read only; not imported, called or copied):")
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, g1, g2, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        blk = "\n".join(g1[i1:i2] + g2[j1:j2])
        if "| ST24(Z 的条件不满足) |" in blk:
            c = "MAJOR-2 (ST24 cell in P_TABLE)"
        elif "0.420 小时" in blk or "checks_x_1_15" in blk:
            c = "BLOCK 2 (margin in S13 / S15 / arm_space)"
        elif '"t_F": ' in blk and '"t_coarse": ' in blk:
            c = "BLOCK 1 (constants in arm_space)"
        elif re.search(r"EXTRA_FIELDS|extra_field|xf|^\s+(242|316|380|381): |MAJOR-1|listed in EXTRA_FIELDS", blk, re.M):
            c = "MAJOR-1 (part-4 list: EXTRA_LINES / EXTRA_FIELDS / 4.2 intro)"
        else:
            c = None
            unexpected.append(f"generator {op} {i1 + 1}-{i2} / {j1 + 1}-{j2}: «{blk[:120]}»")
        print(f"    {op:<7} r1 {i1 + 1}-{i2} r2 {j1 + 1}-{j2}: {c or 'UNEXPECTED'}")
    print(f"  changes outside 已修: {unexpected if unexpected else 'none'}")
    L.cmp("every change belongs to an item of 已修", unexpected, [], "R1_HANDLING.md 已修")

    # ---------------------------------------------------------------- c. parts 1-3, round 1 vs round 2 (+ compact rebuild)
    print()
    print("== c. E2B_CHANGES.md parts 1-3: round 1 vs round 2; rebuild from the E2 frozen protocol ==")
    ch1, ch2 = L.r1_text(CH).decode(), L.tree_text(CH).decode()
    P1a, P2a, P3a, _ = parts(ch1)
    P1b, P2b, P3b, P4b = parts(ch2)
    it1, it2 = part1_items(P1a), part1_items(P1b)
    L.cmp("part 1 item count r1, r2", (len(it1), len(it2)), (48, 48), "E2B_CHANGES.md part 1 heading (48 处)")
    ch_items = [n for (n, t, o, nw), (n2, t2, o2, nw2) in zip(it1, it2) if (t, o, nw) != (t2, o2, nw2)]
    same_orig = all(o == o2 and t == t2 for (n, t, o, nw), (n2, t2, o2, nw2) in zip(it1, it2))
    print(f"  part-1 items whose text changed r1 -> r2: {ch_items}; headings and originals unchanged: {same_orig}")
    L.cmp("part-1 items changed", (ch_items, same_orig), (["1.40", "1.44", "1.46"], True), "R1_HANDLING (ST24 in 11.4; 13 margin; 15 margin)")
    for n, t, o, nw in it2:
        if n in ("1.40", "1.44", "1.46"):
            old_nw = next(x[3] for x in it1 if x[0] == n)
            dl = [(a, b) for a, b in zip(old_nw.split("\n"), nw.split("\n")) if a != b]
            kinds = [classify_pair(a, b) for a, b in dl]
            print(f"    {n} {t[:40]}: changed lines {len(dl)}: {kinds}")
            if None in kinds or len(old_nw.split("\n")) != len(nw.split("\n")):
                L.FAILS.append(f"part 1 item {n}: change not of the fixed kinds")
    L.cmp("part 2 identical r1 -> r2", P2a == P2b, True, "round 1")
    i31, i32 = part3_items(P3a), part3_items(P3b)
    ch3 = [(f, p) for (f, p, o, n), (f2, p2, o2, n2) in zip(i31, i32) if (f, p, o, n) != (f2, p2, o2, n2)]
    print(f"  part-3 items r1 {len(i31)}, r2 {len(i32)}; changed: {ch3}")
    L.cmp("part 3: 69 items, only ARM_SPACE compute changed", (len(i31), len(i32), ch3), (69, 69, [("ARM_SPACE.json", "compute")]), "R1_HANDLING (BLOCK 1, 2)")
    # compact rebuild (the full check with all prints is R5 section a)
    e2p = L.e2_text("metrix/e2/METRIX_E2_PROTOCOL.md").decode()
    prot = L.tree_text(PROT).decode()
    spans = sorted((e2p.index(o), e2p.index(o) + len(o), nw) for n, t, o, nw in it2)
    x, last = [], 0
    for a, b, nw in spans:
        x.append(e2p[last:a]); x.append(nw); last = b
    x.append(e2p[last:])
    lines = "".join(x).split("\n")
    rows = []
    for line in P2b.splitlines():
        m = re.match(r"^\| (\d+) \| (.*) \|$", line)
        if m:
            cl = re.split(r"(?<!\\) \| ", m.group(2))
            rows.append((cl[0].replace("\\|", "|"), cl[1].replace("\\|", "|")))
    for o, nw in rows:
        lines = [nw if l_ == o else l_ for l_ in lines]
    rebuilt = "\n".join(lines)
    print(f"  E2 frozen protocol + part 1 ({len(it2)} items) + part 2 ({len(rows)} rows) == E2B protocol: {rebuilt == prot}")
    L.cmp("rebuild == E2B protocol", rebuilt == prot, True, "E2B protocol")
    FILES = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"]
    e2j = {f: json.loads(L.e2_text(f"metrix/e2/{f}")) for f in FILES}
    e2bj = {f: json.loads(L.tree_text(f"metrix/e2b/{f}")) for f in FILES}
    bad = []
    for f, p, o, nw in i32:
        try:
            vo = S.resolve(e2j[f], p)
        except KeyError:
            vo = "<absent>"
        try:
            vn = S.resolve(e2bj[f], p)
        except KeyError:
            vn = "<removed>"
        if json.loads(o) != vo or json.loads(nw) != vn:
            bad.append((f, p))
    unl = [(f, d) for f in FILES for d in S.diffs(e2j[f], e2bj[f]) if not any(d == p or d.startswith(p + ".") for g, p, _, _ in i32 if g == f)]
    print(f"  part 3: items whose 原值 / 新值 differ from E2 frozen / E2B: {bad or 'none'}; differing fields not listed: {unl or 'none'}")
    L.cmp("part 3 exact and complete", (bad, unl), ([], []), "E2B_CHANGES.md part 3")

    # ---------------------------------------------------------------- d. part 4: the added rows
    print()
    print("== d. part 4: rows added in round 2 ==")
    P4a = parts(ch1)[3]
    r41a, r41b = rows41(P4a), rows41(P4b)
    r42a, r42b = rows42(P4a), rows42(P4b)
    lost41 = [r for r in r41a if r not in r41b]
    lost42 = [r for r in r42a if r not in r42b]
    add41 = [r for r in r41b if r not in r41a]
    add42 = [r for r in r42b if r not in r42a]
    print(f"  4.1 rows r1 {len(r41a)} -> r2 {len(r41b)}; round-1 rows missing or altered in r2: {len(lost41)}; added: {[int(cells(r)[0]) for r in add41]}")
    print(f"  4.2 rows r1 {len(r42a)} -> r2 {len(r42b)}; round-1 rows missing or altered in r2: {len(lost42)}; added: {[cells(r)[1].strip('`') for r in add42]}")
    L.cmp("4.1: r1 rows kept, rows added", (len(lost41), [int(cells(r)[0]) for r in add41]), (0, NEW41), "R1_HANDLING MAJOR-1")
    want42 = ["evaluation.when", "stop_codes.ST20", "compute.kappa_rag", "compute.test_ratio", "compute.rag_test_ratio",
              "compute.disk.checkpoints", "compute.disk.gb_each", "compute.disk.total_gb", "compute.disk.suggestion_gb"]
    L.cmp("4.2: r1 rows kept, rows added", (len(lost42), [cells(r)[1].strip("`") for r in add42]), (0, want42), "R1_HANDLING MAJOR-1")
    # 4.1 added rows against the E2 frozen protocol and part 1
    e2l = e2p.split("\n")
    covered = {}
    for n, t, o, nw in it2:
        a = e2p.index(o)
        first = e2p.count("\n", 0, a) + 1
        for ln in range(first, first + o.count("\n") + 1):
            covered.setdefault(ln, []).append(t)
    prot_lines = set(prot.split("\n"))
    for r in add41:
        c = cells(r)
        ln, sec, cat, dec, reason, exc = int(c[0]), c[1], c[2], c[3], c[4], c[5]
        line = e2l[ln - 1]
        exc_ok = line.startswith(exc.rstrip()) and len(exc.rstrip()) >= min(len(line.rstrip()), 80)
        sec_m = section_of(e2l, ln)
        print(f"  4.1 row {ln}: section {sec} (E2 heading above: {sec_m}); category {cat}; decision {dec}")
        print(f"      E2 line {ln}: «{line[:110]}»; excerpt is its start: {exc_ok}")
        print(f"      part-1 items covering line {ln}: {covered.get(ln, [])}")
        L.cmp(f"4.1 row {ln}: excerpt, section, category", (exc_ok, sec, cat), (True, sec_m, "检查(其它)"), "E2 frozen protocol")
        if dec.startswith("改"):
            named = re.match(r"^改\((.*)\)$", dec).group(1).split("; ")
            hit = [t for t in named if any(h.startswith(t + "(") or h == t for h in covered.get(ln, []))]
            L.cmp(f"4.1 row {ln}: 改, named part-1 item covers the line", (bool(covered.get(ln)), hit == named), (True, True), "E2B_CHANGES.md part 1")
        else:
            L.cmp(f"4.1 row {ln}: 不改, line not in part 1 and kept verbatim in E2B", (ln in covered, line in prot_lines), (False, True), "E2B protocol")
        if ln == 242:
            new242 = next(l_ for l_ in prot.split("\n") if l_.startswith("- **时机**:N(段 1)"))
            L.has("4.1 row 242 reason: E2B 时机 adds 第 6.3 节第 3 条", new242, "(各一次,第 6.3 节第 1 条或第 3 条当场)", "E2B protocol 9")
            L.has("4.1 row 242 reason: 6.3 item 3 evaluates COARSE_JUMP", prot, "checkpoint 照常保存、照常做完整 DEV 评测并记录,不参与比较", "E2B protocol 6.3")
        if ln == 316:
            s7 = [t for n, t, o, nw in it2 if t.startswith("第 7 节")]
            print(f"      reason '第 7 节已改': part-1 items of section 7: {s7}")
            L.cmp("4.1 row 316 reason: section 7 E1 changed in part 1", s7, ["第 7 节 E1(原 6;裁决 5 d;E2 协议第 222 行起)"], "E2B_CHANGES.md part 1")
            L.has("4.1 row 316 reason: E1 covers per-step checks", prot, "第 7–11 步强制做目标批的逐步检查(不论 a;不参与任何判定),使 E1 覆盖逐步检查", "E2B protocol")
        if ln in (380, 381):
            s13 = [t for t in covered.get(ln, []) if t.startswith("第 13 节(整节替换)")]
            L.cmp(f"4.1 row {ln}: inside the section-13 replacement", bool(s13), True, "E2B_CHANGES.md 1.44")
    other41 = sum(1 for r in r41b if cells(r)[2] == "检查(其它)")
    m14 = re.search(r"关于检查的执行、保存与记录的 (\d+) 行", P4b)
    print(f"  4.1 rows with category 检查(其它): {other41}; intro says {m14.group(1) if m14 else None}")
    L.cmp("4.1 intro count", int(m14.group(1)) if m14 else None, other41, "4.1 rows")
    # all 4.1 rows marked 改: the named part-1 items cover the line
    bad41 = []
    for r in r41b:
        c = cells(r)
        ln, dec = int(c[0]), c[3]
        if dec.startswith("改("):
            named = re.match(r"^改\((.*)\)$", dec).group(1).split("; ")
            if not all(any(h.startswith(t + "(") or h == t for h in covered.get(ln, [])) for t in named):
                bad41.append((ln, named, covered.get(ln, [])))
    print(f"  all 4.1 改 rows: named part-1 items that do not cover their line: {bad41 or 'none'}")
    L.cmp("4.1 改 rows: named items cover the lines", bad41, [], "E2B_CHANGES.md part 1")
    # 4.2 added rows against the files
    e2a, e2ba = e2j["ARM_SPACE.json"], e2bj["ARM_SPACE.json"]
    for r in add42:
        c = cells(r)
        path, cat, dec = c[1].strip("`"), c[2], c[3]
        va, vb = S.resolve(e2a, path), S.resolve(e2ba, path)
        actual = "不改" if va == vb else "改"
        print(f"  4.2 row {path}: {cat}, {dec}; E2 {json.dumps(va, ensure_ascii=False)[:90]} | E2B equal: {va == vb}")
        L.cmp(f"4.2 row {path}: decision vs files", (cat, dec), ("检查(其它)", actual), "E2 frozen vs E2B ARM_SPACE")
    L.cmp("compute.disk keys (E2, E2B) == the 4 listed", (sorted(e2a["compute"]["disk"]), sorted(e2ba["compute"]["disk"])),
          (sorted(["checkpoints", "gb_each", "total_gb", "suggestion_gb"]),) * 2, "4.2 rows")
    L.has("4.2 evaluation.when reason: text covers every stop with a >= 0.80", e2ba["evaluation"]["when"], "every F-stage1 and A-stage1 stop with a >= 0.80; every arm end point with a >= 0.80", "ARM_SPACE evaluation.when")
    e1a, e1b = e2a["sharing"]["equality_checks"]["E1"], e2ba["sharing"]["equality_checks"]["E1"]
    listed = ("ARM_SPACE.json", "sharing.equality_checks.E1") in [(f, p) for f, p, _, _ in i32]
    print(f"  4.2 ST20 reason 'sharing.E1 已改': E1 changed {e1a != e1b}, listed in part 3 {listed}; E2B E1 mentions per-step checks: {'per-step' in e1b}")
    L.cmp("4.2 ST20 reason: sharing.equality_checks.E1 changed and listed", (e1a != e1b, listed, "per-step" in e1b), (True, True, True), "ARM_SPACE / part 3")
    m6 = re.search(r"另加关键词没有匹配、但与检查的结果或估算有关的 (\d+) 个字段", P4b)
    roots = sorted({next(rt for rt in NEW42_ROOTS if cells(r)[1].strip("`") == rt or cells(r)[1].strip("`").startswith(rt + ".")) for r in r42b if cells(r)[2] == "检查(其它)"})
    print(f"  4.2 intro: {m6.group(1) if m6 else None} fields; distinct fields of the 检查(其它) rows: {roots}")
    L.cmp("4.2 intro count", int(m6.group(1)) if m6 else None, len(roots), "4.2 rows")

    # ---------------------------------------------------------------- e. completeness of part 4 (B item 1: 第 8 项的清单有无遗漏)
    print()
    print("== e. completeness of part 4 (original message B item 1: 第 8 项的清单有无遗漏; A item 8: 全部...出现的位置) ==")
    listed41 = {int(cells(r)[0]) for r in r41b}
    omit = []
    # e1. E2 lines with a literal category word that are not listed
    words = r"间隔|转逐步|转入|超调|上限|耗时|估算|预期"
    print("  e1. E2 frozen protocol lines containing a literal category word (间隔|转逐步|转入|超调|上限|耗时|估算|预期), not in 4.1:")
    for i, l_ in enumerate(e2l, 1):
        w = sorted(set(re.findall(words, l_)))
        if not w or i in listed41:
            continue
        sec = section_of(e2l, i)
        leak = sec.startswith(("2", "3")) and "上限" in w and not set(w) - {"上限"}
        judg = "not a check category (leakage-check limit, section %s)" % sec if leak else "OMITTED"
        print(f"      line {i} (section {sec}) {w}: {judg}; covered by part-1 item(s) {covered.get(i, [])}; «{l_[:90]}»")
        if not leak:
            omit.append((i, sec, w, covered.get(i, [])))
    # e2. the rows of the section-13 estimate table (the 合计 row is listed)
    hdr = next(i for i, l_ in enumerate(e2l, 1) if l_.strip().startswith("| 段 | 上限(小时) | 预期(小时) |"))
    tot = next(i for i in range(hdr, len(e2l) + 1) if e2l[i - 1].strip().startswith("| 合计(计入 H) |"))
    rows_t = [i for i in range(hdr + 2, tot)]
    print(f"  e2. E2 section-13 estimate table: header line {hdr}, 合计 line {tot} (listed: {tot in listed41}); segment rows {rows_t[0]}-{rows_t[-1]} listed: {[i for i in rows_t if i in listed41]}")
    for i in rows_t:
        if i not in listed41:
            omit.append((i, section_of(e2l, i), ["上限/预期 (segment row)"], covered.get(i, [])))
    # e3. section S rows that read the other batch's check value (Acq2 at the stage-1 end; Acq1 at a stage-2 arrival)
    s_lines = [i for i, l_ in enumerate(e2l, 1) if section_of(e2l, i) == "S" and l_.startswith("| ")]
    other = [i for i in s_lines if ("阶段 1 终点的 Acq2" in e2l[i - 1]) or ("阶段 2 首次到达时 Acq1" in e2l[i - 1])]
    print(f"  e3. E2 section-S table rows reading the other batch's check value (阶段 1 终点的 Acq2 / 阶段 2 首次到达时 Acq1): {other}; listed: {[i for i in other if i in listed41]}")
    for i in other:
        print(f"      line {i}: «{e2l[i - 1][:110]}»")
        if i not in listed41:
            omit.append((i, "S", ["读另一批的检查值"], covered.get(i, [])))
    # e4. JSON: an E2 leaf that became a container in E2B, whose children are listed but which has no row of its own
    print("  e4. JSON fields that are a leaf in the E2 frozen file and a container in E2B:")
    omit42 = []
    paths42 = [cells(r)[1].strip("`") for r in r42b if cells(r)[0] == "ARM_SPACE.json"]

    def tchange(a, b, p):
        if isinstance(a, dict) and isinstance(b, dict):
            for k in a:
                if k in b:
                    tchange(a[k], b[k], f"{p}.{k}" if p else k)
        elif not isinstance(a, (dict, list)) and isinstance(b, (dict, list)):
            kids = [q for q in paths42 if q.startswith(p + ".")]
            own = p in paths42
            decs = sorted({cells(r)[3] for r in r42b if cells(r)[1].strip("`") in kids})
            print(f"      {p}: E2 {json.dumps(a, ensure_ascii=False)} -> E2B {json.dumps(b, ensure_ascii=False)}; own 4.2 row: {own}; child rows {kids} marked {decs}")
            if not own:
                omit42.append(p)
    tchange(e2a, e2ba, "")
    print("  omissions found:")
    for i, sec, w, cov in omit:
        print(f"      4.1 missing E2 line {i} (section {sec}; {w}); part 1 changes it: {bool(cov)} -> it would be 改({'; '.join(t.split('(原')[0] for t in cov)})")
    for p_ in omit42:
        print(f"      4.2 missing ARM_SPACE.json `{p_}` (the E2 value is replaced; part 3 lists it) -> it would be 改")
    L.cmp("4.1 has every E2 line of the categories", [x[0] for x in omit], [], "E2B_CHANGES.md 4.1 (清单缺项)")
    L.cmp("4.2 has every E2 field of the categories", omit42, [], "E2B_CHANGES.md 4.2 (清单缺项)")
    L.NOTES.append("information: ARM_SPACE.json fields new in E2B under a listed parent but without a 4.2 row: " +
                   str([q for q in ["stop_codes.trigger_estimates.rules_unchanged"] if q not in paths42]) +
                   " (a sentence that the rules are unchanged; not one of the categories). The changed path fields compute.script, "
                   "compute.stdout and reported_values.0-11.file (14 fields; my round-1 report said 13, its stdout lists 14) are in "
                   "part 3 but not in 4.2; they are file paths, not checks.")
    L.NOTES.append("R5 section e (the round-1 check) treats a changed field as named in 4.2 when a child path is listed; that is why "
                   "acquisition_check.fine_threshold passed there in round 1 and round 2; e4 above checks the E2 field itself.")


if __name__ == "__main__":
    L.run_main(main)
