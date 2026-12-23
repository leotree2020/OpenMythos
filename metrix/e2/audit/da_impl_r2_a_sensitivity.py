"""data-auditor, METRIX-E2 implementation, work commit 1, round 2, item A (sensitivity): do my round-2 drill checks
detect the round-1 defects?

The round-2 checks of da_impl_r2_a_drills.py (my own script) are run, unchanged, on the round-1 drill bundles, i.e. the
blobs metrix/e2/reports/impl/drills/<name>.bundle of the round-1 staged tree 9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4
(read with `git cat-file blob` into the scratch directory; nothing is written into the repository), with the round-1
drill work directories (scratchpad/drills_work/<name>/data) for facts.jsonl. Expected: mismatches in exactly the items
the round-1 fixes changed -- the experiment records' "Statistical plan" (v1b constants), the run cost (F-cons stage-3
rows counted as replay, no stage3_sentences) and the cost summaries built from it, the RAG summaries without
"missing" -- and nothing else. The per-drill JSON of this run goes to the scratch directory, not to metrix/e2/audit/.

My own code only; no Executor code imported, called or copied. CPU only, standard library, no weights, no TEST.
Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_a_sensitivity.py
"""
import collections
import os
import re
import socket
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_impl_r2_lib as L  # noqa: E402
import da_impl_r2_a_drills as A  # noqa: E402

R1_TREE = "9237bfba7cc21ce11f3f073cb5ac4d9baeeac0d4"
OUT = L.WORK + "/sensitivity_r1"


def category(item):
    if "Statistical plan" in item:
        return "Statistical plan"
    if "cost" in item:
        return "cost"
    if "missing" in item or "rag" in item.lower():
        return "RAG summary missing"
    return "other"


def main():
    print("data-auditor impl r2 item A sensitivity; host", socket.gethostname())
    os.makedirs(OUT + "/bundles", exist_ok=True)
    os.makedirs(OUT + "/json", exist_ok=True)
    for n in A.DRILLS:
        blob = subprocess.run(["git", "-C", L.REPO, "cat-file", "blob",
                               "%s:metrix/e2/reports/impl/drills/%s.bundle" % (R1_TREE, n)],
                              capture_output=True, check=True).stdout
        with open(os.path.join(OUT, "bundles", n + ".bundle"), "wb") as f:
            f.write(blob)
        print("  round-1 bundle %s: %d bytes, sha256 %s" % (n, len(blob), L.sha_bytes(blob)))
    A.BUNDLES = OUT + "/bundles"
    A.CLONES = OUT + "/clones"
    A.AUDIT = OUT + "/json"
    A.DRILL_WORK = "/tmp/claude-0/s/126974184287/scratchpad/drills_work"
    os.makedirs(A.CLONES, exist_ok=True)
    total = {}
    for n in A.DRILLS:
        res = A.Drill(n).run()
        cats = collections.Counter(category(m["group"] + " | " + m["item"]) for m in res["mismatch_list"])
        total[n] = (res, cats)
    print("\n" + "=" * 110)
    print("SENSITIVITY (round-2 checks on the round-1 bundles of tree %s)" % R1_TREE)
    ok = True
    for n in A.DRILLS:
        res, cats = total[n]
        print("  %-14s result %-16s compared %5d mismatches %3d missing %d clone_head %s; by category %s" % (
            n, res["result"], res["compared"], res["mismatches"], res["missing"], res["clone_head"], dict(cats)))
        ok = ok and res["mismatches"] > 0 and cats.get("other", 0) == 0 and cats.get("Statistical plan", 0) > 0 \
            and cats.get("cost", 0) > 0
    print("SENSITIVITY RESULT:", "the round-2 checks flag the round-1 defects (Statistical plan, cost) and nothing "
          "else" if ok else "UNEXPECTED")


if __name__ == "__main__":
    main()
