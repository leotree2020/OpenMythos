#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 4 (a) and (c) (ruling items 3a, 3b, 4;
V1-I34): the preflight's in-training evaluation and the 0.80 memory judgement. Item 4 (b) reads the drill clone:
id_4b_preflight_record.py. CPU only; the auditor's random small model; no TEST.

(a) "exactly the code path of a formal dose point":
  static (ast of the review tree): train.train_run calls on_dose_point at exactly one place; that call is inside
  `if k in points and s == last_of_pass[k]` -> `if on_dose_point is not None`, whose statements (no branch on the mode)
  are, in order: the random states saved, the last step's tensors dropped, release_gradients, _versions, model.eval(),
  `with torch.no_grad(): on_dose_point(...)`, model.train(), empty_cache, the random-stream check, the
  parameter / optimizer-state check; the preflight's points are {last pass of the truncated plan: None} only with a
  callback, and last_of_pass is built from the truncated plan (so the call comes after step 20 also when pass 1 has
  more than 20 steps, as in the formal preflight); pipeline.step2 passes on_dose_point=preflight_probe(r), whose probe
  calls r.evaluate(event["model"]) without keywords; Run.train's handler calls the same Run.evaluate with
  with_s_mapping=(method == "S"), i.e. False for F, L, A; Run.evaluate -> evaluate.evaluate_model.
  dynamic (the Executor's train.train_run of the working tree = review tree, as the object under test, on the
  auditor's random small model and the copy of --work/data): a spy callback records the calling frame (file, line),
  model.training, torch.is_grad_enabled(), whether every trainable gradient is None, the step and dose_index --
  preflight of F, L, A (smoke reductions with the preflight's 20 steps) and the dose points of a smoke run of F, L, A:
  expected one call per preflight at step 20 with dose_index None, every call from the same line, eval mode, no
  gradient mode, gradients released.
  training unchanged (ruling 3a): smoke runs of F, L, A with a callback that runs a real DEV evaluation
  (evaluate.evaluate_model, QA / D1 / D2 of a small subset) against the same runs without a callback, and against
  HEAD's train_run (git show HEAD:...train.py, loaded from a scratch copy) with the same evaluating callback: every
  log entry (step, pass, lr, rows, tokens, ce, loss, kl, grad_norm) and the final trainable parameters (the auditor's
  SHA-256 of their float32 bytes) equal.
(c) compute.preflight_memory_check (object under test) against the auditor's judgement on made-up inputs: per method
  max_memory_reserved = the larger of the two windows (same for allocated); over = reserved > 4/5 x total, exact
  (Fraction); measured only when the total and every window are given; the bound 4/5 x total.
Usage: id_4_memory.py <data copy dir> <inputs dir> <scratch dir>
"""
import ast
import hashlib
import importlib.util
import inspect
import os
import subprocess
import sys
from fractions import Fraction

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import id_lib as L  # noqa: E402

NINE = ("facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
        "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl")


def main(data_dir, inputs, scratch):
    import torch
    torch.set_num_threads(4)
    bad, n = [], 0

    def check(cond, what):
        nonlocal n
        n += 1
        print(("  OK   " if cond else "  FAIL ") + what)
        if not cond:
            bad.append(what)

    # ------------------------------------------------------------------------------------------ (a) static
    print("(a) static: the review tree's train.train_run and pipeline (ast)")
    tsrc = open(os.path.join(L.V1, "src/metrix_e1v1/train.py"), encoding="utf-8").read()
    psrc = open(os.path.join(L.V1, "src/metrix_e1v1/pipeline.py"), encoding="utf-8").read()
    tfn = {f.name: f for f in ast.walk(ast.parse(tsrc)) if isinstance(f, ast.FunctionDef)}
    pfn = {f.name: f for f in ast.walk(ast.parse(psrc)) if isinstance(f, ast.FunctionDef)}
    tr = tfn["train_run"]
    parents = {}
    for p in ast.walk(tr):
        for c in ast.iter_child_nodes(p):
            parents[c] = p
    cb_calls = [c for c in ast.walk(tr) if isinstance(c, ast.Call) and isinstance(c.func, ast.Name)
                and c.func.id == "on_dose_point"]
    check(len(cb_calls) == 1, "train_run calls on_dose_point at exactly one place (line %s)" % [c.lineno for c in cb_calls])
    chain, x = [], cb_calls[0]
    while x in parents:
        x = parents[x]
        if isinstance(x, (ast.If, ast.With, ast.For)):
            chain.append(x)
    tests = [ast.unparse(c.test) for c in chain if isinstance(c, ast.If)]
    print("  enclosing conditions (inner to outer):", tests)
    check(tests == ["on_dose_point is not None", "k in points and s == last_of_pass[k]"],
          "the call is inside `if on_dose_point is not None` inside `if k in points and s == last_of_pass[k]`")
    blk = next(c for c in chain if isinstance(c, ast.If) and ast.unparse(c.test) == "on_dose_point is not None")
    stm = [ast.unparse(s).split("\n")[0] for s in blk.body]
    for s in stm:
        print("    | " + s)
    want = ["p0 = time.perf_counter()", "before = _rng_state(device)", "logits = ce = loss = lb = lt = kl = None",
            "release_gradients(params, device)", "versions = _versions(params, opt)", "model.eval()",
            "with torch.no_grad():", "model.train()", "if torch.device(device).type == 'cuda':",
            "if not _same_rng(before, _rng_state(device)):", "if _versions(params, opt) != versions:"]
    check([s for s in stm if s in want] == want, "the block's statements in this order: %s" % want)
    names = {n_.id for s in blk.body for n_ in ast.walk(s) if isinstance(n_, ast.Name)} | \
            {n_.attr for s in blk.body for n_ in ast.walk(s) if isinstance(n_, ast.Attribute)}
    check("timing_only" not in names and "mode" not in names,
          "nothing in the block depends on the mode (no `mode` / `timing_only`)")
    rgf = tfn["release_gradients"]
    rg = "\n".join(ast.unparse(s_) for s_ in rgf.body if not (isinstance(s_, ast.Expr) and isinstance(s_.value, ast.Constant)))
    print("  release_gradients body (docstring dropped): " + rg.replace("\n", " | "))
    check("p.grad = None" in rg and "torch.cuda.empty_cache()" in rg and "opt" not in rg and "state" not in rg,
          "release_gradients sets every trainable gradient to None and empties the CUDA cache; no optimizer / state")
    trs = ast.unparse(tr)
    i_trunc = trs.index("plan = plan[:mode.preflight_steps]")
    i_points = trs.index("points = {plan[-1][1]: None} if on_dose_point is not None else {}")
    i_last = trs.index("last_of_pass = {k: s for s, k, _ in plan}")
    check(i_trunc < i_points < i_last, "preflight: plan truncated to preflight_steps, then points = {last pass of the "
                                       "truncated plan: None} (with a callback), then last_of_pass from the truncated plan")
    s2 = ast.unparse(pfn["step2"])
    pp = ast.unparse(pfn["preflight_probe"])
    rt = ast.unparse(next(f for f in ast.walk(ast.parse(psrc)) if isinstance(f, ast.FunctionDef) and f.name == "train"))
    rev = ast.unparse(next(f for f in ast.walk(ast.parse(psrc)) if isinstance(f, ast.FunctionDef) and f.name == "evaluate"))
    dph = ast.unparse(tfn["dose_point_handler"])
    check("probe = preflight_probe(r)" in s2 and "on_dose_point=probe)" in s2,
          "step2: train_run(..., on_dose_point=preflight_probe(r)) for each of F, L, A")
    check("r.evaluate(event['model'])" in pp, "preflight_probe: r.evaluate(event['model']) (no keywords)")
    check("lambda m: self.evaluate(m, with_s_mapping=spec.method == 'S')" in rt and "on_dose_point=handler" in rt
          and "ev = evaluate(event['model'])" in dph,
          "Run.train: dose_point_handler(..., lambda m: self.evaluate(m, with_s_mapping=spec.method == 'S'), ...) "
          "-> evaluate(event['model']); with_s_mapping False for F, L, A")
    check("return E.evaluate_model(model, self.tok, self.rows, self.fz.templates, self.contract.evaluation, self.mode, "
          "self.device, **kw)" in rev, "Run.evaluate -> evaluate.evaluate_model(..., self.mode, ...) (the Run's mode)")

    # ------------------------------------------------------------------------------------------ (a) dynamic
    print("\n(a) dynamic: the Executor's train_run (object under test) on the auditor's random small model")
    X = L.executor(inputs)
    from metrix_e1v1 import mode as M
    from metrix_e1v1 import stops as STP
    from metrix_e1v1 import train as T
    EV, tok, contract = X["EV"], X["tok"], X["contract"]
    data = {f: L.read_rows(os.path.join(data_dir, f)) for f in NINE}
    small = dict(data, **{"dev_qa.jsonl": data["dev_qa.jsonl"][:8], "general_dev.jsonl": data["general_dev.jsonl"][:4],
                          "d2_dev.jsonl": data["d2_dev.jsonl"][:4]})
    guard = STP.MarginGuard("(auditor: no repository)", None, None, None)
    sp = M.smoke_preflight_mode(M.smoke_mode(2, 1), contract)
    print("  preflight mode (smoke reductions): preflight_steps %s, timing_only %s; contract.preflight_steps %s" % (
        sp.preflight_steps, sp.timing_only, contract.preflight_steps))
    tfile = os.path.realpath(T.__file__)
    calls = {}

    def spy(tag):
        def cb(event):
            fr = inspect.stack()[1]
            params = [p for p in event["model"].parameters() if p.requires_grad]
            calls.setdefault(tag, []).append({"site": (os.path.realpath(fr.filename), fr.lineno), "step": event["step"],
                                              "dose_index": event["dose_index"], "training": event["model"].training,
                                              "grad_enabled": torch.is_grad_enabled(),
                                              "grads_none": all(p.grad is None for p in params)})
            return {}
        return cb

    for m in ("F", "L", "A"):
        T.train_run(L.tiny_model(inputs, 7), tok, data, T.RunSpec(m, 101), contract, sp, "cpu", on_dose_point=spy("pre-" + m))
        T.train_run(L.tiny_model(inputs, 7), tok, data, T.RunSpec(m, 101), contract, M.smoke_mode(2), "cpu",
                    on_dose_point=spy("dose-" + m), margin=guard)
    sites = {c["site"] for v in calls.values() for c in v}
    for tag, v in calls.items():
        print("  %-7s %2d call(s): steps %s, dose_index %s; site %s" % (tag, len(v), [c["step"] for c in v],
                                                                      [c["dose_index"] for c in v], sorted({c["site"][1] for c in v})))
    for m in ("F", "L", "A"):
        v = calls.get("pre-" + m, [])
        check(len(v) == 1 and v[0]["step"] == contract.preflight_steps == 20 and v[0]["dose_index"] is None,
              "preflight %s: exactly one call, after step 20, dose_index None" % m)
        d = calls.get("dose-" + m, [])
        check(len(d) == len(contract.dose.passes) and [c["dose_index"] for c in d] == list(range(1, len(d) + 1)),
              "smoke run %s: one call per dose point (%d), dose_index 1..%d" % (m, len(d), len(d)))
    allc = [c for v in calls.values() for c in v]
    check(len(sites) == 1 and next(iter(sites))[0] == tfile,
          "every call (preflight and dose points, F, L, A) comes from the same line of train.py: %s" % sorted(sites))
    check(all(not c["training"] and not c["grad_enabled"] and c["grads_none"] for c in allc),
          "every call: eval mode, no gradient mode, every trainable gradient None (%d calls)" % len(allc))

    # training unchanged by the evaluations (ruling 3a), and the same as HEAD's train_run
    head_src = subprocess.run(["git", "-C", L.REPO, "show", "HEAD:metrix/e1-v1/src/metrix_e1v1/train.py"],
                              capture_output=True, check=True).stdout
    hp = os.path.join(scratch, "id_head_train_fc5d0501.py")
    with open(hp, "wb") as f:
        f.write(head_src)
    spec = importlib.util.spec_from_file_location("metrix_e1v1._id_head_train", hp)
    HT = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(HT)
    print("  HEAD train.py: sha256 %s, loaded as %s" % (L.sha_file(hp), HT.__name__))

    def evaluating(event):
        ev = EV.evaluate_model(event["model"], tok, small, None, contract.evaluation, M.smoke_mode(2), "cpu",
                               parts=("qa", "d1", "d2"))
        return {"n": len(ev["qa"]) + len(ev["d1"]) + len(ev["d2"])}

    def fingerprint(res, model):
        keys = ("step", "pass", "lr", "rows", "fact_tokens", "ce", "loss", "kl", "anchor_docs", "anchor_tokens", "grad_norm")
        log = [tuple(repr(e.get(k)) for k in keys) for e in res.log]
        h = hashlib.sha256()
        for nm, p in model.named_parameters():
            if p.requires_grad:
                h.update(nm.encode())
                h.update(p.detach().to(torch.float32).contiguous().numpy().tobytes())
        return log, h.hexdigest()

    for m in ("F", "L", "A"):
        out = {}
        for tag, fn, cb in (("new+eval", T.train_run, evaluating), ("new", T.train_run, None),
                            ("HEAD+eval", HT.train_run, evaluating)):
            model = L.tiny_model(inputs, 9)
            res = fn(model, tok, data, T.RunSpec(m, 202), contract, M.smoke_mode(2), "cpu", on_dose_point=cb,
                     margin=guard)
            out[tag] = fingerprint(res, model) + (len(res.dose_points),)
        a, b, c = out["new+eval"], out["new"], out["HEAD+eval"]
        print("  %s: %d steps; final trainable parameters sha256 new+eval %s new %s HEAD+eval %s; dose points %s" % (
            m, len(a[0]), a[1][:16], b[1][:16], c[1][:16], (a[2], b[2], c[2])))
        check(a[0] == b[0] and a[1] == b[1], "%s: the evaluations at the dose points change no log entry and no "
                                             "trainable parameter (with vs without the evaluating callback)" % m)
        check(a[0] == c[0] and a[1] == c[1], "%s: the review tree's train_run = HEAD's train_run (same evaluating "
                                             "callback): every log entry and the final parameters" % m)

    # ------------------------------------------------------------------------------------------ (c)
    print("\n(c) compute.preflight_memory_check against the auditor's judgement")
    from metrix_e1v1 import compute as CP
    check(CP.PREFLIGHT_MEMORY_FRACTION == Fraction(4, 5), "PREFLIGHT_MEMORY_FRACTION = 4/5")

    def mine(windows, total):
        measured = total is not None and all(w.get(k) is not None for w in windows.values() for k in ("steps", "evaluation"))
        out = {"measured": measured, "over": [], "methods": {},
               "bound_bytes": float(Fraction(4, 5) * total) if total is not None else None}
        if not measured:
            return out
        for m_, w in windows.items():
            a_ = max(w["steps"]["max_memory_allocated"], w["evaluation"]["max_memory_allocated"])
            r_ = max(w["steps"]["max_memory_reserved"], w["evaluation"]["max_memory_reserved"])
            ov = Fraction(r_) > Fraction(4, 5) * Fraction(total)
            out["methods"][m_] = {"max_memory_allocated": a_, "max_memory_reserved": r_, "over": ov}
            if ov:
                out["over"].append(m_)
        return out

    def W(sa, sr, ea, er):
        return {"steps": {"max_memory_allocated": sa, "max_memory_reserved": sr},
                "evaluation": {"max_memory_allocated": ea, "max_memory_reserved": er}}
    g80 = 80 * 2 ** 30                       # divisible by 5: bound 68,719,476,736
    a100 = 85094465536                       # 79.25 GiB (the formal log's "total capacity of 79.25 GiB"); not divisible by 5
    b100 = Fraction(4, 5) * a100            # 68075572428.8
    cases = [
        ("100 B: A eval exactly 80 (= 0.80 x)", {"F": W(49, 50, 59, 60), "L": W(29, 30, 39, 40), "A": W(69, 70, 79, 80)}, 100, []),
        ("100 B: A eval 81", {"F": W(49, 50, 59, 60), "L": W(29, 30, 39, 40), "A": W(69, 70, 80, 81)}, 100, ["A"]),
        ("80 GiB: F reserved = bound exactly", {"F": W(1, 2, 3, int(Fraction(4, 5) * g80)), "L": W(1, 2, 3, 4), "A": W(1, 2, 3, 4)}, g80, []),
        ("80 GiB: F reserved = bound + 1", {"F": W(1, 2, 3, int(Fraction(4, 5) * g80) + 1), "L": W(1, 2, 3, 4), "A": W(1, 2, 3, 4)}, g80, ["F"]),
        ("79.25 GiB: reserved floor(bound) (bound not an integer)", {"F": W(1, int(b100), 3, 4), "L": W(1, 2, 3, 4), "A": W(1, 2, 3, 4)}, a100, []),
        ("79.25 GiB: reserved ceil(bound) in the steps window", {"F": W(1, int(b100) + 1, 3, 4), "L": W(1, 2, 3, 4), "A": W(1, 2, 3, 4)}, a100, ["F"]),
        ("79.25 GiB: L and A over (steps / evaluation), F within",
         {"F": W(5 * 10 ** 10, 6 * 10 ** 10, 4 * 10 ** 10, 5 * 10 ** 10), "L": W(1, 7 * 10 ** 10, 3, 4),
          "A": W(6 * 10 ** 10, 6 * 10 ** 10, 7 * 10 ** 10, 7.5 * 10 ** 10)}, a100, ["L", "A"]),
        ("the formal crash's figures as a window: 67.75 GiB reserved of 79.25 GiB",
         {"F": W(int(47.34 * 2 ** 30), int((47.34 + 19.86) * 2 ** 30), 1, 1), "L": W(1, 1, 1, 1), "A": W(1, 1, 1, 1)}, a100, ["F"]),
        ("CPU: total None, windows None", {m_: {"steps": None, "evaluation": None} for m_ in "FLA"}, None, []),
        ("a window None with a total", {"F": W(1, 2, 3, 4), "L": {"steps": None, "evaluation": None}, "A": W(1, 2, 3, 4)}, a100, []),
    ]
    for label, windows, total, want_over in cases:
        got = CP.preflight_memory_check(windows, total)
        exp = mine(windows, total)
        same = (got["measured"] == exp["measured"] and got["over"] == exp["over"] and got["methods"] == exp["methods"]
                and got["bound_bytes"] == exp["bound_bytes"] and got["fraction"] == "4/5" and got["total_memory"] == total)
        check(same and exp["over"] == want_over,
              "%s: Executor measured %s over %s | auditor measured %s over %s (expected over %s); methods and bound equal: %s" % (
                  label, got["measured"], got["over"], exp["measured"], exp["over"], want_over, same))
    print("  note: with a total and a missing window (last case) the check is 'not measured' and nothing stops; on the "
          "A100 every window is a dict (compute.memory_peaks on CUDA), and step2 reads res.dose_points[0] (an "
          "IndexError if the probe was never called)")
    print("\nRESULT item 4 (a), (c): %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
