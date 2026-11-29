#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2, item 2: the designed run of this round's smoke compared
with the round-1 smoke of this patch and with the last smoke of stage C (copied from ic2_2_compare.py; labels and the
second reference added).

The designed run (smoke/synthetic_gate_m.json, written by synthetic.py) must not depend on the round-2 changes
(synthetic.py is not in the round-2 diff; ic2r2_3_testiso (a)). Compares, leaf by leaf, smoke/synthetic_gate_m.json of the
drill clone with the round-1 one and the stage C one (both extracted before the clone was made from the committed
bundles, ic2r2_1_precheck (d)), and the auditor's recomputation stdout of this round (ic2r2_2_synthetic.txt) with that of
round 1 (stdout/impl_c2/ic2_2_synthetic.txt), the path lines aside. Nothing of the Executor's code is used.
Usage: ic2r2_2_compare.py <clone root> <round-1 synthetic_gate_m.json> <stage C synthetic_gate_m.json>
                          <round-1 stdout> <this round's stdout>
"""
import difflib
import hashlib
import json
import sys


def leaves(x, path=()):
    if isinstance(x, dict):
        for k in sorted(x):
            yield from leaves(x[k], path + (str(k),))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            yield from leaves(v, path + (str(i),))
    else:
        yield "/".join(path), x


def body(path):
    out = []
    for ln in open(path, encoding="utf-8").read().splitlines():
        if ln.startswith("$ ") or ln.startswith("designed run: ") or ln.startswith("exit="):
            continue
        out.append(ln)
    return out


def compare_json(label, ref_path, b2, d2, bad):
    b1 = open(ref_path, "rb").read()
    print("synthetic_gate_m.json sha256: %s %s (%d bytes), round 2 %s (%d bytes), byte-identical: %s" % (
        label, hashlib.sha256(b1).hexdigest(), len(b1), hashlib.sha256(b2).hexdigest(), len(b2), b1 == b2))
    d1 = json.loads(b1)
    for part in sorted(set(d1) | set(d2)):
        l1, l2 = dict(leaves(d1.get(part))), dict(leaves(d2.get(part)))
        diff = sorted(k for k in set(l1) | set(l2) if l1.get(k, KeyError) != l2.get(k, KeyError))
        print("  %-10s leaves %s %6d, round 2 %6d, differing %d" % (part, label, len(l1), len(l2), len(diff)))
        for k in diff[:20]:
            print("     %s: %r -> %r" % (k, l1.get(k, "<absent>"), l2.get(k, "<absent>")))
        if diff:
            bad.append("%s %s: %d leaves differ" % (label, part, len(diff)))


def main(clone, r1_json, c_json, r1_out, r2_out):
    bad = []
    p2 = clone + "/metrix/e1-v1/smoke/synthetic_gate_m.json"
    b2 = open(p2, "rb").read()
    d2 = json.loads(b2)
    compare_json("round 1", r1_json, b2, d2, bad)
    compare_json("stage C", c_json, b2, d2, bad)
    o1, o2 = body(r1_out), body(r2_out)
    same = o1 == o2
    print("\nauditor recomputation stdout, path lines aside: round 1 %d lines, round 2 %d lines, identical: %s" % (
        len(o1), len(o2), same))
    if not same:
        for ln in list(difflib.unified_diff(o1, o2, "round1", "round2", lineterm=""))[:60]:
            print("   " + ln)
        bad.append("stdout differs")
    r1 = [ln for ln in o1 if ln.startswith("RESULT")]
    r2 = [ln for ln in o2 if ln.startswith("RESULT")]
    print("round 1: %s\nround 2: %s" % (r1, r2))
    print("\nRESULT designed run round 2 vs round 1 and stage C:", "identical" if not bad else "DIFFERENT %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
