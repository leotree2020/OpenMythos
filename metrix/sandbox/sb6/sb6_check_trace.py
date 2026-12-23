"""SANDBOX：不是证据

sb4_check_trace.py for SB6 / SB7 (read only; sb4_check_trace.py is not changed): the same check of an strace log
(strace -f -e trace=open,openat,openat2) of a command run from the repository root -- every open of every process
under the inputs directory, the work directory and the repository is listed; FAIL on any open, successful or not, of
a path the TEST guard refuses (sb4_data.is_test_path) and on a successful open under --inputs of a file that is not an
input -- with SB6's one new input added to the allowed inputs: the pinned Dolly file (sb6_data.DOLLY; its download
record and, with --fetch, the download's working files follow from it as in sb4_check_trace). A file that is not an
input is marked with sb4_check_trace's words "NOT AN SB4 / SB5 INPUT"; here they mean: not an SB4 / SB5 / SB6 input.
--sb6-work DIR (SB7's traces): after sb4_check_trace's report, the successful opens under SB6's work directory are
listed too (SB7 reads SB6's materials file and stage-1 model files there; OWNER_MESSAGE_PATCH.md items 2, 3); it
changes nothing in the check or its RESULT.

  python metrix/sandbox/sb6/sb6_check_trace.py TRACE --inputs DIR [--work DIR] [--sb6-work DIR] [--weights] [--fetch]
"""
import argparse
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb6_data as SDD                                  # noqa: E402  (puts sb4 on sys.path)
import sb4_check_trace as CT                            # noqa: E402

SB4_ALLOWED_INPUTS = CT.allowed_inputs


def allowed_inputs(fz, inputs):
    """SB4 / SB5's allowed inputs and the Dolly file, resolved."""
    return SB4_ALLOWED_INPUTS(fz, inputs) | {SDD.dolly_path(inputs).resolve()}


def main(argv=None):
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("trace")
    ap.add_argument("--sb6-work")
    known, rest = ap.parse_known_args(sys.argv[1:] if argv is None else argv)
    CT.allowed_inputs = allowed_inputs
    code = CT.main([known.trace] + rest)
    if known.sb6_work:
        w = Path(known.sb6_work).resolve()
        print("successful opens under --sb6-work (SB6's work directory; count, path):")
        for p, n in sorted(Counter(Path(q) for q, ok in CT.opens(known.trace) if ok).items()):
            if CT.under(p, w):
                print("  %4d %s" % (n, p.relative_to(w)))
    return code


if __name__ == "__main__":
    sys.exit(main())
