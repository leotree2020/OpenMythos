#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 3 (ruling item 5, V1-I35): the TEST
memory pre-check before the marker. NO TEST DATA IS GENERATED, READ OR COUNTED: every "TEST" row below is a copy of a
DEV row of the copy of --work/data (canonical hashes = frozen references, id_1_precheck), possibly with filler text or
ids added, held in memory only (no file named like a TEST file is written).

Expected values, computed by the auditor (id_lib; nothing of evaluate.py / pipeline.py is used for them):
  QA = encode(chat(q) + 'The answer is' + ' ' + c), the 4 candidates of every question (candidates.json order),
  questions in dev_qa.jsonl order; D1 = the stored ids of every window; D2 = encode(chat(p) + 'The answer is');
  the largest batch of a part = max over consecutive slices of its batch size of len(slice) x longest sequence;
  batch sizes QA 64, D1 16, D2 32 (the request); over = TEST > 3/2 x DEV, exact (Fraction).
Objects under test: evaluate.part_sequences, part_batch_sizes, batch_token_load, test_load_check;
pipeline.test_load_precheck; evaluate.evaluate_model (the inputs it actually passes to a model, recorded by a forward
pre-hook on the auditor's random small model); the position of test_load_precheck in pipeline.test_evaluate (ast).
 (a) DEV: the auditor's three values; Executor's part_sequences equal the auditor's sequences.
 (b) evaluate_model feeds the model exactly the auditor's sequences, in order, in consecutive slices of the part's
     batch size (small DEV subset, batch_size 8 -> QA 8, D1 2, D2 4); every evaluate_model call of the source uses the
     default batch size (64) and part_batch_sizes() is {qa 64, cb 64, d1 16, d2 32, em 32}.
 (c) test_load_check with TEST = copies of every DEV row: dev = test = the auditor's values, nothing over.
 (d) constructed copies: D2 exactly 1.5 x DEV (not over) and 1.5 x DEV + 16 (over); a QA and a D1 case above the bound;
     a smaller TEST; Executor's {dev, test, over} against the auditor's for every part.
 (e) pipeline.test_load_precheck: within the bound it logs one line of counts only and returns; above the bound it
     raises ProtocolStop(None, BLOCKED) naming the part and the counts; neither the log nor the message holds TEST text
     (a sentinel string put in every TEST copy's question / prompt).
 (f) ast of pipeline.test_evaluate: test_load_precheck after TG.authorize and ST12 (D.verify), after the TEST rows are
     read, before cpu_base_model, r.before_run (the GPU clock), r.base_model and TG.begin_test_evaluation (the marker);
     called once in the source, only there; test_load_check only in test_load_precheck; run_test_evaluate returns
     before final_record for a stop without a code before the marker; the TEST read is at the same place as in HEAD.
Usage: id_3_testload.py <data copy dir> <inputs dir>
"""
import ast
import os
import re
import subprocess
import sys
from fractions import Fraction
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import id_lib as L  # noqa: E402

BS = {"qa": 64, "d1": 16, "d2": 32}
FILES = {"dev": ("dev_qa.jsonl", "general_dev.jsonl", "d2_dev.jsonl"),
         "test": ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")}
SENTINEL = "QZXJSENTINELWQ"
RATIO = Fraction(3, 2)


def main(data_dir, inputs):
    import torch
    torch.set_num_threads(4)
    bad, n = [], 0

    def check(cond, what):
        nonlocal n
        n += 1
        print(("  OK   " if cond else "  FAIL ") + what)
        if not cond:
            bad.append(what)

    at = L.AuditorTokenizer(inputs)
    dev = L.load_data(data_dir)
    print("DEV copy: %s" % ", ".join("%s %d rows" % (k, len(v)) for k, v in dev.items()))
    mine = L.part_inputs(at, dev, *FILES["dev"])
    V = {p: L.largest_batch(mine[p], BS[p]) for p in BS}

    # ------------------------------------------------------------------------------------------------ (a)
    print("\n(a) DEV, the auditor's values (sequences; longest; largest batch = batch size x longest sequence)")
    for p in BS:
        print("  %s: %d sequences, longest %d, batch size %d, largest batch %d" % (
            p, len(mine[p]), max(len(s) for s in mine[p]), BS[p], V[p]))
    X = L.executor(inputs)
    EV, tok, ev = X["EV"], X["tok"], X["contract"].evaluation
    for p in BS:
        ex = EV.part_sequences(tok, dev, "dev", p, ev)
        check(ex == mine[p], "Executor's part_sequences(dev, %s) = the auditor's sequences (%d)" % (p, len(ex)))
        check(EV.batch_token_load(ex, BS[p]) == V[p], "Executor's batch_token_load(%s, %d) = %d (auditor %d)" % (
            p, BS[p], EV.batch_token_load(ex, BS[p]), V[p]))

    # ------------------------------------------------------------------------------------------------ (b)
    print("\n(b) the inputs evaluate_model passes to a model (forward pre-hook), small DEV subset, batch_size 8")
    check(EV.part_batch_sizes() == {"qa": 64, "cb": 64, "d1": 16, "d2": 32, "em": 32} and EV.BATCH_SIZE == 64,
          "part_batch_sizes() = %s, BATCH_SIZE %s" % (EV.part_batch_sizes(), EV.BATCH_SIZE))
    small = dict(dev, **{"dev_qa.jsonl": dev["dev_qa.jsonl"][:9], "general_dev.jsonl": dev["general_dev.jsonl"][:5],
                         "d2_dev.jsonl": dev["d2_dev.jsonl"][:7]})
    mine_small = L.part_inputs(at, small, *FILES["dev"])
    model = L.tiny_model(inputs, 5, "eager")
    fed = []

    def hook(mod, args, kw):
        x, m = kw["input_ids"], kw["attention_mask"]
        fed.append([[int(t) for t, k in zip(row, mrow) if int(k) == 1] for row, mrow in zip(x.tolist(), m.tolist())])
        return None
    h = model.register_forward_pre_hook(hook, with_kwargs=True)
    from metrix_e1v1 import mode as M
    for p, sub in (("qa", 8), ("d1", 2), ("d2", 4)):
        fed.clear()
        EV.evaluate_model(model, tok, small, None, ev, M.smoke_mode(2), "cpu", parts=(p,), batch_size=8)
        flat = [s for b in fed for s in b]
        sizes = [len(b) for b in fed]
        exp_sizes = [min(sub, len(mine_small[p]) - i) for i in range(0, len(mine_small[p]), sub)]
        check(flat == mine_small[p] and sizes == exp_sizes,
              "%s: the %d rows fed (unpadded by the attention mask) = the auditor's sequences in order; batch sizes %s "
              "(expected %s)" % (p, len(flat), sizes, exp_sizes))
    h.remove()
    calls = []
    for rel in subprocess.run(["git", "-C", L.REPO, "ls-files", "metrix/e1-v1/src", "metrix/e1-v1/run_v1.py"],
                              capture_output=True, text=True).stdout.split():
        if not rel.endswith(".py"):
            continue
        for node in ast.walk(ast.parse(open(os.path.join(L.REPO, rel), encoding="utf-8").read())):
            if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("evaluate_model"):
                calls.append((rel, node.lineno, [k.arg for k in node.keywords]))
    print("  evaluate_model calls in the source: %d" % len(calls))
    for c in calls:
        print("    %s:%d keywords %s" % c)
    check(bool(calls) and all("batch_size" not in kw for _, _, kw in calls),
          "no evaluate_model call of the source passes batch_size (64 everywhere)")

    # ------------------------------------------------------------------------------------------------ (c)
    def run_case(label, test_rows, expect_over):
        data = dict(dev, **dict(zip(FILES["test"], test_rows)))
        mt = L.part_inputs(at, data, *FILES["test"])
        T = {p: L.largest_batch(mt[p], BS[p]) for p in BS}
        exp = {p: {"batch_size": BS[p], "dev": V[p], "test": T[p], "over": Fraction(T[p]) > RATIO * V[p]} for p in BS}
        got = EV.test_load_check(tok, data, ev)
        ok = got == exp and [p for p in BS if exp[p]["over"]] == expect_over
        check(ok, "%s: Executor %s | auditor %s | over expected %s" % (
            label, {p: (x["dev"], x["test"], x["over"]) for p, x in got.items()},
            {p: (x["dev"], x["test"], x["over"]) for p, x in exp.items()}, expect_over))
        return data, exp

    print("\n(c) test_load_check with TEST = copies of every DEV row")
    copies = [list(dev["dev_qa.jsonl"]), list(dev["general_dev.jsonl"]), list(dev["d2_dev.jsonl"])]
    run_case("copies of DEV", copies, [])

    # ------------------------------------------------------------------------------------------------ (d)
    print("\n(d) constructed copies")

    def extend_prompt(row, key, target, ctx_len):
        """A copy of `row` whose key text is extended with ' x' until ctx_len(text) == target (exactly)."""
        base = row[key]
        k = 0
        while True:
            t = base + " x" * k
            ln = ctx_len(t)
            if ln == target:
                return dict(row, **{key: t}), k
            if ln > target:
                raise SystemExit("cannot reach %d tokens exactly (k %d gives %d)" % (target, k, ln))
            k += max(1, target - ln)

    d2len = lambda t: len(at.d2_context(t))   # noqa: E731
    target = Fraction(3, 2) * V["d2"] / 16
    print("  D2: DEV largest batch %d; 1.5 x = %s = 16 x %s" % (V["d2"], RATIO * V["d2"], target))
    check(target.denominator == 1, "1.5 x the DEV D2 value is 16 x an integer (%s)" % target)
    for L_, over in ((int(target), []), (int(target) + 1, ["d2"])):
        first, k = extend_prompt(dev["d2_dev.jsonl"][0], "prompt", L_, d2len)
        d2 = [first] + list(dev["d2_dev.jsonl"][1:16])
        print("  D2 case: 16 DEV items, the first prompt + ' x' x %d -> context %d tokens; TEST value 16 x %d = %d "
              "(%s x DEV)" % (k, L_, L_, 16 * L_, Fraction(16 * L_, V["d2"])))
        run_case("D2 %s 1.5 x DEV" % ("exactly" if not over else "above"), [copies[0], copies[1], d2], over)
    qlen = lambda t: max(len(x) for x in at.qa_inputs(t, dev["candidates.json"][dev["dev_qa.jsonl"][0]["fact_id"]]))  # noqa: E731
    q0 = dev["dev_qa.jsonl"][0]
    qmax = max(len(s) for s in mine["qa"])
    qfirst, k = extend_prompt(q0, "question", 2 * qmax, qlen)
    run_case("QA: question 0 + ' x' x %d (longest input %d = 2 x DEV's longest)" % (k, 2 * qmax),
             [[qfirst] + copies[0][1:], copies[1], copies[2]], ["qa"])
    w0 = dict(dev["general_dev.jsonl"][0])
    w0["ids"] = (list(w0["ids"]) * 3)[:2 * max(len(s) for s in mine["d1"])]
    run_case("D1: window 0 with %d ids (2 x DEV's longest)" % len(w0["ids"]), [copies[0], [w0] + copies[1][1:], copies[2]],
             ["d1"])
    run_case("smaller TEST (first 10 questions, 3 windows, 5 items)",
             [copies[0][:10], copies[1][:3], copies[2][:5]], [])

    # ------------------------------------------------------------------------------------------------ (e)
    print("\n(e) pipeline.test_load_precheck: messages hold counts only")
    from metrix_e1v1 import pipeline as P
    from metrix_e1v1.errors import ProtocolStop
    s_qa = [dict(q, question=q["question"] + " " + SENTINEL) for q in copies[0]]
    s_d2 = [dict(it, prompt=it["prompt"] + " " + SENTINEL) for it in copies[2]]
    logs = []
    r = SimpleNamespace(tok=tok, contract=X["contract"], log=logs.append)
    load = P.test_load_precheck(r, dict(dev, **dict(zip(FILES["test"], [s_qa, copies[1], s_d2]))))
    fmt = (r"^TEST memory pre-check, largest batch as batch size x longest sequence \(TEST must be <= 3/2 x DEV\): "
           r"qa DEV (\d+), TEST (\d+); d1 DEV (\d+), TEST (\d+); d2 DEV (\d+), TEST (\d+)$")
    m = re.match(fmt, logs[0]) if len(logs) == 1 else None
    print("  log:", logs)
    check(m is not None and not any(x["over"] for x in load.values()),
          "within the bound: one log line of the count-only format, nothing over, returned")
    check(m is not None and [int(g) for g in m.groups()][::2] == [V["qa"], V["d1"], V["d2"]],
          "the logged DEV counts are the auditor's %s" % [V["qa"], V["d1"], V["d2"]])
    check(SENTINEL not in "".join(logs), "the sentinel of the TEST copies is not in the log")
    first, _ = extend_prompt(s_d2[0], "prompt", int(target) + 50, d2len)
    logs.clear()
    try:
        P.test_load_precheck(r, dict(dev, **dict(zip(FILES["test"], [s_qa, copies[1], [first] + s_d2[1:16]]))))
        check(False, "above the bound: ProtocolStop raised")
    except ProtocolStop as e:
        msg = str(e)
        print("  log:", logs)
        print("  exception:", msg)
        check(e.stop is None and e.status == "BLOCKED", "above the bound: ProtocolStop(stop None, status BLOCKED)")
        check(re.match(r"^BLOCKED: TEST not started \(no marker written\): the largest TEST batch of d2 is above 3/2 x "
                       r"DEV's \(d2 DEV \d+, TEST \d+\); report to the Owner \(Review Gate ruling 2026-12-02 item 5\)$",
                       msg) is not None, "the message names the part and two counts only")
        check(SENTINEL not in msg + "".join(logs) and re.match(fmt, logs[0]) is not None,
              "neither the message nor the log holds the sentinel; the log line has the count-only format")

    # ------------------------------------------------------------------------------------------------ (f)
    print("\n(f) the position of test_load_precheck (ast of the review tree's pipeline.py)")
    src = open(os.path.join(L.V1, "src/metrix_e1v1/pipeline.py"), encoding="utf-8").read()
    tree = ast.parse(src)
    fns = {f.name: f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef)}
    te = fns["test_evaluate"]

    def first_line(fn, pred):
        lines = [c.lineno for c in ast.walk(fn) if isinstance(c, ast.Call) and pred(ast.unparse(c.func), c)]
        return min(lines) if lines else None
    pos = {
        "TG.authorize": first_line(te, lambda f, c: f == "TG.authorize"),
        "D.verify (ST12)": first_line(te, lambda f, c: f == "D.verify"),
        "TEST rows read (FZ.read_jsonl of tdir)": first_line(te, lambda f, c: f == "FZ.read_jsonl"),
        "test_load_precheck": first_line(te, lambda f, c: f == "test_load_precheck"),
        "cpu_base_model": first_line(te, lambda f, c: f == "cpu_base_model"),
        "r.before_run (GPU clock)": first_line(te, lambda f, c: f == "r.before_run"),
        "r.base_model": first_line(te, lambda f, c: f == "r.base_model"),
        "TG.begin_test_evaluation (marker)": first_line(te, lambda f, c: f == "TG.begin_test_evaluation"),
        "E.evaluate_model": first_line(te, lambda f, c: f == "E.evaluate_model"),
    }
    for k, v in pos.items():
        print("  %-40s line %s" % (k, v))
    order = list(pos)
    check(all(pos[k] is not None for k in order) and [pos[k] for k in order] == sorted(pos[k] for k in order),
          "order: authorize < ST12 < TEST read < test_load_precheck < cpu_base_model < GPU clock < N on the device < "
          "marker < TEST evaluation")
    top = [s for s in te.body]
    idx = next(i for i, s in enumerate(top) if "test_load_precheck(" in ast.unparse(s))
    check(isinstance(top[idx], ast.Expr), "test_load_precheck is an unconditional top-level statement of test_evaluate "
                                          "(statement %d)" % idx)
    all_calls = {}
    for rel in ("src/metrix_e1v1/pipeline.py", "src/metrix_e1v1/evaluate.py", "src/metrix_e1v1/testgate.py",
                "src/metrix_e1v1/test_data.py", "run_v1.py"):
        t = ast.parse(open(os.path.join(L.V1, rel), encoding="utf-8").read())
        for f in [x for x in ast.walk(t) if isinstance(x, ast.FunctionDef)]:
            for c in ast.walk(f):
                if isinstance(c, ast.Call):
                    nm = ast.unparse(c.func).split(".")[-1]
                    if nm in ("test_load_precheck", "test_load_check", "part_sequences", "batch_token_load"):
                        all_calls.setdefault(nm, []).append("%s:%s" % (rel, f.name))
    print("  callers:", all_calls)
    check(all_calls.get("test_load_precheck") == ["src/metrix_e1v1/pipeline.py:test_evaluate"]
          and all_calls.get("test_load_check") == ["src/metrix_e1v1/pipeline.py:test_load_precheck"]
          and sorted(set(all_calls.get("part_sequences", []))) == ["src/metrix_e1v1/evaluate.py:test_load_check"],
          "test_load_precheck only in test_evaluate; test_load_check only in test_load_precheck; part_sequences only "
          "in test_load_check")
    rte = ast.unparse(fns["run_test_evaluate"])
    check(re.search(r"if not began:\s+if not isinstance\(e, ProtocolStop\):\s+raise\s+if code is None:\s+r\.log\([^\n]*"
                    r"\)\s+return \(False, e\.status\)", rte) is not None and rte.index("return (False, e.status)")
          < rte.index("final_record("), "run_test_evaluate: a stop without a code before the marker logs and returns "
                                         "(False, status) before final_record (nothing written)")
    head = subprocess.run(["git", "-C", L.REPO, "show", "HEAD:metrix/e1-v1/src/metrix_e1v1/pipeline.py"],
                          capture_output=True, text=True).stdout
    hte = next(f for f in ast.walk(ast.parse(head)) if isinstance(f, ast.FunctionDef) and f.name == "test_evaluate")
    hs = [ast.unparse(s) for s in hte.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    ns = [ast.unparse(s) for s in te.body if not (isinstance(s, ast.Expr) and isinstance(s.value, ast.Constant))]
    added = [s for s in ns if s not in hs]
    removed = [s for s in hs if s not in ns]
    print("  top-level statements of test_evaluate added since HEAD: %s; removed: %s" % (added, removed))
    check(added == ["test_load_precheck(r, data)"] and not removed,
          "the only change of test_evaluate's statements is the added test_load_precheck(r, data); the TEST read "
          "and every other statement are those of HEAD")
    i_read = next(i for i, s in enumerate(ns) if "FZ.read_jsonl" in s)
    h_read = next(i for i, s in enumerate(hs) if "FZ.read_jsonl" in s)
    check(ns[:i_read + 1] == hs[:h_read + 1], "statements up to the TEST read are identical to HEAD's (%d)" % (i_read + 1))
    print("\nRESULT item 3: %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
