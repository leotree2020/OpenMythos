#!/usr/bin/env python3
"""Applies the fix of the data-auditor round-3 BLOCK after the METRIX-E2 supplementary revision (Owner message
metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md part B item 2: a BLOCKER that is only a missing report-list item is
fixed and confirmed by one round of the reviewer that raised it; review record
metrix/e2/reviews/tree-2cb3988e4968/data-auditor_r3.md). Two items, both report-list omissions, no rule or value
changed:
  1. ARM_SPACE.json reported_values: the two experiment records (v1b protocol 14 "实验记录模板…写两份", kept by E2
     protocol 14; E2 protocol 12 TEST step 12) appended as a new last item;
  2. every reported_values item states its field(s) (v1b protocol 14 "逐项列出每个数值、所在的结果文件与字段").
The protocol gets one record row in section 17 (inserted before the last row; no clause changed). Part 5 of
reports/REVISION_CHANGES.md lists every changed leaf with its original and new value and the inserted row.
All checks run before anything is written. Run from the repository root:
  python3 -I metrix/e2/audit/e2_b2_fix.py
"""
import json
import pathlib
import sys

E2 = pathlib.Path("metrix/e2")
PROTO = E2 / "METRIX_E2_PROTOCOL.md"
ARM = E2 / "ARM_SPACE.json"
CHANGES = E2 / "reports/REVISION_CHANGES.md"
PART5 = "## 5. 补充修订之后的审查(data-auditor 第 3 轮)的 BLOCK 的修正"

# field(s) of each existing item, in item order (the record keys the implementation writes)
FIELDS = [
    "trial_record.json: parts, device, equality (E1, Z), decision; gpu_clock.json: whole file",
    "files, batches, leakage, d1_dev, device",
    "preflight",
    "summary, units, pn",
    "summary, retrieval, units",
    "start, checks, stop, evaluation, cost, draws, z",
    "statuses, not_run, equality, early_stop, dev_values, test_checkpoints",
    "files, v1b_regeneration, counts, exclusions, d1_test, test_load",
    "summaries, units, rag, d1_windows, values, comparisons, matching, f_cons_r, secondary, cost, interference, "
    "f_rep1_groups, rag_comparison, qualification, final",
    "whole file",
    "result",
]
EXPECTED_FILES = [
    "metrix/e2/gpu_trial/trial_record.json, gpu_clock.json",
    "metrix/e2/results/step1_record.json",
    "metrix/e2/results/preflight_record.json",
    "metrix/e2/results/n_dev_record.json",
    "metrix/e2/results/rag_dev_record.json",
    "metrix/e2/results/runs/<run>.json",
    "metrix/e2/results/selection_freeze_record.json",
    "metrix/e2/results/st10_record.json",
    "metrix/e2/results/test_evaluation_result.json and metrix/e2/results/test_details/",
    "metrix/e2/results/gpu_clock.json, device_ledger.json",
    "metrix/e2/audit/termination_check.*",
]
NEW_ITEM = {"value": "experiment records (Pilot section 10 template; v1b protocol 14, kept by protocol 14), two: steps "
                     "1-9 (before TEST) and steps 10-12 (protocol 12 TEST step 12)",
            "file": "metrix/e2/results/experiment_record_*.json", "field": "template"}

LAST_ROW_START = "| e2 | 同上 | 同上 | 文件头(状态)、本节;四个 JSON 的 `frozen` | 冻结:按停点 1 裁决消息 B 部分第 3 项"
NEW_ROW = ("| e2 | 同上 | 同上 | 本节;`ARM_SPACE.json`(`reported_values`) | 补充修订之后的审查中 data-auditor 第 3 轮的结论为 "
           "BLOCK,两条都只是报告清单缺项(不改变任何规则与数值),按后一记录 B 部分第 2 项修正,由 data-auditor 确认 1 轮:"
           "1. `reported_values` 加入两份实验记录一项(第 14 节沿用 v1b 第 14 节「实验记录模板」「写两份」;第 12 节 TEST 的"
           "第 12 步),文件 `results/experiment_record_*.json`;2. `reported_values` 的每一项写明所在的字段(第 14 节沿用 "
           "v1b 第 14 节「逐项列出每个数值、所在的结果文件与字段」)。逐项的原值与新值见 `reports/REVISION_CHANGES.md` "
           "第 5 部分 | `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项;"
           "`reviews/tree-2cb3988e4968/data-auditor_r3.md` |")


def dump(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


def main():
    proto = PROTO.read_text(encoding="utf-8")
    raw = ARM.read_text(encoding="utf-8")
    arm = json.loads(raw)
    changes = CHANGES.read_text(encoding="utf-8")
    problems = []
    if dump(arm) != raw:
        problems.append("ARM_SPACE.json is not in the json.dumps(indent=1, ensure_ascii=False) form")
    rv = arm["reported_values"]
    if [x["file"] for x in rv] != EXPECTED_FILES:
        problems.append("reported_values files differ from the expected 11: %r" % [x["file"] for x in rv])
    if any(set(x) != {"value", "file"} for x in rv):
        problems.append("a reported_values item already has keys other than value and file")
    lines = proto.split("\n")
    last = [i for i, ln in enumerate(lines) if ln.startswith(LAST_ROW_START)]
    if (len(last) != 1 or last[0] != max(i for i, ln in enumerate(lines) if ln.startswith("| e2"))
            or NEW_ROW in proto):
        problems.append("protocol: the last section-17 row is not found exactly once as the last row, or the new "
                        "row is already present")
    if PART5 in changes:
        problems.append("REVISION_CHANGES.md already has part 5")
    if problems:
        for p in problems:
            print("FAIL:", p)
        print("nothing written")
        return 1
    new_rv = []
    for x, f in zip(rv, FIELDS):
        new_rv.append({"value": x["value"], "file": x["file"], "field": f})
    new_rv.append(NEW_ITEM)
    arm["reported_values"] = new_rv
    lines.insert(last[0], NEW_ROW)
    new_proto = "\n".join(lines)
    part = [PART5 + "(JSON 12 处,协议 1 处;Owner 消息 `tasks/E2_STOP1_RULING_OWNER_MESSAGE.md` B 部分第 2 项:"
            "报告清单缺项,修正后由提出它的一方确认 1 轮;不改变任何规则与数值)", "",
            "审查记录:`reviews/tree-2cb3988e4968/data-auditor_r3.md`(结论 BLOCK:1. 缺两份实验记录一项;2. 11 项都没有"
            "写字段)。由 `audit/e2_b2_fix.py` 写入(stdout `audit/e2_b2_fix_stdout.txt`)。没有列出的条文与字段不变。", "",
            "### 协议 `METRIX_E2_PROTOCOL.md`", "",
            "### 5.1 第 17 节表:在最后一行(补充修订的“冻结”一行)之前插入 1 行(原有各行不变)", "",
            "插入的行:", "", "```", NEW_ROW, "```", "", "### JSON", ""]
    k = 1
    for i, f in enumerate(FIELDS):
        k += 1
        part += ["### 5.%d `ARM_SPACE.json`: `reported_values.%d.field`(新增键;第 2 条)" % (k, i), "",
                 "原值:(没有这个键)", "", "新值:`%s`" % json.dumps(f, ensure_ascii=False), ""]
    k += 1
    part += ["### 5.%d `ARM_SPACE.json`: `reported_values.11`(新增项,列表末尾;第 1 条)" % k, "",
             "原值:(没有这一项;列表为 11 项)", "", "新值:`%s`" % json.dumps(NEW_ITEM, ensure_ascii=False), ""]
    new_changes = changes.rstrip("\n") + "\n\n" + "\n".join(part).rstrip("\n") + "\n"
    PROTO.write_text(new_proto, encoding="utf-8")
    ARM.write_text(dump(arm), encoding="utf-8")
    CHANGES.write_text(new_changes, encoding="utf-8")
    print("protocol: section 17 row inserted before the last row (line %d)" % (last[0] + 1))
    for i, f in enumerate(FIELDS):
        print("ARM_SPACE.json reported_values.%d.field = %s" % (i, json.dumps(f, ensure_ascii=False)))
    print("ARM_SPACE.json reported_values.11 = %s" % json.dumps(NEW_ITEM, ensure_ascii=False))
    print("protocol rows inserted: 1 | json leaves: %d (11 field keys + 1 item) | REVISION_CHANGES.md part 5 appended"
          % (len(FIELDS) + 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
