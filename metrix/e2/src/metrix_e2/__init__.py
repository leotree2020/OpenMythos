"""METRIX E2 implementation package (E2 protocol metrix/e2/METRIX_E2_PROTOCOL.md, freeze commit recorded in
metrix/e2/PROTOCOL_FROZEN; the v1b and v1 clauses it keeps are read from the v1b and v1 protocols at their freeze
commits).

The Owner's implementation task, part C (metrix/e2/approvals/01_implementation_task_order.md;
metrix/e2/tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md and E2_STOP1_RULING_OWNER_MESSAGE.md). Every module names the
protocol sections it implements in its docstring. Values of the protocol (thresholds, tolerances, check schedule,
seeds, hashes, templates) are read from the frozen files through metrix_e2.frozen_e2 and metrix_e2.contract_e2, not
written into the code. Modules copied from metrix/e1-v1b/src/metrix_e1v1b/ at commit
b76a77d; metrix/e2/SUBMISSION_NOTE.md gives for each file its source path, source sha256 and whether it was copied
unchanged, rewritten or new.
"""
