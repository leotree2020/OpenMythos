"""SANDBOX：不是证据

sb6_check_trace.py for SB17 (read only; sb4_check_trace.py and sb6_check_trace.py are not changed): the same check of
an strace log (strace -f -e trace=open,openat,openat2) of a command run from the repository root -- FAIL on any open,
successful or not, of a path the TEST guard refuses (sb4_data.is_test_path) and on a successful open under --inputs of
a file that is not an input (SB4 / SB5's inputs and the Dolly file, as sb6_check_trace) -- with the one E2B record
the SB17 summary adds to the guard's allowed records (sb17_analysis.allow_rag_record, as sb9_check_trace for SB11):
E2B's RAG DEV record metrix/e2b/results/rag_dev_record.json, the RAG row of the side-by-side table. Every TEST file
name stays refused.

  python metrix/sandbox/sb17/sb17_check_trace.py TRACE --inputs DIR [--work DIR]
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB6 = HERE.parent / "sb6"
if str(SB6) not in sys.path:
    sys.path.insert(0, str(SB6))

import sb6_check_trace as CT6                           # noqa: E402  (puts sb4 on sys.path)
import sb4_data as SD                                   # noqa: E402

RAG_RECORD = "rag_dev_record.json"                      # sb17_analysis.allow_rag_record


def main(argv=None):
    SD.RESULTS_ALLOWED = frozenset(SD.RESULTS_ALLOWED | {RAG_RECORD})
    return CT6.main(argv)


if __name__ == "__main__":
    sys.exit(main())
