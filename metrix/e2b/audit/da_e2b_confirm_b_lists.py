"""data-auditor, METRIX-E2B confirmation round after round 2, items C2 and C3 (my round-2 BLOCK 1 and BLOCK 2).

C2. E2B_CHANGES.md 4.1 lists the E2 frozen protocol lines 24, 25, 193, 365, 367-375; for each row: the excerpt is the E2
    line, the section is the E2 section of the line, the category is the category the line belongs to, 改 / 不改 agrees
    with part 1 (the line lies inside a replaced original) and with the E2B protocol, the part-1 item named in 改(...)
    covers the line, the reason is the reason of its section's other rows; the 4.1 intro counts (14, 13) and the line
    numbers in the intro equal the table. Rerun on the whole table: every 改 row is covered by the named part-1 item(s),
    every 不改 row is not covered.
C3. E2B_CHANGES.md 4.2 has a row for ARM_SPACE.json `acquisition_check.fine_threshold` itself, marked 改; all 4.2 decisions
    agree with the files; walking the four E2 frozen / E2B JSON pairs, every field whose value changes between a single
    value and an object or a list (either direction; also object <-> list) is listed: the field itself has a 4.2 row
    whenever any of its children has one.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_confirm_b_lists.py
"""
import json
import re
import sys

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_confirm_lib as L  # noqa: E402  (my own helper module)

# my round-2 classification of the omitted lines (data-auditor_r2.md BLOCK 1): category name as used in 4.1
WANT_CAT = {24: "另一批", 25: "另一批", 193: "间隔", **{n: "计数" for n in (365, 367, 368, 369, 370, 371, 372, 373, 374, 375)}}
# the part-1 item that replaces each (my round-2 stdout: 第 S 节 -> 1.7, 第 6.2 节 -> 1.23, 第 13 节 -> 1.44)
WANT_ITEM = {24: "1.7", 25: "1.7", 193: "1.23", **{n: "1.44" for n in (365, 367, 368, 369, 370, 371, 372, 373, 374, 375)}}


def kind(v):
    return "object" if isinstance(v, dict) else "list" if isinstance(v, list) else "single value"


def type_changes(a, b, p=""):
    """[(path, E2 value, E2B value)] for every path present in both whose kind (single value / object / list) differs."""
    if kind(a) != kind(b):
        return [(p, a, b)]
    out = []
    if isinstance(a, dict):
        for k in a:
            if k in b:
                out += type_changes(a[k], b[k], f"{p}.{k}" if p else k)
    elif isinstance(a, list):
        for i in range(min(len(a), len(b))):
            out += type_changes(a[i], b[i], f"{p}.{i}" if p else str(i))
    return out


def main():
    L.header("C2 / C3 (data-auditor, E2B confirmation round): E2B_CHANGES.md 4.1 and 4.2 against the E2 frozen and E2B files")
    e2p = L.e2_text("metrix/e2/METRIX_E2_PROTOCOL.md").decode()
    prot = L.tree_text(L.PROT).decode()
    ch = L.tree_text(L.CH).decode()
    p1, p2, p3, p4 = L.parts(ch)
    items = L.part1_items(p1)
    e2l = e2p.split("\n")
    e2bl = prot.split("\n")
    e2b_set = set(e2bl)
    cov = L.covered_lines(e2p, items)
    renamed = {ln for ln, _, _ in L.part2_rows(p2)}
    r41 = L.rows41(p4)
    by_ln = {}
    for r in r41:
        by_ln.setdefault(int(L.cells(r)[0]), []).append(L.cells(r))
    print(f"  E2 frozen protocol {len(e2l)} lines; E2B protocol {len(e2bl)} lines; part 1 items {len(items)}; 4.1 rows {len(r41)}")

    # ------------------------------------------------------------------ C2
    print()
    print("== C2. 4.1 rows for E2 lines 24, 25, 193, 365, 367-375 ==")
    # the reason of each section's other 改 rows (rows not among the 13), per part-1 item
    sec_reason = {}
    for ln, cl in by_ln.items():
        if ln in WANT_CAT:
            continue
        for c in cl:
            if c[3].startswith("改("):
                sec_reason.setdefault(c[1], set()).add(c[4])
    for ln in sorted(WANT_CAT):
        rows = by_ln.get(ln, [])
        line = e2l[ln - 1]
        print(f"  E2 line {ln}: «{line[:100]}»")
        if len(rows) != 1:
            L.cmp(f"C2 line {ln}: exactly one 4.1 row", len(rows), 1, "E2B_CHANGES.md 4.1")
            continue
        n_, sec, cat, dec, reason, exc = rows[0]
        exc_ok = line.startswith(exc.rstrip()) and len(exc.rstrip()) >= min(len(line.rstrip()), 80)
        sec_e2 = L.section_of(e2l, ln)
        cov_items = cov.get(ln, [])
        named = re.match(r"^改\((.*)\)$", dec).group(1).split("; ") if dec.startswith("改(") else []
        named_ok = bool(named) and all(any(t == title or title.startswith(t + "(") for _, title in cov_items) for t in named)
        nums = [num for num, title in cov_items if any(t == title or title.startswith(t + "(") for t in named)]
        in_e2b = line in e2b_set
        print(f"      row: section {sec} | category {cat} | {dec} | reason «{reason}»")
        print(f"      excerpt is the start of the E2 line: {exc_ok}; E2 section of the line: {sec_e2}; part-1 items covering the line: {[(a, b[:40]) for a, b in cov_items]}")
        print(f"      named part-1 item(s) {named} -> item number(s) {nums}; renamed by part 2: {ln in renamed}; E2 line present verbatim in the E2B protocol: {in_e2b}")
        others = sec_reason.get(sec, set())
        print(f"      reasons of the other 改 rows of section {sec}: {sorted(others)}")
        L.cmp(f"C2 line {ln}: excerpt, section, category", (exc_ok, sec, cat), (True, sec_e2, WANT_CAT[ln]), "E2 frozen protocol / my round-2 classification")
        L.cmp(f"C2 line {ln}: 改, named item covers the line, item number", (dec.startswith("改("), named_ok, nums), (True, True, [WANT_ITEM[ln]]), "E2B_CHANGES.md part 1")
        L.cmp(f"C2 line {ln}: reason = the section's reason", others == {reason}, True, f"other 改 rows of section {sec}")
        if in_e2b:
            L.NOTES.append(f"E2 line {ln} («{line.strip()[:50]}») lies inside the replaced original of part-1 item {nums} and also occurs "
                           "verbatim in the E2B protocol (改 here means: covered by a part-1 replacement, as the 4.1 intro defines).")
    # the category of the rows of the same estimate table already listed in round 2 (合计, E2 line 376)
    c376 = by_ln.get(376, [[None, None, None]])[0][2]
    print(f"  category of the 4.1 row for E2 line 376 (合计 row of the same section-13 table, listed since round 1): {c376}")
    L.cmp("C2 lines 365-375: category equals that of the 合计 row 376", {by_ln[n][0][2] for n in range(365, 376) if n in by_ln}, {c376}, "4.1 row 376")
    # facts behind 改 for these lines, from the E2B protocol
    h62 = [x for x in e2bl if x.startswith("### 6.2 ")]
    print(f"  E2B protocol heading of section 6.2: {h62}; E2 heading: «{e2l[192]}»")
    L.cmp("C2 line 193: E2 heading «### 6.2 检查间隔» replaced in E2B", ("### 6.2 检查间隔" in e2b_set, len(h62)), (False, 1), "E2B protocol")
    t_hdr = [i + 1 for i, x in enumerate(e2bl) if x.strip().startswith("| 段 | 上限")]
    print(f"  E2B section-13 table header line(s): {[(i, e2bl[i - 1]) for i in t_hdr]}")
    for i in t_hdr:
        for k in range(i + 2, i + 13):
            if e2bl[k - 1].strip().startswith("|"):
                print(f"      E2B line {k}: «{e2bl[k - 1]}»")
    for ln in (24, 25):
        print(f"  E2 line {ln} kept in E2B: {e2l[ln - 1] in e2b_set}")
    # intro sentence
    intro = p4[p4.index("列出 E2 冻结协议与四个 JSON"):p4.index("### 4.1")]
    m14 = re.search(r"关于检查的执行、保存与记录的 (\d+) 行", intro)
    m13 = re.search(r"但属于上述类别的 (\d+) 行\(data-auditor 第 2 轮:E2 协议第 ([\d、–]+) 行读另一批的检查值,第 (\d+) 行第 6\.2 节标题「检查间隔」,第 ([\d、–]+) 行第 13 节估算表的表头与分段行\)", intro)

    def expand(s):
        out = []
        for part in s.split("、"):
            if "–" in part:
                a, b = part.split("–")
                out += list(range(int(a), int(b) + 1))
            else:
                out.append(int(part))
        return out
    other_rows = sum(1 for cl in by_ln.values() for c in cl if c[2] == "检查(其它)")
    print(f"  4.1 intro: «{intro.strip()[:60]}…»")
    print(f"      '…记录的 N 行' N = {m14.group(1) if m14 else None}; 4.1 rows with category 检查(其它): {other_rows}")
    if m13:
        listed_intro = sorted(expand(m13.group(2)) + [int(m13.group(3))] + expand(m13.group(4)))
        print(f"      '…上述类别的 N 行' N = {m13.group(1)}; line numbers named in the intro: {listed_intro}")
        L.cmp("C2 intro: 13 = number of added rows = the lines named", (int(m13.group(1)), listed_intro), (len(WANT_CAT), sorted(WANT_CAT)), "4.1 table")
    else:
        L.cmp("C2 intro sentence with the 13 lines found", None, "found", "E2B_CHANGES.md 4.1 intro")
    L.cmp("C2 intro: 14 = rows with category 检查(其它)", int(m14.group(1)) if m14 else None, other_rows, "4.1 table")
    # rows of the categories named in the intro: the 13 rows are not 检查(其它)
    L.cmp("C2 none of the 13 rows is 检查(其它)", [ln for ln in WANT_CAT if by_ln.get(ln) and by_ln[ln][0][2] == "检查(其它)"], [], "4.1 table")

    # whole table rerun (my round-2 R5 e and R7 d final check)
    bad = []
    for ln, cl in sorted(by_ln.items()):
        for c in cl:
            dec = c[3]
            if dec.startswith("改("):
                named = re.match(r"^改\((.*)\)$", dec).group(1).split("; ")
                if not (cov.get(ln) and all(any(t == title or title.startswith(t + "(") for _, title in cov[ln]) for t in named)):
                    bad.append((ln, dec[:40], [x[0] for x in cov.get(ln, [])]))
            elif dec == "不改":
                if ln in cov:
                    bad.append((ln, dec, [x[0] for x in cov[ln]]))
            else:
                bad.append((ln, dec, "decision not 改(...) / 不改"))
    n_change = sum(1 for cl in by_ln.values() for c in cl if c[3].startswith("改("))
    n_keep = sum(1 for cl in by_ln.values() for c in cl if c[3] == "不改")
    print(f"  whole 4.1 table: {len(r41)} rows ({n_change} 改, {n_keep} 不改); rows whose decision disagrees with part 1 or whose named item does not cover the line: {bad or 'none'}")
    L.cmp("C2 whole 4.1: decisions agree with part 1", bad, [], "E2B_CHANGES.md part 1")
    keep_not_verbatim = [ln for ln, cl in by_ln.items() for c in cl if c[3] == "不改" and e2l[ln - 1] not in e2b_set and ln not in renamed]
    print(f"  4.1 不改 rows whose E2 line is neither kept verbatim in E2B nor renamed by part 2: {keep_not_verbatim or 'none'}")
    L.cmp("C2 whole 4.1: 不改 lines kept (or only renamed by part 2)", keep_not_verbatim, [], "E2B protocol")

    # ------------------------------------------------------------------ C3
    print()
    print("== C3. 4.2: ARM_SPACE.json acquisition_check.fine_threshold itself; fields changing between a single value and an object / list ==")
    e2j = {f: json.loads(L.e2_text(f"metrix/e2/{f}")) for f in L.FILES}
    e2bj = {f: json.loads(L.tree_text(f"metrix/e2b/{f}")) for f in L.FILES}
    r42 = [L.cells(r) for r in L.rows42(p4)]
    rows_ft = [c for c in r42 if c[0] == "ARM_SPACE.json" and c[1] == "`acquisition_check.fine_threshold`"]
    va = L.resolve(e2j["ARM_SPACE.json"], "acquisition_check.fine_threshold")
    vb = L.resolve(e2bj["ARM_SPACE.json"], "acquisition_check.fine_threshold")
    print(f"  ARM_SPACE.json acquisition_check.fine_threshold: E2 {json.dumps(va, ensure_ascii=False)} ({kind(va)}) -> E2B {json.dumps(vb, ensure_ascii=False)} ({kind(vb)})")
    for c in rows_ft:
        print(f"      4.2 row: {' | '.join(c)}")
    L.cmp("C3 one 4.2 row for the field itself, category 门槛, marked 改", [(c[2], c[3]) for c in rows_ft], [("门槛", "改")], "E2 frozen vs E2B ARM_SPACE (value replaced)")
    sib = {c[4] for c in r42 if c[0] == "ARM_SPACE.json" and c[1].startswith("`acquisition_check.") and c[1] != "`acquisition_check.fine_threshold`"}
    print(f"      reasons of the other acquisition_check rows: {len(sib)} distinct; the new row's reason equals it: {bool(rows_ft) and sib == {rows_ft[0][4]}}")
    L.cmp("C3 reason = the acquisition_check rows' reason", bool(rows_ft) and sib == {rows_ft[0][4]}, True, "4.2 acquisition_check rows")
    kids = [(c[1].strip("`"), c[3]) for c in r42 if c[1].startswith("`acquisition_check.fine_threshold.")]
    pos = [c[1] for c in r42]
    order_ok = bool(rows_ft) and all(pos.index("`acquisition_check.fine_threshold`") < pos.index(f"`{k}`") for k, _ in kids)
    print(f"      child rows: {kids}; the field's own row comes before its children: {order_ok}")
    L.cmp("C3 children still 新加 (stage1-3), own row before them", (kids, order_ok),
          ([("acquisition_check.fine_threshold.stage1", "新加"), ("acquisition_check.fine_threshold.stage2", "新加"), ("acquisition_check.fine_threshold.stage3", "新加")], True), "E2 / E2B ARM_SPACE")
    intro42 = p4[p4.index("### 4.2"):]
    has_sent = "字段的值由单个值改为对象时(`acquisition_check.fine_threshold`),该字段本身另列一行(标「改」),其子字段列为「新加」" in intro42
    m6 = re.search(r"另加关键词没有匹配、但与检查的结果或估算有关的 (\d+) 个字段", intro42)
    print(f"      4.2 intro names this field and the rule: {has_sent}; '…有关的 N 个字段' N = {m6.group(1) if m6 else None}")
    L.cmp("C3 4.2 intro sentence present", has_sent, True, "E2B_CHANGES.md 4.2 intro")

    # whole 4.2: decisions against the files (my round-2 R5 e)
    wrong = []
    for c in r42:
        f, path, dec = c[0], c[1].strip("`"), c[3]
        try:
            x = L.resolve(e2j[f], path); ina = True
        except KeyError:
            ina = False
        try:
            y = L.resolve(e2bj[f], path); inb = True
        except KeyError:
            inb = False
        actual = ("新加" if not ina and inb else "删除" if ina and not inb else "改" if ina and inb and x != y else "不改" if ina and inb else "absent")
        if actual != dec:
            wrong.append((f, path, dec, actual))
    print(f"  whole 4.2 table: {len(r42)} rows; rows whose decision disagrees with the files: {wrong or 'none'}")
    L.cmp("C3 whole 4.2: decisions agree with the files", wrong, [], "E2 frozen vs E2B JSON")

    # every field whose kind changes (single value / object / list), all four files
    print("  fields present in both E2 and E2B whose kind differs (single value / object / list), all four JSON files:")
    found = []
    listed = {(c[0], c[1].strip("`")) for c in r42}
    for f in L.FILES:
        for path, a, b in type_changes(e2j[f], e2bj[f]):
            own = (f, path) in listed
            kid_rows = sorted(p for g, p in listed if g == f and p.startswith(path + "."))
            print(f"      {f} `{path}`: {kind(a)} {json.dumps(a, ensure_ascii=False)[:60]} -> {kind(b)} {json.dumps(b, ensure_ascii=False)[:80]}; own 4.2 row: {own}; child rows: {kid_rows}")
            found.append((f, path, own, bool(kid_rows)))
    print(f"      total: {len(found)}")
    L.cmp("C3 such fields (the only one is fine_threshold)", [(f, p) for f, p, _, _ in found], [("ARM_SPACE.json", "acquisition_check.fine_threshold")], "R2_HANDLING (Executor: only this one)")
    L.cmp("C3 every such field with child rows also has its own row", [(f, p) for f, p, own, kid in found if kid and not own], [], "E2B_CHANGES.md 4.2")
    # fields absent on one side but whose other side is an object/list (new or removed containers): information only
    newc = []
    for f in L.FILES:
        for d in L.diffs(e2j[f], e2bj[f]):
            try:
                L.resolve(e2j[f], d); ina = True
            except KeyError:
                ina = False
            try:
                y = L.resolve(e2bj[f], d); inb = True
            except KeyError:
                inb = False
            if inb and not ina and isinstance(y, (dict, list)):
                newc.append(f"{f} {d} (new {kind(y)})")
            if ina and not inb:
                newc.append(f"{f} {d} (removed)")
    print(f"  information: fields new in E2B as an object / list, or removed (not a single value <-> object change): {newc or 'none'}")


if __name__ == "__main__":
    L.run_main(main)
