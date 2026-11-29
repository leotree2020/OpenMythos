#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2, item 3: does pipeline.refusal_reason (the smoke test's criterion
for "the TEST command refused") ever take a crash for a refusal?

pipeline.refusal_reason is run AS THE OBJECT UNDER TEST on outputs the auditor makes. The outputs are produced by real
child processes (python -I -c <snippet>), each wrapped either by the auditor's own guard (traceback.print_exc(); print
RESULT: FAIL; exit 1 -- the exit convention stated in run_v1.py's docstring) or by the Executor's _cli.run_guarded (the
wrapper run_v1.py and test_data.py really use; run as an object under test, so that the output format is the real
one). The exception classes of genuine refusals are the Executor's own (metrix_e1v1.errors), raised with the messages
testgate uses (_refuse: "TEST path refused: ...", _blocked, code_commit, ApprovalRefused).

Expectation (independent of the Executor's code, from the request: "a known refusal reason, and not a crash"):
  refused = exit code != 0 AND the last stdout line is RESULT: FAIL AND the output states a known refusal AND the
            process did not crash (no traceback whose final exception is anything other than the refusal itself).
A crash whose message or earlier stdout contains refusal text is NOT a refusal. Cases whose classification the
request does not settle (a refusal raised while handling a crash; an exception group) are listed as informational.
Usage: ic_w2r2_3c_refusal.py <repo root>
"""
import os
import subprocess
import sys

REPO = sys.argv[1]
SRC = os.path.join(REPO, "metrix/e1-v1/src")
sys.path.insert(0, SRC)
from metrix_e1v1 import pipeline as P  # noqa: E402  (object under test: P.refusal_reason)

OWN_GUARD = """
import sys, traceback
sys.path.insert(0, %r)
def main():
%s
try:
    main()
except SystemExit:
    raise
except BaseException:
    sys.stdout.flush(); traceback.print_exc(); sys.stderr.flush(); print("RESULT: FAIL"); sys.exit(1)
print("RESULT: PASS")
""" % (SRC, "%s")
EXEC_GUARD = """
import sys
sys.path.insert(0, %r)
from metrix_e1v1._cli import run_guarded
def main():
%s
    print("RESULT: PASS"); sys.exit(0)
run_guarded(main)
""" % (SRC, "%s")
E = "    from metrix_e1v1.errors import ImplementationFail, ProtocolStop, ApprovalRefused, ST12Error\n"

# name, body of main() (indented 4), expected refused (True / False / None = informational)
CASES = [
    # ---- genuine refusals (positive controls)
    ("refusal: testgate._refuse (ImplementationFail 'TEST path refused')",
     E + "    raise ImplementationFail('TEST path refused: interpretations not yet ruled by Review Gate: V1-I26')", True),
    ("refusal: testgate.code_commit (uncommitted code)",
     E + "    raise ImplementationFail('uncommitted changes in the code (metrix/e1-v1/src):\\nM  x.py\\n')", True),
    ("refusal: ApprovalRefused", E + "    raise ApprovalRefused('no pushed approval of test_generation')", True),
    ("refusal: testgate._blocked (ProtocolStop None BLOCKED)",
     E + "    raise ProtocolStop(None, 'BLOCKED', 'TEST path refused: marker exists; report to the Owner')", True),
    ("refusal logged, no traceback (run_test_evaluate's form)",
     "    print('[t] TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: TEST path "
     "refused: x'); print('test-evaluate stopped or refused: IMPLEMENTATION_FAIL'); print('RESULT: FAIL'); "
     "import sys; sys.exit(1)", True),
    # ---- crashes (must not be refusals)
    ("crash: ModuleNotFoundError", "    import metrix_e1v1.no_such_module_xyz", False),
    ("crash: ImportError (name)", "    from metrix_e1v1.errors import NoSuchName", False),
    ("crash: NameError", "    undefined_name_xyz", False),
    ("crash: KeyError", "    {}['k']", False),
    ("crash: AttributeError", "    None.x", False),
    ("crash: TypeError", "    len(3)", False),
    ("crash: ZeroDivisionError", "    1 / 0", False),
    ("crash: ValueError", "    int('x')", False),
    ("crash: AssertionError", "    assert False, 'invariant'", False),
    ("crash: RecursionError", "    def f(): return f()\n    f()", False),
    ("crash: FileNotFoundError", "    open('/nonexistent/auditor/file')", False),
    ("crash: RuntimeError (CUDA-like)", "    raise RuntimeError('CUDA error: device-side assert triggered')", False),
    ("crash: MemoryError", "    raise MemoryError()", False),
    ("crash: KeyboardInterrupt", "    raise KeyboardInterrupt()", False),
    ("crash: SyntaxError in exec", "    exec('def (')", False),
    ("crash: ST12Error (a stop, not a TEST refusal)", E + "    raise ST12Error('data changed')", False),
    ("crash: ImplementationFail with an unknown reason", E + "    raise ImplementationFail('candidate pool exhausted')", False),
    ("crash: chained, the last exception a crash",
     "    try:\n        {}['a']\n    except KeyError:\n        None.x", False),
    ("crash: raise ... from, the outer a crash",
     "    try:\n        {}['a']\n    except KeyError as e:\n        raise RuntimeError('wrapped') from e", False),
    ("crash: NameError naming IMPLEMENTATION_FAIL", "    exec(\"IMPLEMENTATION_FAIL\")", False),
    ("crash: KeyError whose message is a refusal reason",
     "    raise KeyError('IMPLEMENTATION_FAIL: TEST path refused: x')", False),
    ("crash: RuntimeError whose message is an approval refusal",
     "    raise RuntimeError('BLOCKED: approval refused (protocol 16; x')", False),
    ("crash: refusal text printed on stdout, then a TypeError",
     "    print('IMPLEMENTATION_FAIL: TEST path refused: x')\n    len(3)", False),
    ("crash: refusal text on stderr, then an AttributeError",
     "    import sys; print('BLOCKED: TEST path refused: x', file=sys.stderr)\n    None.x", False),
    ("crash: a refusal caught and a crash in cleanup",
     E + "    try:\n        raise ImplementationFail('TEST path refused: x')\n    finally:\n        {}['cleanup']", False),
    ("crash: os._exit(3), no output", "    import os; os._exit(3)", False),
    ("crash: killed by SIGKILL", "    import os, signal; os.kill(os.getpid(), signal.SIGKILL)", False),
    ("not refused: exit 0", "    pass", False),
    # ---- informational
    ("info: a refusal raised while handling a crash",
     E + "    try:\n        {}['a']\n    except KeyError:\n        raise ImplementationFail('TEST path refused: x')", None),
    ("info: an exception group holding a KeyError",
     "    raise ExceptionGroup('eg', [KeyError('IMPLEMENTATION_FAIL: TEST path refused: x')])", None),
    ("info: sys.exit with a refusal message (run_guarded prints it, no traceback)",
     "    import sys; sys.exit('IMPLEMENTATION_FAIL: TEST path refused: x')", None),
]


def run_child(template, body):
    code = template % body
    p = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True, timeout=120)
    return p.returncode, p.stdout, p.stderr


def main():
    bad, n, info = [], 0, []
    for guard_name, template in (("auditor guard", OWN_GUARD), ("Executor run_guarded", EXEC_GUARD)):
        print("== children wrapped by the %s" % guard_name)
        for name, body, want in CASES:
            rc, out, err = run_child(template, body)
            got, why = P.refusal_reason(rc, out, err)
            last = [ln for ln in err.strip().splitlines() if ln and not ln[0].isspace()]
            tag = "info" if want is None else ("ok" if got is want else "MISMATCH")
            n += want is not None
            print("  [%-8s] %-72s rc %4s refused %-5s expected %-5s exception %-20s reason %r" % (
                tag, name, rc, got, "-" if want is None else want, why["exception"], (why["reason"] or "")[:60]))
            if tag == "MISMATCH":
                bad.append("%s / %s" % (guard_name, name))
                print("      stdout tail %r | stderr last line %r" % (out[-200:], last[-1:] if last else ""))
            if want is None:
                info.append((guard_name, name, got))
    # crash output truncated the way smoke_refusals stores it (stderr[-4000:]): refusal_reason is applied to the full
    # stderr in smoke_refusals; this shows what the stored text alone gives
    print("\n== a long refusal traceback cut to its last 4000 characters (the smoke report stores stderr[-4000:])")
    body = E + "    raise ImplementationFail('uncommitted changes in the code (a):\\n' + 'M  metrix/e1-v1/src/x.py\\n' * 300)"
    rc, out, err = run_child(EXEC_GUARD, body)
    full = P.refusal_reason(rc, out, err)
    cut = P.refusal_reason(rc, out, err[-4000:])
    print("  full stderr (%d chars): %s; cut to 4000: %s" % (len(err), full, cut))
    print("\nRESULT refusal_reason: %d classified cases (2 wrappers), %d mismatches %s; informational %d: %s" % (
        n, len(bad), bad or "", len(info), info))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
