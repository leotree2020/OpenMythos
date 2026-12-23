"""SANDBOX：不是证据

Reads an strace log (strace -f -e trace=openat) of `sb2_data.py prepare` and lists every file it opened under the
inputs directory, the data directory and the repository (system and library files left out). PASS when every opened
input file is one of SB2's non-TEST inputs (sb2_data.nontest_input_paths; their parent directories allowed) and every
metrix_e2 module it loaded is one of ALLOWED_MODULES (the data-generation modules); FAIL otherwise.

  python metrix/sandbox/sb2/check_trace.py TRACE --inputs DIR --data DIR
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb2_data as SD                                   # noqa: E402
from metrix_e2 import frozen_e2 as FE                   # noqa: E402

ALLOWED_MODULES = {"__init__", "_cli", "contract", "contract_e2", "damage_data", "damage_e2", "data", "errors", "frozen",
                   "frozen_e2", "interpretations", "interpretations_v1b", "leakage", "names"}
OPEN = re.compile(r'openat\([^"]*"([^"]+)"[^)]*\)\s*=\s*(-?\d+)')


def opened(trace):
    out = Counter()
    for line in Path(trace).read_text(encoding="utf-8", errors="replace").splitlines():
        m = OPEN.search(line)
        if m and int(m.group(2)) >= 0:
            out[m.group(1)] += 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="check_trace.py")
    ap.add_argument("trace")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--data", required=True)
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL)
    fz = FE.load(SD.REPO_ROOT)
    inputs, data, repo = Path(a.inputs).resolve(), Path(a.data).resolve(), SD.REPO_ROOT
    allowed = {Path(p).resolve() for p in SD.nontest_input_paths(fz, inputs).values()}
    parents = {q for p in allowed for q in p.parents if inputs in q.parents or q == inputs}
    files = opened(a.trace)
    bad = []
    print("opened files under --inputs (count, path):")
    for p, n in sorted(files.items()):
        rp = Path(p).resolve()
        if rp == inputs or inputs in rp.parents:
            ok = rp in allowed or rp in parents
            print("  %3d %s %s" % (n, rp.relative_to(inputs), "" if ok else "  <- NOT A NON-TEST INPUT"))
            if not ok:
                bad.append(p)
    print("opened files under --data:")
    for p, n in sorted(files.items()):
        rp = Path(p).resolve()
        if data in rp.parents:
            print("  %3d %s" % (n, rp.relative_to(data)))
    print("opened repository files (not .git):")
    mods = set()
    for p, n in sorted(files.items()):
        rp = Path(p).resolve()
        if repo in rp.parents and ".git" not in rp.relative_to(repo).parts:
            print("  %3d %s" % (n, rp.relative_to(repo)))
            if "metrix_e2" in rp.parts and rp.name.split(".")[-1] not in ("metrix_e2", "__pycache__"):
                mods.add(rp.name.split(".")[0])
    extra = sorted(m for m in mods if m and m not in ALLOWED_MODULES)
    print("metrix_e2 modules loaded: %s" % ", ".join(sorted(m for m in mods if m)))
    if extra:
        print("modules outside ALLOWED_MODULES: %s" % ", ".join(extra))
    ok = not bad and not extra
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
