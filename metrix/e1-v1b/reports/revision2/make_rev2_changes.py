"""METRIX-E1-V1B revision 2 and freeze: apply or check the listed edits, and write the per-item change list.

1. Reads METRIX_E1V1B_PROTOCOL.md and TARGET_SPACE.json at the base commit c7ef183d (git show), applies the edits of
   rev2_protocol_edits.py and rev2_target_edits.py in order. With --apply the results are written to the working tree;
   without it they are compared byte for byte with the working tree (equal = nothing outside the listed edits changed
   in these two files). The revised TARGET_SPACE.json must parse as JSON.
2. Writes reports/REVISION_2_CHANGES.md: for every edit, its place, its revision-2 items, the replaced text and the
   replacement, verbatim; grouped by item of part 1 of tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md.
3. Prints: the sha256 of the three copied JSON files against the v1 freeze commit; lines of the revised files that
   still contain wording revision 2 removes; the changed files under metrix/e1-v1b/ relative to the base.

Usage (from the repository root): python3 -I metrix/e1-v1b/reports/revision2/make_rev2_changes.py [--apply]
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys

BASE = "c7ef183d459115f63b9abfd068cd7cb4e3d5ef33"
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
D = "metrix/e1-v1b/"
FILES = (("METRIX_E1V1B_PROTOCOL.md", "rev2_protocol_edits.py"), ("TARGET_SPACE.json", "rev2_target_edits.py"))
COPIED = ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json")
OUT = D + "reports/REVISION_2_CHANGES.md"
ITEMS = ("1", "2", "3", "4a", "4b", "4c", "4d", "5")
# wording that revision 2 removes (item 1: unconditional 0.70; item 2: pending H, upward-rounded bound; items 4a, 5)
GONE = ("也记为 NOT_REACHED", "与 t = 0.70 都记为", "0.80 and 0.70", "also NOT_REACHED at t = 0.70", "25.37",
        "Owner 待决", "PENDING_OWNER", "以上两种情形", "AWAITING_REVIEW_GATE", "v1b-draft", "PROTOCOL v1b(草案)")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.rsplit("/", 1)[-1][:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def items_of(s):
    """Revision-2 items named in an items string ('1(同步)、4c' -> ['1', '4c']; '4' alone is not used)."""
    return [i for i in ITEMS if re.search(r"(?<![\d.])%s(?![\da-d])" % re.escape(i), s)]


def main():
    apply_mode = "--apply" in sys.argv[1:]
    print("# base commit %s; HEAD %s; mode %s" % (BASE, git("rev-parse", "HEAD").decode().strip(),
                                                    "apply" if apply_mode else "check"))
    all_edits = []
    ok = True
    for fname, modname in FILES:
        base = git("show", "%s:%s%s" % (BASE, D, fname)).decode("utf-8")
        mod = load_module(D + "reports/revision2/" + modname)
        E = mod.edits(base)
        revised = mod.apply(base, E)
        if fname.endswith(".json"):
            json.loads(revised)
        if apply_mode:
            with open(D + fname, "w", encoding="utf-8") as f:
                f.write(revised)
        with open(D + fname, encoding="utf-8") as f:
            tree = f.read()
        same = revised == tree
        ok &= same
        print("%s: %d edits; base sha256 %s; edits applied to base == working tree: %s (sha256 %s)"
              % (fname, len(E), hashlib.sha256(base.encode()).hexdigest(), same,
                 hashlib.sha256(tree.encode()).hexdigest()))
        all_edits += [(fname, *e) for e in E]

    by_item = {i: [] for i in ITEMS}
    for n, (fname, section, items, old, new) in enumerate(all_edits, 1):
        found = items_of(items)
        if not found:
            ok = False
            print("edit %d has no revision-2 item: %r" % (n, items))
        for i in found:
            by_item[i].append(n)
    print("edits per revision-2 item (edit numbers in REVISION_2_CHANGES.md):")
    for i in ITEMS:
        print("  item %-2s: %s" % (i, by_item[i] or "none (item 3: confirmation only, recorded in section 17)"))

    L = ["# METRIX-E1-V1B 协议 修订 2 与冻结:逐项的原句与替换后的条文", "",
         "| 项 | 值 |", "|---|---|",
         "| 依据 | `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md` 第一部分第 1–5 项(Review Gate 第 2 次修订要求与 Owner 的冻结指令,Owner 2026-12-05 批准) |",
         "| 基准 | `%s`(修订 1 之后的最新提交) |" % BASE,
         "| 生成 | `python3 -I metrix/e1-v1b/reports/revision2/make_rev2_changes.py`(本文件由脚本写出;完整 stdout 见 `reports/revision2/make_rev2_changes_stdout.txt`) |",
         "| 完整性 | 把下列编辑按顺序应用于基准中的两个文件,结果与修订后的文件逐字节相同(脚本输出 “edits applied to base == working tree: True”);两个文件中没有列在这里的改动 |",
         "| 其它文件 | 三个复制的 JSON 不改(与 v1 冻结提交逐字节相同,脚本输出 COPIED 部分);`reports/authoring/compute_estimate_v1b.py` 增加 OWNER H 部分并改写建议 H 一行的写法(第 2 项),其输出 `.txt` 重新生成;`reports/revision2/` 下的脚本与本文件为新增 |",
         "", "## 各项对应的编辑", "", "| 修订 2 第 n 项 | 编辑编号 |", "|---|---|"]
    for i in ITEMS:
        L.append("| %s | %s |" % (i, "、".join(str(n) for n in by_item[i]) or "—(只在第 17 节记一行,条文不改)"))
    L += ["", "“同步”指该处原文写有被修订的规则或数值(0.70 的无条件说法、待决的 H 等),随该项改写,不是新的规则。", "",
          "## 编辑全文(原句 → 替换后;逐字)", ""]
    for n, (fname, section, items, old, new) in enumerate(all_edits, 1):
        L += ["### 编辑 %d · `%s` · %s · 修订 2 第 %s 项" % (n, fname, section, items), "",
              "原句:", "", "````text", old.rstrip("\n"), "````", "",
              "替换后:", "", "````text", new.rstrip("\n"), "````", ""]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("wrote %s (%d edits)" % (OUT, len(all_edits)))

    print("COPIED (three JSON files copied from v1; must equal the v1 freeze commit %s):" % V1_FREEZE[:8])
    for c in COPIED:
        here = hashlib.sha256(open(D + c, "rb").read()).hexdigest()
        v1 = hashlib.sha256(git("show", "%s:metrix/e1-v1/%s" % (V1_FREEZE, c))).hexdigest()
        print("  %s  %s  v1 %s  equal: %s" % (here, c, v1, here == v1))
        ok &= here == v1
    for fname, _ in FILES:
        with open(D + fname, encoding="utf-8") as f:
            for no, line in enumerate(f, 1):
                hit = [g for g in GONE if g in line]
                if hit:
                    kind = "RECORD (section 17 change log)" if line.startswith("| v1b |") else "REMAINING"
                    ok &= kind != "REMAINING"
                    print("%s %s in %s line %d: %s" % (kind, hit, fname, no, line.strip()[:120]))
    print("changed files under %s relative to the base (working tree vs %s):" % (D, BASE[:7]))
    sys.stdout.write(git("diff", "--name-status", BASE, "--", D).decode())
    for line in git("status", "--porcelain", "--untracked-files=all", "--", D).decode().splitlines():
        if line.startswith("??"):
            print("A(untracked)\t" + line[3:])
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
