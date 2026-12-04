"""METRIX-E1-V1B revision 1: check that the listed edits are the whole change, and write the per-item change list.

1. Reads METRIX_E1V1B_PROTOCOL.md and TARGET_SPACE.json at the base commit 15577d8 (git show), applies the edits of
   rev1_protocol_edits.py and rev1_target_edits.py in order, and compares the results byte for byte with the working
   tree. Equal = nothing outside the listed edits changed in these two files.
2. Writes reports/REVISION_1_CHANGES.md: for every edit, its place, its revision-1 items, the replaced text and the
   replacement, verbatim; grouped by item of part 1 of tasks/E1V1B_REVIEW_GATE_REVISION_1.md.
3. Prints every line of the revised protocol and TARGET_SPACE.json that contains "0.90", and the changed files under
   metrix/e1-v1b/ relative to the base commit (working tree, before the revision commit).

Usage (from the repository root): python3 -I metrix/e1-v1b/reports/revision1/make_rev1_changes.py
"""
import hashlib
import importlib.util
import json
import re
import subprocess
import sys

BASE = "15577d89cfddba7d8522829a4cbc2c651fac2d3f"
D = "metrix/e1-v1b/"
FILES = (("METRIX_E1V1B_PROTOCOL.md", "rev1_protocol_edits.py"), ("TARGET_SPACE.json", "rev1_target_edits.py"))
OUT = D + "reports/REVISION_1_CHANGES.md"


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def load_module(path):
    spec = importlib.util.spec_from_file_location(path.rsplit("/", 1)[-1][:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def items_of(s):
    """Revision-1 item numbers named in an items string ('2, 3, 11c' -> {2, 3, 11}; '11a–11h' -> {11})."""
    return sorted({int(x) for x in re.findall(r"(?<![\d.])(\d{1,2})(?=[a-h]?(?:[,、–\-(\s]|$))", s) if 1 <= int(x) <= 11})


def main():
    print("# base commit %s; HEAD %s" % (BASE, git("rev-parse", "HEAD").decode().strip()))
    all_edits = []
    ok = True
    for fname, modname in FILES:
        base = git("show", "%s:%s%s" % (BASE, D, fname)).decode("utf-8")
        mod = load_module(D + "reports/revision1/" + modname)
        E = mod.edits(base)
        revised = mod.apply(base, E)
        with open(D + fname, encoding="utf-8") as f:
            tree = f.read()
        same = revised == tree
        ok &= same
        if fname.endswith(".json"):
            json.loads(revised)
        print("%s: %d edits; base sha256 %s; edits applied to base == working tree: %s (sha256 %s)"
              % (fname, len(E), hashlib.sha256(base.encode()).hexdigest(), same,
                 hashlib.sha256(tree.encode()).hexdigest()))
        all_edits += [(fname, *e) for e in E]

    # per-item index
    by_item = {n: [] for n in range(1, 12)}
    records = []
    for i, (fname, section, items, old, new) in enumerate(all_edits, 1):
        nums = items_of(items)
        for n in nums:
            by_item[n].append(i)
        if not nums:
            records.append(i)
    print("edits per revision-1 item (edit numbers in REVISION_1_CHANGES.md):")
    for n in range(1, 12):
        print("  item %2d: %s" % (n, by_item[n] or "none"))
    print("  change-record only (section R table and title): %s" % records)

    # write the change list
    L = ["# METRIX-E1-V1B 协议草案 修订 1:逐项的原句与替换后的条文", "",
         "| 项 | 值 |", "|---|---|",
         "| 依据 | `tasks/E1V1B_REVIEW_GATE_REVISION_1.md` 第一部分第 1–11 项(Review Gate 第 1 次修订要求,含 Owner 2026-12-04 的决定) |",
         "| 基准 | `%s`(修订前的草案) |" % BASE,
         "| 生成 | `python3 -I metrix/e1-v1b/reports/revision1/make_rev1_changes.py`(本文件由脚本写出;完整 stdout 见 `reports/revision1/make_rev1_changes_stdout.txt`) |",
         "| 完整性 | 把下列编辑按顺序应用于基准中的两个文件,结果与修订后的文件逐字节相同(脚本输出 “edits applied to base == working tree: True”);两个文件中没有列在这里的改动 |",
         "| 其它文件 | `reports/authoring/compute_estimate_v1b.py` 与其输出 `.txt` 整体重写(估算脚本,修订 1 第 3、4、6、7 项的数字);`reports/revision1/` 下的脚本与本文件为新增 |",
         "", "## 各项对应的编辑", "", "| 修订 1 第 n 项 | 编辑编号 |", "|---|---|"]
    for n in range(1, 12):
        L.append("| %d | %s |" % (n, "、".join(str(i) for i in by_item[n]) or "—"))
    L.append("| 只是修订记录(第 R 节修订总表与标题) | %s |" % "、".join(str(i) for i in records))
    L += ["", "“同步”指该处原文用到了被修订的数值或规则(0.90、480 步、每 3 步、试跑的重做等),按修订后的规则改写,不是新的规则。", ""]
    L += ["## 编辑全文(原句 → 替换后;逐字)", ""]
    for i, (fname, section, items, old, new) in enumerate(all_edits, 1):
        L += ["### 编辑 %d · `%s` · %s · 修订 1 第 %s 项" % (i, fname, section, items), "",
              "原句:", "", "````text", old.rstrip("\n"), "````", "",
              "替换后:", "", "````text", new.rstrip("\n"), "````", ""]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("wrote %s (%d edits)" % (OUT, len(all_edits)))

    # 0.90 scan
    for fname, _ in FILES:
        with open(D + fname, encoding="utf-8") as f:
            for no, line in enumerate(f, 1):
                if "0.90" in line:
                    print("0.90 in %s line %d: %s" % (fname, no, line.strip()[:240]))
    print("changed files under %s relative to the base (working tree vs %s):" % (D, BASE[:7]))
    sys.stdout.write(git("diff", "--name-status", BASE, "--", D).decode())
    for line in git("status", "--porcelain", "--untracked-files=all", "--", D).decode().splitlines():
        if line.startswith("??"):
            print("A(untracked)\t" + line[3:])
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
