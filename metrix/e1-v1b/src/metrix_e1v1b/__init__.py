"""METRIX E1-V1B implementation package (v1b protocol metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md, freeze commit recorded in
metrix/e1-v1b/PROTOCOL_FROZEN; the v1 clauses it keeps are read from metrix/e1-v1/METRIX_E1V1_PROTOCOL.md at the v1
freeze commit).

Implementation Task Order V1.0 (E1-V1B) (metrix/e1-v1b/tasks/E1V1B_IMPLEMENTATION_TASK_ORDER_V1.md), section 1. Every
module names the protocol sections it implements in its docstring. Values of the protocol (thresholds, tolerances,
check schedule, seeds, hashes, templates) are read from the frozen files through metrix_e1v1b.frozen and
metrix_e1v1b.contract, not written into the code. Every module was copied from metrix/e1-v1/src/metrix_e1v1/ at commit
a8de7a438cdf2cbb0b205ee0fd64071091967ed2; metrix/e1-v1b/SUBMISSION_NOTE.md gives for each file its source path,
source sha256 and whether it was copied unchanged or rewritten.
"""
