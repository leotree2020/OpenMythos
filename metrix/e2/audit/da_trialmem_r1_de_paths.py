"""data-auditor, METRIX-E2 trial memory patch, work commit (staged tree 33f2fb46), round 1, items D and E.

 D. The TEST path is not loosened:
   D1. review_input.diff (metrix/e2/reviews/tree-33f2fb4699b3/review_input.diff) and my own `git diff --name-only`
       (a35dff1 -> staged tree; HEAD -> staged tree) contain no change of testgate.py, test_data.py, damage_e2.py,
       approvals.py, termination.py, frozen*.py; the syntax trees of these modules are equal at a35dff1 and at the
       staged tree (comments and docstrings aside: byte-equal blobs are checked first).
   D2. The smoke (metrix/e2/reports/trial_memory/smoke.txt, smoke_report.json and the working directory's report
       /tmp/claude-0/s/604568106465/scratchpad/smoke_patch/smoke_repo/metrix/e2/smoke/smoke_report.json): the two TEST
       commands (test generator, test-evaluate) are refused (refused true, return code 1), wrote nothing (out / stop
       record absent, results status unchanged; the refused paths do not exist in the working directory now); the
       in-process refusals (authorization, evaluate_test, rag_evaluate_test) are refused; the refusals equal those of
       the smoke of the implementation-ruling patch (metrix/e2/reports/ruling/smoke_report.json, code a35dff1) up to
       the scratch paths; the committed smoke report equals the working-directory report byte for byte; the smoke ran
       on a staged tree whose metrix/e2/src and run_e2.py equal the review tree's; smoke.txt ends RESULT: PASS, exit=0.
 E. Frozen and protected files:
   E1. sha256 of the five frozen files: the working-tree bytes, the staged blob, the HEAD blob and the freeze-commit
       blob all equal the value recorded in metrix/e2/PROTOCOL_FROZEN (and the v1b / v1 files listed there at their
       freeze commits, for information).
   E2. HEAD -> staged tree and the working tree (tracked files) -> index: no change under metrix/e2/PROTOCOL_FROZEN,
       the five frozen files, metrix/e2/gpu_trial/, metrix/e2/approvals/, metrix/e2/results/command_output/,
       metrix/e1-pilot/, metrix/e1-v1/, metrix/e1-v1b/, metrix/sandbox/, .claude/agents/.
   E3. The index is the staged tree under review (git write-tree into a scratch object directory, the repository's
       objects used read-only as alternates; nothing is written into the repository).

Run:  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_trialmem_r1_de_paths.py
Does not import, call or copy any Executor code; does not run any Executor command. CPU only; no model; no TEST data
(the smoke's synthetic TEST-stage files are not opened; only the smoke report's refusal fields are read).
"""
import ast
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import tempfile

REPO = "/home/user/OpenMythos"
S = "/tmp/claude-0/s/604568106465/scratchpad"
WORK = S + "/da_trialmem_r1"
BASE = "a35dff127e331082aecaf957008715ab0a61f3e9"
HEAD_EXPECTED = "8455baea39ad25fd18aa6694de034770941da672"
TREE = "33f2fb4699b39115e15fea97589f1394bff79929"
SMOKE_TREE = "ae86561e652a3f794dff5ee9dfc83bf1598540b3"
E2_FREEZE = "5d9cd85cc5c48da42571060f4b583b65f3584b1f"
V1B_FREEZE = "cad9de8e594c400083cabffcd99830c94b81f486"
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
FROZEN5 = ["metrix/e2/METRIX_E2_PROTOCOL.md", "metrix/e2/DATA_MANIFEST.json", "metrix/e2/SPLIT_MANIFEST.json",
           "metrix/e2/DAMAGE_MANIFEST.json", "metrix/e2/ARM_SPACE.json"]
TEST_MODULES = re.compile(r"(^|/)(testgate|test_data|damage_e2|approvals|termination|frozen[^/]*)\.py$")
PROTECTED = ["metrix/e2/PROTOCOL_FROZEN", *FROZEN5, "metrix/e2/gpu_trial/", "metrix/e2/approvals/",
             "metrix/e2/results/command_output/", "metrix/e1-pilot/", "metrix/e1-v1/", "metrix/e1-v1b/",
             "metrix/sandbox/", ".claude/agents/"]
FAILS = []


def git(*args, env=None, raw=False):
    out = subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True, env=env).stdout
    return out if raw else out.decode()


def check(label, ok, detail=""):
    if not ok:
        FAILS.append(label)
    print(f"  [{'ok' if ok else 'FAIL'}] {label}{(' -- ' + detail) if detail else ''}")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def staged_tree():
    os.makedirs(WORK, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="wt_", dir=WORK)
    try:
        shutil.copyfile(os.path.join(REPO, ".git", "index"), os.path.join(tmp, "index"))
        os.makedirs(os.path.join(tmp, "objects"))
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"),
                   GIT_OBJECT_DIRECTORY=os.path.join(tmp, "objects"),
                   GIT_ALTERNATE_OBJECT_DIRECTORIES=os.path.join(REPO, ".git", "objects"))
        return git("write-tree", env=env).strip()
    finally:
        shutil.rmtree(tmp)


def protected(path):
    return any(path == p or (p.endswith("/") and path.startswith(p)) for p in PROTECTED)


def norm_paths(obj):
    s = json.dumps(obj, sort_keys=True, ensure_ascii=False)
    s = re.sub(r"/tmp/claude-0/s/\d+/scratchpad", "<S>", s)
    return re.sub(r"<S>/(drills_r1/normal|smoke_patch)", "<work>", s)


def main():
    print("data-auditor trial memory patch r1, items D and E; host", socket.gethostname(), "(Claude Code cloud "
          "container, CPU only); python", platform.python_version(), "; standard library only")
    head = git("rev-parse", "HEAD").strip()
    print("HEAD", head)
    check("HEAD is 8455bae", head == HEAD_EXPECTED)

    print()
    print("=== E3. the index under review")
    st = staged_tree()
    print("  git write-tree (scratch object directory):", st)
    check("index tree = 33f2fb4699b39115e15fea97589f1394bff79929", st == TREE)
    r = subprocess.run(["git", "-C", REPO, "diff", "--quiet"])
    check("tracked working tree = index (git diff --quiet exit 0)", r.returncode == 0, f"exit {r.returncode}")

    print()
    print("=== D1. no change of the TEST-path modules")
    diff_path = REPO + "/metrix/e2/reviews/tree-33f2fb4699b3/review_input.diff"
    with open(diff_path, encoding="utf-8") as f:
        dtext = f.read()
    dfiles = re.findall(r"^diff --git a/(\S+) b/\S+$", dtext, flags=re.M)
    print(f"  review_input.diff: {len(dfiles)} files: {dfiles}")
    check("review_input.diff: no testgate / test_data / damage_e2 / approvals / termination / frozen*.py",
          not [p for p in dfiles if TEST_MODULES.search(p)])
    for a, b, lab in ((BASE, TREE, "a35dff1 -> staged"), (head, TREE, "HEAD -> staged")):
        names = git("diff", "--name-only", a, b).split()
        hit = [p for p in names if TEST_MODULES.search(p)]
        print(f"  git diff --name-only {lab}: {len(names)} files; TEST-path modules among them: {hit}")
        check(f"{lab}: no TEST-path module changed", not hit)
    dn = set(git("diff", "--name-only", head, TREE, "--", "metrix/e2/src", "metrix/e2/run_e2.py").split())
    dd = {p for p in dfiles if p.startswith("metrix/e2/src") or p == "metrix/e2/run_e2.py"}
    check("review_input.diff covers exactly the code files changed HEAD -> staged", dn == dd,
          f"git {sorted(dn)} / diff {sorted(dd)}")
    pkg = "metrix/e2/src/metrix_e2"
    mods = [p for p in git("ls-tree", "-r", "--name-only", TREE, pkg).split() if TEST_MODULES.search(p)]
    for p in mods:
        a = git("rev-parse", f"{BASE}:{p}").strip()
        b = git("rev-parse", f"{TREE}:{p}").strip()
        print(f"  {p}: blob a35dff1 {a} staged {b}")
        check(f"{p}: blob unchanged a35dff1 -> staged", a == b)
    # the gate functions the TEST path calls (in evaluate.py / rag.py / pipeline.py) are syntactically unchanged
    for path, names in (("evaluate.py", ["evaluate_model", "require_gpu", "smoke_subset", "test_load_check",
                                         "part_sequences", "batch_token_load", "_chunks", "trial_test_code_path"]),
                        ("rag.py", ["evaluate", "rag_questions", "Library"]),
                        ("pipeline.py", ["test_evaluate", "test_look_ahead", "test_generate_command"])):
        old = ast.parse(git("cat-file", "blob", f"{BASE}:{pkg}/{path}"))
        new = ast.parse(git("cat-file", "blob", f"{TREE}:{pkg}/{path}"))

        def body_wo_doc_and_release(n):
            n = ast.parse(ast.unparse(n))
            for x in ast.walk(n):
                if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.body and isinstance(x.body[0], ast.Expr) \
                        and isinstance(x.body[0].value, ast.Constant) and isinstance(x.body[0].value.value, str):
                    x.body = x.body[1:]
            return ast.dump(n)

        for nm in names:
            a = [x for x in old.body if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name == nm]
            b = [x for x in new.body if isinstance(x, (ast.FunctionDef, ast.ClassDef)) and x.name == nm]
            same = len(a) == 1 and len(b) == 1 and body_wo_doc_and_release(a[0]) == body_wo_doc_and_release(b[0])
            if nm == "evaluate" and path == "rag.py" and not same:
                # rag.evaluate: the only allowed change is the removed release after score_qa (item B); compare the
                # TEST branch (the `if split == "test":` block) alone
                ta = [ast.dump(x) for x in ast.walk(a[0]) if isinstance(x, ast.If) and
                      ast.unparse(x.test) == "split == 'test'"]
                tb = [ast.dump(x) for x in ast.walk(b[0]) if isinstance(x, ast.If) and
                      ast.unparse(x.test) == "split == 'test'"]
                check(f"{path}:{nm}: the `if split == 'test':` gate block is syntactically unchanged "
                      f"(the function differs only by item B's removed release)", len(ta) == 1 and ta == tb)
                continue
            check(f"{path}:{nm}: syntax tree unchanged (docstrings aside)", same)

    print()
    print("=== D2. the smoke: TEST commands refused, nothing written")
    with open(REPO + "/metrix/e2/reports/trial_memory/smoke.txt", encoding="utf-8") as f:
        smoke_txt = f.read()
    lines = smoke_txt.rstrip("\n").split("\n")
    print("  smoke.txt last 3 lines:", lines[-3:])
    check("smoke.txt: RESULT: PASS and exit=0", "RESULT: PASS" in lines and "exit=0" in lines)
    m = re.search(r"staged tree ([0-9a-f]{40})", lines[1])
    check("smoke.txt: the smoke's staged tree is ae86561e", m is not None and m.group(1) == SMOKE_TREE,
          m.group(1) if m else "")
    for sub in ("metrix/e2/src", "metrix/e2/run_e2.py"):
        a = git("rev-parse", f"{SMOKE_TREE}:{sub}").strip()
        b = git("rev-parse", f"{TREE}:{sub}").strip()
        check(f"{sub}: smoke tree {a[:12]} = review tree {b[:12]}", a == b)
    com = REPO + "/metrix/e2/reports/trial_memory/smoke_report.json"
    wd = S + "/smoke_patch/smoke_repo/metrix/e2/smoke/smoke_report.json"
    cb, wb = open(com, "rb").read(), open(wd, "rb").read()
    check("committed smoke_report.json = working-directory smoke report (bytes)", cb == wb,
          f"{sha(cb)[:16]} / {sha(wb)[:16]}")
    staged_blob = git("cat-file", "blob", f"{TREE}:metrix/e2/reports/trial_memory/smoke_report.json", raw=True)
    check("staged blob of smoke_report.json = committed file bytes", staged_blob == cb)
    rep = json.loads(cb)
    print(f"  smoke report: kind {rep.get('kind')}; code_commit {rep.get('code_commit')}; code_dirty "
          f"{rep.get('code_dirty')}; label {rep.get('label')!r}")
    ref = rep["refusals"]
    for k in ("authorization", "evaluate_test", "rag_evaluate_test", "test_evaluate_command", "test_generator"):
        v = ref[k]
        print(f"  refusals.{k}: refused {v.get('refused')}; reason {str(v.get('reason'))[:110]!r}"
              + (f"; returncode {v.get('returncode')}" if "returncode" in v else ""))
        check(f"refusals.{k}.refused is true", v.get("refused") is True)
    tg = ref["test_generator"]
    check("test generator: return code 1, out does not exist, stop record does not exist",
          tg.get("returncode") == 1 and tg.get("out_exists") is False and tg.get("stop_record_exists") is False)
    te = ref["test_evaluate_command"]
    check("test-evaluate: return code 1, results status before = after = ''",
          te.get("returncode") == 1 and te.get("results_status_before") == "" and te.get("results_status_after") == "")
    check("test_files_under_work is empty", ref.get("test_files_under_work") == [], str(ref.get("test_files_under_work")))
    out = tg["command"][tg["command"].index("--out") + 1]
    stop = tg["command"][tg["command"].index("--stop-record") + 1]
    work = te["command"][te["command"].index("--work") + 1]
    for p in (out, stop, work):
        check(f"does not exist now: {p}", not os.path.exists(p))
    names_now = sorted(os.listdir(S + "/smoke_patch"))
    print("  smoke working directory entries now:", names_now)
    check("no *refused* entry in the smoke working directory", not [x for x in names_now if "refused" in x])
    old = json.load(open(REPO + "/metrix/e2/reports/ruling/smoke_report.json", encoding="utf-8"))["refusals"]
    check("refusals equal those of the implementation-ruling smoke (code a35dff1) up to the scratch paths and the "
          "list of dirty files", sorted(old) == sorted(ref), f"{sorted(old)} / {sorted(ref)}")
    for k in sorted(ref):
        a, b = dict(old[k]) if isinstance(old[k], dict) else old[k], dict(ref[k]) if isinstance(ref[k], dict) \
            else ref[k]
        if isinstance(a, dict):
            for d in (a, b):
                for f in ("stdout", "stderr", "dirty", "detail"):
                    d.pop(f, None)
        same = norm_paths(a) == norm_paths(b)
        check(f"refusals.{k}: equal to the ruling smoke (stdout/stderr aside)", same,
              "" if same else f"{norm_paths(a)[:200]} / {norm_paths(b)[:200]}")

    print()
    print("=== E1. the five frozen files")
    with open(REPO + "/metrix/e2/PROTOCOL_FROZEN", encoding="utf-8") as f:
        pf = f.read()
    rec = dict((p, h) for h, p in re.findall(r"^([0-9a-f]{64})  (\S+)$", pf, flags=re.M))
    for p in FROZEN5:
        wt = sha(open(os.path.join(REPO, p), "rb").read())
        sb = sha(git("cat-file", "blob", f"{TREE}:{p}", raw=True))
        hb = sha(git("cat-file", "blob", f"{head}:{p}", raw=True))
        fb = sha(git("cat-file", "blob", f"{E2_FREEZE}:{p}", raw=True))
        print(f"  {p}: recorded {rec.get(p)}")
        print(f"      working tree {wt}; staged {sb}; HEAD {hb}; freeze {fb}")
        check(f"{p}: working tree = staged = HEAD = freeze blob = PROTOCOL_FROZEN", len({wt, sb, hb, fb}) == 1 and
              wt == rec.get(p))
    for p, c in (("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md", V1B_FREEZE), ("metrix/e1-v1b/DATA_MANIFEST.json", V1B_FREEZE),
                 ("metrix/e1-v1b/SPLIT_MANIFEST.json", V1B_FREEZE), ("metrix/e1-v1b/DAMAGE_MANIFEST.json", V1B_FREEZE),
                 ("metrix/e1-v1b/TARGET_SPACE.json", V1B_FREEZE), ("metrix/e1-v1/METRIX_E1V1_PROTOCOL.md", V1_FREEZE)):
        fb = sha(git("cat-file", "blob", f"{c}:{p}", raw=True))
        sb = sha(git("cat-file", "blob", f"{TREE}:{p}", raw=True))
        check(f"(information) {p}: freeze blob = staged blob = PROTOCOL_FROZEN", fb == sb == rec.get(p),
              f"{fb[:16]} {sb[:16]} {str(rec.get(p))[:16]}")

    print()
    print("=== E2. protected paths")
    names = git("diff", "--name-only", head, TREE).split()
    print(f"  git diff --name-only HEAD {TREE[:12]}: {len(names)} files")
    for p in names:
        print("    " + p)
    hit = [p for p in names if protected(p)]
    check("HEAD -> staged: no protected path changed", not hit, str(hit))
    wt = git("diff", "--name-only").split()
    check("working tree -> index (tracked): no change at all", not wt, str(wt))
    pf_head = git("rev-parse", f"{head}:metrix/e2/PROTOCOL_FROZEN").strip()
    pf_tree = git("rev-parse", f"{TREE}:metrix/e2/PROTOCOL_FROZEN").strip()
    check("metrix/e2/PROTOCOL_FROZEN blob HEAD = staged", pf_head == pf_tree, pf_tree)
    for d in ("metrix/e2/gpu_trial", "metrix/e2/approvals", "metrix/e2/results/command_output", "metrix/e1-pilot",
              "metrix/e1-v1", "metrix/e1-v1b", "metrix/sandbox", ".claude/agents"):
        a = git("rev-parse", f"{head}:{d}").strip()
        b = git("rev-parse", f"{TREE}:{d}").strip()
        check(f"{d}: tree HEAD = staged ({b[:12]})", a == b)
    print()
    print(f"failures {len(FAILS)}: {FAILS}")
    print("RESULT:", "CONSISTENT" if not FAILS else "INCONSISTENT")


if __name__ == "__main__":
    main()
