"""SANDBOX：不是证据

sb4_check_trace.py for SB6 / SB7 (read only; sb4_check_trace.py is not changed): the same check of an strace log
(strace -f -e trace=open,openat,openat2) of a command run from the repository root -- every open of every process
under the inputs directory, the work directory and the repository is listed; FAIL on any open, successful or not, of
a path the TEST guard refuses (sb4_data.is_test_path) and on a successful open under --inputs of a file that is not an
input -- with SB6's one new input added to the allowed inputs: the pinned Dolly file (sb6_data.DOLLY; its download
record and, with --fetch, the download's working files follow from it as in sb4_check_trace). A file that is not an
input is marked with sb4_check_trace's words "NOT AN SB4 / SB5 INPUT"; here they mean: not an SB4 / SB5 / SB6 input.

  python metrix/sandbox/sb6/sb6_check_trace.py TRACE --inputs DIR [--work DIR] [--weights] [--fetch]
"""
import sys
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
    CT.allowed_inputs = allowed_inputs
    return CT.main(argv)


if __name__ == "__main__":
    sys.exit(main())
