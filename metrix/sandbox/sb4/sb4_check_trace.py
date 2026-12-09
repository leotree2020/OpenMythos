"""SANDBOX：不是证据

Reads an strace log (strace -f -e trace=openat,open,execve) of an SB4 or SB5 command run from the repository root
(`sb4_data.py fetch / check`, `run_sb4.py --smoke`, `run_sb5.py --smoke`, the tests, ...) and lists every file the
processes opened under the inputs directory, the work directory and the repository (system and library files left
out). The Python TEST guard (sb4_data.install_test_guard) does not see the files opened by native code (pyarrow, the
Rust tokenizer, git); this check sees every open of every process. (SB3's check_trace.py, with SB4's new inputs.)

FAIL when:
- any open, successful or not, of a path the TEST guard refuses (sb4_data.is_test_path: an E2B TEST file name, a TEST
  split file of MMLU or GSM8K, anything in a TEST detail directory, the TEST result and marker files, metrix/e2b/audit/,
  a file of metrix/e2b/results/ that is not one of sb4_data.RESULTS_ALLOWED);
- a successful open under --inputs of a file that is not an SB4 / SB5 input: SB3's non-TEST inputs
  (sb3_data.nontest_input_paths), SB3's MMLU dev parquet, qwen_model/config.json, qwen_model/ weights only with
  --weights, the GSM8K train file, the IFEval file, the four files of the official checker, the punkt_tab zip and its
  unpacked files; a directory on the way to one of them; or the download record of one (<dir>/.cache/huggingface/
  download/<file>.metadata).
With --fetch (the trace of `sb4_data.py fetch`), the files the download itself writes are allowed too
(fetch_working_file): <input file>.tmp, and in a Hugging Face download directory the cache files .cache/huggingface/
{.gitignore, .gitignore.lock, CACHEDIR.TAG}, the .lock / .metadata of an allowed file and the hashed .incomplete /
tmp_ files of the download in progress.

  python metrix/sandbox/sb4/sb4_check_trace.py TRACE --inputs DIR [--work DIR] [--weights] [--fetch]
"""
import argparse
import os
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb4_data as SD                                   # noqa: E402  (puts sb3 and metrix/e2b/src on sys.path)
import sb3_data as SD3                                  # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402

OPEN = re.compile(r'(?:openat|open)\((?:[^,"]*,\s*)?"([^"]+)"[^)]*\)\s*=\s*(-?\d+)')


def opens(trace):
    """[(path, ok)] of every open / openat in the log (relative paths from the repository root)."""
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
    parts = p.relative_to(inputs).parts
    if len(parts) > 4 and parts[1:4] == (".cache", "huggingface", "download") and p.name.endswith(".metadata"):
        return inputs.joinpath(parts[0], *parts[4:-1], p.name[:-len(".metadata")])
    return None


def fetch_working_file(p, inputs, allowed):
    """--fetch: True for a file the download writes on the way to an allowed input (module docstring)."""
    if p.suffix == ".tmp" and p.with_suffix("") in allowed:
        return True
    parts = p.relative_to(inputs).parts
    if len(parts) < 4 or parts[1:3] != (".cache", "huggingface"):
        return False
    if len(parts) == 4:
        return parts[3] in (".gitignore", ".gitignore.lock", "CACHEDIR.TAG")
    if parts[3] != "download":
        return False
    if p.name.endswith((".lock", ".metadata")):
        return inputs.joinpath(parts[0], *parts[4:-1], p.name.rsplit(".", 1)[0]) in allowed
    return p.name.endswith(".incomplete") or p.name.startswith("tmp_")


def allowed_inputs(fz, inputs):
    """Every file SB4 / SB5 may open under --inputs (module docstring), resolved."""
    allowed = {Path(p).resolve() for p in SD3.nontest_input_paths(fz, inputs).values()}
    allowed.add(SD3.qa_source_path(inputs).resolve())
    allowed.add((MD.model_dir(inputs) / "config.json").resolve())
    allowed |= {SD.gsm8k_path(inputs).resolve(), SD.ifeval_path(inputs).resolve(), SD.punkt_zip_path(inputs).resolve()}
    pkg = SD.checker_dir(inputs) / SD.CHECKER["package"]
    allowed |= {(pkg / n).resolve() for n in SD.CHECKER["files"]}
    tree = SD.nltk_dir(inputs) / "tokenizers" / "punkt_tab"
    if tree.is_dir():
        allowed |= {p.resolve() for p in tree.rglob("*")}
    return allowed


def main(argv=None):
    ap = argparse.ArgumentParser(prog="sb4_check_trace.py")
    ap.add_argument("trace")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work")
    ap.add_argument("--weights", action="store_true", help="the A100 run: qwen_model/ weights are inputs too")
    ap.add_argument("--fetch", action="store_true", help="the trace of sb4_data.py fetch: download working files")
    a = ap.parse_args(argv)
    print(SD.SANDBOX_LABEL)
    fz = FE.load(SD.REPO_ROOT)
    inputs, repo = Path(a.inputs).resolve(), SD.REPO_ROOT
    work = Path(a.work).resolve() if a.work else None
    allowed = allowed_inputs(fz, inputs)
    mdir = MD.model_dir(inputs).resolve()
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
            work_file = not ok and a.fetch and fetch_working_file(p, inputs, allowed)
            print("  %4d %s%s" % (n, p.relative_to(inputs), "  (download working file)" if work_file else
                                  "" if ok else "  <- NOT AN SB4 / SB5 INPUT"))
            ok = ok or work_file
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
