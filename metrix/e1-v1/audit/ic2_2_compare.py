#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree 536eec00), round 1, item 2: the designed run of this smoke compared with the
last smoke of stage C (copied from ic_w2r2_2_compare.py; only the labels changed).

The designed run must not depend on the stage C patch (synthetic.py is not in the patch's diff; ic2_3_testiso (a)).
Compares, leaf by leaf, smoke/synthetic_gate_m.json of the drill clone with the stage C one (extracted before the clone
was made from the committed stage C bundle reports/impl/c/smoke_r2/smoke_repo.bundle, ic2_1_precheck (d)), and the
auditor's recomputation stdout of this round (ic2_2_synthetic.txt) with that of stage C (stdout/impl_c/
ic_w2r2_2_synthetic.txt), the path lines aside. Nothing of the Executor's code is used.
Usage: ic2_2_compare.py <clone root> <stage C synthetic_gate_m.json> <stage C stdout> <this round's stdout>
"""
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


def main(clone, r1_json, r1_out, r2_out):
    bad = []
    p2 = clone + "/metrix/e1-v1/smoke/synthetic_gate_m.json"
    b1, b2 = open(r1_json, "rb").read(), open(p2, "rb").read()
    print("synthetic_gate_m.json sha256: stage C %s (%d bytes), stage C patch %s (%d bytes), byte-identical: %s" % (
        hashlib.sha256(b1).hexdigest(), len(b1), hashlib.sha256(b2).hexdigest(), len(b2), b1 == b2))
    d1, d2 = json.loads(b1), json.loads(b2)
    for part in sorted(set(d1) | set(d2)):
        l1, l2 = dict(leaves(d1.get(part))), dict(leaves(d2.get(part)))
        diff = sorted(k for k in set(l1) | set(l2) if l1.get(k, KeyError) != l2.get(k, KeyError))
        print("  %-10s leaves stage C %6d, stage C patch %6d, differing %d" % (part, len(l1), len(l2), len(diff)))
        for k in diff[:20]:
            print("     %s: %r -> %r" % (k, l1.get(k, "<absent>"), l2.get(k, "<absent>")))
        if diff:
            bad.append("%s: %d leaves differ" % (part, len(diff)))
    o1, o2 = body(r1_out), body(r2_out)
    same = o1 == o2
    print("\nauditor recomputation stdout, path lines aside: stage C %d lines, stage C patch %d lines, identical: %s" % (
        len(o1), len(o2), same))
    if not same:
        import difflib
        for ln in list(difflib.unified_diff(o1, o2, "stageC", "stageC_patch", lineterm=""))[:60]:
            print("   " + ln)
        bad.append("stdout differs")
    r1 = [ln for ln in o1 if ln.startswith("RESULT")]
    r2 = [ln for ln in o2 if ln.startswith("RESULT")]
    print("stage C: %s\nstage C patch: %s" % (r1, r2))
    print("\nRESULT designed run stage C patch vs stage C:", "identical" if not bad else "DIFFERENT %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:5]))
