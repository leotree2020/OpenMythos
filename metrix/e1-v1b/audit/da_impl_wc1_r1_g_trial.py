"""Part G (Task item G; v1b protocol section 10 step T, TARGET_SPACE gpu_trial): the GPU-trial records of the smoke.

Records checked: gpu_trial/trial_record.json of gpu_trial_smoke_repo.bundle (the `gpu-trial --smoke` command; the
object named by the instruction) and, the same checks, of smoke_repo.bundle (segment T of the full smoke run).
  - seed 909; arms in the order F 3e-5, L 1e-4, L 3e-4, A 1e-4 (order from the parts list, which is appended in
    execution order; the runs object is key-sorted); lambda of A derived from its log: loss - ce = lambda * kl;
  - 12 steps each, checks after steps 3, 6, 9, 12; one forced save + one full DEV evaluation after the check at step 6
    (parts order: check 6 < forced save 6 < full DEV evaluation 6 < check 9);
  - reload of the F step-6 checkpoint, state_sha256 equal; the TEST code path on dev_qa.jsonl, general_dev.jsonl,
    d2_dev.jsonl with the N parts (qa, em, cb, d1, d2), no TEST file anywhere (record text, repo history, work dirs);
  - the checkpoint files exist with the recorded byte counts (not loaded: no weights are loaded by the auditor).
data-auditor; independent (no Executor code imported, called or copied); standard library only.
"""
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r1_lib import (TREE, FREEZE, V1B, HEAD_COMMIT, SMOKE_WORK, TRIAL_WORK, TEST_FILES, GENERATED, header,  # noqa: E402
                                git_text, git_blob, Tally, clone_dirs, repo_paths_all_commits, canonical_sha_of_file)

header("da_impl_wc1_r1_g_trial.py")
T = Tally()
ts = json.loads(git_text(FREEZE, V1B + "/TARGET_SPACE.json"))
gt = ts["gpu_trial"]
dm = json.loads(git_text(FREEZE, V1B + "/DATA_MANIFEST.json"))
proto = git_text(FREEZE, V1B + "/METRIX_E1V1B_PROTOCOL.md")

print("== G0. the frozen design (protocol 10 step T; TARGET_SPACE gpu_trial)")
T.true("protocol T: '种子 909(`TRIAL_SEED`);F(3e-5)、L(1e-4)、L(3e-4)、A(1e-4,λ 1)各训练 12 步'",
       "训练:种子 909(`TRIAL_SEED`);F(3e-5)、L(1e-4)、L(3e-4)、A(1e-4,λ 1)各训练 12 步" in proto, width=100)
T.true("protocol T: '在第 3、6、9、12 步之后各做一次学习量检查;第 6 步的检查之后,…强制做一次…'",
       "在第 3、6、9、12 步之后各做一次学习量检查;第 6 步的检查之后,在训练循环内强制做一次“保存 checkpoint(含 `state_sha256`)+ 完整 DEV 评测”" in proto, width=100)
T.true("protocol T: dev_qa / general_dev / d2_dev in place of the TEST files",
       "`dev_qa.jsonl` 代替 `test_qa.jsonl`,`general_dev.jsonl` 代替 `general_test.jsonl`,`d2_dev.jsonl` 代替 `d2_test.jsonl`" in proto, width=100)
ARMS = [("F", 3e-05, None), ("L", 0.0001, None), ("L", 0.0003, None), ("A", 0.0001, 1.0)]
T.eq("TARGET_SPACE gpu_trial: seed, arms (method, lr, lambda), steps, checks, forced step",
     (gt["seed"], [(a["method"], a["learning_rate"], a.get("anchor_lambda")) for a in gt["arms"]], gt["steps_per_arm"],
      gt["check_steps"], gt["forced_save_and_full_dev_evaluation_after_check_at_step"]),
     (909, ARMS, 12, [3, 6, 9, 12], 6), width=100)
T.eq("TARGET_SPACE methods.A.config.anchor_lambda", ts["methods"]["A"]["config"]["anchor_lambda"], 1.0, width=100)
T.eq("TARGET_SPACE seeds.trial_seed", ts["seeds"]["trial_seed"], 909, width=100)
csrc = git_text(TREE, V1B + "/src/metrix_e1v1b/contract.py")
T.true("contract.py: _eq(arms, [(\"F\", 3e-5), (\"L\", 1e-4), (\"L\", 3e-4), (\"A\", 1e-4)])",
       '_eq(arms, [("F", 3e-5), ("L", 1e-4), ("L", 3e-4), ("A", 1e-4)], "gpu_trial arms (protocol 10 step T)")' in csrc, width=100)
T.true("contract.py: trial A lambda == methods A lambda", '_eq(a["anchor_lambda"], m["anchor_lambda"], "gpu_trial A lambda")' in csrc, width=100)
esrc = git_text(TREE, V1B + "/src/metrix_e1v1b/evaluate.py")
tsrc = git_text(TREE, V1B + "/src/metrix_e1v1b/testgate.py")
T.true("evaluate.py: TRIAL_TEST_FILES = DEV files; TRIAL_TEST_PARTS = (qa, em, cb, d1, d2)",
       'TRIAL_TEST_FILES = {"qa": "dev_qa.jsonl", "d1": "general_dev.jsonl", "d2": "d2_dev.jsonl"}' in esrc
       and 'TRIAL_TEST_PARTS = ("qa", "em", "cb", "d1", "d2")' in esrc, width=100)
T.true("testgate.py: N_PARTS = (qa, em, cb, d1, d2) (the TEST evaluation of N)",
       'N_PARTS = ("qa", "em", "cb", "d1", "d2")' in tsrc, width=100)
k = esrc.index("def trial_test_code_path(")
body = esrc[k:esrc.index("\ndef ", k + 1)]
T.true("evaluate.trial_test_code_path: _score_parts(..., \"test\", TRIAL_TEST_FILES, TRIAL_TEST_PARTS, ...) (no gate, no marker)",
       '"test", TRIAL_TEST_FILES,' in body and "TRIAL_TEST_PARTS, False, batch_size)" in body
       and "testgate" not in body and "marker" not in body.split('"""')[2], width=100)
print()

WANT_ORDER = ["trial_F-seed909", "trial_L-lr0.0001-seed909", "trial_L-lr0.0003-seed909", "trial_A-seed909"]
ULP = 2.0 ** -20          # float32 spacing for values in [8, 16): the losses are ~12


def check_record(name, repo, work):
    rel = V1B + "/gpu_trial/trial_record.json"
    raw = git_blob("HEAD", rel, repo)
    rec = json.loads(raw)
    print("== G-%s. %s:%s (sha256 of the blob %s); work dir %s" % (name, os.path.basename(repo), rel,
                                                                  __import__("hashlib").sha256(raw).hexdigest(), work))
    T.eq("kind / label / mode / frozen_commit / code_commit",
         (rec["kind"], rec["label"], rec["mode"], rec["frozen_commit"], rec["code_commit"]),
         ("gpu_trial", "SMOKE — NOT A RESULT", "smoke", FREEZE, HEAD_COMMIT), width=100)
    T.eq("decision: PASS, no problems, no stop", (rec["decision"]["result"], rec["decision"]["problems"], rec["decision"]["stop"]),
         ("PASS", [], None), width=100)
    T.eq("seed 909", rec["seed"], 909, width=100)
    parts = rec["parts"]
    order = []
    for p in parts:
        if p["part"] == "base load" and p["arm"] is not None and p["arm"] not in order:
            order.append(p["arm"])
    print("  parts: %d; arm order (first 'base load' of each arm): %s" % (len(parts), order))
    T.eq("arm order F 3e-5, L 1e-4, L 3e-4, A 1e-4", order, WANT_ORDER, width=100)
    T.eq("first part: the base load without arm (N's state_sha256)", (parts[0]["part"], parts[0]["arm"]), ("base load", None), width=100)
    T.eq("runs: exactly the four arms", sorted(rec["runs"]), sorted(WANT_ORDER), width=100)
    for arm, (code, lr, lam) in zip(WANT_ORDER, ARMS):
        r = rec["runs"][arm]
        T.eq("%s: learning_rate %s" % (arm, lr), r["learning_rate"], lr, width=100)
        T.eq("%s: steps_run 12; log steps 1..12; lr in the log" % arm,
             (r["steps_run"], [e["step"] for e in r["log"]], {e["lr"] for e in r["log"]}), (12, list(range(1, 13)), {lr}), width=100)
        T.eq("%s: checks after steps 3, 6, 9, 12 (exact a_q strings)" % arm,
             ([c["step"] for c in r["checks"]], all(isinstance(c["a_q"], str) for c in r["checks"])), ([3, 6, 9, 12], True), width=100)
        T.eq("%s: one event, at step 6, with a checkpoint of step 6 (state_sha256)" % arm,
             ([e["step"] for e in r["events"]], r["events"][0]["checkpoint"]["step"],
              bool(re.fullmatch(r"[0-9a-f]{64}", r["events"][0]["checkpoint"]["state_sha256"]))), ([6], 6, True), width=100)
        mine = [(p["part"], p["step"]) for p in parts if p["arm"] == arm and p["part"] != "training step"
                and not (p["part"] in ("reload", "TEST-code-path evaluation"))]
        T.eq("%s: parts in execution order: load, check 3, check 6, forced save 6, full DEV 6, check 9, check 12" % arm, mine,
             [("base load", None), ("learning-quantity check", 3), ("learning-quantity check", 6), ("forced save", 6),
              ("full DEV evaluation", 6), ("learning-quantity check", 9), ("learning-quantity check", 12)], width=100)
        T.eq("%s: 12 training-step parts (steps 1..12)" % arm,
             [p["step"] for p in parts if p["arm"] == arm and p["part"] == "training step"], list(range(1, 13)), width=100)
        T.eq("%s: event accounting at step 6 == the step-6 check's accounting (same point of the loop)" % arm,
             r["events"][0]["accounting"], r["checks"][1]["accounting"], width=100)
        if code == "A":
            d = [(e["loss"] - e["ce"], e["kl"]) for e in r["log"]]
            lam_ls = sum(x * y for x, y in d) / sum(y * y for _, y in d)
            res1 = max(abs(x - 1.0 * y) for x, y in d)
            res_half = max(abs(x - 0.5 * y) for x, y in d)
            print("  %s: loss - ce vs kl per step: %s" % (arm, ["%.3e/%.3e" % (x, y) for x, y in d]))
            print("  %s: least-squares lambda = %.4f; max |loss - ce - 1.0 kl| = %.3e (float32 ulp at 12: %.3e); "
                  "with lambda 0.5: %.3e" % (arm, lam_ls, res1, ULP, res_half))
            T.true("%s: loss = ce + 1.0 x kl within one float32 ulp at every step (lambda 1)" % arm, res1 <= ULP, width=100)
            T.true("%s: lambda 0.5 does not fit (residual > 10 ulp)" % arm, res_half > 10 * ULP, width=100)
            T.true("%s: least-squares lambda within 1 +- 0.02" % arm, abs(lam_ls - 1) < 0.02, width=100)
            T.eq("%s: 4 anchor documents (512 anchor tokens) per step" % arm,
                 {(len(e["anchor_docs"]), e["anchor_tokens"]) for e in r["log"]}, {(4, 512)}, width=100)
            T.eq("%s: frozen base copy unchanged (before == after == base_state_sha256)" % arm,
                 r["frozen_sha256"], [rec["base_state_sha256"]] * 2, width=100)
        else:
            T.eq("%s: no anchor term (loss == ce, no kl key)" % arm,
                 (all(e["loss"] == e["ce"] for e in r["log"]), any("kl" in e for e in r["log"])), (True, False), width=100)
        ck = r["events"][0]["checkpoint"]
        p = os.path.join(work, "gpu_trial", "checkpoints", os.path.basename(ck["path"]))
        T.eq("%s: checkpoint file %s exists with the recorded byte count (not loaded)" % (arm, os.path.basename(p)),
             (os.path.dirname(ck["path"]) == os.path.join(work, "gpu_trial", "checkpoints"), os.path.getsize(p) if os.path.exists(p) else None),
             (True, ck["bytes"]), width=100)
    rl = rec["reload"]
    T.eq("reload: the F step-6 checkpoint", rl["checkpoint"], rec["runs"]["trial_F-seed909"]["events"][0]["checkpoint"], width=100)
    T.eq("reload: state_sha256 after reload == saved; equal True",
         (rl["state_sha256_reloaded"], rl["equal"]), (rl["checkpoint"]["state_sha256"], True), width=100)
    tail = [(p["part"], p["arm"]) for p in parts[-2:]]
    T.eq("last two parts: reload (F), TEST-code-path evaluation (F)", tail,
         [("reload", "trial_F-seed909"), ("TEST-code-path evaluation", "trial_F-seed909")], width=100)
    tp = rec["test_code_path"]
    T.eq("test_code_path.files == {qa: dev_qa.jsonl, d1: general_dev.jsonl, d2: d2_dev.jsonl}", tp["files"],
         {"qa": "dev_qa.jsonl", "d1": "general_dev.jsonl", "d2": "d2_dev.jsonl"}, width=100)
    T.eq("test_code_path.parts == the N parts (qa, em, cb, d1, d2)", tp["parts"], ["qa", "em", "cb", "d1", "d2"], width=100)
    txt = raw.decode("utf-8")
    hits = {f: txt.count(f) for f in TEST_FILES}
    T.eq("TEST data file names in the record text: none", hits, {f: 0 for f in TEST_FILES}, width=100)
    T.eq("device: smoke CPU, host vm; gpu_seconds None (smoke: no GPU clock)",
         (rec["device"]["name"], rec["device"]["hostname"], rec["gpu_seconds"]), ("cpu (smoke)", "vm", None), width=100)
    clk = json.loads(git_blob("HEAD", V1B + "/gpu_trial/gpu_clock.json", repo))
    T.eq("gpu_trial/gpu_clock.json: smoke label, no clock", clk, {"label": "SMOKE — NOT A RESULT", "note": "smoke: no GPU clock"}, width=100)
    # data of the trial: the generated files == the reference hashes and the record's hashes
    ddir = os.path.join(work, "gpu_trial", "data")
    files = sorted(x for x in os.listdir(ddir) if x != "LABEL.txt")
    T.eq("trial data dir: the 9 generated files + pilot_facts.jsonl, nothing else", files,
         sorted(list(GENERATED) + ["pilot_facts.jsonl"]), width=100)
    for f in GENERATED:
        got = canonical_sha_of_file(os.path.join(ddir, f))
        T.eq("  %s: canonical sha256 == record files[%s].canonical_sha256" % (f, f), got,
             rec["data_hashes"]["files"][f]["canonical_sha256"], width=100)
    # no TEST anywhere: the work dir and the repository history
    found = []
    for root, dirs, fs in os.walk(work):
        if "/.git" in root or root.endswith(".git"):
            continue
        found += [os.path.join(root, f) for f in fs if f in TEST_FILES]
    T.eq("work dir %s: no TEST data file (walk)" % work, found, [], width=100)
    revs, paths = repo_paths_all_commits(repo)
    T.eq("%s: no TEST data file in any of %d commits" % (os.path.basename(repo), len(revs)),
         [p for p in paths if os.path.basename(p) in TEST_FILES], [], width=100)
    print()
    return rec


d = clone_dirs()
r1 = check_record("trial", d["trial"], TRIAL_WORK)
r2 = check_record("smoke", d["smoke"], SMOKE_WORK)
print("== G-cmp. the two trial records (same seed, same code, CPU): information only, not a protocol requirement")
for arm in WANT_ORDER:
    a, b = r1["runs"][arm], r2["runs"][arm]
    print("  %-26s loss logs equal %s; a_q equal %s; step-6 checkpoint state_sha256 equal %s" % (
        arm, [e["loss"] for e in a["log"]] == [e["loss"] for e in b["log"]],
        [c["a_q"] for c in a["checks"]] == [c["a_q"] for c in b["checks"]],
        a["events"][0]["checkpoint"]["state_sha256"] == b["events"][0]["checkpoint"]["state_sha256"]))
T.summary("PART G")
