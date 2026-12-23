#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2, item 1: the drill's numbers of round 2 compared with those
of round 1, and where differences come from.

 (1) the two drill stdouts (round 1: stdout/impl_c2/termination_check_c2.txt; round 2: stdout/impl_c2/
     ic2r2_termination_check.txt): the RESULT line, the D2 lines, the presence count and the per-category table of
     compared items / mismatches.
 (2) the committed records of the two smokes, leaf by leaf: the round-1 records are those of the committed round-1
     bundle reports/impl/c2/smoke/smoke_repo.bundle, extracted into the scratch directory BEFORE the drill clone was made
     (ic2r2_1_precheck (d)); the round-2 records are those of the drill clone. Every JSON file under metrix/e1-v1/results,
     metrix/e1-v1/smoke and metrix/e1-v1/audit/st10_test_counts.json: leaves only in one, leaves that differ, grouped by
     path pattern (list indices and run / model names replaced by '#'), with the first example of each group.
Written by the data-auditor; nothing of the Executor's code is used.
Usage: ic2r2_1b_vs_round1.py <round-1 drill stdout> <round-2 drill stdout> <round-1 bundle clone> <drill clone>
"""
import json
import os
import re
import sys


def leaves(x, path=()):
    if isinstance(x, dict):
        if not x:
            yield "/".join(path), {}
        for k in sorted(x):
            yield from leaves(x[k], path + (str(k),))
    elif isinstance(x, list):
        if not x:
            yield "/".join(path), []
        for i, v in enumerate(x):
            yield from leaves(v, path + (str(i),))
    else:
        yield "/".join(path), x


def parse(path):
    text = open(path, encoding="utf-8").read()
    res = re.search(r"^RESULT termination check.*$", text, re.M).group(0)
    d2 = re.findall(r"^D2 rows .*$", text, re.M)
    pres = re.search(r"present: (\d+) items; missing: (\d+)", text)
    tab = {}
    m = re.search(r"comparisons by category \(items / mismatches\):\n(.*?)\n\n", text, re.S)
    for ln in m.group(1).splitlines():
        mm = re.match(r"^\s+(\S+)\s+(\d+) / (\d+)$", ln)
        if mm:
            tab[mm.group(1)] = (int(mm.group(2)), int(mm.group(3)))
    final = re.findall(r"^TERMINATION CHECK: .*$", text, re.M)
    return res, d2, (int(pres.group(1)), int(pres.group(2))), tab, final


NAME = re.compile(r"^(Z0|P\+|F|S|Y|L|A)-seed\d+(@\d+)?$|^N$|^\d+$")


def pattern(p):
    return "/".join("#" if NAME.match(x) else x for x in p.split("/"))


def json_files(root):
    out = {}
    for sub in ("metrix/e1-v1/results", "metrix/e1-v1/smoke"):
        for dp, dn, fn in os.walk(os.path.join(root, sub)):
            for f in fn:
                if f.endswith(".json"):
                    rel = os.path.relpath(os.path.join(dp, f), root)
                    out[re.sub(r"_\d{8}T\d{6}Z", "_<start>", rel)] = rel
    a = "metrix/e1-v1/audit/st10_test_counts.json"
    if os.path.exists(os.path.join(root, a)):
        out[a] = a
    return out


def main(o1, o2, r1, r2):
    print("(1) the drill stdouts")
    p1, p2 = parse(o1), parse(o2)
    print("  round 1: %s\n  round 2: %s" % (p1[0], p2[0]))
    for a, b in zip(p1[1], p2[1]):
        print("  round 1: %s\n  round 2: %s" % (a, b))
    print("  presence (present, missing): round 1 %s, round 2 %s" % (p1[2], p2[2]))
    print("  final line: round 1 %s, round 2 %s" % (p1[4], p2[4]))
    print("  %-34s %16s %16s %s" % ("category", "round 1", "round 2", "same"))
    same_all = True
    for c in sorted(set(p1[3]) | set(p2[3])):
        a, b = p1[3].get(c), p2[3].get(c)
        same_all &= a == b
        print("  %-34s %16s %16s %s" % (c, "%d / %d" % a if a else "-", "%d / %d" % b if b else "-", a == b))
    tot1 = sum(v[0] for k, v in p1[3].items() if not k.startswith("x:"))
    tot2 = sum(v[0] for k, v in p2[3].items() if not k.startswith("x:"))
    print("  sum of the protocol 14 (2) categories (without x:*): round 1 %d, round 2 %d" % (tot1, tot2))
    print("  every category count equal: %s" % same_all)

    print("\n(2) the committed records of the two smokes, leaf by leaf (round 1 from the committed bundle, extracted "
          "before the clone; round 2 the drill clone)")
    f1, f2 = json_files(r1), json_files(r2)
    print("  JSON files: round 1 %d, round 2 %d; only in round 1 %s; only in round 2 %s" % (
        len(f1), len(f2), sorted(set(f1) - set(f2)) or "none", sorted(set(f2) - set(f1)) or "none"))
    groups = {}
    n_leaves = n_diff = 0
    per_file = []
    for key in sorted(set(f1) & set(f2)):
        l1 = dict(leaves(json.load(open(os.path.join(r1, f1[key]), encoding="utf-8"))))
        l2 = dict(leaves(json.load(open(os.path.join(r2, f2[key]), encoding="utf-8"))))
        n_leaves += len(l2)
        diff = sorted(k for k in set(l1) | set(l2) if l1.get(k, KeyError) != l2.get(k, KeyError))
        n_diff += len(diff)
        per_file.append((key, len(l1), len(l2), len(diff), diff if len(diff) <= 12 else None))
        for k in diff:
            g = groups.setdefault((key.split("/")[2] if key.count("/") > 2 else key, pattern(k)), [0, None])
            g[0] += 1
            if g[1] is None:
                g[1] = (key, k, l1.get(k, "<absent>"), l2.get(k, "<absent>"))
    print("  leaves compared (round 2 side): %d; differing: %d" % (n_leaves, n_diff))
    print("  per file (leaves round 1 / round 2 / differing):")
    for key, a, b, d, paths in per_file:
        print("    %-78s %6d %6d %6d" % (key, a, b, d))
        for k in paths or []:
            print("        differs: %s" % k[:150])
    print("  differing leaves grouped by path pattern (count; first example round 1 -> round 2):")
    for (area, pat), (cnt, ex) in sorted(groups.items()):
        v1, v2 = repr(ex[2])[:70], repr(ex[3])[:70]
        print("    %5d  %s :: %s\n           e.g. %s:%s  %s -> %s" % (cnt, area, pat[:150], ex[0].split("/")[-1], ex[1][:90],
                                                                    v1, v2))
    print("\nRESULT round 2 vs round 1: the drill's numbers %s; %d of %d record leaves differ (see the groups above)" % (
        "identical" if same_all and p1[2] == p2[2] else "DIFFERENT", n_diff, n_leaves))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
