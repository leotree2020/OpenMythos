# ic_4 helper: run `python -m metrix_e1v1.test_data <args>` (the object under test) under a Python audit hook that
# appends the path of every file the process opens, and every directory it lists, to $IC_OPEN_LOG (paths only; no
# file content is read by the hook). Written by the data-auditor; used by ic_4_testpaths.py.
import os
import runpy
import sys

_log = open(os.environ["IC_OPEN_LOG"], "w", encoding="utf-8")


def _hook(event, args):
    if event == "open" and args and not isinstance(args[0], int):
        _log.write("open\t%s\n" % os.fsdecode(args[0]))
        _log.flush()
    elif event in ("os.listdir", "os.scandir") and args and args[0] is not None and not isinstance(args[0], int):
        _log.write("list\t%s\n" % os.fsdecode(args[0]))
        _log.flush()


sys.addaudithook(_hook)
sys.argv = ["metrix_e1v1.test_data"] + sys.argv[1:]
runpy.run_module("metrix_e1v1.test_data", run_name="__main__", alter_sys=True)
