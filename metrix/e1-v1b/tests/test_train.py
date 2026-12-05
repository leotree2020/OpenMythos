"""Training (v1b protocol 4, 6.3, 6.7, 6.9, 10 step T, 11; train.py) with random-initialisation models on the CPU.

Implementation Task Order V1.0 (E1-V1B):
  1.2 (b)  two-stage checks (coarse every 15 steps until the first a_q >= 0.50 at q0, then fine every 3), s_t, the stop
           at a_q >= 0.80 or after the check at S_max; at s_t one checkpoint and one full DEV evaluation in place (one
           for every t first crossed at the same check); F@d0 (and S, Y, Z0, P+) as fixed-length runs with an end
           event; the checks change no parameter, optimizer state or random stream; v1's stage D memory handling (the
           gradients released before every event);
  2        "检查不改变训练": runs with and without the checks (and the s_t saves and full DEV evaluations) end with
           every tensor equal (torch.equal per tensor of the model and of the optimizer state), the same random state
           and the same per-step losses, gradient norms and rows;
  1.2 (f)  the GPU trial arms: 12 steps, checks at 3, 6, 9, 12, a forced event after the check at 6, step memory.
Also: the 26-run plan, the schedule (B1, B3, warmup then constant), trainable counts, learning rates, formal / smoke /
preflight modes, checkpoints (an L checkpoint holds only its adapter and reloads bit for bit), ST6, ST15 guard.

Copied from metrix/e1-v1/tests/test_train.py (commit a8de7a43) and rewritten for v1b.
"""
import dataclasses
from fractions import Fraction

import pytest
import torch

from conftest import GUARD, small_contract, tiny_model
from metrix_e1v1b import evaluate as EV
from metrix_e1v1b import iso as ISO
from metrix_e1v1b import mode as M
from metrix_e1v1b import train as T
from metrix_e1v1b.errors import ImplementationFail, ProtocolStop

Fr = Fraction


# ----------------------------------------------------------------------------------------------- plan, schedule

def test_plan_has_26_runs_in_protocol_order(contract, fz):
    plan = T.check_plan_count(T.run_plan(contract), fz)
    names = [s.name for s in plan]
    assert len(plan) == 26 == fz.target_space["counts"]["total_training_runs"]
    seeds = (101, 202, 303)
    assert names == (["Z0-seed%d" % s for s in seeds] + ["P+-seed%d" % s for s in seeds]
                     + ["F_d0-seed%d" % s for s in seeds] + ["S-seed%d" % s for s in seeds]
                     + ["Y-seed%d" % s for s in seeds]
                     + ["L_select-lr0.0001-seed404", "L_select-lr0.0003-seed404"]
                     + ["F-seed%d" % s for s in seeds] + ["A-seed%d" % s for s in seeds] + ["L-seed%d" % s for s in seeds])
    assert names[6] == "F_d0-seed101"                               # step 6 starts with F@d0 seed 101 (ST3)
    assert [s.lr for s in plan if s.method == "L_select"] == [1e-4, 3e-4]


def test_trial_plan(contract):
    plan = T.trial_plan(contract)
    assert [(s.method, s.seed, s.lr) for s in plan] == [("trial_F", 909, 3e-5), ("trial_L", 909, 1e-4),
                                                         ("trial_L", 909, 3e-4), ("trial_A", 909, 1e-4)]
    assert [s.name for s in plan] == ["trial_F-seed909", "trial_L-lr0.0001-seed909", "trial_L-lr0.0003-seed909",
                                      "trial_A-seed909"]
    assert [T.learning_rate(s, contract) for s in plan] == [3e-5, 1e-4, 3e-4, 1e-4]


def test_run_length(contract):
    """V1B-I17: the checked runs keep their step bounds in every mode (S_max 240; the trial's 12); the fixed-length runs
    use their passes of the mode's steps per pass; the preflight its 20 steps."""
    f, smoke = M.FORMAL_MODE, M.smoke_mode(2)
    want_formal = {"F": (240, 8), "A": (240, 8), "L": (240, 8), "L_select": (240, 8), "F_d0": (330, 11),
                   "S": (330, 11), "Y": (330, 11), "Z0": (60, 2), "P+": (330, 11), "trial_F": (12, 1)}
    for m, want in want_formal.items():
        assert T.run_length(T.RunSpec(m, contract.methods[m].seeds[0]), contract, f) == want, m
    assert T.run_length(T.RunSpec("F", 101), contract, smoke) == (240, 120)
    assert T.run_length(T.RunSpec("trial_A", 909), contract, smoke) == (12, 6)
    assert T.run_length(T.RunSpec("F_d0", 101), contract, smoke) == (22, 11)
    assert T.run_length(T.RunSpec("Z0", 101), contract, smoke) == (4, 2)
    assert T.run_length(T.RunSpec("A", 101), contract, M.preflight_mode(contract)) == (20, 1)


def test_learning_rates(contract):
    assert T.learning_rate(T.RunSpec("F", 101), contract) == 3e-5
    assert T.learning_rate(T.RunSpec("A", 101), contract) == 1e-4
    assert T.learning_rate(T.RunSpec("L", 101, 3e-4), contract) == 3e-4
    assert T.learning_rate(T.RunSpec("L_select", 404, 1e-4), contract) == 1e-4
    for bad in (T.RunSpec("L", 101), T.RunSpec("L", 101, 1e-3), T.RunSpec("F", 101, 1e-4),
                T.RunSpec("trial_F", 909, 1e-4), T.RunSpec("trial_A", 909, 3e-4)):
        with pytest.raises(ImplementationFail, match="learning rate"):
            T.learning_rate(bad, contract)


def test_schedule_warmup_then_constant(contract):
    tr = contract.training
    peak = contract.methods["F"].learning_rate
    assert [T.lr_at(s, peak, tr.warmup_steps) for s in (1, 15, 30, 31, 240)] == \
        [peak / 30, peak * 15 / 30, peak, peak, peak]
    with pytest.raises(ValueError):
        T.lr_at(0, peak, tr.warmup_steps)
    plan = T.schedule(240, 8, 101, 8, tr.order_purpose)
    assert len(plan) == 240 and plan[0][:2] == (1, 1) and plan[29][:2] == (30, 1) and plan[30][:2] == (31, 2)
    for k in (1, 2, 8):
        rows = sorted(i for _, kk, b in plan if kk == k for i in b)
        assert rows == list(range(240))                             # every row once per pass (B3)
    assert T.pass_batches(240, 8, 101, 1, tr.order_purpose) != T.pass_batches(240, 8, 101, 2, tr.order_purpose)
    # the first passes do not depend on how many passes the run may use (a run that stops early trains a prefix)
    assert T.schedule(240, 8, 101, 3, tr.order_purpose) == plan[:90]
    assert T.anchor_docs(1, tr) == [4, 5, 6, 7] and T.anchor_docs(128, tr) == [0, 1, 2, 3]


def test_formal_mode_cannot_take_smoke_reductions(contract):
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, steps_per_pass=2)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, eval_units=3)
    with pytest.raises(ValueError):
        M.RunMode(M.FORMAL, preflight_steps=20)
    assert M.FORMAL_MODE.pass_steps(contract.training.steps_per_pass) == 30
    with pytest.raises(ValueError):
        M.smoke_mode(30).pass_steps(30)
    with pytest.raises(ValueError):
        M.RunMode(M.PREFLIGHT, preflight_steps=20, steps_per_pass=2)
    assert M.preflight_mode(contract).preflight_steps == contract.preflight_steps == 20


def test_formal_and_preflight_refuse_the_cpu(contract, tok, data_rows):
    for mode in (M.FORMAL_MODE, M.preflight_mode(contract)):
        with pytest.raises(ImplementationFail, match="only on the GPU"):
            T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), contract, mode, "cpu", margin=GUARD,
                        on_event=lambda e: {})
    with pytest.raises(ImplementationFail):
        EV.require_gpu(M.FORMAL_MODE, "cpu")


@pytest.mark.parametrize("method", ["F", "A", "S", "Y", "Z0", "P+", "L"])
def test_trainable_counts(contract, method):
    m = tiny_model()
    full = T.count_parameters(m)
    T.prepare(m, T.RunSpec(method, 101), contract, M.smoke_mode(2))
    if method == "L":
        cfg = m.config
        h, inter, q, kv = cfg.hidden_size, cfg.intermediate_size, cfg.num_attention_heads * cfg.head_dim, \
            cfg.num_key_value_heads * cfg.head_dim
        shapes = [(h, q), (h, kv), (h, kv), (q, h), (h, inter), (h, inter), (inter, h)]
        want = cfg.num_hidden_layers * sum(32 * (i + o) for i, o in shapes)
        assert T.count_parameters(m, True) == want
        assert all(p.requires_grad == n.endswith(T.LORA_KEYS) for n, p in m.named_parameters())
    else:
        assert T.count_parameters(m, True) == full


def test_step6_runs_need_the_margin_guard(contract, tok, data_rows):
    """ST15 prevention (V1-I18 kept): F@d0, S, Y, the L selection and the main runs are refused without the guard of
    the committed MARGIN_RECORD; Z0, P+ and the trial arms are not step 6 runs."""
    c = small_contract(contract)
    for spec in (T.RunSpec("F", 101), T.RunSpec("F_d0", 101), T.RunSpec("L_select", 404, 1e-4)):
        with pytest.raises(ProtocolStop, match="prevents ST15"):
            T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(2), "cpu", on_event=lambda e: {})
    T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 101), c, M.smoke_mode(1), "cpu", on_event=lambda e: {})


# ------------------------------------------------------------------------------------- two-stage checks (6.3)

def designed(values, events=None):
    """An on_event that answers every check with the designed exact value values[q] (Fraction("0") when not listed)
    and records every event (kind, step, targets)."""
    events = [] if events is None else events

    def cb(event):
        events.append((event["kind"], event["step"], event.get("targets")))
        if event["kind"] == "check":
            return {"a_q": Fr(values.get(event["step"], "0"))}
        return {}
    cb.events = events
    return cb


CASES = {
    # coarse checks 15, 30 (a_q < 0.50 at 15), q0 = 30, fine 33, 36, 39; 0.70 first crossed at 33, 0.80 at 39
    "two_stage": (45, {15: "0.30", 30: "0.55", 33: "0.72", 36: "0.75", 39: "0.81"},
                  [15, 30, 33, 36, 39], 30, {33: ["0.70"], 39: ["0.80"]}, 39, "a_q >= 0.80"),
    # a coarse check crosses 0.70 (q0 = 15 as well): s_t(0.70) = 15, fine checks afterwards
    "coarse_crosses_070": (30, {15: "0.72", 18: "0.74", 21: "0.80"}, [15, 18, 21], 15, {15: ["0.70"], 21: ["0.80"]},
                           21, "a_q >= 0.80"),
    # one check crosses both targets: one s_t event (one checkpoint, one evaluation) for both
    "one_check_both": (30, {15: "0.40", 30: "0.85"}, [15, 30], 30, {30: ["0.70", "0.80"]}, 30, "a_q >= 0.80"),
    # never 0.80: the run stops after the check at S_max
    "never": (30, {q: "0.60" for q in range(15, 31, 3)}, [15, 18, 21, 24, 27, 30], 15, {}, 30, "S_max"),
    # 0.70 and 0.80 reached only at the last check (S_max)
    "only_at_s_max": (30, {**{q: "0.60" for q in range(15, 28, 3)}, 30: "0.80"}, [15, 18, 21, 24, 27, 30], 15,
                      {30: ["0.70", "0.80"]}, 30, "a_q >= 0.80"),
    # a_q falls below 0.50 after q0: the fine checks continue
    "falls_back": (30, {15: "0.55", 18: "0.40", 21: "0.45", 24: "0.71", 27: "0.20", 30: "0.10"},
                   [15, 18, 21, 24, 27, 30], 15, {24: ["0.70"]}, 30, "S_max"),
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_two_stage_checks_and_s_t_events(case, contract, tok, data_rows):
    s_max, values, checks, q0, s_t, stop, reason = CASES[case]
    c = small_contract(contract, s_max=s_max)
    cb = designed({q: Fr(v) for q, v in values.items()})
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(3), "cpu", margin=GUARD,
                      on_event=cb)
    assert [x["step"] for x in res.checks] == checks
    assert all(type(x["a_q"]) is Fraction for x in res.checks)
    assert (res.q0, res.stop_step, res.steps_run, res.stop_reason) == (q0, stop, stop, reason)
    assert {e["step"]: e["targets"] for e in res.events} == s_t and all(e["kind"] == "s_t" for e in res.events)
    # every s_t event right after the check of its step; nothing else
    want = []
    for q in checks:
        want.append(("check", q, None))
        if q in s_t:
            want.append(("s_t", q, s_t[q]))
    assert cb.events == want
    assert [x["first_crossed"] for x in res.checks] == [s_t.get(q, []) for q in checks]
    assert len(res.log) == stop
    # the recorded (q, a_q) alone reproduce q0, the stop and its reason (iso.replay)
    assert ISO.replay([(x["step"], x["a_q"]) for x in res.checks], c.iso) == {"q0": q0, "stop_step": stop,
                                                                              "stop_reason": reason}


def test_l_selection_run_has_checks_only(contract, tok, data_rows):
    """Protocol 6.9: the L selection runs make the learning-quantity checks only (no s_t save or full evaluation)."""
    c = small_contract(contract)
    cb = designed({15: Fr("0.6"), 18: Fr("0.75"), 21: Fr("0.82")})
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("L_select", 404, 3e-4), c, M.smoke_mode(3), "cpu",
                      margin=GUARD, on_event=cb)
    assert [k for k, _, _ in cb.events] == ["check"] * 3 and res.events == []
    assert (res.stop_step, res.learning_rate, res.stop_reason) == (21, 3e-4, "a_q >= 0.80")


@pytest.mark.parametrize("bad", [None, 0.7, "0.70", True])
def test_a_check_must_return_an_exact_a_q(bad, contract, tok, data_rows):
    c = small_contract(contract)

    def cb(event):
        return {} if bad is None else {"a_q": bad}
    with pytest.raises(ImplementationFail, match="returned no exact a_q"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(3), "cpu", margin=GUARD,
                    on_event=cb)


def test_checked_runs_need_on_event(contract, tok, data_rows):
    c = small_contract(contract)
    for spec in (T.RunSpec("F", 101), T.RunSpec("trial_A", 909, 1e-4), T.RunSpec("F_d0", 101)):
        with pytest.raises(ImplementationFail, match="need on_event"):
            T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(3), "cpu", margin=GUARD)


# ------------------------------------------------------------------- the checks do not change the training (2)

def _capture_optimizer(monkeypatch):
    opts = []
    make = T.make_optimizer
    monkeypatch.setattr(T, "make_optimizer", lambda *a, **k: opts.append(make(*a, **k)) or opts[-1])
    return opts


def _optimizer_tensors(opt, model):
    names = {id(p): n for n, p in model.named_parameters()}
    return {(names[id(p)], k): t.detach().clone() for p, st in opt.state.items() for k, t in st.items()
            if torch.is_tensor(t)}


@pytest.mark.parametrize("method", ["F", "L", "A"])
def test_checks_do_not_change_training(method, contract, fz, tok, data_rows, tmp_path, monkeypatch):
    """Task Order (E1-V1B) section 2: the same run (seed 101; L 3e-4) with the checks -- the production acquisition
    check evaluate.acquisition_check at every check step, the designed a_q driving the schedule, and at each s_t a
    checkpoint save and a full DEV evaluation (evaluate.evaluate_model) -- and without any event, for the same steps.
    Every tensor of the model's state_dict and of the optimizer state is torch.equal, the random state is equal, and
    every step's loss, gradient norm and rows are equal."""
    c = small_contract(contract, s_max=30)
    mode = M.smoke_mode(3, eval_units=1)
    spec = T.RunSpec(method, 101, 3e-4 if method == "L" else None)
    values = {15: Fr("0.6"), 18: Fr("0.72"), 21: Fr("0.75"), 24: Fr("0.81")}
    seen = []
    base_sha = T.state_sha256(tiny_model())

    def with_checks(event):
        seen.append((event["kind"], event["step"]))
        if event["kind"] == "check":
            out = EV.acquisition_check(event["model"], tok, data_rows, c.evaluation, mode, "cpu")
            return {"a_q_measured": out["a_q"], "a_q": values[event["step"]]}
        ck = T.save_checkpoint(event["model"], event["spec"], event["step"], tmp_path,
                               base_state_sha256=base_sha if method == "L" else None)
        EV.evaluate_model(event["model"], tok, data_rows, fz.templates, c.evaluation, mode, "cpu")
        return {"checkpoint": ck}

    opts = _capture_optimizer(monkeypatch)
    torch.manual_seed(7)
    m1 = tiny_model()
    r1 = T.train_run(m1, tok, data_rows, spec, c, mode, "cpu", margin=GUARD, on_event=with_checks)
    rng1 = torch.get_rng_state()
    assert seen == [("check", 15), ("check", 18), ("s_t", 18), ("check", 21), ("check", 24), ("s_t", 24)]
    assert r1.stop_step == 24 and len(list(tmp_path.glob("*.pt"))) == 2

    # the same run without checks and evaluations: a fixed length of 24 steps (8 passes of 3 steps)
    plain = dataclasses.replace(c.methods[method], checks=None, full_eval=None, passes=8)
    c2 = dataclasses.replace(c, methods=dict(c.methods, **{method: plain}))
    torch.manual_seed(7)
    m2 = tiny_model()
    r2 = T.train_run(m2, tok, data_rows, spec, c2, mode, "cpu", margin=GUARD)
    rng2 = torch.get_rng_state()
    assert r2.steps_run == 24 and r2.checks == [] and r2.events == []

    sd1, sd2 = m1.state_dict(), m2.state_dict()
    assert sd1.keys() == sd2.keys()
    unequal = [k for k in sd1 if not torch.equal(sd1[k], sd2[k])]
    assert unequal == [], unequal
    o1, o2 = _optimizer_tensors(opts[0], m1), _optimizer_tensors(opts[1], m2)
    assert o1.keys() == o2.keys() and o1
    assert [k for k in o1 if not torch.equal(o1[k], o2[k])] == []
    assert torch.equal(rng1, rng2)
    keys = ("step", "pass", "lr", "rows", "loss", "ce", "grad_norm", "fact_tokens")
    assert [tuple(e[k] for k in keys) for e in r1.log] == [tuple(e[k] for k in keys) for e in r2.log]
    # the comparison is not vacuous: training changed the model
    assert T.state_sha256(m1) != T.state_sha256(tiny_model())


def test_a_random_stream_change_is_detected(contract, tok, data_rows):
    c = small_contract(contract)

    def bad(event):
        torch.rand(1)
        return {"a_q": Fr(0)}
    with pytest.raises(ImplementationFail, match="changed a random stream"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(3), "cpu", margin=GUARD,
                    on_event=bad)


def test_events_run_in_eval_mode_without_gradients(contract, tok, data_rows):
    c = small_contract(contract)
    seen = []

    def cb(event):
        seen.append((event["kind"], event["model"].training, torch.is_grad_enabled()))
        return {"a_q": Fr("0.9")} if event["kind"] == "check" else {}
    T.train_run(tiny_model(), tok, data_rows, T.RunSpec("A", 101), c, M.smoke_mode(3), "cpu", margin=GUARD,
                on_event=cb)
    assert seen == [("check", False, False), ("s_t", False, False)]


@pytest.mark.parametrize("method", ["F", "L", "A"])
def test_gradients_are_released_before_each_event(method, contract, tok, data_rows):
    """Review Gate ruling 2026-12-02, item 3b (kept, Task Order 1.2 b): before every check and every s_t the gradients
    of the last step are released; the trainable parameters are unchanged by the event (same values and the same
    in-place versions before and after it)."""
    c = small_contract(contract)
    seen = []
    spec = T.RunSpec(method, 101, 1e-4 if method == "L" else None)

    def cb(event):
        params = [p for p in event["model"].parameters() if p.requires_grad]
        before = [(p._version, p.detach().clone()) for p in params]
        seen.append(all(p.grad is None for p in params))
        EV.evaluate_model(event["model"], tok, data_rows, None, contract.evaluation, M.smoke_mode(2, eval_units=1),
                          "cpu", parts=("d1", "d2"))
        assert all(v == p._version and torch.equal(t, p) for (v, t), p in zip(before, params))
        return {"a_q": Fr("0.5") if event["step"] == 15 else Fr("0.85")} if event["kind"] == "check" else {}
    T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(3), "cpu", margin=GUARD, on_event=cb)
    assert seen == [True] * 3                                       # check 15, check 18, s_t 18


@pytest.mark.parametrize("change", ["parameter", "optimizer state"])
def test_a_parameter_or_optimizer_state_change_is_detected(change, contract, tok, data_rows, monkeypatch):
    """The in-place version of every trainable parameter and optimizer state tensor is compared around every event:
    an event that changes one of them in place stops the run (protocol 6.3)."""
    c = small_contract(contract)
    opts = _capture_optimizer(monkeypatch)

    def bad(event):
        p = next(p for p in event["model"].parameters() if p.requires_grad)
        with torch.no_grad():
            if change == "parameter":
                p.add_(0.0)
            else:
                opts[0].state[p]["exp_avg"].mul_(1.0)
        return {"a_q": Fr(0)}
    with pytest.raises(ImplementationFail, match="changed a parameter or the optimizer state"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(3), "cpu", margin=GUARD,
                    on_event=bad)


@pytest.mark.parametrize("method", ["F", "L", "A"])
def test_preflight_checks_and_evaluates_once_after_its_last_step(method, contract, tok, data_rows):
    """v1b 10 step 2 (and V1-I34): in preflight mode one check and then one evaluation event ("preflight", on the code
    path of an s_t) after the last preflight step, the model in eval mode, no gradient mode, the gradients released;
    the preflight needs the callback; the losses are those of the same steps of a normal run."""
    sp = M.smoke_preflight_mode(M.smoke_mode(2, 1), contract)
    seen = []
    spec = T.RunSpec(method, 101, 1e-4 if method == "L" else None)

    def cb(event):
        params = [p for p in event["model"].parameters() if p.requires_grad]
        seen.append((event["kind"], event["step"], event["model"].training, torch.is_grad_enabled(),
                     all(p.grad is None for p in params)))
        return {"a_q": Fr(0)} if event["kind"] == "check" else {}
    res = T.train_run(tiny_model(), tok, data_rows, spec, contract, sp, "cpu", on_event=cb)
    n = contract.preflight_steps
    assert seen == [("check", n, False, False, True), ("preflight", n, False, False, True)]
    assert res.steps_run == n and len(res.checks) == 1 and len(res.events) == 1
    assert res.events[0]["event_seconds"] >= 0 and res.checks[0]["event_seconds"] >= 0
    with pytest.raises(ImplementationFail, match="need on_event"):
        T.train_run(tiny_model(), tok, data_rows, spec, contract, sp, "cpu")
    c = small_contract(contract, s_max=30)
    full = T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(2, 1), "cpu", margin=GUARD,
                       on_event=lambda e: {"a_q": Fr(0)} if e["kind"] == "check" else {})
    assert [e["loss"] for e in full.log[:n]] == [e["loss"] for e in res.log]


# ------------------------------------------------------------------------------- GPU trial (10 step T), end runs

@pytest.mark.parametrize("arm", range(4))
def test_gpu_trial_arm(arm, contract, tok, data_rows):
    """10 step T: 12 steps, checks after steps 3, 6, 9, 12 whatever a_q is, the forced save and full DEV evaluation
    after the check at 6 (in the training loop), each step's memory recorded (CPU: none), no margin needed."""
    spec = T.trial_plan(contract)[arm]
    cb = designed({3: Fr("0.9"), 6: Fr("0.95")})
    res = T.train_run(tiny_model(), tok, data_rows, spec, contract, M.smoke_mode(2), "cpu", on_event=cb,
                      step_memory=True)
    assert cb.events == [("check", 3, None), ("check", 6, None), ("forced", 6, None), ("check", 9, None),
                         ("check", 12, None)]
    assert (res.steps_run, res.stop_reason, res.learning_rate) == (12, "trial steps", spec.lr)
    assert all("memory" in e and e["memory"] is None for e in res.log)


@pytest.mark.parametrize("method, steps", [("F_d0", 11), ("S", 11), ("Y", 11), ("Z0", 2), ("P+", 11)])
def test_fixed_length_runs_end_with_one_event(method, steps, contract, tok, data_rows):
    """F@d0, S, Y, Z0, P+: no checks; one "end" event (save + full DEV evaluation) after the last step (6.3, 6.7)."""
    cb = designed({})
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec(method, 101), contract, M.smoke_mode(1), "cpu",
                      margin=GUARD, on_event=cb)
    assert cb.events == [("end", steps, None)] and res.checks == [] and res.steps_run == steps
    assert res.q0 is None and res.stop_reason is None


def test_controls_use_the_f_code_path(contract, tok, data_rows):
    res = T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 303), contract, M.smoke_mode(2), "cpu",
                      margin=GUARD, on_event=lambda e: {})
    assert res.steps_run == 4 and [e["kind"] for e in res.events] == ["end"]
    assert all(e["lr"] == 0.0 for e in res.log)
    with pytest.raises(ImplementationFail, match="not a seed"):
        T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 404), contract, M.smoke_mode(2), "cpu",
                    margin=GUARD, on_event=lambda e: {})


# --------------------------------------------------------------------------------------------- checkpoints

def test_full_checkpoint_stores_the_tied_embedding_once(contract, tmp_path):
    m = tiny_model()
    assert m.model.embed_tokens.weight.data_ptr() == m.lm_head.weight.data_ptr()          # tied
    info = T.save_checkpoint(m, T.RunSpec("Z0", 101), 2, tmp_path)
    unique = sum(p.numel() * p.element_size() for p in m.parameters())
    assert info["bytes"] < 1.05 * unique, (info["bytes"], unique)
    sd = torch.load(info["path"], map_location="cpu", weights_only=True)["state_dict"]
    assert sd["model.embed_tokens.weight"].data_ptr() == sd["lm_head.weight"].data_ptr()


def test_lora_checkpoint_holds_only_the_adapter_and_reloads_bitwise(contract, tok, data_rows, tmp_path):
    c = small_contract(contract)
    mode = M.smoke_mode(3)
    base_hash = T.state_sha256(tiny_model())
    model = tiny_model()
    spec = T.RunSpec("L", 202, 1e-4)
    res = T.train_run(model, tok, data_rows, spec, c, mode, "cpu", margin=GUARD, on_event=designed({15: Fr("0.85")}))
    info = T.save_checkpoint(model, spec, res.stop_step, tmp_path, base_state_sha256=base_hash)
    assert info["name"] == "L-seed202-step015"
    payload = torch.load(info["path"], map_location="cpu", weights_only=True)
    assert payload["kind"] == "lora_adapter" and payload["base_state_sha256"] == base_hash
    assert payload["adapter"] and all(n.rsplit(".", 1)[-1] in T.LORA_KEYS for n in payload["adapter"])
    n_adapter = sum(t.numel() for t in payload["adapter"].values())
    assert n_adapter == T.count_parameters(model, True) and n_adapter < T.count_parameters(model) / 10
    reloaded, sha = T.reload_checkpoint(info["path"], tiny_model, c, spec, mode)
    assert sha == info["state_sha256"] == T.state_sha256(model)
    x = torch.tensor([tok.encode("The capital of Zorbax is", add_special_tokens=False)])
    with torch.no_grad():
        assert torch.equal(model(input_ids=x).logits, reloaded(input_ids=x).logits)
    assert any(n.endswith("lora_B") and t.abs().sum() > 0 for n, t in payload["adapter"].items())
    with pytest.raises(ImplementationFail, match="was trained on"):
        T.reload_checkpoint(info["path"], lambda: tiny_model(seed=1), c, spec, mode)


def test_full_checkpoint_reload_and_no_overwrite(contract, tok, data_rows, tmp_path):
    model = tiny_model()
    spec = T.RunSpec("P+", 101)
    res = T.train_run(model, tok, data_rows, spec, contract, M.smoke_mode(1), "cpu", margin=GUARD,
                      on_event=lambda e: {})
    info = T.save_checkpoint(model, spec, res.steps_run, tmp_path)
    reloaded, sha = T.reload_checkpoint(info["path"], tiny_model, contract, spec, M.smoke_mode(1))
    assert sha == info["state_sha256"]
    with pytest.raises(ImplementationFail, match="not overwritten"):
        T.save_checkpoint(model, spec, res.steps_run, tmp_path)
    with pytest.raises(ImplementationFail, match="needs the base state_sha256"):
        T.save_checkpoint(model, T.RunSpec("L", 101, 1e-4), 1, tmp_path)


def test_st6_non_finite(contract, tok, data_rows):
    c = small_contract(contract)
    m = tiny_model()
    with torch.no_grad():
        m.model.embed_tokens.weight.fill_(float("nan"))
    with pytest.raises(T.NonFinite) as e:
        T.train_run(m, tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(2), "cpu", margin=GUARD,
                    on_event=lambda e: {"a_q": Fr(0)})
    assert (e.value.stop, e.value.status) == ("ST6", "IMPLEMENTATION_FAIL")


def test_arm_a_base_copy_is_frozen_and_anchor_kl_is_zero_at_start(contract, tok, data_rows):
    m = tiny_model()
    base = T.make_base_copy(m)
    ids, mask = T.pad_right([r["ids"] for r in data_rows["anchor_text.jsonl"][:4]], contract.training.endoftext_id, "cpu")
    with torch.no_grad():
        assert float(T.anchor_kl(m(input_ids=ids, attention_mask=mask).logits,
                                 base(input_ids=ids, attention_mask=mask).logits, mask)) == 0.0
    assert T.count_parameters(base, True) == 0
