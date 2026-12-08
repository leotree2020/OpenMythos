"""SANDBOX：不是证据

Reads an strace log (strace -f -e trace=openat,open,execve) of an SB3 command run from the repository root
(`sb3_data.py prepare`, `run_sb3.py --smoke`, ...) and lists every file the processes opened under the inputs
directory, the data / work directory and the repository (system and library files left out). The Python TEST guard
(sb3_data.install_test_guard) does not see the files opened by native code (pyarrow, the Rust tokenizer, git); this
check sees every open of every process.

FAIL when:
- any open, successful or not, of a path the TEST guard refuses (sb3_data.is_test_path: an E2B TEST file name, an
  MMLU test split file, anything in a TEST detail directory, the TEST result and marker files, metrix/e2b/audit/, a
  file of metrix/e2b/results/ that is not one of sb3_data.RESULTS_ALLOWED);
- a successful open under --inputs of a file that is not an SB3 input (sb3_data.nontest_input_paths, the MMLU dev
  parquet, qwen_model/config.json, qwen_model/ weights only with --weights), a directory on the way to one, or the
  download record of one (<dir>/.cache/huggingface/download/<file>.metadata, written by hf_hub_download; E2B's
  models.check_model_dir reads the one of config.json to check the frozen revision).

  python metrix/sandbox/sb3/check_trace.py TRACE --inputs DIR [--work DIR] [--weights]
"""
import argparse
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb3_data as SD                                   # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402

OPEN = re.compile(r'(?:openat|open)\((?:[^,"]*,\s*)?"([^"]+)"[^)]*\)\s*=\s*(-?\d+)')


def opens(trace):
    """[(path, ok)] of every open / openat in the log (relative paths taken from the repository root, where the SB3
    commands are run)."""
    out = []
    for line in Path(trace).read_text(encoding="utf-8", errors="replace").splitlines():
        m = OPEN.search(line)
        if m:
            p = m.group(1)
            if not os.path.isabs(p):
                p = str(SD.REPO_ROOT / p)
            out.append((os.path.normpath(p), int(m.group(2)) >= 0))
    return out


def under(p, root):
    return p == root or root in p.parents


def download_record_of(p, inputs):
    """The input file whose hf_hub_download record p is (<inputs>/<dir>/.cache/huggingface/download/<rel>.metadata ->
    <inputs>/<dir>/<rel>), else None."""
    parts = p.relative_to(inputs).parts
    if len(parts) > 4 and parts[1:4] == (".cache", "huggingface", "download") and p.name.endswith(".metadata"):
        return inputs.joinpath(parts[0], *parts[4:-1], p.name[:-len(".metadata")])
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="check_trace.py")
    ap.add_argument("trace")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work")
    ap.add_argument("--weights", action="store_true", help="the A100 run: qwen_model/ weights are inputs too")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL)
    fz = FE.load(SD.REPO_ROOT)
    inputs, repo = Path(a.inputs).resolve(), SD.REPO_ROOT
    work = Path(a.work).resolve() if a.work else None
    allowed = {Path(p).resolve() for p in SD.nontest_input_paths(fz, inputs).values()}
    allowed.add(SD.qa_source_path(inputs).resolve())
    mdir = MD.model_dir(inputs).resolve()
    allowed.add(mdir / "config.json")
    dirs = {q for p in allowed for q in p.parents if under(q, inputs)}
    seen = opens(a.trace)
    test_hits = sorted({p for p, _ in seen if SD.is_test_path(p)})
    ok_files = Counter(Path(p) for p, ok in seen if ok)
    failed = Counter(Path(p) for p, ok in seen if not ok)
    bad = []
    print("open calls in the trace: %d (%d successful)" % (len(seen), sum(1 for _, ok in seen if ok)))
    print("successful opens under --inputs (count, path):")
    for p, n in sorted(ok_files.items()):
        if under(p, inputs):
            rec = download_record_of(p, inputs)
            ok = p in allowed or p in dirs or (a.weights and under(p, mdir)) or (
                rec is not None and (rec in allowed or (a.weights and under(rec, mdir))))
            print("  %4d %s%s" % (n, p.relative_to(inputs), "" if ok else "  <- NOT AN SB3 INPUT"))
            if not ok:
                bad.append(str(p))
    print("failed opens under --inputs (count, path; files the libraries look for and do not find):")
    for p, n in sorted(failed.items()):
        if under(p, inputs):
            print("  %4d %s" % (n, p.relative_to(inputs)))
    if work is not None:
        print("successful opens under --work:")
        for p, n in sorted(ok_files.items()):
            if under(p, work):
                print("  %4d %s" % (n, p.relative_to(work)))
    print("successful opens of repository files (not .git; count, path):")
    for p, n in sorted(ok_files.items()):
        if under(p, repo) and ".git" not in p.relative_to(repo).parts and not p.is_dir():
            print("  %4d %s" % (n, p.relative_to(repo)))
    res = sorted({str(Path(p).relative_to(SD.E2B_RESULTS)) for p, _ in seen
                  if under(Path(p), SD.E2B_RESULTS) and Path(p) != SD.E2B_RESULTS})
    print("files of metrix/e2b/results/ opened or tried: %s" % (", ".join(res) or "none"))
    print("opens (successful or not) of a path the TEST guard refuses: %s" % (
        "none" if not test_hits else ", ".join(test_hits)))
    ok = not bad and not test_hits
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
