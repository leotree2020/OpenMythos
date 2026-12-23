#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 7: TEST isolation. Nothing of the
Executor's code is imported or called (ast, json and git only). Reads the review repository (code of HEAD and of the
review tree, the smoke log reports/impl/d/t2_smoke.txt) and the drill clone; the --work listing (no TEST-named file
under --work) is part (a) of id_1_precheck.py, run before the clone.
 (a) the smoke log t2_smoke.txt: the smoke's own `find` over --work for the three TEST names (count 0); results/ status
     before and after the smoke; every line naming a TEST file or the word TEST.
 (b) the smoke report of the drill clone (byte-identical to reports/impl/d/smoke/smoke_report.json, id_0_object): every
     refusal, its reason and exception; the stored traceback / stdout frames: where each command was refused (before
     the TEST authorization, before any TEST read and before test_load_precheck); test_files_under_work empty; the
     generator's output directory not created.
 (c) the clone's committed TEST-stage files (synthetic) carry no text / ids / prompts (V1-I30); no file named like a
     TEST file in the clone.
 (d) the patch (HEAD -> review tree): every function of the source that is new or changed, and which of them names a
     TEST file / directory / split; each such function is reached only from pipeline.test_evaluate after TG.authorize
     (item 3 (f) shows the order); the new functions of the preflight and of the evaluation memory (preflight_probe,
     release_device_cache, release_gradients, _versions, memory_peaks, reset_memory_peaks, total_memory,
     preflight_memory_check, Run.reset_peaks) name nothing of TEST; no new read_jsonl / open / generate call outside
     test_evaluate; testgate.py, test_data.py, damage_data.py, leakage.py and data.py are unchanged.
Usage: id_7_testiso.py <repo root> <clone root>
"""
import ast
import json
import os
import re
import subprocess
import sys

TREE = "fcd54380d458c996694a2fe3fc44205e7bb73230"
SRC = "metrix/e1-v1/src/metrix_e1v1/"
TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
TEST_WORDS = re.compile(r"test_qa|general_test|d2_test|TEST_FILES|TEST_DIR|PART_FILES|\"test\"|'test'|split")


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace")


def funcs(src):
    out = {}
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, ast.FunctionDef):
                    out["%s.%s" % (node.name, f.name)] = f
    for f in tree.body:
        if isinstance(f, ast.FunctionDef):
            out[f.name] = f
    return out


def body_text(f):
    body = [s for s in f.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    return "\n".join(ast.unparse(s) for s in body)


def main(repo, clone):
    bad, n = [], 0

    def check(label, ok):
        nonlocal n
        n += 1
        print("  [%s] %s" % ("ok" if ok else "VIOLATED", label))
        if not ok:
            bad.append(label)

    # ------------------------------------------------------------------------------------------- (a)
    print("(a) the smoke log reports/impl/d/t2_smoke.txt")
    t2 = open(os.path.join(repo, "metrix/e1-v1/reports/impl/d/t2_smoke.txt"), encoding="utf-8").read()
    m = re.search(r"-name\\ test_qa\.jsonl\\ -o\\ -name\\ general_test\.jsonl\\ -o\\ -name\\ d2_test\.jsonl\\ \\\|\\ wc\\ -l\n(\d+)\nexit=0", t2)
    check("the smoke's own find over --work for the three TEST names counts %s" % (m.group(1) if m else None),
          bool(m) and m.group(1) == "0")
    st = re.findall(r"^\$ git status --porcelain --untracked-files=all -- metrix/e1-v1/results\n(.*?)exit=0", t2, re.M | re.S)
    check("results/ of the review repository empty before and after the smoke: %r" % st, len(st) == 2 and all(not s.strip() for s in st))
    lines = [ln for ln in t2.splitlines() if re.search(r"TEST|test_qa|general_test|d2_test", ln)]
    print("  lines naming TEST / a TEST file: %d" % len(lines))
    for ln in lines:
        print("    " + ln[:220])
    named = [ln for ln in lines if re.search(r"test_qa|general_test|d2_test", ln)]
    check("the only line naming a TEST file is the smoke's find command: %d line(s)" % len(named),
          len(named) == 1 and named[0].startswith("$ sh -c find"))
    other = [ln for ln in lines if not (ln.startswith("#") or ln.startswith("$ sh -c find")
                                        or re.match(r"^[0-9a-f]{40} metrix: E1-V1 SMOKE", ln)
                                        or "NOT_TESTED" in ln or "不生成 TEST" in ln or "the synthetic TEST stage" in ln
                                        or re.search(r"; 0 TEST checkpoints$", ln))]
    check("every other line naming TEST is the header, a git log subject, a NOT_TESTED status, a 'no TEST' stop text, "
          "step 9's count of TEST checkpoints or the synthetic TEST stage (no TEST file generated or read): %s" % (other or "none"), not other)

    # ------------------------------------------------------------------------------------------- (b)
    print("\n(b) the smoke report of the drill clone: refusals")
    rep = json.load(open(os.path.join(clone, "metrix/e1-v1/smoke/smoke_report.json"), encoding="utf-8"))
    ref = rep["refusals"]
    for k, v in ref.items():
        if isinstance(v, dict):
            print("  %-22s refused %s | reason %s | exception %s | returncode %s" % (
                k, v.get("refused"), (v.get("reason") or "")[:150], v.get("exception"), v.get("returncode")))
        else:
            print("  %-22s %r" % (k, v))
    check("every refusal entry refused", all(v.get("refused") is True for v in ref.values() if isinstance(v, dict)))
    check("test_files_under_work is empty: %r" % ref.get("test_files_under_work"), ref.get("test_files_under_work") == [])
    tg = ref["test_generator"]
    frames = re.findall(r'File "([^"]+)", line (\d+), in (\w+)', tg.get("stderr", ""))
    print("  test_generator traceback frames: %s" % [(os.path.basename(f), int(l_), fn) for f, l_, fn in frames])
    check("test generator: refused in TG.code_commit called from generate_test (before the authorization and any TEST "
          "source read); output directory not created (out_exists %s)" % tg.get("out_exists"),
          bool(frames) and frames[-1][2] == "code_commit" and any(fn == "generate_test" for _, _, fn in frames)
          and tg.get("out_exists") is False and tg.get("exception") == "ImplementationFail")
    te = ref["test_evaluate_command"]
    check("test-evaluate command: 'refused before it began (nothing evaluated)', reason uncommitted code, results/ "
          "status unchanged", "TEST evaluation refused before it began (nothing evaluated): IMPLEMENTATION_FAIL: "
                              "uncommitted changes in the code" in te.get("stdout", "")
          and te.get("results_status_before") == te.get("results_status_after") == "" and te.get("exception") is None)
    src = open(os.path.join(repo, SRC + "pipeline.py"), encoding="utf-8").read()
    fs = funcs(src)
    tev = fs["test_evaluate"]
    order = [ast.unparse(s).split("\n")[0][:80] for s in tev.body
             if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    i_cc = next(i for i, s in enumerate(order) if "TG.code_commit" in s)
    i_auth = next(i for i, s in enumerate(order) if "TG.authorize" in s)
    i_read = next(i for i, s in enumerate(order) if "FZ.read_jsonl" in s)
    i_pre = next(i for i, s in enumerate(order) if "test_load_precheck" in s)
    print("  pipeline.test_evaluate statements: code_commit #%d, authorize #%d, TEST read #%d, test_load_precheck #%d" % (
        i_cc, i_auth, i_read, i_pre))
    check("the test-evaluate refusal (TG.code_commit) is raised before the TEST authorization, the TEST read and "
          "test_load_precheck", i_cc < i_auth < i_read < i_pre)
    for k in ("authorization", "evaluate_test"):
        print("  in-process refusal %s: %s" % (k, ref[k].get("reason")))
    check("the in-process refusals: authorization (Gate 0 record not committed: protocol 9.5 / ST13) and evaluate_test "
          "(formal mode only)", "is not committed at HEAD" in ref["authorization"]["reason"]
          and "TEST is evaluated in formal mode only" in ref["evaluate_test"]["reason"])
    syn = rep.get("synthetic_test_stage")
    print("  synthetic_test_stage keys: %s" % (sorted(syn) if isinstance(syn, dict) else syn))

    # ------------------------------------------------------------------------------------------- (c)
    print("\n(c) the clone's committed TEST-stage files (synthetic) carry no text / ids (V1-I30)")
    tdd = os.path.join(clone, "metrix/e1-v1/results/test_details")
    keys = {}
    for f in sorted(os.listdir(tdd)):
        u = json.load(open(os.path.join(tdd, f), encoding="utf-8"))["units"]
        for part, rows in u.items():
            if isinstance(rows, list):
                for row in rows:
                    keys.setdefault(part, set()).update(row.keys())
    for part, ks in sorted(keys.items()):
        print("  %s row keys: %s" % (part, sorted(ks)))
    leaked = {p: sorted(k & {"question", "text", "ids", "prompt", "answer", "output", "generated", "window", "choices",
                             "subject", "context"}) for p, k in keys.items()}
    leaked = {p: v for p, v in leaked.items() if v}
    check("no text / id / prompt / letter field in the TEST details: %s" % (leaked or "none"), not leaked)
    found = [os.path.join(dp, f) for dp, dn, fn in os.walk(clone) for f in fn if f in TEST_NAMES]
    check("no file named like a TEST file in the clone: %s" % (found or "none"), not found)

    # ------------------------------------------------------------------------------------------- (d)
    print("\n(d) the patch HEAD -> review tree %s: new and changed functions and TEST" % TREE[:8])
    _, names = git(repo, "diff", "--name-status", "HEAD", TREE, "--", "metrix/e1-v1/src", "metrix/e1-v1/run_v1.py")
    print("  " + names.strip().replace("\n", "\n  "))
    changed_files = [ln.split("\t")[1] for ln in names.splitlines() if ln.strip()]
    for f in ("testgate.py", "test_data.py", "damage_data.py", "leakage.py", "data.py", "termination.py", "record.py"):
        check("%s unchanged" % f, SRC + f not in changed_files)
    touching = {}
    for rel in changed_files:
        _, old = git(repo, "show", "HEAD:%s" % rel)
        _, new = git(repo, "show", "%s:%s" % (TREE, rel))
        fo, fn_ = funcs(old), funcs(new)
        for name, f in fn_.items():
            if name in fo and body_text(fo[name]) == body_text(f):
                continue
            words = sorted(set(TEST_WORDS.findall(body_text(f))))
            reads = sorted({ast.unparse(c.func) for c in ast.walk(f) if isinstance(c, ast.Call)
                            and ast.unparse(c.func).split(".")[-1] in ("read_jsonl", "open", "read_text", "generate",
                                                                       "generate_test", "parse_jsonl", "load_rows")})
            print("  %-48s %s; TEST-related words %s; reads %s" % (
                rel.split("/")[-1] + ":" + name, "new" if name not in fo else "changed", words or "-", reads or "-"))
            if words or reads:
                touching[rel.split("/")[-1] + ":" + name] = (words, reads)
    allowed = {"evaluate.py:part_sequences", "evaluate.py:test_load_check", "evaluate.py:evaluate_model",
               "pipeline.py:test_load_precheck", "pipeline.py:test_evaluate"}
    print("  functions of the patch naming TEST words or reading files: %s" % sorted(touching))
    check("only part_sequences, test_load_check, evaluate_model (unchanged TEST branch; batch sizes), test_load_precheck "
          "and test_evaluate name TEST or read files: %s" % sorted(set(touching) - allowed or ["none other"]),
          set(touching) <= allowed)
    ev_new = funcs(open(os.path.join(repo, SRC + "evaluate.py"), encoding="utf-8").read())
    _, ev_old_src = git(repo, "show", "HEAD:%sevaluate.py" % SRC)
    ev_old = funcs(ev_old_src)
    t_old = [ast.unparse(s) for s in ev_old["evaluate_model"].body if "test" in ast.unparse(s).split("\n")[0]]
    t_new = [ast.unparse(s) for s in ev_new["evaluate_model"].body if "test" in ast.unparse(s).split("\n")[0]]
    check("evaluate_model: its TEST branch (the statements naming 'test') is unchanged from HEAD", t_old == t_new)
    newfn = ("pipeline.py:preflight_probe", "evaluate.py:release_device_cache", "train.py:release_gradients",
             "train.py:_versions", "compute.py:memory_peaks", "compute.py:reset_memory_peaks", "compute.py:total_memory",
             "compute.py:preflight_memory_check", "pipeline.py:Run.reset_peaks", "pipeline.py:step2", "train.py:train_run",
             "evaluate.py:batch_token_load", "evaluate.py:_chunks", "evaluate.py:part_batch_sizes")
    check("the preflight / memory functions name nothing of TEST and read no file: %s" % [
        x for x in newfn if x in touching], not [x for x in newfn if x in touching])
    print("\nRESULT item 7: %d checks, %d violations %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
