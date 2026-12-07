#!/usr/bin/env python3
"""Writes metrix/e2b/approvals/TEMPLATE.md (copied from metrix/e2/approvals/TEMPLATE.md at commit 45a0c52; only the
paths metrix/e2/ -> metrix/e2b/, the module metrix_e2 -> metrix_e2b, the protocol name and the provenance lines change)
and metrix/e2b/approvals/01_implementation_task_order.md (the original message and the stop-point-1 ruling message,
both byte for byte from their evidence files, between two ===== lines). Run from the repository root:
  python3 -I make_c1_files.py <received UTC> <received JST> <time source text>
"""
import subprocess
import sys

E2_COMMIT = "45a0c52976aaa5ebb85e4253b555c6af866fc104"
ORIG = "metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md"
RULE = "metrix/e2b/tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md"
ORIG_FIRST, RULE_FIRST = 13, 14   # first line of the message text in each evidence file (after "---" and a blank line)


def blob(path, commit="HEAD"):
    return subprocess.run(["git", "cat-file", "blob", "%s:%s" % (commit, path)], capture_output=True,
                          check=True).stdout.decode("utf-8")


# ---- TEMPLATE.md
t = blob("metrix/e2/approvals/TEMPLATE.md", E2_COMMIT)
head_old = t.split("\n\n", 2)
old_title, old_prov = head_old[0], head_old[1]
assert old_title.startswith("# 模板:Owner 批准的入库文件(E2 协议第 16 节"), old_title
assert old_prov.startswith("本文件只说明格式。"), old_prov
title = "# 模板:Owner 批准的入库文件(E2B 协议第 16 节,沿用 E2 / v1b / v1 第 16 节;不是批准)"
prov = ("本文件只说明格式。名称不符合 `<序号>_<事件>.md`,所以 `metrix_e2b.approvals` 不把它当作批准。\n"
        "本文件由 `metrix/e2/approvals/TEMPLATE.md`(提交 45a0c52)复制(原消息 C 部分第 1 项「复制 E2 的」):只把路径 "
        "`metrix/e2/` 改为 `metrix/e2b/`、\n模块 `metrix_e2` 改为 `metrix_e2b`、协议名改为 E2B;受控事件、格式与判定规则未改。")
rest = head_old[2]
n_path, n_mod = rest.count("metrix/e2/"), rest.count("metrix_e2")
rest = rest.replace("metrix/e2/", "metrix/e2b/").replace("metrix_e2.", "metrix_e2b.")
rest = rest.replace("解释 V1-I1、V1-I2,E2 沿用", "解释 V1-I1、V1-I2,E2、E2B 沿用")
assert "metrix/e2/" not in rest and "metrix_e2." not in rest
template = title + "\n\n" + prov + "\n\n" + rest
open("metrix/e2b/approvals/TEMPLATE.md", "w", encoding="utf-8").write(template)
print("TEMPLATE.md: from metrix/e2/approvals/TEMPLATE.md @ %s; replaced %d paths, %d module names" % (E2_COMMIT[:7],
                                                                                                        n_path, n_mod))

# ---- 01_implementation_task_order.md
utc, jst, src = sys.argv[1], sys.argv[2], sys.argv[3]
o = blob(ORIG).split("\n")
r = blob(RULE).split("\n")
assert o[ORIG_FIRST - 3] == "---" and o[ORIG_FIRST - 2] == "" and o[ORIG_FIRST - 1].startswith("读 "), o[ORIG_FIRST - 3:ORIG_FIRST]
assert r[RULE_FIRST - 3] == "---" and r[RULE_FIRST - 2] == "" and r[RULE_FIRST - 1].startswith("读 "), r[RULE_FIRST - 3:RULE_FIRST]
otext = "\n".join(o[ORIG_FIRST - 1:]).rstrip("\n")
rtext = "\n".join(r[RULE_FIRST - 1:]).rstrip("\n")
assert "=====" not in otext.split("\n") and "=====" not in rtext.split("\n")  # no line is exactly ===== (TEMPLATE.md)
orig_commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", ORIG], capture_output=True, check=True,
                             text=True).stdout.strip()
rule_commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", RULE], capture_output=True, check=True,
                             text=True).stdout.strip()
frozen = blob("metrix/e2b/PROTOCOL_FROZEN")
fc = [l for l in frozen.split("\n") if l.startswith("| 冻结提交(完整 hash) |")][0].split("`")[1]
pf_commit = subprocess.run(["git", "log", "-1", "--format=%h", "--", "metrix/e2b/PROTOCOL_FROZEN"], capture_output=True,
                           check=True, text=True).stdout.strip()
rows = [
    ("序号", "01"),
    ("事件", "implementation_task_order(Owner 批准 METRIX-E2B 的 Implementation:原消息 C 部分,停点 1 裁决消息 B 部分)"),
    ("收到时间(UTC)", utc),
    ("收到时间(JST)", jst),
    ("时间来源", src),
    ("条件", "无"),
    ("被批准的内容", "原消息 C 部分(实现)与停点 1 裁决消息 B 部分;协议已冻结:冻结提交 %s,`metrix/e2b/PROTOCOL_FROZEN` 在提交 %s"
     % (fc, pf_commit)),
    ("证据文件", "原消息:`%s`(提交 %s,已推送);停点 1 裁决消息:`%s`(提交 %s,已推送)" % (ORIG, orig_commit, RULE, rule_commit)),
    ("运行环境", "Claude Code 远程云容器(主机名 `vm`,CPU only,没有 GPU),工作目录 /home/user/OpenMythos"),
    ("格式", "按 `metrix/e2b/approvals/TEMPLATE.md`(由 `metrix/e2/approvals/TEMPLATE.md` 复制,只改路径与模块名,见其开头)"),
    ("记录依据", "原消息 C 部分第 1 项(按模板写本文件,单独提交并推送);停点 1 裁决消息 B 部分第 2 项(两行 ===== 之间放原消息全文与本消息全文)"),
    ("原文排列", "两行 ===== 之间:先原消息全文(上述证据文件第 %d 行起至文件末),空一行,再停点 1 裁决消息全文(上述证据文件第 %d 行起至文件末);"
     "两段均由脚本 `metrix/e2b/reports/impl/make_c1_files.py` 从证据文件原样取出,未改动" % (ORIG_FIRST, RULE_FIRST)),
]
out = ["# 01_implementation_task_order", "", "| 项 | 值 |", "|---|---|"] + ["| %s | %s |" % kv for kv in rows] + [
    "", "以下两条分隔线之间为两条消息的全文,原文,未改动。", "", "=====", "", otext, "", rtext, "", "=====", ""]
open("metrix/e2b/approvals/01_implementation_task_order.md", "w", encoding="utf-8").write("\n".join(out))
print("01_implementation_task_order.md: original message %d lines, ruling message %d lines" % (
    otext.count("\n") + 1, rtext.count("\n") + 1))
