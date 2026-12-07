"""METRIX E2B implementation package (E2B protocol metrix/e2b/METRIX_E2B_PROTOCOL.md, freeze commit recorded in
metrix/e2b/PROTOCOL_FROZEN; the METRIX-E2, v1b and v1 clauses it keeps are read from those protocols at their freeze
commits).

The Owner's implementation task, part C (metrix/e2b/approvals/01_implementation_task_order.md;
metrix/e2b/tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md as amended by E2B_STOP1_RULING_OWNER_MESSAGE.md). Every module names
the protocol sections it implements in its docstring (a module unchanged from METRIX-E2 names E2's sections, which
E2B keeps unless its protocol says otherwise). Values of the protocol (thresholds, check schedule, step limits, seeds,
hashes, templates) are read from the frozen files through metrix_e2b.frozen_e2 and metrix_e2b.contract_e2, not written
into the code. Modules copied from metrix/e2/src/metrix_e2/ at commit 45a0c52 (METRIX-E2's own copies from
metrix/e1-v1b/src/metrix_e1v1b/ at commit b76a77d); metrix/e2b/SUBMISSION_NOTE.md gives for each file its source path,
source sha256 and whether it was copied unchanged, rewritten or new.
"""
