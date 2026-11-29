#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree fa25b15c), round 2, item 3: TEST isolation -- static part (ast of the review
tree), the smoke log, the smoke report's refusals and the drill clone's TEST-stage files. Copied from ic2_3_testiso.py
(round 1); changed: the review tree, the smoke log (t5_smoke_r2.txt), and the new part (h) on the round-2 changes.
Nothing of the Executor's code is imported or called (ast and git only; the dynamic checks of the CPU checkpoint check
are ic2_4b_verify_driver.py, rerun this round).
 (a) which source files the patch changes (git diff --cached HEAD); the unchanged ones carry the stage C checks over.
 (b) pipeline.test_evaluate: position of the new CPU checks (cpu_base_model, T.state_sha256 of the CPU base,
     TG.test_models, check_checkpoint_files, verify_checkpoint_hashes) relative to the code check, the TEST
     authorization, ST12, the TEST file reads, the ST7 look-ahead (the GPU clock), the TEST marker
     (TG.begin_test_evaluation) and the TEST evaluation; unconditional statements; where the TEST rows `data` flow;
     what the new functions call (no commit / push / write / marker); every place of the source that names the
     marker path; testgate.begin_test_evaluation (unchanged): ST10 and the marker refusal before the marker is written;
     run_test_evaluate: a stop without a code before the marker returns before final_record.
 (c) test_data (--stop-record): the stop file is written only for a ProtocolStop with a stop code, with its code,
     status, str(e) and the time; every raise with a stop code in the functions generate_test reaches after the TEST
     source is read, with its message format and arguments (no TEST text); the command's experiment record is built
     from the stop file's fields and the TEST file names only; generate_test's statement order.
 (d) D2 correct-option index: every call of write_test_detail, test_details_rows and unit_rows(split="test"); the
     keys of the TEST D2 rows; the fields of the ST10 record and the marker (no per-item answer).
 (e) the smoke log reports/impl/c2/t5_smoke_r2.txt: find over --work for the three TEST names; results/ status before and
     after; every line naming a TEST file.
 (f) the smoke report of the drill clone (byte-identical to reports/impl/c2/smoke_r2/smoke_report.json, ic2r2_0_object):
     each refusal and where it was raised (the stored traceback frames, the ast position of that statement before
     the TEST authorization and before any TEST read).
 (g) the clone's committed TEST-stage files carry no question / window / item text, ids or prompts (V1-I30).
 (h) round 2 (round-1 review tree 536eec00 -> fa25b15c): the source files changed are only termination.py,
     interpretations.py and pipeline.py; pipeline.py and interpretations.py change only in string constants
     (docstrings and interpretation texts: their ast with every string constant blanked is identical); termination.py:
     the functions changed, every call of the changed functions, the module's file reads (unchanged set), no TEST file
     name, no read_jsonl / test_data / generate / write / commit / push / marker; nothing of the TEST path calls
     termination (no source module other than run_v1 / pipeline imports it, and those only for the termination-check
     command and the smoke's self-check); test files changed: only tests/test_termination.py.
Usage: ic2r2_3_testiso.py <repo root> <clone root>
"""
import ast
import json
import os
import re
import subprocess
import sys

TREE = "fa25b15c3ede26cd058fabe42ef5518d4ef0e964"
ROUND1_TREE = "536eec00ffc31b4893f67818be1824249325da5a"
SRC_REL = "metrix/e1-v1/src/metrix_e1v1/"
TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
KNOWN_REFUSAL_CLASSES = {"ImplementationFail", "ProtocolStop", "ApprovalRefused"}
STOP_CLASSES = {"ST10Error": "ST10", "ST12Error": "ST12", "ST8Error": "ST8"}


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
    return {n.name: n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)}


def blob(repo, rel):
    return git(repo, "show", "%s:%s" % (TREE, rel))[1].decode("utf-8")


def main(repo, clone):
    bad, n = [], 0

    def check(label, ok):
        nonlocal n
        n += 1
        print("  [%s] %s" % ("ok" if ok else "VIOLATED", label))
        if not ok:
            bad.append(label)

    # ------------------------------------------------------------------------------------------- (a)
    print("(a) source files changed by the patch (HEAD -> staged tree %s):" % TREE[:8])
    _, ch = git(repo, "diff", "--cached", "--name-status", "--", SRC_REL)
    print("  " + "\n  ".join(ch.decode().strip().splitlines()))
    changed = {ln.split("\t")[1].rsplit("/", 1)[-1] for ln in ch.decode().splitlines() if ln.strip()}
    for f in ("synthetic.py", "testgate.py", "record.py", "evaluate.py", "data.py", "damage_data.py", "leakage.py",
              "frozen.py", "train.py", "approvals.py"):
        check("%s unchanged (the stage C audit of it carries over)" % f, f not in changed)
    _, wt = git(repo, "diff", "--name-only")
    check("working tree equals the index (the ast below is of the code that runs)", not wt.strip())

    pipe = blob(repo, SRC_REL + "pipeline.py")
    fs = fdefs(pipe)
    # ------------------------------------------------------------------------------------------- (b)
    print("\n(b) pipeline.test_evaluate: call order (line numbers of the review tree)")
    te = fs["test_evaluate"]
    calls = sorted([(c.lineno, c.col_offset, cname(c), c) for c in ast.walk(te) if isinstance(c, ast.Call)],
                   key=lambda x: (x[0], x[1]))

    def at(pred, label):
        hits = [ln for ln, _, nm, c in calls if pred(nm, c)]
        print("  %-70s line %s" % (label, hits))
        return hits
    cc_ = at(lambda nm, c: nm == "TG.code_commit", "TG.code_commit (code committed)")
    rf = at(lambda nm, c: nm == "refuse_if_test_evaluated", "refuse_if_test_evaluated (no result / marker)")
    au = at(lambda nm, c: nm == "TG.authorize", "TG.authorize (selection freeze, Gate 0/D records, test_generation)")
    dv = at(lambda nm, c: nm == "D.verify", "D.verify (ST12)")
    tr = at(lambda nm, c: nm == "FZ.read_jsonl" and "tdir" in ast.unparse(c), "FZ.read_jsonl(tdir / n) (the TEST files)")
    cb = at(lambda nm, c: nm == "cpu_base_model", "cpu_base_model (N on the CPU; NEW)")
    bs = at(lambda nm, c: nm == "T.state_sha256" and "cpu_base" in ast.unparse(c), "T.state_sha256(cpu_base) (NEW position)")
    tm = at(lambda nm, c: nm == "TG.test_models", "TG.test_models (marker models; moved before the try)")
    ck = at(lambda nm, c: nm == "check_checkpoint_files", "check_checkpoint_files")
    vh = at(lambda nm, c: nm == "verify_checkpoint_hashes", "verify_checkpoint_hashes (NEW)")
    la = at(lambda nm, c: nm == "r.before_run" and "test_look_ahead" in ast.unparse(c),
            "r.before_run(test_look_ahead(...)) (ST7; the GPU clock opens)")
    bm = at(lambda nm, c: nm == "r.base_model", "r.base_model (N on the device)")
    bt = at(lambda nm, c: nm == "TG.begin_test_evaluation", "TG.begin_test_evaluation (the TEST marker)")
    ev = at(lambda nm, c: nm == "E.evaluate_model", "E.evaluate_model(split='test')")
    wd = at(lambda nm, c: nm == "write_test_detail", "write_test_detail (results/test_details/, with the D2 index)")
    fi = at(lambda nm, c: nm == "TG.finish_test_evaluation", "TG.finish_test_evaluation (result commit)")
    one = all(len(x) == 1 for x in (cc_, rf, au, dv, cb, tm, ck, vh, la, bt, ev, wd, fi))
    check("each of these calls occurs once", one)
    if one:
        check("code check < refusal if evaluated < TEST authorization < ST12 < TEST file reads",
              cc_[0] < rf[0] < au[0] < dv[0] < tr[0])
        check("TEST file reads < cpu_base_model < test_models < check_checkpoint_files < verify_checkpoint_hashes",
              tr[0] < cb[0] < tm[0] < ck[0] < vh[0])
        check("verify_checkpoint_hashes < ST7 look-ahead (GPU clock) < base model on the device < TEST marker",
              vh[0] < la[0] < bm[0] < bt[0])
        check("TEST marker < TEST evaluation < write_test_detail < finish_test_evaluation", bt[0] < ev[0] < wd[0] < fi[0])
    body_calls = {cname(s.value) for s in te.body if isinstance(s, ast.Expr) and isinstance(s.value, ast.Call)}
    body_assigns = {cname(s.value) for s in te.body if isinstance(s, ast.Assign) and isinstance(s.value, ast.Call)}
    check("check_checkpoint_files and verify_checkpoint_hashes are statements of the function body (unconditional, "
          "outside the try whose finally closes the GPU clock)", {"check_checkpoint_files", "verify_checkpoint_hashes"}
          <= body_calls)
    check("cpu_base_model and TG.test_models are assignments of the function body (unconditional)",
          {"cpu_base_model", "TG.test_models"} <= body_assigns)
    uses = sorted({(c.lineno, cname(c)) for c in ast.walk(te) if isinstance(c, ast.Call)
                   for a in list(c.args) + [k.value for k in c.keywords] if isinstance(a, ast.Name) and a.id == "data"})
    print("  calls receiving the TEST rows `data`:", uses)
    check("the TEST rows flow only to begin_test_evaluation and evaluate_model (not to the CPU checks)",
          {nm for _, nm in uses} == {"TG.begin_test_evaluation", "E.evaluate_model"})
    for fn in ("cpu_base_model", "verify_checkpoint_hashes", "check_checkpoint_files", "checkpoint_of"):
        cs = sorted({cname(c) for c in ast.walk(fs[fn]) if isinstance(c, ast.Call)})
        print("  %s calls: %s" % (fn, ", ".join(cs)))
        names = {x.id for x in ast.walk(fs[fn]) if isinstance(x, ast.Name)} | \
                {x.attr for x in ast.walk(fs[fn]) if isinstance(x, ast.Attribute)}
        check("%s: no commit / push / write / marker / TEST file / fetch" % fn,
              not any(re.search(r"commit|push|write|MARKER|begin_test|TEST_DIR|read_jsonl|fetch", c) for c in cs)
              and not ({"MARKER_REL", "TEST_DIR", "TEST_FILES"} & names))
    print("  every reference to MARKER_REL / the marker file name in the source of the review tree:")
    refs = []
    for f in sorted(x for x in os.listdir(os.path.join(repo, SRC_REL)) if x.endswith(".py")):
        src = blob(repo, SRC_REL + f)
        for fn, node in fdefs(src).items():
            for x in ast.walk(node):
                if (isinstance(x, ast.Attribute) and x.attr == "MARKER_REL") or (isinstance(x, ast.Name) and x.id == "MARKER_REL"):
                    refs.append("%s:%s" % (f, fn))
        for ln in src.splitlines():
            if "test_evaluation_marker.json" in ln:
                refs.append("%s: literal %r" % (f, ln.strip()[:90]))
    for x in sorted(set(refs)):
        print("    " + x)
    tg = fdefs(blob(repo, SRC_REL + "testgate.py"))
    def marker_writers(funcs):
        """Functions with a write_bytes / write_text call on a name assigned from an expression naming MARKER_REL."""
        out = []
        for fn, node in funcs.items():
            mvars = {t.id for a in ast.walk(node) if isinstance(a, ast.Assign)
                     and any(isinstance(y, ast.Name) and y.id == "MARKER_REL" or isinstance(y, ast.Attribute)
                             and y.attr == "MARKER_REL" for y in ast.walk(a.value))
                     for t in a.targets if isinstance(t, ast.Name)}
            for x in ast.walk(node):
                if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and \
                        x.func.attr in ("write_bytes", "write_text", "open") and \
                        (isinstance(x.func.value, ast.Name) and x.func.value.id in mvars
                         or "MARKER_REL" in ast.unparse(x.func.value)):
                    out.append(fn)
        return sorted(set(out))
    writers = []
    for f in sorted(x for x in os.listdir(os.path.join(repo, SRC_REL)) if x.endswith(".py")):
        writers += ["%s:%s" % (f, fn) for fn in marker_writers(fdefs(blob(repo, SRC_REL + f)))]
    print("  functions of the source that write to a path built from MARKER_REL:", writers)
    check("the marker is written only by testgate.begin_test_evaluation", writers == ["testgate.py:begin_test_evaluation"])
    bte = tg["begin_test_evaluation"]
    seq = [(s.lineno, ast.unparse(s).split("\n")[0][:80]) for s in bte.body]
    pos = {k: next((ln for ln, t in seq if k in t), None) for k in
           ("refuse_if_marker(", "verify(", "AP.require(", "st10_check(", "test_models(", "check_commit_preconditions(",
            "path.write_bytes(blob)")}
    print("  testgate.begin_test_evaluation (unchanged) statement lines:", pos)
    check("begin_test_evaluation: marker refusal, authorization, approval, ST10, models, preconditions before the "
          "marker is written", all(pos[k] is not None for k in pos) and
          pos["refuse_if_marker("] < pos["verify("] < pos["AP.require("] < pos["st10_check("] < pos["test_models("]
          < pos["check_commit_preconditions("] < pos["path.write_bytes(blob)"])
    rte = fs["run_test_evaluate"]
    handler = next(h for t in ast.walk(rte) if isinstance(t, ast.Try) for h in t.handlers
                   if isinstance(h.type, ast.Name) and h.type.id == "BaseException")
    first_if = next(s for s in handler.body if isinstance(s, ast.If))
    txt = ast.unparse(first_if)
    print("  run_test_evaluate, first branch of the BaseException handler:\n    " + "\n    ".join(txt.splitlines()))
    check("run_test_evaluate: not begun and a ProtocolStop without a code -> return before final_record (no record)",
          "if code is None" in txt and "return (False, e.status)" in txt and "final_record" not in txt)

    # ------------------------------------------------------------------------------------------- (c)
    print("\n(c) test_data --stop-record")
    tds = blob(repo, SRC_REL + "test_data.py")
    td = fdefs(tds)
    mn = td["main"]
    print("  test_data.main:\n    " + "\n    ".join(ast.unparse(mn).splitlines()[6:]))
    tries = [t for t in ast.walk(mn) if isinstance(t, ast.Try)]
    ok = len(tries) == 1 and len(tries[0].handlers) == 1 and ast.unparse(tries[0].handlers[0].type) == "ProtocolStop"
    hb = ast.unparse(tries[0].handlers[0]) if ok else ""
    check("the stop file is written only in 'except ProtocolStop' with 'e.stop is not None', then re-raised",
          ok and "a.stop_record is not None and e.stop is not None" in hb and "write_stop_record(a.stop_record, e)" in hb
          and hb.rstrip().endswith("raise"))
    check("--stop-record must lie outside the repository and must not exist yet",
          "_outside(a.stop_record, FZ.default_repo_root())" in ast.unparse(mn) and "Path(a.stop_record).exists()" in ast.unparse(mn))
    ws = td["write_stop_record"]
    d = next(x for x in ast.walk(ws) if isinstance(x, ast.Dict))
    fields = {ast.unparse(k): ast.unparse(v) for k, v in zip(d.keys, d.values)}
    print("  write_stop_record fields:", fields)
    check("stop file fields: kind, code (e.stop), status (e.status), message (str(e)), utc",
          fields == {"'kind'": "STOP_RECORD_KIND", "'code'": "e.stop", "'status'": "e.status", "'message'": "str(e)",
                     "'utc'": "time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())"})
    gt = td["generate_test"]
    order = [(s.lineno, ast.unparse(s).split("\n")[0][:110]) for s in gt.body]
    print("  generate_test statements:")
    for ln, t in order:
        print("    %4d %s" % (ln, t))
    first_test = next(ln for ln, t in order if "build_test_qa(" in t or "DD.build_d1_test(" in t)
    authz = next(ln for ln, t in order if "TG.authorize(" in t)
    code = next(ln for ln, t in order if "TG.code_commit(" in t)
    check("generate_test: code check < TEST authorization < the first TEST read (build_test_qa)", code < authz < first_test)
    print("  raises with a stop code in the functions generate_test reaches from the TEST authorization on "
          "(message format; arguments):")
    targets = {"damage_data.py": ("build_d1_test", "build_d2_test", "_read_items", "_select_d2", "_rows_of_split",
                                  "_window", "d2_prompt"),
               "leakage.py": ("run_test_part", "verify_authorization"),
               "testgate.py": ("write_st10_record", "st10_record", "commit_paths", "authorize"),
               "data.py": ("verify", "check_inputs", "load_qwen_tokenizer", "load_parcae_tokenizer"),
               "test_data.py": ("build_test_qa", "test_per_fact")}
    raises = []
    for f, fns in targets.items():
        ff = fdefs(blob(repo, SRC_REL + f))
        for fn in fns:
            if fn not in ff:
                print("    %s:%s not found" % (f, fn))
                continue
            for x in ast.walk(ff[fn]):
                if isinstance(x, ast.Raise) and isinstance(x.exc, ast.Call):
                    nm = cname(x.exc)
                    code_ = STOP_CLASSES.get(nm)
                    if nm == "ProtocolStop" and x.exc.args and not (isinstance(x.exc.args[0], ast.Constant)
                                                                     and x.exc.args[0].value is None):
                        code_ = ast.unparse(x.exc.args[0])
                    if code_:
                        raises.append((f, fn, code_, ast.unparse(x.exc)))
    for f, fn, code_, txt in raises:
        print("    %s:%s %s: %s" % (f, fn, code_, txt[:200]))
    text_like = [r for r in raises if re.search(r"\[['\"](text|prompt|question|choices|answer|subject)['\"]\]|\b(r|w|it|row|q)\[",
                                                 r[3].split("%", 1)[-1])]
    check("no stop-coded raise formats TEST text (only domain names, counts, paths, hashes): %s" % (
        [x[3][:80] for x in text_like] or "none"), not text_like)
    rtg = fs["run_test_generate"]
    fr = next(c for c in ast.walk(rtg) if isinstance(c, ast.Call) and cname(c) == "final_record")
    print("  run_test_generate's record:", ast.unparse(fr)[:400])
    built = {x.id for x in ast.walk(fr) if isinstance(x, ast.Name)}
    check("run_test_generate's record is built from the stop file (s), the TEST file names (present) and constants",
          built <= {"final_record", "r", "s", "present", "stop", "TEST_GENERATE_STEP"})
    pres = next(s for s in rtg.body if isinstance(s, ast.If) for t in ast.walk(s) if isinstance(t, ast.Assign)
                and any(isinstance(y, ast.Name) and y.id == "present" for y in t.targets))
    pr = next(ast.unparse(t) for t in ast.walk(pres) if isinstance(t, ast.Assign) and any(
        isinstance(y, ast.Name) and y.id == "present" for y in t.targets))
    print("  present =", pr)
    check("only the names of TEST files are recorded (exists(), no read)", ".exists()" in pr and "read" not in pr)

    # ------------------------------------------------------------------------------------------- (d)
    print("\n(d) the D2 correct-option index on TEST")
    sites = []
    for f in sorted(x for x in os.listdir(os.path.join(repo, SRC_REL)) if x.endswith(".py")):
        for fn, node in fdefs(blob(repo, SRC_REL + f)).items():
            for x in ast.walk(node):
                if isinstance(x, ast.Call) and cname(x).split(".")[-1] in ("write_test_detail", "test_details_rows") \
                        or (isinstance(x, ast.Call) and cname(x).split(".")[-1] == "unit_rows" and "test" in ast.unparse(x)):
                    sites.append((f, fn, x.lineno, ast.unparse(x)[:90]))
    for s in sites:
        print("    %s:%s line %d: %s" % s)
    check("write_test_detail is called only by pipeline.test_evaluate (after the marker and the evaluation) and "
          "synthetic.test_stage (smoke)", sorted({(f, fn) for f, fn, _, t in sites if "write_test_detail" in t})
          == [("pipeline.py", "test_evaluate"), ("synthetic.py", "test_stage")])
    check("test_details_rows only in write_test_detail; unit_rows(split='test') only in test_details_rows",
          sorted({(f, fn) for f, fn, _, t in sites if "test_details_rows" in t}) == [("pipeline.py", "write_test_detail")]
          and sorted({(f, fn) for f, fn, _, t in sites if "unit_rows" in t}) == [("pipeline.py", "test_details_rows")])
    syn = fdefs(blob(repo, SRC_REL + "synthetic.py"))["test_stage"]
    check("synthetic.test_stage raises unless the Run is in smoke mode (its first statement after the import)",
          "if not run.mode.smoke" in ast.unparse(syn.body[2]) and "raise" in ast.unparse(syn.body[2]))
    m = re.search(r'^D2_KEYS = (\{.*?\})\n', pipe, re.M | re.S)
    print("  D2_KEYS =", m.group(1).replace("\n", " ") if m else None)
    check("TEST D2 rows carry item, answer_index, scores, correct, prediction, top2_gap (no prompt / letter text)",
          m is not None and '"test": ("item", "answer_index", "scores", "correct", "prediction", "top2_gap")' in m.group(1))
    st10 = next(x for x in ast.walk(tg["st10_record"]) if isinstance(x, ast.Dict))
    keys = sorted(ast.literal_eval(k) for k in st10.keys)
    print("  ST10 record fields:", keys)
    check("the ST10 record (written before the TEST evaluation) holds no per-item answer",
          keys == sorted(["kind", "mode", "label", "frozen_commit", "authorization", "files", "exclusions",
                          "code_commit", "counts"]))
    mk = next(x for x in ast.walk(bte) if isinstance(x, ast.Dict))
    mkeys = sorted(ast.literal_eval(k) for k in mk.keys)
    print("  TEST marker fields:", mkeys)
    check("the TEST marker holds no per-item answer", not set(mkeys) & {"answers", "answer_index", "units", "items"})

    # ------------------------------------------------------------------------------------------- (e)
    print("\n(e) the smoke log reports/impl/c2/t5_smoke_r2.txt")
    log = open(os.path.join(repo, "metrix/e1-v1/reports/impl/c2/t5_smoke_r2.txt"), encoding="utf-8").read()
    m = re.search(r"-name\\ d2_test\.jsonl\\ \\\|\\ wc\\ -l\n(\d+)\nexit=0", log)
    print("  find over --work for the three TEST names | wc -l ->", m.group(1) if m else "NOT FOUND")
    check("no TEST-named file under --work after the smoke (the smoke's own find)", m is not None and m.group(1) == "0")
    st = re.findall(r"\$ git status --porcelain --untracked-files=all -- metrix/e1-v1/results\n(.*?)exit=0", log, re.S)
    print("  git status of metrix/e1-v1/results before / after the smoke:", st)
    check("the repository's results/ is unchanged by the smoke (status empty before and after)",
          len(st) == 2 and not any(x.strip() for x in st))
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
            finals = [ln for ln in v.get("stderr", "").splitlines() if re.match(r"^[A-Za-z_][\w.]*(Error|Fail|Stop|Refused|"
                                                                                 r"Exception|Interrupt|Exit)\b(:|$)", ln)]
            mine = finals[-1].split(":", 1)[0].rsplit(".", 1)[-1] if finals else None
            if mine != exc:
                errs.append("final exception line gives %r, recorded %r" % (mine, exc))
            frames = re.findall(r'File "([^"]+)", line (\d+), in (\w+)', v.get("stderr", ""))
            print("  %-22s refused %s rc %s exception %r (auditor: %r) reason %r" % (
                k, v.get("refused"), v.get("returncode"), exc, mine, v.get("reason")))
            print("      traceback frames: %s" % ([("%s:%s" % (os.path.basename(f), ln), fn) for f, ln, fn in frames] or
                                                  "none (refusal printed, no traceback)"))
            print("      stored stdout: %r" % v.get("stdout", "")[-400:])
            if k == "test_generator":
                print("      out_exists %s" % v.get("out_exists"))
                if v.get("out_exists"):
                    errs.append("--out created")
                fr_ = [(os.path.basename(f), int(ln), fn) for f, ln, fn in frames]
                gen_line = next((ln for f, ln, fn in fr_ if f == "test_data.py" and fn == "generate_test"), None)
                stmt = next((t for ln, t in order if ln == gen_line), None)
                print("      raised at test_data.py line %s in generate_test: %r (the authorization is at line %d, the "
                      "first TEST read at line %d)" % (gen_line, stmt, authz, first_test))
                if not (gen_line is not None and stmt and "TG.code_commit" in stmt and gen_line < authz < first_test):
                    errs.append("not raised at the code check before the authorization")
            else:
                print("      results status before %r after %r" % (v.get("results_status_before"), v.get("results_status_after")))
                if v.get("results_status_before") or v.get("results_status_after"):
                    errs.append("results status")
                if "refused before it began" not in v.get("stdout", "") or "uncommitted changes in the code" not in v.get("stdout", ""):
                    errs.append("not the code check")
                print("      raised by TG.code_commit, the first check of test_evaluate (line %d; the authorization at "
                      "line %d, the TEST reads at line %d)" % (cc_[0], au[0], tr[0]))
        else:
            print("  %-22s refused %s reason %r" % (k, v.get("refused"), v.get("reason")))
        n += 1
        if errs:
            bad.append("%s: %s" % (k, errs))
            print("      PROBLEM: %s" % errs)
    auth_calls = sorted({cname(c) for c in ast.walk(tg["authorize"]) if isinstance(c, ast.Call)})
    print("  in-process TG.authorize (refused: %r) calls: %s" % (rf["authorization"]["reason"][:120], auth_calls))
    check("testgate.authorize reads no TEST file (no TEST name, read_jsonl or parquet in it)",
          not any(re.search(r"read_jsonl|parquet|TEST_FILES|open", c) for c in auth_calls))
    print("  test_files_under_work:", rf.get("test_files_under_work"))
    check("smoke report: no TEST file under --work", not rf.get("test_files_under_work"))
    why = {k: rf[k]["reason"] for k in ("test_generator", "test_evaluate_command")}
    print("  reasons of the two TEST commands:", why, "(no longer PENDING: pending() is empty since the ruling)")

    # ------------------------------------------------------------------------------------------- (g)
    print("\n(g) the clone's committed TEST-stage files (synthetic) carry no text / ids (V1-I30)")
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
                             "subject"}) for p, k in keys.items()}
    leaked = {p: v for p, v in leaked.items() if v}
    check("no text / id / prompt / letter field in the TEST details: %s" % (leaked or "none"), not leaked)
    found = [os.path.join(dp, f) for dp, dn, fn in os.walk(clone) for f in fn if f in TEST_NAMES]
    check("no file named like a TEST file in the clone: %s" % (found or "none"), not found)
    # ------------------------------------------------------------------------------------------- (h)
    print("\n(h) round 2: the changes from the round-1 review tree %s to %s" % (ROUND1_TREE[:8], TREE[:8]))
    _, ch2 = git(repo, "diff", "--name-status", ROUND1_TREE, TREE, "--", "metrix/e1-v1/src", "metrix/e1-v1/run_v1.py",
                 "metrix/e1-v1/tests")
    print("  " + "\n  ".join(ch2.decode().strip().splitlines()))
    ch2 = {ln.split("\t")[1] for ln in ch2.decode().splitlines() if ln.strip()}
    check("code and tests changed in round 2: only termination.py, interpretations.py, pipeline.py and "
          "tests/test_termination.py", ch2 == {SRC_REL + "termination.py", SRC_REL + "interpretations.py",
                                               SRC_REL + "pipeline.py", "metrix/e1-v1/tests/test_termination.py"})

    class Blank(ast.NodeTransformer):
        def visit_Constant(self, node):
            return ast.copy_location(ast.Constant("<str>"), node) if isinstance(node.value, str) else node

    def blanked(tree_, rel):
        src = git(repo, "show", "%s:%s" % (tree_, rel))[1].decode("utf-8")
        return ast.dump(Blank().visit(ast.parse(src)), include_attributes=False)
    for f in ("pipeline.py", "interpretations.py"):
        same = blanked(ROUND1_TREE, SRC_REL + f) == blanked(TREE, SRC_REL + f)
        check("%s: round 1 -> round 2 changes only string constants (ast with strings blanked identical)" % f, same)
    t1 = fdefs(git(repo, "show", "%s:%s" % (ROUND1_TREE, SRC_REL + "termination.py"))[1].decode("utf-8"))
    t2src = git(repo, "show", "%s:%s" % (TREE, SRC_REL + "termination.py"))[1].decode("utf-8")
    t2 = fdefs(t2src)
    changed_fn = sorted(k for k in set(t1) | set(t2) if k not in t1 or k not in t2 or
                        ast.dump(Blank().visit(t1[k])) != ast.dump(Blank().visit(t2[k])))
    print("  termination.py functions whose code (strings blanked) changed:", changed_fn)
    check("termination.py: no function added or removed", set(t1) == set(t2))
    calls1 = {fn: sorted({cname(c) for c in ast.walk(t1[fn]) if isinstance(c, ast.Call)}) for fn in changed_fn}
    calls2 = {fn: sorted({cname(c) for c in ast.walk(t2[fn]) if isinstance(c, ast.Call)}) for fn in changed_fn}
    for fn in changed_fn:
        print("  %s calls, round 2: %s; added in round 2: %s" % (fn, calls2[fn], sorted(set(calls2[fn]) - set(calls1[fn]))))
    added = sorted({c for fn in changed_fn for c in set(calls2[fn]) - set(calls1[fn])})
    check("termination.py: the changed functions call nothing new except step_of (the module's own step table) and "
          "a dict .get ('?.get': x['stop'].get) (added: %s)" % added, set(added) <= {"step_of", "?.get"})
    every = sorted({cname(c) for c in ast.walk(ast.parse(t2src)) if isinstance(c, ast.Call)})
    print("  every call in termination.py (round 2):", ", ".join(every))
    name_uses = [(x.lineno, ast.unparse(x)) for x in ast.walk(ast.parse(t2src)) if isinstance(x, ast.Call) and any(
        isinstance(a, ast.Constant) and a.value in TEST_NAMES for a in x.args)]
    name_lines = [i + 1 for i, ln in enumerate(t2src.splitlines()) if any(nm in ln for nm in TEST_NAMES)]
    print("  TEST file names in termination.py (lines %s): %s" % (name_lines, name_uses))
    check("termination.py: a TEST file name occurs only as the key of the ST10 record's 'files' (files.get, its sha256; "
          "as in round 1), never as a path", all(u.startswith("files.get(") for _, u in name_uses)
          and len(name_uses) == 2 and len(name_lines) == 1)
    check("termination.py: no read_jsonl, test_data, generate_test, marker, begin_test, commit, push, write, unlink",
          not any(nm in t2src for nm in ("read_jsonl", "test_data", "MARKER_REL", "begin_test", "generate_test",
                                         "test_evaluation_marker"))
          and not any(re.search(r"commit|push|write|unlink|rmtree", c) for c in every))
    reads1 = sorted({cname(c) for c in ast.walk(ast.parse(git(repo, "show", "%s:%s" % (ROUND1_TREE, SRC_REL +
                     "termination.py"))[1].decode("utf-8"))) if isinstance(c, ast.Call) and
                     re.search(r"read_text|read_bytes|open|glob|iterdir|json.load", cname(c))})
    reads2 = sorted({c for c in every if re.search(r"read_text|read_bytes|open|glob|iterdir|json.load", c)})
    print("  termination.py file-reading calls: round 1 %s; round 2 %s" % (reads1, reads2))
    check("termination.py: the set of file-reading calls is unchanged in round 2", reads1 == reads2)
    importers = []
    for f in sorted(x for x in os.listdir(os.path.join(repo, SRC_REL)) if x.endswith(".py")):
        tr_ = ast.parse(blob(repo, SRC_REL + f))
        for x in ast.walk(tr_):
            if isinstance(x, ast.ImportFrom) and any(a.name == "termination" for a in x.names):
                importers.append(f)
            if isinstance(x, ast.Import) and any(a.name.endswith("termination") for a in x.names):
                importers.append(f)
    rv = git(repo, "show", "%s:metrix/e1-v1/run_v1.py" % TREE)[1].decode("utf-8")
    print("  source modules importing termination: %s; run_v1.py names termination: %s" % (
        sorted(set(importers)), "termination" in rv))
    users = []
    for f in sorted(set(importers)):
        for fn, node in fdefs(blob(repo, SRC_REL + f)).items():
            if any(isinstance(c, ast.Call) and cname(c).startswith(("TM.", "termination.")) for c in ast.walk(node)):
                users.append("%s:%s" % (f, fn))
    print("  functions calling termination:", users)
    check("termination is not called by test_data, testgate, the TEST evaluation or the TEST generation",
          not any(u.split(":")[0] in ("test_data.py", "testgate.py", "evaluate.py") or
                  u.split(":")[1] in ("test_evaluate", "run_test_evaluate", "run_test_generate", "generate_test")
                  for u in users))

    print("\nRESULT TEST isolation (static, log, report, clone): %d checks, %d problems %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
