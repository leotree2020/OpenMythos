"""SANDBOX：不是证据

Tests of SB6 (CPU only; no model weights; the smoke model is random). From the repository root:
  SB6_INPUTS=DIR SB6_DATA=DIR python -m pytest -v -p no:cacheprovider metrix/sandbox/sb6/test_sb6.py
SB6_INPUTS: SB3's non-TEST inputs, SB4's new inputs, the Dolly file (sb6_data.py fetch) and qwen_model/config.json;
SB6_DATA: E2B's non-TEST data directory (sb3_data prepare; for N's reference read from SB4). The tests that need them
are skipped without them.

OWNER_MESSAGE.md part E for SB6:
- no Metrix TEST file is opened: the SB6 / SB7 sources name no TEST file (static scan with SB4's patterns), the TEST
  guard refuses E2B's TEST files and lets every record SB6 / SB7 read through (the strace checks are in acceptance/);
- GSM8K: train only (SB4's pinned train file), the 300 review rows are positions 200..499 of SB4's order and disjoint
  from the 200 evaluation rows; Dolly: empty context only, none equal to an IFEval prompt of SB4's 150;
- the recipe (part B): with empty review materials train_stage_diet equals metrix_e2b.train.train_stage step by step
  (stage 1 and stage 2; with and without the check schedule); one DIET step's two-phase gradient equals the loss
  written in one graph; the self-answer loss comes from the answer positions only (its gradient on every prompt
  position is zero; changing a prompt target changes nothing); stage 2 takes F-rep4's old sentences;
- the plan, the smoke designs, the NEVER end point, the time rules (Guard, run_units, the simulated scenarios), the
  smoke outputs when present, the analysis recomputed, the RUN_ON_A100.md commands;
- OWNER_MESSAGE_PATCH.md item 3: the stage-1 model saved at its stop (file, its sha256, state_sha256, bytes; timed;
  never overwritten; the work directory refused if it holds files or, on the A100, too little disk), for_sb7 carries
  it, and stage 2 from the loaded file equals stage 2 from the replay step by step (state_sha256, loss);
- the estimate's model-file items (save, file sha256, load) and SB7 with and without SB6's files.
"""
import dataclasses
import hashlib
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent / "sb5"))                # sb5_analysis: E2B's formal run records

import run_sb6 as RUN                           # noqa: E402  (installs SB4's TEST guard in this process)
import sb6_analysis as AN                       # noqa: E402
import sb6_data as SDD                          # noqa: E402
import sb6_estimate as EST                      # noqa: E402
import sb6_train as DT                          # noqa: E402
import sb4_limits as LM                         # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import mode as M                # noqa: E402
from metrix_e2b import models as MD             # noqa: E402
from metrix_e2b import streams as SS            # noqa: E402
from metrix_e2b import train as T               # noqa: E402

SD = SDD.SD
INPUTS = os.environ.get("SB6_INPUTS")
DATA = os.environ.get("SB6_DATA")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB6_INPUTS not set")
needs_data = pytest.mark.skipif(not (INPUTS and DATA), reason="SB6_INPUTS and SB6_DATA not set")
F = Fraction
SD.install_test_guard()
SB7 = HERE.parent / "sb7"
# SB4's static patterns (metrix/sandbox/sb4/test_sb4.py FORBIDDEN), repeated here so that this file runs alone
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")
MODE = M.smoke_mode(1000)


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


# ------------------------------------------------------------------------------------------------ no TEST

def test_sources_name_no_test():
    hits = []
    for p in sorted(x for d in (HERE, SB7) for x in d.glob("*.py") if not x.name.startswith("test_")):
        text = p.read_text(encoding="utf-8")
        for i, ln in enumerate(text.splitlines(), 1):
            hits += [(p.name, i, pat) for pat in FORBIDDEN if re.search(pat, ln)]
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (p.name, m.group(0))
    assert hits == []


def test_guard_refuses_a_test_file_and_lets_the_records_through():
    for name in SD.TEST_GUARD_NAMES:
        p = SD.E2B_RESULTS / name
        if p.exists():
            before = len(SD._GUARD["refused"])
            with pytest.raises(PermissionError, match="SB4 TEST guard"):
                open(p, "rb").close()
            assert SD._GUARD["refused"][before:] == [str(p)]
    import sb5_analysis as AN5
    for p in (AN.N_RECORD, RUN.SB4_RESULT, EST.SB3_RESULT, EST.SB5_RESULT) + tuple(
            AN5.E2B_RUNS / ("%s.json" % n) for n in ("F-rep4-101", "F-rep4-202")):
        open(p, "rb").close()


def test_check_trace_adds_the_dolly_file_only(tmp_path, capsys, monkeypatch):
    """sb6_check_trace: the Dolly file and its download record pass (sb4_check_trace alone fails them); another file
    in the Dolly directory and a TEST split file only tried still fail."""
    import sb4_check_trace as CT
    import sb6_check_trace as CT6
    monkeypatch.setattr(CT, "allowed_inputs", CT.allowed_inputs)       # restored after the test
    inputs = (tmp_path / "inputs").resolve()
    dolly = SDD.dolly_path(inputs)
    record = dolly.parent / ".cache" / "huggingface" / "download" / (dolly.name + ".metadata")
    split = SD.TEST_GUARD_PARQUET[0] + "00000-of-00001" + SD.TEST_GUARD_PARQUET[1]

    def run(main, lines):
        trace = tmp_path / ("t%d.txt" % len(list(tmp_path.glob("t*.txt"))))
        trace.write_text("".join('1 openat(AT_FDCWD, "%s", O_RDONLY|O_CLOEXEC) = %d\n' % (p, rc) for p, rc in lines))
        code = main([str(trace), "--inputs", str(inputs)])
        return code, capsys.readouterr().out
    assert run(CT.main, [(dolly, 3)])[0] == 1
    code, out = run(CT6.main, [(dolly, 3), (record, 4)])
    assert code == 0 and "NOT AN" not in out and out.rstrip().endswith("RESULT: PASS")
    assert run(CT6.main, [(dolly.parent / "other.jsonl", 3)])[0] == 1
    code, out = run(CT6.main, [(dolly, 3), (inputs / SD.GSM8K["dir"] / "main" / split, -1)])
    assert code == 1 and "a path the TEST guard refuses: none" not in out


# ------------------------------------------------------------------------------------------------ the materials

@needs_inputs
def test_gsm8k_review_rows_train_only_and_disjoint():
    assert SD.GSM8K["file"].startswith("main/train-")
    gsm = SD.read_gsm8k(Path(INPUTS))
    order = SD.sample_order(len(gsm), SD.GSM8K_PURPOSE)
    review = SDD.review_math_rows(gsm)
    evaluated = SD.gsm8k_sample(gsm)
    assert len(review) == 300 and len(evaluated) == 200
    assert [r["row"] for r in review] == order[200:500]
    assert [r["row"] for r in evaluated] == order[:200]
    assert not ({r["row"] for r in review} & {r["row"] for r in evaluated})
    assert [r["row"] for r in review[:10]] == [2740, 2635, 2104, 6256, 5420, 4748, 163, 3671, 6034, 5851]


@needs_inputs
def test_dolly_selection():
    inputs = Path(INPUTS)
    assert hashlib.sha256(SDD.dolly_path(inputs).read_bytes()).hexdigest() == SDD.DOLLY["sha256"]
    dolly, ife = SDD.read_dolly(inputs), SD.read_ifeval(inputs)
    elig, excluded = SDD.eligible_instructions(dolly, ife)
    rows = SDD.review_instruction_rows(dolly, ife)
    prompts = {r["prompt"] for r in SD.ifeval_sample(ife)}
    assert len(prompts) == 150 and len(elig) == 10544 and excluded == []
    assert len(rows) == 300 and len({r["index"] for r in rows}) == 300
    assert all(r["context"] == "" and r["instruction"] not in prompts for r in rows)
    assert [r["index"] for r in rows[:10]] == [13920, 7693, 12593, 11731, 6585, 783, 5746, 11876, 9490, 4952]
    assert SDD.review_instruction_rows(dolly, ife) == rows


def test_dolly_exclusion_by_hand(monkeypatch):
    ife = [{"key": i, "prompt": "P%d" % i} for i in range(3)]
    monkeypatch.setattr(SD, "ifeval_sample", lambda rows, n=SD.IFEVAL_N: rows)
    dolly = [{"index": 0, "instruction": "P1", "context": "", "category": "c", "response": "r"},
             {"index": 1, "instruction": "Q", "context": "x", "category": "c", "response": "r"},
             {"index": 2, "instruction": "Q", "context": "", "category": "c", "response": "r"}]
    rows, excluded = SDD.eligible_instructions(dolly, ife)
    assert [r["index"] for r in rows] == [2] and excluded == [0]


def _items(pool, n, prompt=(5, 6, 7), answer=(8, 9)):
    key = (lambda i: {"row": i}) if pool == "math" else (lambda i: {"index": i, "category": "c"})
    return [dict(key(i), user_text="u%d" % i, prompt_ids=list(prompt) + [i], answer_ids=list(answer) + [i],
                 answer_text="a", n_new=3, stopped=True, truncated=False) for i in range(n)]


def test_materials_record_roundtrip(tmp_path):
    text = [{"doc": i, "ids": [1, 2, i]} for i in range(5)]
    data, sha, rec = SDD.build_materials(_items("math", 4), _items("instruction", 3), text, {"s": 1}, {"g": 2})
    assert data.startswith((SD.SANDBOX_LABEL + "\n").encode("utf-8"))
    (tmp_path / "m.json").write_bytes(data)
    rec2, sha2 = SDD.read_materials(tmp_path / "m.json")
    assert sha2 == sha and rec2 == json.loads(json.dumps(rec))
    assert SDD.build_materials(_items("math", 4), _items("instruction", 3), text, {"s": 1}, {"g": 2})[1] == sha
    pools = SDD.review_pools(rec)
    assert pools["math"][0] == {"ids": [5, 6, 7, 0, 8, 9, 0], "start": 4}
    orders = SDD.review_orders(pools)
    assert {p: sorted(o) for p, o in orders.items()} == {p: list(range(len(pools[p]))) for p in SDD.POOLS}
    DT.check_review({"pools": pools, "orders": orders})
    stats = SDD.material_stats(rec)
    assert stats["math"]["items"] == 4 and stats["instruction"]["categories"] == {"c": 3}


def test_review_step_cycles_through_the_order():
    order = [3, 0, 4, 1, 2]
    assert SDD.review_step(order, 1, 2) == [3, 0]
    assert SDD.review_step(order, 3, 2) == [2, 3]
    assert [SDD.review_step(order, s, 2) for s in range(1, 6)] == [[3, 0], [4, 1], [2, 3], [0, 4], [1, 2]]
    with pytest.raises(ValueError):
        SDD.review_step(order, 0, 2)


# ------------------------------------------------------------------------------------------------ the loss

def test_answer_ce_reads_answer_positions_only():
    g = torch.Generator().manual_seed(3)
    L, V, start = 9, 17, 5
    ids = torch.randint(0, V, (1, L), generator=g)
    logits = torch.randn(1, L, V, generator=g, requires_grad=True)
    loss = DT.answer_ce(logits, ids, start)
    ref = -sum(torch.log_softmax(logits[0, t - 1], -1)[ids[0, t]] for t in range(start, L)) / (L - start)
    assert torch.allclose(loss, ref, rtol=1e-6)
    loss.backward()
    rows = logits.grad[0].abs().sum(-1)
    assert torch.all(rows[:start - 1] == 0) and rows[L - 1] == 0 and torch.all(rows[start - 1:L - 1] > 0)
    other = ids.clone()
    other[0, :start] = (other[0, :start] + 1) % V              # every prompt target changed
    assert torch.equal(DT.answer_ce(logits.detach(), other, start), loss.detach())
    for bad in (0, L):
        with pytest.raises(Exception):
            DT.answer_ce(logits, ids, bad)


# ------------------------------------------------------------------------------------------------ the plan

def test_plan(contract):
    assert RUN.check_plan(contract)
    s1, s2 = DT.stage_spec(contract, 1, 101), DT.stage_spec(contract, 2, 202)
    assert (s1.parts, s1.steps, s1.target, s1.method, s1.learning_rate, s1.weight_decay) == (
        (("stage1", 8),), 160, "Acq1", "F", contract.lr["F"], contract.weight_decay["F"])
    assert (s2.parts, s2.steps, s2.target, s2.method) == ((("stage2", 8), ("replay", 4)), 200, "Acq2", "F")
    r2 = DT.check_rule(contract, 2)
    assert (r2.coarse, r2.fine, r2.threshold[2], r2.stop_level) == (6, 3, F(1, 5), F(4, 5))
    r1 = DT.check_rule(contract, 1)
    assert (r1.coarse, r1.fine, r1.threshold[1], r1.stop_level) == (6, 1, F(2, 5), F(4, 5))
    assert DT.stage_spec(contract, 1, 101, steps=15).steps == 15
    assert RUN.UNITS == EST.ORDER["sb6"]


def test_plan_refusals(contract, monkeypatch):
    for mod, name, value in ((DT, "EXTRA_WEIGHT", 0.5), (SDD, "PER_STEP", {"text": 2, "math": 2, "instruction": 1}),
                             (DT, "STAGE_PARTS", {1: (("stage1", 8),), 2: (("stage2", 8), ("replay", 8))}),
                             (RUN, "UNITS", ("DIET-s1-101", "generation", "DIET-s1-202"))):
        with monkeypatch.context() as mp:
            mp.setattr(mod, name, value)
            with pytest.raises(Exception):
                RUN.check_plan(contract)


def test_stage2_takes_f_rep4s_old_sentences(contract):
    """DIET stage 2's batch-1 rows of every step are F-rep4.stage2's (the replay stream, 4 per step, same seed)."""
    for seed in (101, 202):
        diet = DT.stage_spec(contract, 2, seed)
        rep4 = T.stage_spec(contract, "F-rep4.stage2", seed)
        a = SS.StageStreams(seed, diet.parts, contract.streams.purposes, contract.streams.rows)
        b = SS.StageStreams(seed, rep4.parts, contract.streams.purposes, contract.streams.rows)
        for s in range(1, 201):
            ra, rb = a.step(s), b.step(s)
            assert [r for r in ra if r[0] == "batch1"] == [r for r in rb if r[0] == "batch1"]
            assert len([r for r in ra if r[0] == "batch2"]) == 8 and len(ra) == 12


# ------------------------------------------------------------------------------------------------ the step

@pytest.fixture(scope="module")
def tok(fz):
    if not INPUTS:
        pytest.skip("SB6_INPUTS not set")
    import sb3_data as SD3
    return SD3.load_tokenizer(fz, INPUTS)


@pytest.fixture(scope="module")
def smoke(fz, contract, tok):
    import sb3_data as SD3
    from metrix_e2b import compute as CP
    from metrix_e2b import data as D
    CP.set_determinism(contract)
    tr = contract.v1b.training
    rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    g = torch.Generator().manual_seed(11)

    def item(i):
        p, a = 6 + i % 5, 3 + i % 4
        ids = torch.randint(5, cfg.vocab_size - 5, (p + a,), generator=g).tolist()
        return {"ids": ids, "start": p}
    pools = {"text": [r["ids"] for r in rows["anchor_text.jsonl"]], "math": [item(i) for i in range(7)],
             "instruction": [item(i + 7) for i in range(5)]}
    review = {"pools": pools, "orders": SDD.review_orders(pools)}
    DT.check_review(review)
    return {"cfg": cfg, "seqs": seqs, "n": len(seqs["batch1"]), "review": review}


def _model(sm):
    return MD.smoke_model(sm["cfg"], "cpu")


def _e2b(contract, sm, spec, a0=None, on_event=None, checks=False):
    m, shas = _model(sm), []
    res = T.train_stage(m, sm["seqs"], spec, contract, MODE, "cpu", a0, on_event or (lambda e: {}), checks=checks,
                        log_fn=lambda e: shas.append(T.state_sha256(m)), streams_n=sm["n"])
    return res.log, shas, res


def _diet(contract, sm, spec, a0=None, on_event=None, checks=False, review=None, rule=None):
    m, shas = _model(sm), []
    res = DT.train_stage_diet(m, sm["seqs"], spec, contract, MODE, "cpu", a0, on_event or (lambda e: {}),
                              review=review, checks=checks, rule=rule, log_fn=lambda e: shas.append(T.state_sha256(m)),
                              streams_n=sm["n"])
    return res["log"], shas, res


@needs_inputs
@pytest.mark.parametrize("number", [1, 2])
def test_empty_review_equals_e2b_train_stage(contract, smoke, number):
    """Part E: with no review item, DIET's stage (8 / 12 fact sentences) equals train_stage step by step."""
    spec = DT.stage_spec(contract, number, 101, steps=8)
    log_e, sha_e, _ = _e2b(contract, smoke, spec)
    log_d, sha_d, _ = _diet(contract, smoke, spec)
    assert len(sha_e) == len(sha_d) == 8 and sha_e == sha_d and len(set(sha_e)) == 8
    for key in ("rows", "lr", "fact_tokens", "ce", "loss", "grad_norm"):
        assert [e[key] for e in log_e] == [e[key] for e in log_d], key
    assert len(log_d[0]["rows"]) == (8 if number == 1 else 12)
    assert "review_items" not in log_d[0] and "extra_loss" not in log_d[0]


@needs_inputs
def test_empty_review_equals_e2b_with_checks_and_stop(contract, smoke):
    """With E2B's schedule: a_0 = 1/5, coarse 6 at 1/2 (switch), per step 7, 8 at 1/2, 9 at 4/5: REACHED at 9."""
    spec = DT.stage_spec(contract, 1, 101)

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        return {"acq1": F(4, 5) if ev["step"] >= 9 else F(1, 2), "acq2": F(1, 10)}
    log_e, sha_e, r_e = _e2b(contract, smoke, spec, F(1, 5), on_event, True)
    log_d, sha_d, r_d = _diet(contract, smoke, spec, F(1, 5), on_event, True)
    assert sha_e == sha_d and len(sha_d) == 9
    assert (r_e.outcome, r_e.s_star, r_e.switch_step, r_e.stop_step) == (r_d["outcome"], r_d["s_star"],
                                                                         r_d["switch_step"], r_d["stop_step"])
    assert [(c["step"], c["check_kind"]) for c in r_e.checks] == [(c["step"], c["check_kind"]) for c in r_d["checks"]]
    for key in ("ce", "loss", "grad_norm"):
        assert [e[key] for e in log_e] == [e[key] for e in log_d], key


@needs_inputs
def test_stage2_rule_checks_every_third_step(contract, smoke):
    """Stage 2's rule: a_0 1/10, coarse 6 at 1/4 (>= 1/5: switch), checks of batch 2 at 9, 12 (1/2), 15 (4/5)."""
    spec = DT.stage_spec(contract, 2, 101)
    seen = []

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        seen.append((ev["step"], ev["check_kind"]))
        a = F(1, 4) if ev["step"] == 6 else (F(4, 5) if ev["step"] >= 15 else F(1, 2))
        return {"acq1": F(9, 10), "acq2": a}
    _, _, r = _diet(contract, smoke, spec, F(1, 10), on_event, True, review=smoke["review"],
                    rule=DT.check_rule(contract, 2))
    assert seen == [(6, T.COARSE), (9, T.FINE), (12, T.FINE), (15, T.FINE), (15, T.OTHER)]
    assert (r["outcome"], r["s_star"], r["switch_step"], r["steps_run"]) == (T.REACHED, 15, 6, 15)


@needs_inputs
def test_replay_without_checks_equals_the_checked_run(contract, smoke):
    """SB7's replay: the stage without checks to the checked run's stop step gives the same state (checks change no
    parameter and no random stream)."""
    spec = DT.stage_spec(contract, 1, 202)

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        return {"acq1": F(17, 20) if ev["step"] >= 12 else F(3, 10), "acq2": F(1, 10)}
    _, sha_c, r = _diet(contract, smoke, spec, F(1, 5), on_event, True, review=smoke["review"])
    assert (r["outcome"], r["stop_step"]) == (T.COARSE_JUMP, 12)
    _, sha_r, r2 = _diet(contract, smoke, DT.stage_spec(contract, 1, 202, steps=12), review=smoke["review"])
    assert sha_r == sha_c and r2["outcome"] is None and r2["stop_step"] == 12


class _Clock:
    t = 0.0

    def now(self):
        return self.t


def _op():
    g = LM.Guard(EST.FIRST_ESTIMATE, "T", now=_Clock().now, watchdog=False)
    g.start()
    out = {"seconds": {}, "memory": {}}
    return LM.operation(g, LM.Memory("cpu"), out["seconds"], out["memory"]), out


def test_save_stage1_writes_the_file_and_its_hashes(tmp_path):
    """OWNER_MESSAGE_PATCH.md item 3 (SB6): the file under <work>/stage1, its sha256 = the bytes', its state_sha256 =
    the model's, its bytes; both steps timed (kinds save, hash_file); a second save of the same step refused."""
    torch.manual_seed(0)
    model = torch.nn.Linear(4, 3)
    op, timed = _op()
    ctx = SimpleNamespace(checkpoint_dir=tmp_path / RUN.STAGE1_DIR, device="cpu", log=lambda m: None)
    rec = RUN.save_stage1(ctx, model, "DIET-s1-101", 15, op, {"name": "DIET-s1-101"})
    path = Path(rec["path"])
    assert path == tmp_path / "stage1" / "DIET-s1-101-step015.pt" and path.is_file()
    assert rec["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest() == RUN.file_sha256(path)
    assert rec["state_sha256"] == T.state_sha256(model) and rec["bytes"] == path.stat().st_size
    assert rec["step"] == 15 and set(timed["seconds"]) == {"save", "hash_file"}
    back, sha = T.reload_checkpoint(path, lambda: torch.nn.Linear(4, 3))
    assert sha == rec["state_sha256"] and torch.equal(back.weight, model.weight)
    with pytest.raises(Exception, match="not overwritten"):
        RUN.save_stage1(ctx, model, "DIET-s1-101", 15, op, {"name": "DIET-s1-101"})


def test_save_counts_in_the_60_minute_rule(tmp_path):
    """The save is an operation of the guard: it does not start when it would end after 60 minutes."""
    c = _Clock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "T", now=c.now, watchdog=False)
    g.start()
    c.t = LM.HARD_SECONDS - EST.FIRST_ESTIMATE["save"] + 1.0
    op = LM.operation(g, LM.Memory("cpu"), {}, {})
    ctx = SimpleNamespace(checkpoint_dir=tmp_path / "stage1", device="cpu", log=lambda m: None)
    with pytest.raises(LM.TimeLimit, match="not started"):
        RUN.save_stage1(ctx, torch.nn.Linear(2, 2), "DIET-s1-202", 12, op, {"name": "DIET-s1-202"})
    assert not (tmp_path / "stage1").exists()


def test_check_stage1_dir(tmp_path, monkeypatch):
    rec = RUN.check_stage1_dir(tmp_path, smoke=True)
    assert rec["needed_bytes"] is None
    (tmp_path / "stage1").mkdir()
    assert RUN.check_stage1_dir(tmp_path, smoke=True)["dir"] == str(tmp_path / "stage1")
    (tmp_path / "stage1" / "x.pt").write_bytes(b"x")
    with pytest.raises(SystemExit, match="already holds files"):
        RUN.check_stage1_dir(tmp_path, smoke=True)
    w = tmp_path / "w"
    w.mkdir()
    need = 2 * RUN.CHECKPOINT_BYTES + RUN.DISK_MARGIN
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need - 1))
    with pytest.raises(SystemExit, match="bytes free"):
        RUN.check_stage1_dir(w, smoke=False)
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need))
    assert RUN.check_stage1_dir(w, smoke=False)["needed_bytes"] == need


def test_for_sb7_carries_the_checkpoint():
    ck = {"path": "/w/stage1/DIET-s1-101-step015.pt", "sha256": "a" * 64, "state_sha256": "b" * 64, "bytes": 9,
          "step": 15, "save_seconds": 1.0, "hash_seconds": 2.0}
    res = {"units": [{"name": "generation", "status": "DONE", "materials": {"sha256": "c" * 64, "file": "/w/m.json"}},
                     {"name": "DIET-s1-101", "status": "DONE", "stop_step": 15, "parts_done": ["train", "save"],
                      "checkpoint": ck},
                     {"name": "DIET-s1-202", "status": "CUT", "stop_step": 12, "parts_done": ["train"],
                      "checkpoint": None}]}
    f7 = AN.for_sb7(res)
    assert f7["seeds"]["101"]["checkpoint"] == {k: ck[k] for k in ("path", "sha256", "state_sha256", "bytes", "step")}
    assert f7["seeds"]["202"]["checkpoint"] is None and f7["seeds"]["202"]["trained_to_stop"]
    assert f7["materials"]["file"] == "/w/m.json"


@needs_inputs
def test_loaded_stage1_then_stage2_equals_replay_then_stage2(contract, smoke, tmp_path):
    """OWNER_MESSAGE_PATCH.md item 3: SB6's stage 1 with checks to a COARSE_JUMP at 12, its model saved
    (run_sb6.save_stage1); SB7's two ways to the stage-1 model -- the file (run_sb7.load_stage1: both hashes checked)
    and the replay without checks (run_sb7.replay_stage1) -- then stage 2 (a new optimizer and warmup) from each for
    15 steps: every step's state_sha256 and loss equal."""
    sys.path.insert(0, str(SB7))
    import run_sb7 as R7
    ctx = SimpleNamespace(checkpoint_dir=tmp_path / "stage1", device="cpu", log=lambda m: None, contract=contract,
                          mode=MODE, seqs=smoke["seqs"], review=smoke["review"], load_base=lambda: _model(smoke),
                          n_verified=True, n_sha=None, guard=None)

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        return {"acq1": F(17, 20) if ev["step"] >= 12 else F(3, 10), "acq2": F(1, 10)}
    m6 = _model(smoke)
    r6 = DT.train_stage_diet(m6, smoke["seqs"], DT.stage_spec(contract, 1, 202), contract, MODE, "cpu", F(1, 5),
                             on_event, review=smoke["review"], checks=True, streams_n=smoke["n"])
    assert (r6["outcome"], r6["stop_step"]) == (T.COARSE_JUMP, 12)
    op, _ = _op()
    ck = RUN.save_stage1(ctx, m6, "DIET-s1-202", 12, op, {"name": "DIET-s1-202"})
    del m6
    out = {"name": "DIET-202", "stage1": {"replay": None}}
    loaded, crec = R7.load_stage1(ctx, op, out, ck)
    assert crec["sha256_equal"] and crec["state_sha256_equal"] and crec["bytes"] == ck["bytes"]
    holder = {}
    replayed = R7.replay_stage1(ctx, op, out, DT.stage_spec(contract, 1, 202, run="DIET-s1-202", steps=12), 12, {},
                                holder)
    assert holder["model"] is replayed and out["stage1"]["replay"]["steps_run"] == 12
    assert T.state_sha256(loaded) == T.state_sha256(replayed) == ck["state_sha256"]
    spec2 = DT.stage_spec(contract, 2, 202, run="DIET-s2-202", steps=15)
    runs = []
    for model in (loaded, replayed):
        T.release_gradients(T.trainable_parameters(model), "cpu")          # as run_sb6.score_both before stage 2
        model.eval()
        model.train()
        shas = []
        r = DT.train_stage_diet(model, smoke["seqs"], spec2, contract, MODE, "cpu", None, None,
                                review=smoke["review"], checks=False, log_fn=lambda e, m=model: shas.append(
                                    T.state_sha256(m)), streams_n=smoke["n"])
        runs.append((shas, r["log"]))
    (sha_l, log_l), (sha_r, log_r) = runs
    assert len(sha_l) == 15 and sha_l == sha_r and len(set(sha_l)) == 15
    for key in ("loss", "ce", "extra_loss", "grad_norm", "lr", "rows"):
        assert [e[key] for e in log_l] == [e[key] for e in log_r], key


@needs_inputs
@pytest.mark.parametrize("number", [1, 2])
def test_diet_gradient_equals_its_loss_in_one_graph(contract, smoke, monkeypatch, number):
    """One DIET step (two phases: facts + 2 texts, then each self-answer alone) against the loss written in one graph:
    fact CE + 1.0 x (2 text CE + 2 math answer CE + 2 instruction answer CE) / 6; every parameter tensor's gradient
    within 1e-4 of its largest reference gradient; ce, loss and the extra loss."""
    tr = contract.v1b.training
    spec = DT.stage_spec(contract, number, 101, steps=1)
    got = {}
    orig = torch.nn.utils.clip_grad_norm_

    def grab(params, *a, **k):
        params = list(params)
        got["grads"] = [p.grad.detach().clone() for p in params]
        return orig(params, *a, **k)
    monkeypatch.setattr(torch.nn.utils, "clip_grad_norm_", grab)
    m = _model(smoke)
    names = [n for n, p in m.named_parameters() if p.requires_grad]
    res = DT.train_stage_diet(m, smoke["seqs"], spec, contract, MODE, "cpu", None, None, review=smoke["review"],
                              checks=False, streams_n=smoke["n"])
    monkeypatch.undo()
    entry = res["log"][0]
    # the reference, independent of train_stage_diet
    rv = smoke["review"]
    m = _model(smoke)
    m.train()
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, smoke["n"])
    ac = dict(device_type="cpu", dtype=torch.bfloat16)
    ids, mask = T.pad_right([smoke["seqs"][b][i] for b, i in streams.step(1)], tr.endoftext_id, "cpu")
    with torch.autocast(**ac):
        lf = m(input_ids=ids, attention_mask=mask).logits
    ce = T.token_ce(lf, ids, mask)
    items = []
    picks = {p: SDD.review_step(rv["orders"][p], 1, k) for p, k in SDD.PER_STEP.items()}
    a_ids, a_mask = T.pad_right([rv["pools"]["text"][j] for j in picks["text"]], tr.endoftext_id, "cpu")
    with torch.autocast(**ac):
        lt = m(input_ids=a_ids, attention_mask=a_mask).logits
    lp = torch.log_softmax(lt[:, :-1].float(), -1)
    nll = -lp.gather(-1, a_ids[:, 1:].unsqueeze(-1)).squeeze(-1)
    w = a_mask[:, 1:].float()
    items += list((nll * w).sum(1) / w.sum(1))
    for p in ("math", "instruction"):
        for j in picks[p]:
            it = rv["pools"][p][j]
            x = torch.tensor([it["ids"]])
            with torch.autocast(**ac):
                lq = m(input_ids=x).logits
            lp = torch.log_softmax(lq[0].float(), -1)
            items.append(-torch.stack([lp[t - 1, it["ids"][t]] for t in range(it["start"], len(it["ids"]))]).mean())
    extra = sum(items) / 6
    loss = ce + 1.0 * extra
    m.zero_grad(set_to_none=True)
    loss.backward()
    ref = {n: p.grad.detach().clone() for n, p in m.named_parameters() if p.grad is not None}
    assert len(got["grads"]) == len(names) == len(ref)
    worst = 0.0
    for n, g in zip(names, got["grads"]):
        r = ref[n]
        worst = max(worst, (g - r).abs().max().item() / max(r.abs().max().item(), 1e-12))
    print("stage %d: largest |difference| / largest |reference gradient| over the parameter tensors = %.3e" % (
        number, worst))
    assert worst < 1e-4
    assert entry["ce"] == pytest.approx(ce.item(), rel=1e-6)
    assert entry["extra_loss"] == pytest.approx(extra.item(), rel=1e-5)
    assert entry["loss"] == pytest.approx(loss.item(), rel=1e-5)
    assert entry["review_items"] == 6 and len(entry["rows"]) == (8 if number == 1 else 12)
    assert entry["math_items"] == picks["math"] and entry["instruction_items"] == picks["instruction"]
    assert entry["answer_tokens"] == [len(rv["pools"][p][j]["ids"]) - rv["pools"][p][j]["start"]
                                      for p in ("math", "instruction") for j in picks[p]]


# ------------------------------------------------------------------------------------------------ the end point

def test_never_end_point_scores_both_batches(contract, monkeypatch):
    calls = []

    def fake(ctx, spec, model, step, op, out, kind="check_end"):
        calls.append((step, kind))
        return {"acq1": F(1, 2), "acq2": F(1, 10), "scores": {"b": F(0), "a": F(1)}}
    monkeypatch.setattr(RUN, "score_both", fake)
    spec = DT.stage_spec(contract, 1, 101)
    rec = RUN.stage_end(None, spec, None, {"outcome": T.NEVER, "stop_step": 160, "checks": []}, None, {})
    assert calls == [(160, "check_end")]
    assert (rec["step"], rec["check_kind"], rec["composed_of"]) == (160, "both-batch scoring at S_max (NEVER)",
                                                                    [T.COARSE])
    assert list(rec["scores"]) == ["a", "b"] and RUN.measured_values(rec) == (F(1, 2), F(1, 10))


def _replay(design, run, a0, number=1, rule=None, s_max=160):
    rule = rule or SimpleNamespace(coarse=6, fine=DT.FINE[number], threshold={1: F(2, 5), 2: F(1, 5)},
                                   stop_level=F(4, 5))
    sch = T.CheckSchedule(rule, number, s_max, a0)
    for q in range(1, s_max + 1):
        k = sch.kind(q)
        if k is not None:
            sch.record(q, k, F(design[run]["batch%d" % number](q), 100))
        if sch.stopped:
            return sch.outcome, sch.s_star, sch.switch_step, q
    return T.NEVER, None, sch.switch_step, s_max


def test_smoke_design_paths():
    assert _replay(RUN.SMOKE_DESIGN, "DIET-s1-101", F(1, 5)) == (T.REACHED, 15, 12, 15)
    assert _replay(RUN.SMOKE_DESIGN, "DIET-s1-202", F(1, 5)) == (T.COARSE_JUMP, None, None, 12)
    for name in EST.SIM_COSTS["sb6"]:
        rows = EST.sim_rows("sb6", name)
        d = RUN.sim_design(rows)
        for unit, (sw, ss) in rows.items():
            assert _replay(d, unit, F(1, 5))[:3] == (T.REACHED, ss, sw)


# ------------------------------------------------------------------------------------------------ the time rules

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def test_first_estimates_cover_every_kind():
    kinds = set()
    for p in (HERE / "run_sb6.py", HERE / "sb6_train.py", SB7 / "run_sb7.py"):
        kinds |= set(re.findall(r'op\("([a-z_0-9]+)"', p.read_text(encoding="utf-8")))
    # the kinds named by a format (generation per pool, checks per kind) and run_sb4's parts SB6 / SB7 call
    kinds |= {"step_DIET", "gen_math", "gen_instruction", "check_coarse", "check_fine", "check_other", "check_end",
              "gen_gsm8k", "gen_ifeval", "d2prime"}
    assert kinds <= set(EST.FIRST_ESTIMATE), kinds - set(EST.FIRST_ESTIMATE)
    for run in ("sb6", "sb7"):
        for name in EST.SIM_COSTS[run]:
            assert set(EST.SIM_COSTS[run][name]) == set(EST.FIRST_ESTIMATE)


def test_guard_rules_with_sb6_estimates():
    c = FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB6", now=c.now, watchdog=False)
    g.start()
    c.t = LM.HARD_SECONDS - EST.FIRST_ESTIMATE["evaluation"] + 1.0
    with pytest.raises(LM.TimeLimit, match="not started"):
        g.may_start("evaluation", "x")
    g.observe("evaluation", 110.0)
    assert g.estimate("evaluation") == 165.0
    c.t = LM.HARD_SECONDS - 166.0
    g.may_start("evaluation", "x")
    c.t = LM.SOFT_SECONDS - 1.0
    assert g.may_start_run()
    c.t = LM.SOFT_SECONDS
    assert not g.may_start_run()


def test_run_units_not_run_cut_and_stop():
    c = FakeClock()
    g = LM.Guard(EST.FIRST_ESTIMATE, "SB6", now=c.now, watchdog=False)
    g.start()
    ctx = SimpleNamespace(guard=g, log=lambda m: None, write=None)

    def long(cx, out):
        out.update(status="DONE")
        c.t += LM.SOFT_SECONDS
    out = []
    end = RUN.run_units(ctx, out, [("a", long), ("b", long), ("c", long)])
    assert [u["status"] for u in out] == ["DONE", "NOT_RUN", "NOT_RUN"] and "no new unit" in end

    def cut(cx, o):
        o.update(status="CUT")
        raise LM.TimeLimit("x")

    def stop(cx, o):
        o.update(status="MATERIALS_MISMATCH")
        raise RUN.StopRun("INVALID: differ")
    for fn, word in ((cut, "time limit during a"), (stop, "INVALID: differ")):
        c.t = 0.0
        out = []
        end = RUN.run_units(ctx, out, [("a", fn), ("b", long)])
        assert [u["status"] for u in out] == [out[0]["status"], "NOT_RUN"] and end.startswith(word)


@pytest.mark.parametrize("run,name", [(r, n) for r in ("sb6", "sb7") for n in ("hard", "soft")])
def test_sim_scenarios_replayed(run, name):
    res, _ = EST.simulate(EST.sim_ops(run, name), run)
    assert {r["model"]: r["status"] for r in res} == EST.SIM_EXPECT[run][name]


def test_estimate_cases_and_suggestions():
    m, _ = EST.measured()
    for run in ("sb6", "sb7"):
        res, _ = EST.simulate(EST.run_ops(run, "EXPECTED", m), run)
        assert all(r["status"] == "DONE" for r in res)
    res, _ = EST.simulate(EST.run_ops("sb6", "LATEST", m), "sb6")
    assert [r["status"] for r in res] == ["DONE", "DONE", "CUT"]
    assert "stage-1 step cap 160 -> " in EST.suggest("sb6", "LATEST", m)
    for case in EST.CASES:
        res, _ = EST.simulate(EST.run_ops("sb7", case, m), "sb7")
        assert all(r["status"] == "DONE" for r in res), case


def test_estimate_model_file_items():
    """OWNER_MESSAGE_PATCH.md item 3: the save and the file's sha256 in each SB6 seed, after its training; SB7 with
    SB6's files reads the materials and loads each model (no replay step, no generation); without them it regenerates
    and replays. The measured inputs come from E2B's allowed DEV run records."""
    m, src = EST.measured()
    assert m["save"]["n"] == 15 and m["reload"]["n"] == 9 and m["checkpoint_bytes"]["max"] == RUN.CHECKPOINT_BYTES
    assert 13.0 < m["save"]["mean"] < 19.0 and 18.0 < m["reload"]["mean"] < 21.0
    for case in EST.CASES:
        ops6 = EST.run_ops("sb6", case, m)
        for unit in EST.ORDER["sb6"][1:]:
            kinds = [k for k, _, _ in ops6[unit]]
            assert kinds.index("save") == kinds.index("hash_file") - 1 and kinds.index("save") > max(
                i for i, k in enumerate(kinds) if k == "step_DIET") and kinds.index("hash_file") < kinds.index(
                "evaluation")
        with_f, without = EST.run_ops("sb7", case, m), EST.run_ops("sb7", case, m, files=False)
        assert [k for k, _, _ in with_f["materials"]] == ["read_materials"]
        assert "gen_math" in [k for k, _, _ in without["materials"]]
        for unit in EST.ORDER["sb7"][1:]:
            assert [k for k, _, _ in with_f[unit][:3]] == ["hash_file", "reload", "check_end"]
            assert [k for k, _, _ in without[unit][:2]] == ["load", "step_DIET"]
        fs = EST.file_seconds(case, m)
        if case == "EXPECTED":
            assert (fs["save"][0], fs["reload"][0]) == (m["save"]["mean"], m["reload"]["mean"])
        else:
            assert fs["save"][0] == m["save"]["max"] + m["verify_n"]["max"]


@needs_inputs
def test_estimate_prompt_tokens_from_the_inputs(tok):
    import statistics
    inputs = Path(INPUTS)
    gsm, dolly, ife = SD.read_gsm8k(inputs), SDD.read_dolly(inputs), SD.read_ifeval(inputs)
    for pool, rows in (("math", SDD.review_math_rows(gsm)), ("instruction", SDD.review_instruction_rows(dolly, ife))):
        lens = [len(x) for x in SDD.contexts(tok, pool, rows)]
        assert round(statistics.fmean(lens), 1) == EST.PROMPT_TOKENS[pool]["mean"]
        assert max(lens) == EST.PROMPT_TOKENS[pool]["max"]


# ------------------------------------------------------------------------------------------------ N's reference

@needs_data
def test_n_reference_from_sb4():
    import sb3_data as SD3
    from metrix_e2b import evaluate as E
    rows = SD3.load_rows(Path(DATA))
    fz = FE.load(SD.REPO_ROOT)
    ev = CE.load(fz).v1b.evaluation
    d2 = E.smoke_subset(rows, M.FORMAL_MODE, ev)["d2_dev.jsonl"]
    inputs = Path(INPUTS)
    g_rows, i_rows = SD.gsm8k_sample(SD.read_gsm8k(inputs)), SD.ifeval_sample(SD.read_ifeval(inputs))
    ref = RUN.n_reference_sb4(RUN.SB4_RESULT, d2, g_rows, i_rows)
    nv = AN.n_values(ref)
    assert (nv["d2prime"], nv["gsm8k"], nv["ifeval_loose"]) == (F(403, 700), F(169, 200), F(99, 150))
    assert all(v["equal"] for v in ref["message_values"].values())


def test_n_reference_refuses_a_smoke_file(tmp_path):
    p = tmp_path / "sb4.json"
    p.write_text(json.dumps({"label": SD.SANDBOX_LABEL, "smoke": "SMOKE"}), encoding="utf-8")
    with pytest.raises(SystemExit, match="REFUSED"):
        RUN.n_reference_sb4(p, [], [], [])


# ------------------------------------------------------------------------------------------------ outputs

def test_inputs_have_no_weights():
    if not INPUTS:
        pytest.skip("SB6_INPUTS not set")
    mdir = Path(INPUTS) / "qwen_model"
    assert (mdir / "config.json").exists()
    assert not any(mdir.glob("*.safetensors")) and not any(mdir.glob("*.bin"))


def _load(p):
    if not p.exists():
        pytest.skip("no smoke output %s" % p)
    return json.loads(p.read_text(encoding="utf-8"))


def test_smoke_output_when_present():
    res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    assert res["label"] == SD.SANDBOX_LABEL and res["smoke"] and res["exit_code"] == 0
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(SD.SANDBOX_LABEL)
    u = {x["name"]: x for x in res["units"]}
    assert [x["status"] for x in res["units"]] == ["DONE", "DONE", "DONE"]
    assert (u["DIET-s1-101"]["outcome"], u["DIET-s1-101"]["s_star"], u["DIET-s1-101"]["switch_step"]) == (
        "REACHED", 15, 12)
    assert (u["DIET-s1-202"]["outcome"], u["DIET-s1-202"]["stop_step"]) == ("COARSE_JUMP", 12)
    for name in ("DIET-s1-101", "DIET-s1-202"):
        e = u[name]
        assert {"evaluation", "d2prime", "gsm8k", "ifeval", "train", "save"} <= set(e["parts_done"])
        ck = e["checkpoint"]
        assert Path(ck["path"]).name == "%s-step%03d.pt" % (name, e["stop_step"]) and ck["step"] == e["stop_step"]
        assert len(ck["sha256"]) == len(ck["state_sha256"]) == 64 and ck["bytes"] > 0
        if Path(ck["path"]).is_file():                  # the smoke's work directory (outside the repository)
            assert RUN.file_sha256(ck["path"]) == ck["sha256"] and Path(ck["path"]).stat().st_size == ck["bytes"]
        assert all(x["review_items"] == 6 for x in e["log"]) and len(e["log"]) == e["stop_step"]
        assert e["end_check"]["acq1"] and e["end_check"]["scores"]
    assert res["test_guard_refused"] == []
    f7 = res["for_sb7"]
    assert f7["materials"]["sha256"] == u["generation"]["materials"]["sha256"]
    assert {s: (v["stop_step"], v["trained_to_stop"]) for s, v in f7["seeds"].items()} == {"101": (15, True),
                                                                                           "202": (12, True)}
    assert {s: v["checkpoint"]["sha256"] for s, v in f7["seeds"].items()} == {
        "101": u["DIET-s1-101"]["checkpoint"]["sha256"], "202": u["DIET-s1-202"]["checkpoint"]["sha256"]}
    assert f7["materials"]["file"] == u["generation"]["materials"]["file"] and res["disk"]["needed_bytes"] is None


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {x["name"]: x["status"] for x in res["units"]} == EST.SIM_EXPECT["sb6"][name]
    want, end = EST.simulate(EST.sim_ops("sb6", name), "sb6")
    assert res["gpu_seconds"] == pytest.approx(end)


def test_analysis_script_recomputes_the_smoke_outputs():
    for d in (RUN.SMOKE_DIR, RUN.SIM_DIR / "hard", RUN.SIM_DIR / "soft"):
        p = d / RUN.RESULT_JSON
        if not p.exists():
            pytest.skip("no smoke output %s" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb6_analysis.py"), str(p)], cwd=str(SD.REPO_ROOT),
                             capture_output=True, text=True, env={k: v for k, v in os.environ.items()
                                                                   if k != "PYTHONPATH"})
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_summary_renders_from_the_json_also_as_an_a100_result():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    res = _load(p)
    an = res.pop("analysis")
    assert AN.summary_md(res, an, res["smoke"]) == (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8")
    res["smoke"] = None
    assert AN.summary_md(res, AN.analyze(res), None).startswith(SD.SANDBOX_LABEL)


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    assert SDD.DOLLY["sha256"] in text and SDD.DOLLY["revision"] in text
    table = dict(re.findall(r"^\| `(metrix/[^`]+\.json)` \|[^|]*\| `([0-9a-f]{64})` \|$", text, flags=re.M))
    assert table
    for path, sha in table.items():
        assert hashlib.sha256((SD.REPO_ROOT / path).read_bytes()).hexdigest() == sha, path
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    assert "--force" not in text and "push -f" not in text and "--tags" not in text


def test_dataclass_spec_is_frozen_e2b(contract):
    spec = DT.stage_spec(contract, 1, 101)
    base = T.stage_spec(contract, "F-stage1", 101)
    assert dataclasses.replace(spec, stage=base.stage, run=base.run) == base
