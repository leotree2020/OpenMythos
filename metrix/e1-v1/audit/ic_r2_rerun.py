# ic_r2_rerun (item 4): re-runs one of the auditor's own round-1 scripts (ic_1_interp_gate_m, ic_2_ib24, ic_3_ib47,
# ic_5_termination; unchanged files) on the round-2 review tree: ic_r2_lib switches ic_lib.TREE to
# 45330bd7eef11fe1fa53be230bef0a4714d968c8 and the scratch directory to ic_r2_audit before the script imports ic_lib,
# so its blobs, its throw-away base repository (the review tree as a commit, checked by `git write-tree`) and its
# boxes are those of round 2. The expectations are the round-1 ones (computed by the auditor's code), unchanged.
# Usage: python ic_r2_rerun.py ic_2_ib24.py
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ic_r2_lib as R2  # noqa: E402

name = sys.argv[1]
assert name in ("ic_1_interp_gate_m.py", "ic_2_ib24.py", "ic_3_ib47.py", "ic_5_termination.py"), name
R2.L.out("ic_r2_rerun: %s with ic_lib.TREE = %s, ic_lib.TMP = %s" % (name, R2.L.TREE, R2.L.TMP))
sys.argv = [os.path.join(HERE, name)]
runpy.run_path(os.path.join(HERE, name), run_name="__main__")
