#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 1, item 3: TEST isolation of the smoke test.

Nothing of the Executor's code is imported or called. Checks:
 (a) static (ast) check of src/metrix_e1v1/synthetic.py: every call in the module and, one level down, in the functions
     its TEST stage calls (testgate.check_checkout, test_models, auditor_counts_record; record.pushed_record;
     test_data.test_per_fact; pipeline.write_test_detail, test_result_content): no call of a TEST builder
     (build_test_qa, build_d1_test, build_d2_test, run_test_part), of D.fill (instantiating question text), of
     open / parquet readers on a TEST source, no reference to eval_sets / the MMLU test parquet;
 (b) the refusals recorded by the smoke report (clone copy) and the smoke log;
 (c) --work: names only (os.walk, no file is opened): no test_qa.jsonl / general_test.jsonl / d2_test.jsonl;
 (d) the repository's results/: git status (with ignored files) and git ls-files, names only;
 (e) the committed TEST-stage files of the clone carry no question / window / item text or token ids (V1-I30).
Usage: ic_w2_3_testiso.py <repo root> <clone root> <work dir>
"""
import ast
import json
import os
import re
import subprocess
import sys

TEST_NAMES = {"test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"}
FORBIDDEN_CALLS = {"build_test_qa", "build_d1_test", "build_d2_test", "run_test_part", "fill", "read_parquet",
                   "read_table", "ParquetFile", "parquet_rows", "iter_batches"}
SUSPECT_STRINGS = re.compile(r"eval_sets|test-00000-of-00001|all/test|mmlu.*test|general_test\.jsonl|d2_test\.jsonl|test_qa\.jsonl")


def calls_in(node):
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Name):
                out.append(f.id)
            elif isinstance(f, ast.Attribute):
                base = f.value.id if isinstance(f.value, ast.Name) else "?"
                out.append("%s.%s" % (base, f.attr))
    return out


def strings_in(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def funcs(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    return tree, {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def main(repo, clone, work):
    bad = []
    src = os.path.join(repo, "metrix/e1-v1/src/metrix_e1v1")
    print("(a) static check of synthetic.py and the functions its TEST stage calls")
    tree, fs = funcs(os.path.join(src, "synthetic.py"))
    allc = calls_in(tree)
    hits = sorted({c for c in allc if c.split(".")[-1] in FORBIDDEN_CALLS or c in ("open", "Path.open")})
    print("  synthetic.py: %d calls; forbidden or file-opening calls: %s" % (len(allc), hits or "none"))
    bad += ["synthetic.py calls %s" % hits] if hits else []
    for name in ("test_stage", "designed_run", "synthetic_evaluation", "_test_questions"):
        c = calls_in(fs[name])
        print("  synthetic.%s calls: %s" % (name, ", ".join(sorted(set(c)))))
        sus = [s for s in strings_in(fs[name]) if SUSPECT_STRINGS.search(s)]
        print("    string constants naming TEST files or sources: %s" % (sus or "none"))
    # the strings of test_stage name the three TEST files only as keys of the synthetic unit lists: show the context
    ts_src = ast.get_source_segment(open(os.path.join(src, "synthetic.py"), encoding="utf-8").read(), fs["test_stage"])
    for ln in ts_src.splitlines():
        if any(n in ln for n in TEST_NAMES):
            print("    | " + ln.strip())
    imports = sorted({"%s%s" % ("." * (n.level or 0), n.module or "") + ":" + ",".join(a.name for a in n.names)
                      for n in ast.walk(tree) if isinstance(n, (ast.ImportFrom,))})
    print("  synthetic.py from-imports:", imports)
    lazy = [n for n in ast.walk(fs["test_stage"]) if isinstance(n, ast.ImportFrom)]
    print("  test_stage lazy imports:", [("." * n.level) + (n.module or "") + ":" + ",".join(a.name for a in n.names) for n in lazy])
    one_down = {"testgate.py": ("check_checkout", "test_models", "auditor_counts_record"), "record.py": ("pushed_record",),
                "test_data.py": ("test_per_fact",), "pipeline.py": ("write_test_detail", "test_result_content")}
    for fn, names in one_down.items():
        _, fns = funcs(os.path.join(src, fn))
        for nm in names:
            if nm not in fns:
                print("  %s.%s: NOT FOUND" % (fn, nm))
                bad.append("%s.%s not found" % (fn, nm))
                continue
            c = calls_in(fns[nm])
            h = sorted({x for x in c if x.split(".")[-1] in FORBIDDEN_CALLS or x == "open"})
            sus = [s for s in strings_in(fns[nm]) if SUSPECT_STRINGS.search(s)]
            fileish = sorted({x for x in c if re.search(r"read|open|load|parquet|listdir|glob|walk", x, re.I)})
            print("  %s.%s: forbidden calls %s; file-ish calls %s; TEST-source strings %s" % (
                fn, nm, h or "none", fileish or "none", sus or "none"))
            bad += ["%s.%s calls %s" % (fn, nm, h)] if h else []

    print("\n(b) refusals recorded by the smoke run")
    rep = json.load(open(os.path.join(clone, "metrix/e1-v1/smoke/smoke_report.json"), encoding="utf-8"))
    rf = rep["refusals"]
    for k, v in rf.items():
        if isinstance(v, dict):
            print("  %s: refused=%s returncode=%s out_exists=%s results_status_before=%r after=%r" % (
                k, v.get("refused"), v.get("returncode"), v.get("out_exists"), v.get("results_status_before"),
                v.get("results_status_after")))
            print("     reason/stdout: %s" % (v.get("reason") or v.get("stdout", "")).strip().splitlines()[0][:220])
            if v.get("stderr"):
                print("     stderr (last line): %s" % v["stderr"].strip().splitlines()[-1][:220] if "ImplementationFail" not in v["stderr"]
                      else "     stderr: %s" % [ln for ln in v["stderr"].splitlines() if "ImplementationFail:" in ln][0].strip()[:220])
            if v.get("refused") is not True or v.get("returncode", 1) == 0 or v.get("out_exists") or \
                    v.get("results_status_before", "") or v.get("results_status_after", ""):
                bad.append("refusal %s" % k)
        else:
            print("  %s: %r" % (k, v))
            if k == "test_files_under_work" and v:
                bad.append("test files under work: %r" % v)
    log = open(os.path.join(repo, "metrix/e1-v1/reports/impl/c/t6_smoke.txt"), encoding="utf-8").read()
    for pat in ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"):
        lines = [ln for ln in log.splitlines() if pat in ln]
        print("  smoke log lines naming %s: %d" % (pat, len(lines)))
        for ln in lines:
            print("     | " + ln[:240])
    m = re.search(r"-name\\ d2_test\.jsonl\\ \\\|\\ wc\\ -l\n(\d+)\n", log)
    print("  smoke log: find over --work for the 3 TEST file names -> %s" % (m.group(1) if m else "not found"))
    st = re.findall(r"\$ git status --porcelain --untracked-files=all -- metrix/e1-v1/results\n(.*?)exit=0", log, re.S)
    print("  smoke log: git status of metrix/e1-v1/results before / after the smoke: %r" % st)
    if not m or m.group(1) != "0" or len(st) != 2 or any(x.strip() for x in st):
        bad.append("smoke log evidence")
    print("  smoke log: lines mentioning 'TEST' with 'generat': %s" % (
        [ln[:160] for ln in log.splitlines() if "TEST" in ln and "generat" in ln.lower()] or "none"))

    print("\n(c) --work (names only):", work)
    found, nfiles = [], 0
    for dp, dn, fn in os.walk(work):
        for f in fn:
            nfiles += 1
            if f in TEST_NAMES:
                found.append(os.path.join(dp, f))
    print("  files under --work: %d; named like a TEST file: %s" % (nfiles, found or "none"))
    bad += ["TEST-named files under work: %s" % found] if found else []
    dd = os.path.join(work, "data")
    if os.path.isdir(dd):
        print("  --work/data file names:", sorted(os.listdir(dd)))
    found2 = [os.path.join(dp, f) for dp, dn, fn in os.walk(clone) for f in fn if f in TEST_NAMES]
    print("  files named like a TEST file in the drill clone: %s" % (found2 or "none"))
    bad += ["TEST-named files in the clone"] if found2 else []

    print("\n(d) the repository's results/ (names only)")
    for args in (["git", "status", "--porcelain", "--untracked-files=all", "--ignored", "--", "metrix/e1-v1/results"],
                 ["git", "ls-files", "--", "metrix/e1-v1/results"],
                 ["git", "log", "--oneline", "-3", "--", "metrix/e1-v1/results"]):
        r = subprocess.run(args, cwd=repo, capture_output=True, text=True)
        print("  $ %s -> %r" % (" ".join(args), r.stdout.strip()))
        if r.stdout.strip() and args[1] != "log":
            bad.append("results/ not empty: %s" % args[1])
    print("  metrix/e1-v1/results exists:", os.path.exists(os.path.join(repo, "metrix/e1-v1/results")))

    print("\n(e) committed TEST-stage files of the clone carry no text / ids (V1-I30)")
    td = os.path.join(clone, "metrix/e1-v1/results/test_details")
    keys = {}
    for f in sorted(os.listdir(td)):
        u = json.load(open(os.path.join(td, f), encoding="utf-8"))["units"]
        for part, rows in u.items():
            if isinstance(rows, list):
                for row in rows:
                    keys.setdefault(part, set()).update(row.keys())
    for part, ks in sorted(keys.items()):
        print("  %s row keys: %s" % (part, sorted(ks)))
    leaked = {p: sorted(k & {"question", "text", "ids", "prompt", "answer", "output", "generated"}) for p, k in keys.items()}
    leaked = {p: v for p, v in leaked.items() if v}
    print("  text / id / answer-letter fields present: %s" % (leaked or "none"))
    bad += ["text fields %s" % leaked] if leaked else []
    s10 = json.load(open(os.path.join(clone, "metrix/e1-v1/results/st10_record.json"), encoding="utf-8"))
    print("  st10_record synthetic note: %s | synthetic_units: %s" % (s10.get("synthetic"), s10.get("synthetic_units")))
    print("\nRESULT TEST isolation:", "PASS" if not bad else "FAIL %s" % bad)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
