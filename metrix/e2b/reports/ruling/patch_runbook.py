"""Apply the RUNBOOK sync of the E2B implementation-ruling patch (Owner message
metrix/e2b/tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md, part B item 4: "P0 中「裁决解释」一项改为已完成并写出处；其余不改") to the
file given; the second argument is the work commit hash. Exactly one replacement, asserted to occur exactly once.
Usage (repository root): python3 -I metrix/e2b/reports/ruling/patch_runbook.py metrix/e2b/RUNBOOK_A100_E2B.md <work commit>"""
import sys

p, work = sys.argv[1], sys.argv[2]
t = open(p, encoding="utf-8").read()
OLD = ("(1) Review Gate 对 E2B-I1–E2B-I6 作出裁决,并在 CPU 环境中落入代码(`pending()` 为空;开头第 2 项);")
NEW = ("(1) **已完成**:Review Gate 对 E2B-I1–E2B-I6 的裁决(2026-12-08,Owner 批准:全部 ACCEPTED,文字不改;IM-4 不加 "
       "t_coarse ≤ 6 × t_fine 的断言,理由记入 E2B-I2 的裁决说明)已在 CPU 环境中落入代码,`pending()` 为 `[]`(出处:Owner 消息 "
       "`tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md`,证据提交 `dd23a4ec1a9c3d1068b02e9213eff8a7bbde8f35`;工作提交 `" + work +
       "`;报告 `reports/IMPL_RULING_REPORT.md`;已提交代码上的 `pending()` 与 TEST 两条命令的拒绝 "
       "`reports/ruling/ruling_test_refusal.txt`);")
assert t.count(OLD) == 1, t.count(OLD)
t = t.replace(OLD, NEW)
open(p, "w", encoding="utf-8").write(t)
print("replaced 1 (section 8, P0 item (1))")
