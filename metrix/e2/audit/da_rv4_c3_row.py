"""data-auditor, METRIX-E2, confirmation round (round 4) of the round-3 BLOCK, item C3: the inserted section-17 row.

Object: the staged tree 0542dce8 (NEW) against the round-3 tree 2cb3988e (OLD), read with git show.
C3.1 the row: located as the one line of NEW not in OLD; cut into its six cells; "同上" resolved to the row it refers to.
C3.2 every statement of the row against its source: my round-3 text (conclusion, the two findings, their category),
     the ruling (part B item 2), the approval-record order (前一记录 / 后一记录), the actual JSON change, v1b 14 and
     E2 12 / 14 quotes, REVISION_CHANGES.md part 5, the two paths of the source cell.
C3.3 consistency with the status line, the last ("freeze") row and frozen.condition of the four JSON files; the
     round-3 code-reviewer conclusion (the other review of the same round); freeze state (no PROTOCOL_FROZEN, no tag).
My own code only. No TEST data. No model or tokenizer. CPU only. Run:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv4_c3_row.py
"""
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
OLD = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"
NEW = "0542dce829e6986331e030f4dd09073a2c5f7b0a"
V1B = "cad9de8e594c400083cabffcd99830c94b81f486"
E2 = "metrix/e2/"
FAILS = []
OBS = []


def git(*args, check=True):
    r = subprocess.run(["git", "-C", REPO, *args], capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.decode())
    return r


def show(rev, path):
    return git("show", f"{rev}:{path}").stdout.decode("utf-8")


def exists(rev, path):
    return git("cat-file", "-e", f"{rev}:{path}", check=False).returncode == 0


def cmp(label, got, want, tag="expected", width=96):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def section(text, num):
    lines = text.split("\n")
    start = next(i for i, l in enumerate(lines) if l.startswith(f"## {num}."))
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start:end])


def cells(row):
    assert row.startswith("| ") and row.endswith(" |")
    return [c.strip() for c in row[2:-2].split(" | ")]


print("data-auditor rv4 item C3 (the inserted section-17 row); OLD", OLD, "NEW", NEW)
print("host", socket.gethostname(), "; python", platform.python_version(),
      "; CPU only; no model, no tokenizer, no TEST data")

PO = show(OLD, E2 + "METRIX_E2_PROTOCOL.md")
PN = show(NEW, E2 + "METRIX_E2_PROTOCOL.md")
ARMO = json.loads(show(OLD, E2 + "ARM_SPACE.json"))
ARMN = json.loads(show(NEW, E2 + "ARM_SPACE.json"))
RUL = show(NEW, E2 + "tasks/E2_STOP1_RULING_OWNER_MESSAGE.md")
R3 = show(NEW, E2 + "reviews/tree-2cb3988e4968/data-auditor_r3.md")
CR3 = show(NEW, E2 + "reviews/tree-2cb3988e4968/code-reviewer_r3.md")
CHG = show(NEW, E2 + "reports/REVISION_CHANGES.md")
V1B14 = section(show(V1B, "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md"), 14)
S12, S14, S17 = section(PN, 12), section(PN, 14), section(PN, 17)

# ---------------------------------------------------------------- C3.1
print("\n== C3.1 the row")
new_lines = [l for l in PN.split("\n") if l not in set(PO.split("\n"))]
cmp("lines of NEW not in OLD", len(new_lines), 1)
row = new_lines[0]
c = cells(row)
cmp("six cells (版本 | 时间 | 提交 | 节 | 改动 | 原因)", len(c), 6)
hdr = "| 版本 | 时间 | 提交 | 节 | 改动 | 原因 |"
cmp("section-17 table header is '%s'" % hdr, hdr in S17, True)
for name, v in zip(("版本", "时间", "提交", "节", "改动", "原因"), c):
    print(f"   {name}: {v}")
rows17 = [l for l in S17.split("\n") if l.startswith("| e2")]
k = rows17.index(row)
cmp("position: second-to-last row of section 17; next row is the freeze row", (k, len(rows17) - 2,
    "冻结:按停点 1 裁决消息 B 部分第 3 项" in rows17[k + 1]), (len(rows17) - 2, len(rows17) - 2, True))


def resolve(j, col):
    while cells(rows17[j])[col] == "同上":
        j -= 1
    return j, cells(rows17[j])[col]


jt, t = resolve(k, 1)
jc, cm = resolve(k, 2)
print(f"   '同上' (时间) -> row {jt} '{cells(rows17[jt])[0]}': {t}")
print(f"   '同上' (提交) -> row {jc} '{cells(rows17[jc])[0]}': {cm}")
cmp("version cell 'e2'; 同上 resolves to the 'e2(补充修订)' row for time and commit",
    (c[0], cells(rows17[jt])[0], cells(rows17[jc])[0]), ("e2", "e2(补充修订)", "e2(补充修订)"))
cmp("that time is the receipt time of the ruling message (07:45:42 UTC; file: '2026-12-06 07:45:42 UTC')",
    (t.startswith("2026-12-06 07:45:42 UTC(收到停点 1 裁决消息的时间"), "（2026-12-06 07:45:42 UTC）" in RUL), (True, True))
cmp("that commit is '冻结提交(完整 hash 见 `PROTOCOL_FROZEN`)'", cm, "冻结提交(完整 hash 见 `PROTOCOL_FROZEN`)")
print("   other rows using 同上 for the same ruling:", [cells(r)[4][:30] for r in rows17[jt + 1:] if r != row])

# ---------------------------------------------------------------- C3.2
print("\n== C3.2 statements of the row against their sources")
cmp("节: '本节;`ARM_SPACE.json`(`reported_values`)'", c[3], "本节;`ARM_SPACE.json`(`reported_values`)")
diff_top = sorted(k_ for k_ in set(ARMO) | set(ARMN) if ARMO.get(k_) != ARMN.get(k_))
cmp("actual ARM_SPACE.json change is confined to the top-level key reported_values", diff_top, ["reported_values"])
other = [f for f in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json")
         if show(OLD, E2 + f) != show(NEW, E2 + f)]
cmp("other three JSON files unchanged", other, [])
body = c[4]
cmp("改动 starts '补充修订之后的审查中 data-auditor 第 3 轮的结论为 BLOCK'",
    body.startswith("补充修订之后的审查中 data-auditor 第 3 轮的结论为 BLOCK,"), True)
r3_last = R3.rstrip("\n").split("\n")[-1]
cmp("my round-3 text: title round 3 on tree 2cb3988e; last line '结论：BLOCK（1. ...；2. ...）'",
    (R3.startswith("## data-auditor：E2 补充修订第 3 轮审查（暂存树 2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c）"),
     r3_last.startswith("结论：BLOCK（1. "), "；2. " in r3_last), (True, True, True))
cmp("'两条都只是报告清单缺项(不改变任何规则与数值)': my two findings are each '报告清单缺项' and '不改变任何规则与数值'",
    ("两条都只是报告清单缺项(不改变任何规则与数值)" in body, r3_last.count("报告清单缺项"),
     "两条都不改变任何规则与数值" in r3_last), (True, 2, True))
print("   my round-3 categories: 1. 「报告清单缺项」; 2. 「报告清单缺项／协议与 JSON 之间的同步遗漏」 -> both within the ruling's three kinds")
b2 = "2. 这一轮的结论有 BLOCKER 时：若它只是「协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致」（不改变任何规则与数值），修正后只请提出它的那一方再确认 1 轮；确认通过则继续。"
cmp("ruling B item 2 text present (B. 审查与冻结)", ("B. 审查与冻结" in RUL, b2 in RUL), (True, True))
cmp("'按后一记录 B 部分第 2 项修正,由 data-auditor 确认 1 轮' (data-auditor raised it)",
    "按后一记录 B 部分第 2 项修正,由 data-auditor 确认 1 轮" in body, True)
status = next(l for l in PN.split("\n") if l.startswith("| 状态 |"))
i1 = status.index("`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`")
i2 = status.index("`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md`")
cmp("status line: first record = E2_REVISION_FREEZE_IMPL, second (后一记录) = E2_STOP1_RULING; '后一记录 B 部分第 1–3 项'",
    (i1 < i2, "(后一记录 B 部分第 1–3 项)" in status), (True, True))
fr = json.loads(show(NEW, E2 + "ARM_SPACE.json"))["frozen"]["approval_record"]
cmp("frozen.approval_record lists the same two files in the same order",
    fr.index("E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md") < fr.index("E2_STOP1_RULING_OWNER_MESSAGE.md"), True)
it1 = ("1. `reported_values` 加入两份实验记录一项(第 14 节沿用 v1b 第 14 节「实验记录模板」「写两份」;第 12 节 TEST 的第 12 步),"
       "文件 `results/experiment_record_*.json`")
cmp("item 1 text present", it1 in body, True)
cmp("item 1 sources: v1b 14 has '实验记录模板' and '写两份'; E2 14 keeps v1b 14; E2 12 '第 12 步 实验记录'",
    ("**实验记录模板**" in V1B14, "写两份" in V1B14, "沿用 v1b 第 14 节(入库要求、报告清单" in S14, "第 12 步 实验记录" in S12),
    (True, True, True, True))
cmp("item 1 matches the JSON: a new last item, file metrix/e2/ + 'results/experiment_record_*.json'",
    (len(ARMO["reported_values"]), len(ARMN["reported_values"]), ARMN["reported_values"][-1]["file"]),
    (11, 12, "metrix/e2/results/experiment_record_*.json"))
it2 = "2. `reported_values` 的每一项写明所在的字段(第 14 节沿用 v1b 第 14 节「逐项列出每个数值、所在的结果文件与字段」)"
cmp("item 2 text present", it2 in body, True)
cmp("item 2 source: v1b 14 has '逐项列出每个数值、所在的结果文件与字段'", "逐项列出每个数值、所在的结果文件与字段" in V1B14, True)
cmp("item 2 matches the JSON: every item of NEW has a field; none of OLD had one",
    (all("field" in r for r in ARMN["reported_values"]), any("field" in r for r in ARMO["reported_values"])), (True, False))
cmp("'逐项的原值与新值见 `reports/REVISION_CHANGES.md` 第 5 部分' and part 5 exists in NEW",
    (body.endswith("逐项的原值与新值见 `reports/REVISION_CHANGES.md` 第 5 部分"),
     "\n## 5. 补充修订之后的审查(data-auditor 第 3 轮)的 BLOCK 的修正" in CHG), (True, True))
cmp("原因 cell", c[5], "`tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项;`reviews/tree-2cb3988e4968/data-auditor_r3.md`")
paths = re.findall(r"`([^`]+\.md)`", c[5])
cmp("both paths of the 原因 cell exist in NEW (relative to metrix/e2/)", [exists(NEW, E2 + p) for p in paths], [True, True])
cmp("'条文不改': the row's 节 lists no clause section; the protocol change is only this row (scope: da_rv4_c2)",
    "本节" == c[3].split(";")[0], True)

# ---------------------------------------------------------------- C3.3
print("\n== C3.3 consistency with the status line, the freeze row and frozen.condition")
cond_p = "结论有 BLOCKER 而它只是协议与 JSON 之间的同步遗漏、报告清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过"
cmp("status line condition contains the B2 clause", cond_p in status, True)
cmp("freeze row (last) contains the same clause", cond_p in rows17[-1], True)
cmp("status line identical in OLD and NEW", status in PO.split("\n"), True)
conds = set()
for f in ("ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    conds.add(json.loads(show(NEW, E2 + f))["frozen"]["condition"])
cond_j = ("a BLOCKER that is only a protocol/JSON sync omission, a missing report-list item or a text/number mismatch "
          "is fixed and confirmed by one round of the reviewer that raised it; part B items 1-3 of the second record")
cmp("frozen.condition identical in the four JSON files and contains the B2 clause", (len(conds), cond_j in next(iter(conds))),
    (1, True))
print("   the row applies exactly this path: kind '报告清单缺项' (one of the three kinds), fixed, confirmed by the raiser")
cr_last = CR3.rstrip("\n").split("\n")[-1]
cmp("the other review of the same round (code-reviewer round 3) ends '结论：PASS' (so only my BLOCK needed the path)",
    cr_last, "结论：PASS")
cmp("freeze state now: no PROTOCOL_FROZEN in NEW, HEAD or the worktree; no local tag metrix-e2*",
    (exists(NEW, E2 + "PROTOCOL_FROZEN"), exists("HEAD", E2 + "PROTOCOL_FROZEN"),
     __import__("os").path.exists(f"{REPO}/{E2}PROTOCOL_FROZEN"),
     git("tag", "-l", "metrix-e2*").stdout.decode().strip()), (False, False, False, ""))
print("   the status 'PROTOCOL_FROZEN' becomes true only after the freeze commit under part B item 3, i.e. after this")
print("   confirmation round passes (same reading as my round 3, R4)")
OBS.append("time cell '同上' = 07:45:42 UTC, the receipt time of the ruling, not the time of the fix (about 08:10 UTC "
           "by step0_tools.txt); the same convention as the m13 and freeze rows of the same ruling")
OBS.append("the row calls both findings '报告清单缺项'; my round 3 called the second '报告清单缺项／协议与 JSON 之间的"
           "同步遗漏' — both kinds are in the ruling's list, so the path is the same")

print("\n== observations (not counted)")
for o in OBS:
    print("  -", o)
print("\n== summary")
print("  FAILS:", FAILS)
print("  C3:", "consistent" if not FAILS else "NOT consistent")
