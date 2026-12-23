#!/usr/bin/env python3
"""METRIX-E2B (Owner message metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part A item 8; metrix/CLAUDE.md
section 12 item 4): every position in the frozen E2 protocol and its four JSON files where a check interval, the
switch threshold, the overshoot, a step limit, a check time or an estimate count occurs, and every position that reads
a value of the non-target batch at a check (the subject of the stop report). Reads the files at the E2 freeze commit
with git cat-file (the bytes the E2 freeze record names). Pure text search on CPU.
Usage: python -I -B metrix/e2b/audit/e2b_position_inventory.py
"""
import json
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
FREEZE = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
FILES = ["METRIX_E2_PROTOCOL.md", "ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
CATS = [
    ("interval", r"每 ?12 ?步|每 ?3 ?步|每 ?6 ?步|q ∈|(?<![0-9a-f])q0(?![0-9a-f])|粗检|细检|检查步|检查间隔|coarse|fine_|schedule|interval|checks\"?:|\{12, 24|第 6、12 步|第 12、24 步"),
    ("switch", r"0\.50|(?<![0-9/])1/2(?![0-9])|a_0|(?<![0-9a-f])a0(?![0-9a-f])|120/240|转入"),
    ("overshoot", r"超调|OVERSHOOT|τ_OS|tau_os|overshoot|204/240|216/240|0\.85|0\.90"),
    ("s_max", r"S_max|s_max|S_MAX|步数上限"),
    ("check_time", r"t_chk|15\.93|15\.9327|19\.09|19\.088|18\.32|检查耗时|检查次数"),
    ("estimate", r"n_chk|1,299|1299|upper_counts|expected_hours|upper_hours|expected_basis|upper_rule|H_rule|8\.487|4\.592|9\.348|9\.349|10\.683|9\.699|1\.138|0\.276|0\.380|0\.38\b|trial_hours|67\.7%|8\.580|9\.456"),
    ("non_target", r"终点检查|检查值|480 个 learned|480 问|每次检查|240 条 learned|同时得到 Acq1 与 Acq2|480 learned|both batches|batch-2 questions|240 learned Scores|learned Scores"),
]


def blob(path):
    return subprocess.run(["git", "-C", str(REPO), "cat-file", "blob", "%s:metrix/e2/%s" % (FREEZE, path)],
                          check=True, capture_output=True).stdout.decode("utf-8")


def heading_of(lines, i):
    for j in range(i, -1, -1):
        if lines[j].startswith("#"):
            return lines[j].strip("# ").split(" ")[0] if lines[j].startswith("## ") or lines[j].startswith("### ") else ""
    return ""


def walk(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk(v, "%s.%s" % (path, k) if path else k)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk(v, "%s[%d]" % (path, i))
    else:
        yield path, node


def main():
    print("METRIX-E2B position inventory (item 8): E2 freeze commit %s" % FREEZE)
    total = 0
    for name in FILES:
        text = blob(name)
        print()
        print("== metrix/e2/%s ==" % name)
        if name.endswith(".md"):
            lines = text.split("\n")
            for cat, pat in CATS:
                hits = []
                for i, line in enumerate(lines):
                    for m in re.finditer(pat, line):
                        lo, hi = max(0, m.start() - 40), min(len(line), m.end() + 40)
                        hits.append("    L%-4d [%s] ...%s..." % (i + 1, heading_of(lines, i), line[lo:hi].replace("\n", " ")))
                print("  %s: %d" % (cat, len(hits)))
                total += len(hits)
                for h in hits:
                    print(h)
        else:
            data = json.loads(text)
            for cat, pat in CATS:
                hits = []
                for path, val in walk(data):
                    s = "%s = %s" % (path, json.dumps(val, ensure_ascii=False))
                    if re.search(pat, s):
                        hits.append("    %s" % (s if len(s) < 220 else s[:217] + "..."))
                print("  %s: %d" % (cat, len(hits)))
                total += len(hits)
                for h in hits:
                    print(h)
    print()
    print("total hits (a position can be listed under more than one category): %d" % total)
    print("RESULT: DONE")


if __name__ == "__main__":
    main()
