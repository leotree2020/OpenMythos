"""data-auditor, METRIX-E2B confirmation round after round 2, item C5: rerun of my round-2 R7 section e (completeness of
E2B_CHANGES.md part 4: 第 8 项的清单有无遗漏) on the tree under review, with the JSON part widened.

  e1. E2 frozen protocol lines containing a literal category word (间隔|转逐步|转入|超调|上限|耗时|估算|预期) not in 4.1
      (the leakage-check 上限 of sections 2 and 3 is not a check category), as in round 2.
  e2. the rows of the E2 section-13 estimate table (header, segment rows, 合计) all in 4.1, as in round 2.
  e3. the E2 section-S table rows that read the other batch's check value (阶段 1 终点的 Acq2 / 阶段 2 首次到达时 Acq1)
      all in 4.1, as in round 2.
  e4. JSON: every field of the four files whose value changes between a single value and an object / list (either
      direction; round 2 checked only single value -> object in ARM_SPACE) has its own 4.2 row when its children have rows.
  e5. (added) E2 lines naming Acq1 / Acq2 together with 检查 (a check value) that are not in 4.1.
  e6. (added, strict form of my round-2 R5 e information line) every field that differs between the E2 frozen and E2B
      JSON files: has its own 4.2 row, or lies inside a list / object listed as a whole, or is a new / removed object whose
      children have rows, or is not named in 4.2.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_confirm_c_omit.py
"""
import json
import re
import sys

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_confirm_lib as L  # noqa: E402  (my own helper module)
from da_e2b_confirm_b_lists import kind, type_changes  # noqa: E402  (my own C3 script; main() not run on import)

META = {"protocol", "version", "status", "frozen", "origin"}


def main():
    L.header("C5 (data-auditor, E2B confirmation round): rerun of round-2 R7 section e (part-4 omissions) on the tree under review")
    e2p = L.e2_text("metrix/e2/METRIX_E2_PROTOCOL.md").decode()
    ch = L.tree_text(L.CH).decode()
    p1, p2, p3, p4 = L.parts(ch)
    items = L.part1_items(p1)
    cov = L.covered_lines(e2p, items)
    e2l = e2p.split("\n")
    r41 = L.rows41(p4)
    r42 = L.rows42(p4)
    listed41 = {int(L.cells(r)[0]) for r in r41}
    print(f"  4.1 rows {len(r41)}; 4.2 rows {len(r42)}")
    omit = []

    print()
    print("== e1. E2 lines with a literal category word (间隔|转逐步|转入|超调|上限|耗时|估算|预期) not in 4.1 ==")
    words = r"间隔|转逐步|转入|超调|上限|耗时|估算|预期"
    for i, x in enumerate(e2l, 1):
        w = sorted(set(re.findall(words, x)))
        if not w or i in listed41:
            continue
        sec = L.section_of(e2l, i)
        leak = sec.startswith(("2", "3")) and set(w) == {"上限"}
        judg = f"not a check category (leakage-check limit, section {sec})" if leak else "OMITTED"
        print(f"      line {i} (section {sec}) {w}: {judg}; part-1 item(s) {[n for n, _ in cov.get(i, [])]}; «{x[:90]}»")
        if not leak:
            omit.append((i, sec, w))

    print()
    print("== e2. E2 section-13 estimate table ==")
    hdr = next(i for i, x in enumerate(e2l, 1) if x.strip().startswith("| 段 | 上限(小时) | 预期(小时) |"))
    tot = next(i for i in range(hdr, len(e2l) + 1) if e2l[i - 1].strip().startswith("| 合计(计入 H) |"))
    rows_t = [hdr] + list(range(hdr + 2, tot + 1))
    print(f"      header line {hdr}, separator line {hdr + 1} («{e2l[hdr].strip()}»), 合计 line {tot}; table rows {rows_t}")
    print(f"      listed in 4.1: {[i for i in rows_t if i in listed41]}; not listed: {[i for i in rows_t if i not in listed41]}")
    for i in rows_t:
        if i not in listed41:
            omit.append((i, "13", ["estimate table row"]))

    print()
    print("== e3. E2 section-S rows reading the other batch's check value ==")
    s_lines = [i for i, x in enumerate(e2l, 1) if L.section_of(e2l, i) == "S" and x.startswith("| ")]
    other = [i for i in s_lines if ("阶段 1 终点的 Acq2" in e2l[i - 1]) or ("阶段 2 首次到达时 Acq1" in e2l[i - 1])]
    print(f"      rows: {other}; listed in 4.1: {[i for i in other if i in listed41]}")
    for i in other:
        print(f"      line {i}: «{e2l[i - 1][:110]}»")
        if i not in listed41:
            omit.append((i, "S", ["读另一批的检查值"]))

    print()
    print("== e5. (added) E2 lines naming Acq1 / Acq2 together with 检查, not in 4.1 ==")
    e5 = [i for i, x in enumerate(e2l, 1) if re.search(r"Acq[12]", x) and "检查" in x and i not in listed41]
    for i in e5:
        print(f"      line {i} (section {L.section_of(e2l, i)}): «{e2l[i - 1][:110]}»")
    print(f"      count: {len(e5)}")
    for i in e5:
        omit.append((i, L.section_of(e2l, i), ["Acq + 检查"]))

    print()
    print("== e4. JSON fields whose value changes between a single value and an object / list (all four files, both directions) ==")
    e2j = {f: json.loads(L.e2_text(f"metrix/e2/{f}")) for f in L.FILES}
    e2bj = {f: json.loads(L.tree_text(f"metrix/e2b/{f}")) for f in L.FILES}
    listed42 = {(L.cells(r)[0], L.cells(r)[1].strip("`")): L.cells(r)[3] for r in r42}
    omit42 = []
    for f in L.FILES:
        for path, a, b in type_changes(e2j[f], e2bj[f]):
            own = (f, path) in listed42
            kids = sorted((p, d) for (g, p), d in listed42.items() if g == f and p.startswith(path + "."))
            print(f"      {f} `{path}`: {kind(a)} -> {kind(b)}; own 4.2 row: {listed42.get((f, path), 'none')}; child rows: {kids}")
            if kids and not own:
                omit42.append((f, path))

    print()
    print("== e6. (added) every field differing between the E2 frozen and E2B JSON files, strictly against the 4.2 rows ==")
    named, by_ancestor, by_children, not_named = [], [], [], []
    for f in L.FILES:
        for d in L.diffs(e2j[f], e2bj[f]):
            if d.split(".")[0] in META:
                continue
            if (f, d) in listed42:
                named.append((f, d))
                continue
            anc = [p for (g, p) in listed42 if g == f and d.startswith(p + ".")]
            if anc:  # the whole list / object containing d is one 4.2 row (e.g. a list of check steps listed as a whole)
                by_ancestor.append((f, d, anc))
                continue
            kids = [p for (g, p) in listed42 if g == f and p.startswith(d + ".")]
            try:
                x = L.resolve(e2j[f], d); ina = True
            except KeyError:
                x, ina = None, False
            try:
                y = L.resolve(e2bj[f], d); inb = True
            except KeyError:
                y, inb = None, False
            container_new_or_removed = (not ina and isinstance(y, (dict, list))) or (not inb and isinstance(x, (dict, list)))
            if kids and container_new_or_removed:
                by_children.append((f, d, "new" if not ina else "removed", len(kids)))
            else:
                not_named.append((f, d, kids))
    print(f"      differing fields: {len(named) + len(by_ancestor) + len(by_children) + len(not_named)}; with their own 4.2 row: {len(named)}")
    print(f"      listed through the row of the list / object containing them: {[(f'{f} {d}', a) for f, d, a in by_ancestor] or 'none'}")
    print(f"      new / removed objects listed through their children: {by_children or 'none'}")
    print(f"      not named in 4.2: {[f'{f} {d}' + (f' (children listed: {k})' if k else '') for f, d, k in not_named] or 'none'}")
    paths = [d for f, d, k in not_named]
    expected_paths = ["compute.script", "compute.stdout"] + [f"reported_values.{i}.file" for i in range(12)]
    L.cmp("e6 fields not named in 4.2 are only the 14 file-path fields (round-2 note 2)", sorted(paths), sorted(expected_paths), "my round-2 note")
    no_kids_issue = [(f, d) for f, d, k in not_named if k]
    L.cmp("e6 no differing field with child rows but without its own row", no_kids_issue, [], "E2B_CHANGES.md 4.2")
    # the 14 path fields: their values are file paths only
    for f, d, k in not_named:
        x = L.resolve(e2j[f], d); y = L.resolve(e2bj[f], d)
        if not (isinstance(x, str) and isinstance(y, str) and "/" in x and "/" in y):
            L.FAILS.append(f"e6 {f} {d}: not a file-path field")
    print(f"      the 14 not named: E2 / E2B values are file paths (contain '/'): {all(isinstance(L.resolve(e2bj[f], d), str) and '/' in L.resolve(e2bj[f], d) for f, d, k in not_named)}")

    print()
    print("  omissions found:")
    for i, sec, w in omit:
        print(f"      4.1 missing E2 line {i} (section {sec}; {w}); part-1 item(s) {[n for n, _ in cov.get(i, [])]}")
    for f, p in omit42:
        print(f"      4.2 missing {f} `{p}`")
    if not omit and not omit42:
        print("      none")
    L.cmp("C5 4.1 has every E2 line of the categories (e1, e2, e3, e5)", [x[0] for x in omit], [], "E2B_CHANGES.md 4.1")
    L.cmp("C5 4.2 has every type-changing field itself (e4)", omit42, [], "E2B_CHANGES.md 4.2")
    L.NOTES.append("as in round 2: ARM_SPACE.json stop_codes.trigger_estimates.rules_unchanged (new in E2B; a sentence that the rules "
                   "are unchanged) has no 4.2 row: " + str(("ARM_SPACE.json", "stop_codes.trigger_estimates.rules_unchanged") not in listed42)
                   + "; not one of the categories.")


if __name__ == "__main__":
    L.run_main(main)
