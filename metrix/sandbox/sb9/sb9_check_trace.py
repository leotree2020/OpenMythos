"""SANDBOX：不是证据

sb4_check_trace.py for SB9 / SB10 / SB11 (read only; sb4_check_trace.py is not changed): the same check of an strace
log (strace -f -e trace=open,openat,openat2) of a command run from the repository root -- every open under the inputs
directory, the work directory and the repository is listed; FAIL on any open, successful or not, of a path the TEST
guard refuses (sb4_data.is_test_path) and on a successful open under --inputs of a file that is not an input -- with
the one E2B record the SB11 summary adds to the guard's allowed records (grow_run.allow_rag_record: E2B's RAG DEV
record metrix/e2b/results/rag_dev_record.json, the RAG row of part E5). Every TEST file name stays refused.
--prev-work DIR (SB11's traces): after sb4_check_trace's report, the successful opens under SB10's work directory are
listed too (SB11 reads SB10's table files there); it changes nothing in the check or its RESULT.

  python metrix/sandbox/sb9/sb9_check_trace.py TRACE --inputs DIR [--work DIR] [--prev-work DIR]
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB4 = HERE.parent / "sb4"
for _p in (HERE, SB4):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb4_data as SD                                   # noqa: E402
import sb4_check_trace as CT                            # noqa: E402

RAG_RECORD = "rag_dev_record.json"                      # grow_run.RAG_RECORD


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("trace")
    ap.add_argument("--prev-work")
    known, rest = ap.parse_known_args(sys.argv[1:] if argv is None else argv)
    SD.RESULTS_ALLOWED = frozenset(SD.RESULTS_ALLOWED | {RAG_RECORD})
    code = CT.main([known.trace] + rest)
    if known.prev_work:
        w = Path(known.prev_work).resolve()
        print("successful opens under --prev-work (SB10's work directory; count, path):")
        for p, n in sorted(Counter(Path(q) for q, ok in CT.opens(known.trace) if ok).items()):
            if CT.under(p, w):
                print("  %4d %s" % (n, p.relative_to(w)))
    return code


if __name__ == "__main__":
    sys.exit(main())
