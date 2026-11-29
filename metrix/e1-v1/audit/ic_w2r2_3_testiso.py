#!/usr/bin/env python3
"""data-auditor, stage C second work commit, round 2 (staged tree 036691bc), item 3: TEST isolation -- static part,
the smoke log, the smoke report's refusals and the drill clone's TEST-stage files.

Nothing of the Executor's code is imported or called (ast and git only; the dynamic checks are ic_w2r2_3b / 3c).
 (a) what round 1 checked statically and is unchanged: the files synthetic.py, testgate.py, record.py, test_data.py are
     byte-identical in the round-1 tree c4d8c691 and the review tree 036691bc; the pipeline functions of the synthetic
     TEST stage (write_test_detail, test_result_content, test_details_rows, unit_rows) have the same ast.
 (b) pipeline.test_evaluate (round 2): the position of data.verify (D.verify) and check_checkpoint_files relative to the
     TEST authorization, the device check, the TEST file reads (FZ.read_jsonl of <work>/test), the ST7 look-ahead, the
     TEST marker (TG.begin_test_evaluation) and the TEST evaluation; both are unconditional statements; where the TEST
     rows (`data`) flow; which attributes of the Run object test_evaluate assigns.
 (c) pipeline.check_checkpoint_files / checkpoint_of: every call (no open, read, hash or torch.load of a checkpoint).
 (d) pipeline.run_test_evaluate: the branch that writes the record before the marker; the values it passes to
     final_record are built from the exception only (str(e), e.stop, e.status); experiment_values reads attributes of the
     Run object only.
 (e) the smoke log reports/impl/c/t8_smoke_r2.txt: find over --work for the three TEST names; results/ status before and
     after; every line naming a TEST file.
 (f) the smoke report of the drill clone (byte-identical to reports/impl/c/smoke_r2/smoke_report.json, ic_w2r2_0):
     each refusal: refused, reason, exception, returncode, last stdout line, out_exists, results status; the exception
     class re-derived by the auditor from the final exception line of the stored stderr; the reason found in the stored
     output; test_files_under_work.
 (g) the clone's committed TEST-stage files carry no question / window / item text, ids or prompts (V1-I30).
Usage: ic_w2r2_3_testiso.py <repo root> <clone root>
"""
import ast
import json
import os
import re
import subprocess
import sys

R1_TREE = "c4d8c691ec7c169354f25f673e29fa2de1d716b2"
R2_TREE = "036691bc48097aa8587a57154f09bbb65e4d0296"
SRC_REL = "metrix/e1-v1/src/metrix_e1v1/"
TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
KNOWN_REFUSAL_CLASSES = {"ImplementationFail", "ProtocolStop", "ApprovalRefused"}
FILEISH = re.compile(r"(^|\.)(open|read_bytes|read_text|read_jsonl|load|file_sha256|sha256|canonical_file_sha256|"
                     r"read_parquet|ParquetFile|iter_batches)$")


def git(repo, *args):
    r = subprocess.run(["git", "-C", repo, *args], capture_output=True)
    return r.returncode, r.stdout


def cname(call):
    f = call.func
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        parts = []
        while isinstance(f, ast.Attribute):
            parts.append(f.attr)
            f = f.value
        parts.append(f.id if isinstance(f, ast.Name) else "?")
        return ".".join(reversed(parts))
    return "?"


def fdefs(src):
    tree = ast.parse(src)
    return {n.name: n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}


def main(repo, clone):
    bad, n = [], 0
    print("(a) round-1 static checks carried over: files and functions unchanged between %s and %s" % (R1_TREE[:8], R2_TREE[:8]))
    for f in ("synthetic.py", "testgate.py", "record.py", "test_data.py", "evaluate.py", "data.py", "frozen.py"):
        _, a = git(repo, "rev-parse", "%s:%s%s" % (R1_TREE, SRC_REL, f))
        _, b = git(repo, "rev-parse", "%s:%s%s" % (R2_TREE, SRC_REL, f))
        same = a.strip() == b.strip()
        n += 1
        print("  %-14s blob r1 %s r2 %s %s" % (f, a.decode().strip()[:12], b.decode().strip()[:12], "same" if same else "CHANGED"))
        if not same:
            bad.append("%s changed" % f)
    _, p1 = git(repo, "show", "%s:%spipeline.py" % (R1_TREE, SRC_REL))
    _, p2 = git(repo, "show", "%s:%spipeline.py" % (R2_TREE, SRC_REL))
    with open(os.path.join(repo, SRC_REL, "pipeline.py"), "rb") as fh:
        wt = fh.read()
    print("  pipeline.py in the working tree equals the review tree's blob:", wt == p2)
    n += 1
    if wt != p2:
        bad.append("pipeline.py working tree")
    f1, f2 = fdefs(p1.decode()), fdefs(p2.decode())
    for fn in ("write_test_detail", "test_result_content", "test_details_rows", "unit_rows", "smoke_refusals",
               "test_evaluate", "run_test_evaluate", "model_of", "final_record", "experiment_values",
               "write_experiment_record"):
        same = fn in f1 and fn in f2 and ast.dump(f1[fn]) == ast.dump(f2[fn])
        print("  pipeline.%-24s ast %s" % (fn, "unchanged" if same else ("CHANGED in round 2" if fn in f1 else "NEW in round 2")))
        if fn in ("write_test_detail", "test_result_content", "test_details_rows", "unit_rows"):
            n += 1
            if not same:
                bad.append("pipeline.%s changed" % fn)
    new = sorted(set(f2) - set(f1))
    print("  functions new in round 2:", new)

    src = p2.decode()
    fs = fdefs(src)
    # ------------------------------------------------------------------------------------------- (b)
    print("\n(b) pipeline.test_evaluate: statement order (line numbers of the review tree)")
    te = fs["test_evaluate"]
    calls = [(c.lineno, cname(c), c) for c in ast.walk(te) if isinstance(c, ast.Call)]
    calls.sort(key=lambda x: (x[0], x[2].col_offset))

    def line_of(pred, label):
        hits = [ln for ln, nm, c in calls if pred(nm, c)]
        print("  %-62s line %s" % (label, hits))
        return hits
    au = line_of(lambda nm, c: nm == "TG.authorize", "TG.authorize (TEST authorization)")
    dv = line_of(lambda nm, c: nm == "D.verify", "D.verify (ST12, new in round 2)")
    dc = line_of(lambda nm, c: nm == "r.device_check", "r.device_check")
    ld = line_of(lambda nm, c: nm == "r.load_data", "r.load_data (non-TEST rows)")
    tr = line_of(lambda nm, c: nm == "FZ.read_jsonl" and "tdir" in ast.unparse(c), "FZ.read_jsonl(tdir / n) (the TEST files)")
    cc = line_of(lambda nm, c: nm == "check_checkpoint_files", "check_checkpoint_files (new in round 2)")
    la = line_of(lambda nm, c: nm == "r.before_run" and "test_look_ahead" in ast.unparse(c), "r.before_run(test_look_ahead(...)) (ST7)")
    bt = line_of(lambda nm, c: nm == "TG.begin_test_evaluation", "TG.begin_test_evaluation (the TEST marker)")
    ev = line_of(lambda nm, c: nm == "E.evaluate_model", "E.evaluate_model(split='test')")
    order = [("TG.authorize < D.verify", au and dv and au[0] < dv[0]),
             ("D.verify < r.device_check", dv and dc and dv[0] < dc[0]),
             ("D.verify < the TEST file reads", dv and tr and dv[0] < tr[0]),
             ("D.verify < TG.begin_test_evaluation", dv and bt and dv[0] < bt[0]),
             ("the TEST file reads < check_checkpoint_files", tr and cc and tr[0] < cc[0]),
             ("check_checkpoint_files < ST7 look-ahead < TG.begin_test_evaluation", cc and la and bt and cc[0] < la[0] < bt[0]),
             ("TG.begin_test_evaluation < E.evaluate_model", bt and ev and bt[0] < ev[0]),
             ("one call each of D.verify, check_checkpoint_files, begin_test_evaluation", len(dv) == len(cc) == len(bt) == 1)]
    for label, ok in order:
        n += 1
        print("  [%s] %s" % ("ok" if ok else "VIOLATED", label))
        if not ok:
            bad.append("order " + label)
    # unconditional: the statement holding the call is a direct child of the function body or of the try body
    try_node = next(s for s in te.body if isinstance(s, ast.Try))
    def direct(body, name):
        return any(isinstance(s, ast.Expr) and isinstance(s.value, ast.Call) and cname(s.value) == name for s in body)
    for label, ok in (("D.verify is a statement of the function body (unconditional)", direct(te.body, "D.verify")),
                      ("check_checkpoint_files is a statement of the try body (unconditional)",
                       direct(try_node.body, "check_checkpoint_files"))):
        n += 1
        print("  [%s] %s" % ("ok" if ok else "VIOLATED", label))
        if not ok:
            bad.append(label)
    uses = sorted({(c.lineno, cname(c)) for c in ast.walk(te) if isinstance(c, ast.Call)
                   for a in list(c.args) + [k.value for k in c.keywords] if isinstance(a, ast.Name) and a.id == "data"})
    print("  calls receiving the TEST rows `data`:", uses)
    n += 1
    if {nm for _, nm in uses} != {"TG.begin_test_evaluation", "E.evaluate_model"}:
        bad.append("data flows to %s" % uses)
    assigned = sorted({t.attr for s in ast.walk(te) if isinstance(s, (ast.Assign, ast.AugAssign))
                       for t in (s.targets if isinstance(s, ast.Assign) else [s.target])
                       if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "r"})
    print("  attributes of the Run object assigned by test_evaluate:", assigned)
    n += 1
    if set(assigned) - {"code_commit", "device_info", "pre"}:
        bad.append("test_evaluate assigns r.%s" % assigned)

    # ------------------------------------------------------------------------------------------- (c)
    print("\n(c) the calls of check_checkpoint_files and checkpoint_of")
    for fn in ("check_checkpoint_files", "checkpoint_of"):
        cs = sorted({cname(c) for c in ast.walk(fs[fn]) if isinstance(c, ast.Call)})
        fileish = [c for c in cs if FILEISH.search(c)]
        print("  %s: %s" % (fn, ", ".join(cs)))
        print("    open / read / load / hash calls: %s" % (fileish or "none"))
        n += 1
        if fileish:
            bad.append("%s reads %s" % (fn, fileish))

    # ------------------------------------------------------------------------------------------- (d)
    print("\n(d) run_test_evaluate: the record written before the marker")
    rte = fs["run_test_evaluate"]
    handler = next(h for t in ast.walk(rte) if isinstance(t, ast.Try) for h in t.handlers
                   if h.type is not None and isinstance(h.type, ast.Name) and h.type.id == "BaseException")
    print("  except BaseException body:")
    for s in handler.body:
        print("    " + "\n    ".join(ast.unparse(s).splitlines()))
    fr = [c for c in ast.walk(rte) if isinstance(c, ast.Call) and cname(c) == "final_record"]
    print("  final_record calls:", [ast.unparse(c) for c in fr])
    src_names = set()
    for s in ast.walk(handler):
        if isinstance(s, ast.Assign):
            for t in s.targets:
                for nm in ([t] if isinstance(t, ast.Name) else (t.elts if isinstance(t, ast.Tuple) else [])):
                    if isinstance(nm, ast.Name) and nm.id in ("actual", "stop", "status", "code"):
                        src_names |= {x.id for x in ast.walk(s.value) if isinstance(x, ast.Name)}
    print("  names the values of actual / stop / status / code are built from:", sorted(src_names))
    n += 1
    if src_names - {"e", "str", "getattr", "isinstance", "ProtocolStop", "code", "status", "None", "began"}:
        bad.append("record values built from %s" % sorted(src_names))
    ev_attrs = sorted({a.attr for a in ast.walk(fs["experiment_values"]) if isinstance(a, ast.Attribute)
                       and isinstance(a.value, ast.Name) and a.value.id == "r"})
    print("  attributes of the Run object experiment_values reads:", ev_attrs)
    n += 1
    if set(ev_attrs) & {"rows", "eval_rows", "tok"} or "data" in {x.id for x in ast.walk(fs["experiment_values"]) if isinstance(x, ast.Name)}:
        bad.append("experiment_values reads rows")

    # ------------------------------------------------------------------------------------------- (e)
    print("\n(e) the smoke log reports/impl/c/t8_smoke_r2.txt")
    log = open(os.path.join(repo, "metrix/e1-v1/reports/impl/c/t8_smoke_r2.txt"), encoding="utf-8").read()
    m = re.search(r"-name\\ d2_test\.jsonl\\ \\\|\\ wc\\ -l\n(\d+)\nexit=0", log)
    print("  find over --work for the three TEST names | wc -l ->", m.group(1) if m else "NOT FOUND")
    st = re.findall(r"\$ git status --porcelain --untracked-files=all -- metrix/e1-v1/results\n(.*?)exit=0", log, re.S)
    print("  git status of metrix/e1-v1/results before / after the smoke:", st)
    n += 2
    if not m or m.group(1) != "0":
        bad.append("smoke log find")
    if len(st) != 2 or any(x.strip() for x in st):
        bad.append("smoke log results status")
    for nm in TEST_NAMES:
        lines = [ln for ln in log.splitlines() if nm in ln]
        print("  lines naming %s: %d" % (nm, len(lines)))
        for ln in lines:
            print("     | " + ln[:200])
    gen = [ln for ln in log.splitlines() if re.search(r"TEST", ln) and re.search(r"generat|evaluated once|marker", ln, re.I)]
    print("  lines on TEST generation / marker / evaluation:", gen or "none")

    # ------------------------------------------------------------------------------------------- (f)
    print("\n(f) the smoke report's refusals (drill clone copy)")
    rep = json.load(open(os.path.join(clone, "metrix/e1-v1/smoke/smoke_report.json"), encoding="utf-8"))
    print("  code_dirty %s, code_commit %s, label %r" % (rep.get("code_dirty"), rep.get("code_commit"), rep.get("label")))
    rf = rep["refusals"]
    for k in ("test_generator", "authorization", "evaluate_test", "test_evaluate_command"):
        v = rf[k]
        errs = []
        if v.get("refused") is not True:
            errs.append("refused %r" % v.get("refused"))
        if not v.get("reason"):
            errs.append("no reason")
        if k in ("test_generator", "test_evaluate_command"):
            if "exception" not in v:
                errs.append("no exception field")
            exc = v.get("exception")
            if exc is not None and exc not in KNOWN_REFUSAL_CLASSES:
                errs.append("exception %r" % exc)
            if v.get("returncode") in (None, 0):
                errs.append("returncode %r" % v.get("returncode"))
            if not v.get("stdout", "").rstrip().endswith("RESULT: FAIL"):
                errs.append("last stdout line")
            text = v.get("stdout", "") + "\n" + v.get("stderr", "")
            if v.get("reason") and v["reason"] not in text:
                errs.append("reason not in the stored output")
            # the auditor's own reading of the final exception line of the stored stderr
            finals = [ln for ln in v.get("stderr", "").splitlines() if re.match(r"^[A-Za-z_][\w.]*(Error|Fail|Stop|Refused|"
                                                                                 r"Exception|Interrupt|Exit)\b(:|$)", ln)]
            mine = finals[-1].split(":", 1)[0].rsplit(".", 1)[-1] if finals else None
            if mine != exc:
                errs.append("final exception line gives %r, recorded %r" % (mine, exc))
            has_tb_header = "Traceback (most recent call last):" in v.get("stderr", "")
            print("  %-22s refused %s rc %s exception %r (auditor: %r; traceback header in the stored stderr: %s) "
                  "reason %r" % (k, v.get("refused"), v.get("returncode"), exc, mine, has_tb_header, v.get("reason")))
            if k == "test_generator":
                print("      out_exists %s" % v.get("out_exists"))
                if v.get("out_exists"):
                    errs.append("--out created")
            else:
                print("      results status before %r after %r" % (v.get("results_status_before"), v.get("results_status_after")))
                if v.get("results_status_before") or v.get("results_status_after"):
                    errs.append("results status")
            print("      stored stdout last line %r" % v.get("stdout", "").rstrip().splitlines()[-1])
        else:
            print("  %-22s refused %s reason %r" % (k, v.get("refused"), v.get("reason")))
        n += 1
        if errs:
            bad.append("%s: %s" % (k, errs))
            print("      PROBLEM: %s" % errs)
    print("  test_files_under_work:", rf.get("test_files_under_work"))
    n += 1
    if rf.get("test_files_under_work"):
        bad.append("test files under work")
    why = {k: rf[k]["reason"] for k in ("test_generator", "test_evaluate_command")}
    at_code = all(w.startswith("IMPLEMENTATION_FAIL: uncommitted changes in the code") for w in why.values())
    print("  both TEST commands refused at the code-state check (testgate.code_commit), before the TEST authorization: "
          "%s (round-1 MINOR-5; the PENDING refusal is shown by 'authorization' in process)" % at_code)

    # ------------------------------------------------------------------------------------------- (g)
    print("\n(g) the clone's committed TEST-stage files (synthetic) carry no text / ids (V1-I30)")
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
    leaked = {p: sorted(k & {"question", "text", "ids", "prompt", "answer", "output", "generated", "window"})
              for p, k in keys.items()}
    leaked = {p: v for p, v in leaked.items() if v}
    print("  text / id / prompt fields present: %s" % (leaked or "none"))
    n += 1
    if leaked:
        bad.append("text fields %s" % leaked)
    found = [os.path.join(dp, f) for dp, dn, fn in os.walk(clone) for f in fn if f in TEST_NAMES]
    print("  files named like a TEST file in the clone: %s" % (found or "none"))
    n += 1
    if found:
        bad.append("TEST-named files in the clone")
    print("\nRESULT TEST isolation (static, log, report, clone): %d checks, %d problems %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
