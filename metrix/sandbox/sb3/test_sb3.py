"""SANDBOX：不是证据

Tests of SB3 (CPU; no model weights; the smoke model is random). Run from the repository root:
  SB3_INPUTS=DIR [SB3_DATA=DIR] python -m pytest -v -p no:cacheprovider metrix/sandbox/sb3/test_sb3.py
SB3_INPUTS: the non-TEST inputs (sb3_data.py fetch) and qwen_model/config.json; SB3_DATA: the data directory of
`sb3_data.py prepare` (the real QA items); the tests that need them are skipped without them.

The three checks of OWNER_MESSAGE.md part C item 4:
- no TEST file is opened: the SB3 sources name no TEST file outside the guard block (static scan); the TEST guard
  refuses the TEST files of this checkout (metrix/e2b/results/test_details/, test_evaluation_result.json, ...) and
  lets the files SB3 reads through; fetch downloads no TEST file (the download function replaced by a recorder);
  check_trace.py sees every open of the smoke (the acceptance outputs);
- the QA items do not overlap the D2 DEV prompts (made-up rows; the real MMLU dev items with SB3_DATA);
- with no extra item, train_stage_sb3 equals metrix_e2b.train.train_stage step by step (state_sha256 after every
  step, ce, loss, gradient norm; F stage 1, F-seq stage 2) and with A's plain-text KL only it equals E2B's arm-A step
  (also kl); the same with the checks and the stop.
The three checks of the revision (the second Owner message of OWNER_MESSAGE.md, part A item 2):
- (1) M-KL without its QA items equals E2B's arm-A step step by step (the test above, kept);
- (2) KL_ans comes from one position of each QA item, the position the D2 scoring function reads: answer_kl reads
  answer_position only (made-up logits; the gradient is zero elsewhere); with the smoke model, M-KL's QA input is the
  D2 scoring context and the letter log-probabilities at answer_position equal evaluate.score_d2's scores; in the
  training step, every item's kl_ans equals the KL at the last position of its D2 context (written independently);
- (3) the gradient of each recipe (two phases) equals the gradient of its loss written in one graph, within the bound
  of 4a1969c (1e-4 of the largest reference gradient of each tensor); M-KL's model is moved away from N's copy first,
  so that KL_text, KL_ans and their gradients are not zero (at step 1 theta = N's copy and every KL is 0).
And: the plan; the time rules and run_all's NOT_RUN / CUT handling;
the steps, step times and switch kept by a run stopped in the middle (keep_progress);
the simulated-clock scenarios; the analysis against the E2B records (with SB3_DATA: the stop-evaluation summary
of the A100 path, applied to the recorded units of each E2B baseline, equals the summary E2B recorded).
"""
import contextlib
import dataclasses
import os
import re
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import sb3_data as SD                           # noqa: E402
import sb3_train as TR                          # noqa: E402
import sb3_analysis as AN                       # noqa: E402
import estimate_gpu_time as EST                 # noqa: E402
import run_sb3 as RUN                           # noqa: E402  (installs the TEST guard in this process)
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import damage_data as DD        # noqa: E402
from metrix_e2b import data as D                # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import mode as M                # noqa: E402
from metrix_e2b import models as MD             # noqa: E402
from metrix_e2b import streams as SS            # noqa: E402
from metrix_e2b import train as T               # noqa: E402

INPUTS = os.environ.get("SB3_INPUTS")
DATA = os.environ.get("SB3_DATA")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB3_INPUTS (tokenizer, qwen_model/config.json) not set")
needs_data = pytest.mark.skipif(not (INPUTS and DATA), reason="SB3_INPUTS and SB3_DATA not set")
F = Fraction
SD.install_test_guard()


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


# ------------------------------------------------------------------------------------------------ no TEST

SOURCES = ("sb3_data.py", "sb3_train.py", "sb3_analysis.py", "run_sb3.py", "estimate_gpu_time.py", "check_trace.py")
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")


def test_sources_name_no_test():
    """The only TEST names in the SB3 sources: the guard block of sb3_data.py and the key of the input SB3 leaves out
    (NOT_USED_INPUT). evaluate_model is called only with parts=P.EVAL_PARTS (DEV), never with a split."""
    data_lines = (HERE / "sb3_data.py").read_text(encoding="utf-8").splitlines()
    a = data_lines.index("# --- TEST guard names (the only TEST file names in the SB3 sources; test_sb3.py allows "
                         "them in this block only)")
    b = data_lines.index("# --- end of the TEST guard names")
    allowed_lines = set(range(a + 1, b + 2)) | {i + 1 for i, ln in enumerate(data_lines)
                                                if ln.startswith('NOT_USED_INPUT = "d2_test_source"')}
    hits = []
    for name in SOURCES:
        text = (HERE / name).read_text(encoding="utf-8")
        for pat in FORBIDDEN:
            for m in re.finditer(pat, text):
                line = text[:m.start()].count("\n") + 1
                if not (name == "sb3_data.py" and line in allowed_lines):
                    hits.append((name, line, m.group(0)))
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (name, m.group(0))
    assert hits == []
    assert b - a == 4


def _refused(path):
    before = len(SD._GUARD["refused"])
    with pytest.raises(PermissionError, match="SB3 TEST guard"):
        open(path, "rb").close()
    assert SD._GUARD["refused"][before:] == [str(path)]


def test_guard_refuses_the_test_files_of_this_checkout(tmp_path):
    res = SD.E2B_RESULTS
    for name in ("test_evaluation_result.json", "test_evaluation_marker.json", "gpu_clock.json",
                 "device_ledger.json", "runs/F-cons-101.json", "runs/Z-101.json"):
        if (res / name).exists():
            _refused(res / name)                # exists, so PermissionError proves the guard (not ENOENT)
    details = res / "test_details"
    if details.exists():
        with pytest.raises(PermissionError):
            os.listdir(details)
        _refused(details / "any_name.json")
    audit = SD.E2B_AUDIT
    if audit.exists():
        with pytest.raises(PermissionError):
            os.listdir(audit)
    for name in FE.TEST_FILES + ("test-00000-of-00001.parquet",):
        _refused(tmp_path / name)               # does not exist: PermissionError, not FileNotFoundError
    _refused(tmp_path / "x" / "test_details" / "a.json")
    assert SD.is_test_path(res / "command_output" / "anything.txt")


def test_guard_lets_the_sb3_files_through(fz, tmp_path):
    for name in sorted(SD.RESULTS_ALLOWED):
        p = SD.E2B_RESULTS / name
        assert p.is_file(), name
        open(p, "rb").close()
    for p in (SD.REPO_ROOT / "metrix" / "e2b" / "PROTOCOL_FROZEN", tmp_path / "anchor_text.jsonl",
              tmp_path / "d2_dev.jsonl", tmp_path / "dev-00000-of-00001.parquet"):
        assert not SD.is_test_path(p), p
    (tmp_path / "d2_dev.jsonl").write_text("{}\n")
    assert (tmp_path / "d2_dev.jsonl").read_text() == "{}\n"


def test_nontest_layout_leaves_out_the_test_source(fz, tmp_path):
    paths = SD.nontest_input_paths(fz, tmp_path)
    assert SD.NOT_USED_INPUT not in paths
    assert not any(SD.is_test_path(p) or "test" in Path(p).name for p in paths.values())
    assert "test" not in SD.qa_source_path(tmp_path).name and SD.MMLU_DEV["file"].startswith("all/dev-")


def test_fetch_downloads_no_test_file(fz, tmp_path, monkeypatch):
    import huggingface_hub
    calls = []
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda *a, **k: calls.append((a, k)))
    monkeypatch.setattr(SD, "check_nontest_inputs", lambda fz_, d: ({}, {}))
    SD.fetch_nontest(fz, tmp_path)
    files = [a[1] for a, k in calls]
    dp = DD.damage_params(fz.v1b)
    assert dp.d2_dev_file in files and SD.MMLU_DEV["file"] in files and len(files) == 8
    assert not any("test" in Path(f).name for f in files)


# ------------------------------------------------------------------------------------------------ QA items

@pytest.fixture(scope="module")
def tok(fz):
    if not INPUTS:
        pytest.skip("SB3_INPUTS not set")
    return SD.load_tokenizer(fz, INPUTS)


def test_qa_items_exclude_d2_dev_prompts(fz):
    dp = DD.damage_params(fz.v1b)
    src = [{"question": "Q%d?" % i, "subject": "s%d" % (i % 3), "choices": ["a", "b", "c", "d"], "answer": i % 4}
           for i in range(8)]
    src.append({"question": "bad", "subject": "s", "choices": ["a", "b", "c"], "answer": 0})
    dev = {"e2b_d2_dev": {DD.d2_prompt(dp, "Q2?", ["a", "b", "c", "d"])},
           "v1_d2_dev": {DD.d2_prompt(dp, "Q5?", ["a", "b", "c", "d"]), DD.d2_prompt(dp, "Q2?", ["a", "b", "c", "d"])}}
    items, info = SD.build_qa_items(dp, src, dev)
    assert [x["source_row"] for x in items] == [0, 1, 3, 4, 6, 7]
    assert info["excluded"] == {"not_4_choices_or_answer": 1, "prompt_equal_to_e2b_d2_dev_prompt": 1,
                                "prompt_equal_to_v1_d2_dev_prompt": 1}
    assert info["equal_prompts_per_dev_set"] == {"e2b_d2_dev": 1, "v1_d2_dev": 2}
    assert not ({x["prompt"] for x in items} & set().union(*dev.values()))
    assert [x["answer"] for x in items] == [dp.d2_letters[i % 4] for i in (0, 1, 3, 4, 6, 7)]


@needs_inputs
def test_smoke_qa_items_do_not_overlap_d2_dev(fz, contract, tok):
    rows, _, qa_rows = SD.synthetic_data(fz, tok, contract.v1b.training.anchor_n_docs)
    qa = SD.prepare_qa_smoke(fz, tok, contract.v1b.evaluation, rows, qa_rows)
    dev = {x["prompt"] for x in rows["d2_dev.jsonl"]} | {x["prompt"] for x in rows[D.V1_D2_DEV_FILE]}
    assert qa["items"] and not ({x["prompt"] for x in qa["items"]} & dev)
    assert qa["info"]["excluded"]["prompt_equal_to_e2b_d2_dev_prompt"] == 1     # the made-up rows hold one


@needs_data
def test_real_qa_items_do_not_overlap_d2_dev(fz, contract, tok):
    rows = SD.load_rows(DATA)
    qa = SD.prepare_qa(fz, tok, contract.v1b.evaluation, INPUTS, rows)
    dev_e2b = {x["prompt"] for x in rows["d2_dev.jsonl"]}
    dev_v1 = {x["prompt"] for x in rows[D.V1_D2_DEV_FILE]}
    prompts = {x["prompt"] for x in qa["items"]}
    assert len(dev_e2b) == 700 and len(dev_v1) == 800
    assert not (prompts & dev_e2b) and not (prompts & dev_v1)
    info = qa["info"]
    assert info["source_rows"] == 285 and info["items"] == len(qa["items"]) == 284
    assert info["excluded"] == {"not_4_choices_or_answer": 0, "prompt_equal_to_e2b_d2_dev_prompt": 0,
                                "prompt_equal_to_v1_d2_dev_prompt": 1}
    assert info["source_sha256"] == SD.MMLU_DEV["sha256"]
    assert info["items_canonical_sha256"] == "5c8a3787fb67adfa9d5e3a49d8e04aa81a963c757413fd4cf894255da981bdaf"
    assert sorted(qa["order"]) == list(range(284)) and qa["order"][:4] == [32, 182, 166, 197]
    ev = contract.v1b.evaluation
    for it, sq in zip(qa["items"], qa["seqs"]):
        assert sq["letter_id"] == ev.d2_letter_ids[ev.d2_letters.index(it["answer"])]
    assert max(len(s["ids"]) for s in qa["seqs"]) == 553


def test_qa_order_and_steps():
    order = SD.qa_order(9)
    assert sorted(order) == list(range(9)) and order == SD.qa_order(9) and order != list(range(9))
    assert SD.qa_step(order, 1) == order[:4] and SD.qa_step(order, 2) == order[4:8]
    assert SD.qa_step(order, 3) == [order[8], order[0], order[1], order[2]]
    with pytest.raises(ValueError):
        SD.qa_step(order, 0)


@needs_inputs
def test_qa_sequence_is_the_d2_context_and_the_letter(fz, contract, tok):
    from metrix_e2b import evaluate as E
    ev = contract.v1b.evaluation
    dp = DD.damage_params(fz.v1b)
    item = {"prompt": DD.d2_prompt(dp, "What is 2 + 2?", ["3", "4", "5", "6"]), "answer": "B"}
    sq = SD.qa_sequences(tok, ev, [item])[0]
    ctx = E.d2_context(tok, item["prompt"], ev)
    assert sq["ids"] == ctx + [ev.d2_letter_ids[1]] and sq["context_len"] == len(ctx)
    TR.check_qa_item(sq)
    assert tok.decode([sq["letter_id"]]).strip() == "B"


# ------------------------------------------------------------------------------------------------ plan

def test_plan_matches_the_frozen_contract(contract):
    assert TR.check_plan(contract)
    assert [r.name for r in TR.RUNS] == ["M-KL-s1", "R-TQ-s1", "R-T-s1", "M-KL-s2", "R-TQ-s2", "R-T-s2"]
    assert {k: (r.config, r.text, r.qa, r.extra) for k, r in TR.RECIPES.items()} == {
        "M-KL": ("A", 4, 4, "kl"), "R-TQ": ("F", 4, 4, "ce"), "R-T": ("F", 4, 0, "ce")}
    st = contract.stages
    assert [st[TR.stage_key(TR.RECIPES[r.recipe], r.number)].s_max for r in TR.RUNS] == [160] * 3 + [120] * 3
    assert st["A-stage1"].parts == st["F-stage1"].parts and st["A-seq.stage2"].parts == st["F-seq.stage2"].parts
    assert contract.lr == {"F": 3e-5, "A": 1e-4} and contract.anchor_lambda == 1.0 and TR.EXTRA_WEIGHT == 1.0
    assert T.stage_spec(contract, "F-stage1", TR.SEED).seed == 101
    bad = dataclasses.replace(contract, stages=dict(contract.stages, **{
        "F-seq.stage2": dataclasses.replace(contract.stages["F-seq.stage2"], s_max=150)}))
    with pytest.raises(Exception, match="S_max 150"):
        TR.check_plan(bad)
    with pytest.raises(Exception, match="cannot start"):
        TR.check_plan(contract, runs=(TR.RunDef("A", "M-KL", 1), TR.RunDef("B", "R-T", 2, "A")))


# ------------------------------------------------------------------------------------------------ losses

def test_answer_kl_reads_one_position():
    """(revision, test (2), made-up logits) KL_ans of one QA item is KL(p_base || p_theta) at answer_position (the
    last position of the D2 context, context_len - 1) and at no other position: new logits at every other position
    leave it bitwise unchanged, a change at that position changes it, its gradient is zero at every other position;
    it is train.anchor_kl (A's KL) over a window holding that one position."""
    g = torch.Generator().manual_seed(3)
    L, V = 17, 41
    item = {"ids": list(range(100, 100 + L)) + [5], "context_len": L, "letter_id": 5}
    TR.check_qa_item(item)
    assert TR.answer_input(item) == item["ids"][:L] and TR.answer_position(item) == L - 1
    lt = torch.randn(1, L, V, generator=g, requires_grad=True)
    lb = torch.randn(1, L, V, generator=g)
    k = TR.answer_kl(lt, lb, item)
    pb, pt = torch.log_softmax(lb[0, L - 1], -1), torch.log_softmax(lt[0, L - 1].detach(), -1)
    assert torch.allclose(k.detach(), (pb.exp() * (pb - pt)).sum(), rtol=1e-6, atol=0) and k.item() > 0
    one = T.anchor_kl(lt.detach()[:, L - 1:].repeat(1, 2, 1), lb[:, L - 1:].repeat(1, 2, 1),
                      torch.ones(1, 2, dtype=torch.long))
    assert torch.allclose(one, k.detach(), rtol=1e-6, atol=0)
    lt2, lb2 = lt.detach().clone(), lb.clone()
    lt2[0, :L - 1] = 5 * torch.randn(L - 1, V, generator=g)
    lb2[0, :L - 1] = 5 * torch.randn(L - 1, V, generator=g)
    assert torch.equal(TR.answer_kl(lt2, lb2, item), k.detach())
    lt3 = lt.detach().clone()
    lt3[0, L - 1] += torch.randn(V, generator=g)
    assert not torch.equal(TR.answer_kl(lt3, lb, item), k.detach())
    k.backward()
    assert lt.grad[0, :L - 1].abs().max().item() == 0.0 and lt.grad[0, L - 1].abs().max().item() > 0.0


def test_sequence_ce_and_letter_ce():
    g = torch.Generator().manual_seed(1)
    logits = torch.randn(3, 10, 23, generator=g)
    ids = torch.randint(0, 23, (3, 10), generator=g)
    mask = torch.ones(3, 10, dtype=torch.long)
    mask[1, 6:] = 0
    mask[2, 3:] = 0
    per = TR.sequence_ce(logits, ids, mask)
    for i, L in enumerate((10, 6, 3)):
        one = T.token_ce(logits[i:i + 1, :L], ids[i:i + 1, :L], mask[i:i + 1, :L])
        assert torch.allclose(per[i], one, rtol=1e-6, atol=0)
    item = {"ids": [1, 2, 3, 4, 9], "context_len": 4, "letter_id": 9}
    lg = torch.randn(1, 5, 23, generator=g)
    assert torch.allclose(TR.letter_ce(lg, item), -torch.log_softmax(lg[0, 3], -1)[9])
    with pytest.raises(Exception):
        TR.check_qa_item({"ids": [1, 2, 3, 4, 8], "context_len": 4, "letter_id": 9})


# ------------------------------------------------------------------------------------------------ training step

@pytest.fixture(scope="module")
def smoke(fz, contract, tok):
    from metrix_e2b import compute as CP
    CP.set_determinism(contract)
    tr = contract.v1b.training
    rows, batches, qa_rows = SD.synthetic_data(fz, tok, tr.anchor_n_docs)
    qa = SD.prepare_qa_smoke(fz, tok, contract.v1b.evaluation, rows, qa_rows)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    return {"rows": rows, "batches": batches, "cfg": cfg, "seqs": seqs, "qa": {"seqs": qa["seqs"], "order": qa["order"]},
            "qa_items": qa["items"], "anchors": [r["ids"] for r in rows["anchor_text.jsonl"]], "n": len(seqs["batch1"])}


MODE = M.smoke_mode(1000)
MOVE_SCALE = 0.01                               # the noise that moves theta away from N's copy (tests of KL only)


def _model(sm, method, moved=False):
    """The smoke model and, for configuration A, N's frozen copy of it; `moved`: theta then moved away from N's copy
    by seeded noise (MOVE_SCALE x N(0, 1) on every parameter), the same every call."""
    m = MD.smoke_model(sm["cfg"], "cpu")
    base = T.make_base_copy(m) if method == "A" else None
    if moved:
        g = torch.Generator().manual_seed(7)
        with torch.no_grad():
            for p in m.parameters():
                p.add_(MOVE_SCALE * torch.randn(p.shape, generator=g, dtype=p.dtype))
    return m, base


def _e2b(contract, sm, spec, a0=None, on_event=None, checks=False):
    m, base = _model(sm, spec.method)
    shas = []
    res = T.train_stage(m, sm["seqs"], spec, contract, MODE, "cpu", a0, on_event or (lambda e: {}), base=base,
                        anchors=sm["anchors"] if base is not None else None, checks=checks,
                        log_fn=lambda e: shas.append(T.state_sha256(m)), streams_n=sm["n"])
    return res.log, shas, res


def _sb3(contract, sm, spec, recipe, a0=None, on_event=None, checks=False):
    m, base = _model(sm, recipe.config)
    shas = []
    res = TR.train_stage_sb3(m, sm["seqs"], spec, contract, MODE, "cpu", a0, on_event or (lambda e: {}), recipe,
                             docs=sm["anchors"] if recipe.text else None, qa=sm["qa"] if recipe.qa else None,
                             base=base, checks=checks, log_fn=lambda e: shas.append(T.state_sha256(m)),
                             streams_n=sm["n"])
    return res["log"], shas, res


@needs_inputs
@pytest.mark.parametrize("stage,recipe", [("F-stage1", TR.NO_EXTRAS), ("F-seq.stage2", TR.NO_EXTRAS),
                                          ("A-stage1", TR.A_TEXT_ONLY), ("A-seq.stage2", TR.A_TEXT_ONLY)])
def test_empty_extras_equal_e2b_train_stage(contract, smoke, stage, recipe):
    spec = dataclasses.replace(T.stage_spec(contract, stage, TR.SEED), steps=8)
    log_e, sha_e, _ = _e2b(contract, smoke, spec)
    log_s, sha_s, res = _sb3(contract, smoke, spec, recipe)
    assert len(sha_e) == len(sha_s) == 8 and sha_e == sha_s and len(set(sha_e)) == 8
    keys = ("rows", "lr", "fact_tokens", "ce", "loss", "grad_norm") + (("kl", "anchor_docs", "anchor_tokens")
                                                                       if recipe.extra == "kl" else ())
    for key in keys:
        assert [e[key] for e in log_e] == [e[key] for e in log_s], key
    assert "qa" not in log_s[0] and "extra_loss" not in log_s[0]
    if recipe.extra == "kl":
        assert res["base_sha256_before"] == res["base_sha256_after"]


@needs_inputs
@pytest.mark.parametrize("stage,recipe", [("F-stage1", TR.NO_EXTRAS), ("A-stage1", TR.A_TEXT_ONLY)])
def test_empty_extras_equal_e2b_with_checks_and_stop(contract, smoke, stage, recipe):
    """With the schedule: a_0 = 1/5, coarse 6 at 1/2 (switch), per-step 7, 8 at 1/2, 9 at 4/5: REACHED at 9."""
    spec = T.stage_spec(contract, stage, TR.SEED)

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        a = F(4, 5) if ev["step"] >= 9 else F(1, 2)
        return {"acq1": a, "acq2": F(1, 10)}
    log_e, sha_e, r_e = _e2b(contract, smoke, spec, F(1, 5), on_event, True)
    log_s, sha_s, r_s = _sb3(contract, smoke, spec, recipe, F(1, 5), on_event, True)
    assert sha_e == sha_s and len(sha_s) == 9
    assert (r_e.outcome, r_e.s_star, r_e.switch_step, r_e.stop_step) == (r_s["outcome"], r_s["s_star"],
                                                                         r_s["switch_step"], r_s["stop_step"])
    assert (r_s["outcome"], r_s["s_star"], r_s["switch_step"]) == (T.REACHED, 9, 6)
    assert [(c["step"], c["check_kind"]) for c in r_e.checks] == [(c["step"], c["check_kind"]) for c in r_s["checks"]]
    assert [e["kind"] for e in r_e.events] == [e["kind"] for e in r_s["events"]] == ["stop"]
    for key in ("ce", "loss", "grad_norm"):
        assert [e[key] for e in log_e] == [e[key] for e in log_s], key


def _reference_grads(contract, sm, spec, recipe, moved=False):
    """The recipe's loss of step 1 written out directly in ONE graph (independent of train_stage_sb3): its value, the
    KL terms / extra loss and the gradient of every parameter. M-KL: KL_text = A's KL over the 4 documents (positions
    t >= 2, token mean); KL_ans = the mean over the 4 QA items of the KL at the LAST position of the item's D2 scoring
    context (fed alone, as evaluate.score_d2 feeds it)."""
    tr, lam = contract.v1b.training, contract.anchor_lambda
    m, base = _model(sm, recipe.config, moved)
    m.train()
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, sm["n"])
    ids, mask = T.pad_right([sm["seqs"][b][i] for b, i in streams.step(1)], tr.endoftext_id, "cpu")
    ac = dict(device_type="cpu", dtype=torch.bfloat16)
    with torch.autocast(**ac):
        lf = m(input_ids=ids, attention_mask=mask).logits
    ce = T.token_ce(lf, ids, mask)
    a_ids, a_mask = T.pad_right([sm["anchors"][d] for d in T.anchor_docs(1, tr)], tr.endoftext_id, "cpu")
    qs = [sm["qa"]["seqs"][j] for j in SD.qa_step(sm["qa"]["order"], 1)] if recipe.qa else []
    out = {}
    if recipe.extra == "kl":
        def kl_rows(x_ids, x_mask):
            """KL(p_N || p_theta) of every position that predicts a next token: [b, L - 1]."""
            with torch.no_grad(), torch.autocast(**ac):
                lb = base(input_ids=x_ids, attention_mask=x_mask).logits
            with torch.autocast(**ac):
                lt = m(input_ids=x_ids, attention_mask=x_mask).logits
            pb = torch.log_softmax(lb[:, :-1].float(), -1)
            pt = torch.log_softmax(lt[:, :-1].float(), -1)
            return (pb.exp() * (pb - pt)).sum(-1)
        w = a_mask[:, 1:].float()
        kl_text = (kl_rows(a_ids, a_mask) * w).sum() / w.sum()
        ans = []
        for q in qs:
            ctx = q["ids"][:q["context_len"]]                       # the D2 scoring context
            x = torch.tensor([ctx + [q["letter_id"]]])               # + the letter, so that its last row predicts it
            ans.append(kl_rows(x, torch.ones_like(x))[0, -1])
        kl_ans = sum(ans) / len(ans)
        loss = ce + lam * (kl_text + kl_ans)
        out.update(kl=(kl_text + kl_ans).item(), kl_text=kl_text.item(), kl_ans=kl_ans.item(),
                   kl_ans_items=[a.item() for a in ans], context_lengths=[q["context_len"] for q in qs])
    else:
        with torch.autocast(**ac):
            lt = m(input_ids=a_ids, attention_mask=a_mask).logits
        lp = torch.log_softmax(lt[:, :-1].float(), -1)
        nll = -lp.gather(-1, a_ids[:, 1:].unsqueeze(-1)).squeeze(-1)
        w = a_mask[:, 1:].float()
        items = list((nll * w).sum(1) / w.sum(1))
        for q in qs:
            with torch.autocast(**ac):
                lq = m(input_ids=torch.tensor([q["ids"]])).logits
            items.append(-torch.log_softmax(lq[0, q["context_len"] - 1].float(), -1)[q["letter_id"]])
        extra = sum(items) / len(items)
        loss = ce + TR.EXTRA_WEIGHT * extra
        out["extra_loss"] = extra.item()
    m.zero_grad(set_to_none=True)
    loss.backward()
    out["loss"], out["ce"] = loss.item(), ce.item()
    out["grads"] = {n: p.grad.detach().clone() for n, p in m.named_parameters() if p.grad is not None}
    return out


@needs_inputs
@pytest.mark.parametrize("name", ["M-KL", "R-TQ", "R-T"])
def test_recipe_gradient_equals_its_loss_in_one_graph(contract, smoke, monkeypatch, name):
    """(revision, tests (2) and (3)) One step of train_stage_sb3 (two phases) against the recipe's loss written in one
    graph (_reference_grads): the gradient of every parameter tensor within 1e-4 of its largest reference gradient
    (the bound of 4a1969c), ce, loss and the KL terms / extra loss. M-KL starts from a model moved away from N's copy
    (_model moved=True), so that KL_text, KL_ans and their gradients are not zero; its kl_ans of every QA item equals
    the KL at the last position of the item's D2 context in the reference (one position per item, the one that
    predicts the letter), the logged position is that one and the tokens fed are the context's."""
    recipe = TR.RECIPES[name]
    moved = recipe.extra == "kl"
    spec = dataclasses.replace(T.stage_spec(contract, TR.stage_key(recipe, 1), TR.SEED), steps=1)
    got = {}
    orig = torch.nn.utils.clip_grad_norm_

    def grab(params, *a, **k):
        params = list(params)
        got["grads"] = [p.grad.detach().clone() for p in params]
        return orig(params, *a, **k)
    monkeypatch.setattr(torch.nn.utils, "clip_grad_norm_", grab)
    m, base = _model(smoke, recipe.config, moved)
    names = [n for n, p in m.named_parameters() if p.requires_grad]
    res = TR.train_stage_sb3(m, smoke["seqs"], spec, contract, MODE, "cpu", None, lambda e: {}, recipe,
                             docs=smoke["anchors"], qa=smoke["qa"] if recipe.qa else None, base=base, checks=False,
                             streams_n=smoke["n"])
    monkeypatch.undo()
    entry = res["log"][0]
    ref = _reference_grads(contract, smoke, spec, recipe, moved)
    assert len(got["grads"]) == len(names) == len(ref["grads"])
    worst = 0.0
    for n, g in zip(names, got["grads"]):
        r = ref["grads"][n]
        scale = r.abs().max().item()
        worst = max(worst, (g - r).abs().max().item() / max(scale, 1e-12))
    print("%s: largest |difference| / largest |reference gradient| over the parameter tensors = %.3e" % (name, worst))
    assert worst < 1e-4
    assert entry["ce"] == pytest.approx(ref["ce"], rel=1e-6)
    assert entry["loss"] == pytest.approx(ref["loss"], rel=1e-5)
    if recipe.extra == "kl":
        print("%s: kl_text %.6g (reference %.6g), kl_ans %.6g (reference %.6g), per item %s (reference %s)" % (
            name, entry["kl_text"], ref["kl_text"], entry["kl_ans"], ref["kl_ans"],
            ["%.6g" % v["kl_ans"] for v in entry["qa"]], ["%.6g" % v for v in ref["kl_ans_items"]]))
        assert ref["kl_text"] > 0 and min(ref["kl_ans_items"]) > 0          # theta moved: neither term is zero
        assert entry["kl_text"] == pytest.approx(ref["kl_text"], rel=1e-5)
        assert entry["kl_ans"] == pytest.approx(ref["kl_ans"], rel=1e-4)
        assert entry["kl"] == pytest.approx(entry["kl_text"] + entry["kl_ans"], rel=1e-12)
        assert entry["kl"] == pytest.approx(ref["kl"], rel=1e-4)
        assert [v["kl_ans"] for v in entry["qa"]] == pytest.approx(ref["kl_ans_items"], rel=1e-4)
        assert [v["position"] for v in entry["qa"]] == [L - 1 for L in ref["context_lengths"]]
        assert entry["qa_lengths"] == ref["context_lengths"] and len(entry["qa"]) == 4
        assert "kl_positions" not in entry
    else:
        assert entry["extra_loss"] == pytest.approx(ref["extra_loss"], rel=1e-5)
        assert entry["extra_items"] == (8 if recipe.qa else 4) and len(entry["text_ce"]) == 4
    assert entry.get("qa_items", []) == (SD.qa_step(smoke["qa"]["order"], 1) if recipe.qa else [])


@needs_inputs
def test_kl_ans_position_is_the_d2_scoring_position(contract, smoke, tok):
    """(revision, test (2), the smoke model) For every smoke QA item: M-KL's QA input (answer_input) is the D2 scoring
    context of its prompt (evaluate.d2_context) and answer_position is the position evaluate.score_d2 reads: the four
    letter log-probabilities of the model's float32 logits at that position equal score_d2's scores of the item (one
    position earlier they do not). With theta moved away from N's copy, answer_kl is the KL of that one position and
    not the mean over the context's positions."""
    from metrix_e2b import evaluate as E
    ev = contract.v1b.evaluation
    items, seqs = smoke["qa_items"], smoke["qa"]["seqs"]
    assert len(items) == len(seqs) >= 4
    m, base = _model(smoke, "A", moved=True)
    m.eval()
    rows = E.score_d2(m, tok, [dict(it, item="qa-%d" % i) for i, it in enumerate(items)], ev, "cpu")
    letters = torch.tensor(list(ev.d2_letter_ids))
    worst = 0.0
    for it, sq, row in zip(items, seqs, rows):
        x = TR.answer_input(sq)
        pos = TR.answer_position(sq)
        assert x == E.d2_context(tok, it["prompt"], ev) and pos == len(x) - 1 == row["context_ids"] - 1
        with torch.no_grad():
            lt = m(input_ids=torch.tensor([x])).logits              # float32, no autocast, as score_d2
            lb = base(input_ids=torch.tensor([x])).logits
        want = torch.tensor(row["scores"], dtype=torch.float64)
        at = torch.log_softmax(lt[0, pos].float(), -1)[letters].double()
        before = torch.log_softmax(lt[0, pos - 1].float(), -1)[letters].double()
        worst = max(worst, (at - want).abs().max().item())
        assert torch.allclose(at, want, rtol=0, atol=1e-5)
        assert not torch.allclose(before, want, rtol=0, atol=1e-3)
        k = TR.answer_kl(lt, lb, sq)
        every = [TR.answer_kl(lt, lb, {"context_len": t + 1}) for t in range(len(x))]     # KL at each position t
        assert torch.equal(k, every[pos]) and k.item() > 0
        mean_all = sum(every) / len(every)
        assert abs(mean_all.item() - k.item()) > 1e-3 * k.item()
    print("largest |letter log-probability at answer_position - score_d2| = %.3e over %d items" % (worst, len(items)))


@needs_inputs
def test_snapshot_restore_exact(smoke):
    m, _ = _model(smoke, "F")
    sha = T.state_sha256(m)
    snap = TR.snapshot_state(m)
    with torch.no_grad():
        for p in m.parameters():
            p.add_(1.0)
    assert T.state_sha256(m) != sha
    m.load_state_dict(snap, strict=True)
    assert T.state_sha256(m) == sha


def test_stage2_from_a0_at_or_above_080_trains_zero_steps(contract):
    g = TR.Guard(watchdog=False)
    g.start()
    ctx = SimpleNamespace(contract=contract, device="cpu", guard=g, memory=TR.Memory("cpu"), a0_designed=None)
    start = {"state": {}, "run": "R-T-s1", "step": 11, "end_check": {"acq1": F(4, 5), "acq2": F(4, 5)},
             "evaluation": {"step": 11, "summary": {}}}
    out = {}
    assert TR.run_stage(ctx, TR.RunDef("R-T-s2", "R-T", 2, "R-T-s1"), out, start=start) is None
    assert (out["status"], out["outcome"], out["steps_run"], out["s_star"]) == (TR.DONE, TR.ZERO_STEPS, 0, 0)
    assert out["start"]["a0"] == F(4, 5) and "R-T-s1" in out["evaluation"]["note"]


@needs_inputs
@pytest.mark.parametrize("where", ["before step 9", "after step 9", "at the stop of step 9"])
def test_a_stopped_run_keeps_its_steps_switch_and_step_times(contract, smoke, where):
    """A TimeLimit in the middle of a stage (R-T, stage 1; a_0 = 1/5, coarse 6 at 1/2: switch, per-step 7, 8 at 1/2,
    9 at 4/5 when reached): the record keeps the optimizer steps trained, the step times of its log and the switch
    (keep_progress, called by run_stage's CUT / MEMORY_STOP / ERROR paths). "after step 9": the hard stop came when
    step 9 had been trained (no log entry); "at the stop of step 9": s* reached, its evaluation refused."""
    spec = T.stage_spec(contract, "F-stage1", TR.SEED)
    m, _ = _model(smoke, "F")

    @contextlib.contextmanager
    def op(kind, what):
        if where == "before step 9" and what.endswith(" step 9"):
            raise TR.TimeLimit("%s not started" % what)
        with TR.timed(kind, what) as t:
            yield t
        if where == "after step 9" and what.endswith(" step 9"):
            raise TR.TimeLimit("%s ended after the hard stop" % what)

    def on_event(ev):
        if ev["kind"] == "stop":
            raise TR.TimeLimit("evaluation at step %d not started" % ev["step"])
        return {"acq1": F(4, 5) if ev["step"] >= 9 else F(1, 2), "acq2": F(1, 10)}
    out, progress = {"log": []}, {}
    with pytest.raises(TR.TimeLimit):
        TR.train_stage_sb3(m, smoke["seqs"], spec, contract, MODE, "cpu", F(1, 5), on_event, TR.RECIPES["R-T"],
                           docs=smoke["anchors"], op=op, log_fn=out["log"].append, streams_n=smoke["n"],
                           progress=progress)
    TR.keep_progress(out, progress)
    steps, logged, reached = {"before step 9": (8, 8, False), "after step 9": (9, 8, False),
                              "at the stop of step 9": (9, 9, True)}[where]
    assert (out["steps_run"], out["step_seconds"]["n"], out["switch_step"]) == (steps, logged, 6)
    assert [e["step"] for e in out["log"]] == list(range(1, logged + 1))
    assert (out.get("outcome"), out.get("s_star")) == ((T.REACHED, 9) if reached else (None, None))
    row = AN.run_row(dict(out, run="R-T-s1", recipe="R-T", number=1, status=TR.CUT, end="time limit"))
    assert (row["steps"], row["switch_step"], row["step_seconds"]["n"]) == (steps, 6, logged)


# ------------------------------------------------------------------------------------------------ time rules

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def test_guard_soft_hard_and_estimates():
    c = FakeClock()
    g = TR.Guard(now=c.now, watchdog=False)
    g.start()
    with g.op("evaluation", "e") as r:
        c.t += 100.0
    assert r["seconds"] >= 0 and g.estimate("evaluation") == TR.SAFETY * g.largest["evaluation"]
    g.observe("evaluation", 100.0)
    c.t = TR.HARD_SECONDS - 149.0
    with pytest.raises(TR.TimeLimit, match="not started"):
        g.may_start("evaluation", "e")
    c.t = TR.HARD_SECONDS - 151.0
    g.may_start("evaluation", "e")
    c.t = TR.SOFT_SECONDS - 0.5
    assert g.may_start_run()
    c.t = TR.SOFT_SECONDS
    assert not g.may_start_run()
    c.t = TR.HARD_SECONDS - 200.0
    with pytest.raises(TR.TimeLimit, match="hard stop"):
        with g.op("step_R-T", "late"):
            c.t = TR.HARD_SECONDS + 1.0
    assert (TR.SOFT_SECONDS, TR.HARD_SECONDS) == (55 * 60, 60 * 60)
    kinds = {"load", "verify_n", "restore", "snapshot", "check_coarse", "check_fine", "check_other", "evaluation"}
    assert kinds | {"step_%s" % r for r in TR.RECIPES} <= set(TR.DEFAULT_ESTIMATE)
    assert set(EST.SIM_COSTS) <= set(TR.DEFAULT_ESTIMATE)


def test_watchdog_ends_the_process():
    import threading
    import time
    ended, codes = threading.Event(), []

    def exit_fn(code):
        codes.append(code)
        ended.set()
    g = TR.Guard(hard=0.05, grace=0.0, exit_fn=exit_fn)
    g.start()
    assert ended.wait(5.0) and codes == [TR.WATCHDOG_EXIT]
    g2 = TR.Guard(hard=0.2, grace=0.0, exit_fn=exit_fn)
    g2.start()
    g2.stop_watchdog()
    time.sleep(0.4)
    assert codes == [TR.WATCHDOG_EXIT]


def _ctx(guard):
    return SimpleNamespace(guard=guard, log=lambda m: None, write=None, n_verified=False)


def test_run_all_never_cut_and_dependencies():
    c = FakeClock()
    g = TR.Guard(now=c.now, watchdog=False)
    g.start()
    seen = []

    def stage(ctx, rd, out, start=None):
        seen.append((rd.name, None if start is None else start["run"]))
        c.t += 300.0
        out["gpu_seconds"] = 300.0
        if rd.name == "R-TQ-s1":
            out.update(status=TR.DONE, outcome=T.NEVER)
            return None
        if rd.name == "M-KL-s2":
            out["status"] = TR.CUT
            raise TR.TimeLimit("test")
        out.update(status=TR.DONE, outcome=T.REACHED)
        return {"run": rd.name} if rd.number == 1 else None
    runs = []
    end = TR.run_all(_ctx(g), runs, stage=stage)
    assert seen == [("M-KL-s1", None), ("R-TQ-s1", None), ("R-T-s1", None), ("M-KL-s2", "M-KL-s1")]
    st = {r["run"]: (r["status"], r.get("end")) for r in runs}
    assert st["M-KL-s2"][0] == TR.CUT and "time limit during M-KL-s2" in end
    assert st["R-TQ-s2"][0] == TR.NOT_RUN and st["R-T-s2"][0] == TR.NOT_RUN and len(runs) == 6
    # NEVER without a time limit: its stage 2 is NOT_RUN with the reason, the others run
    c.t = 0.0
    g2 = TR.Guard(now=c.now, watchdog=False)
    g2.start()
    seen.clear()

    def stage2(ctx, rd, out, start=None):
        seen.append(rd.name)
        out.update(status=TR.DONE, outcome=T.NEVER if rd.name == "R-TQ-s1" else T.REACHED, gpu_seconds=0.0)
        return {"run": rd.name} if rd.number == 1 and rd.name != "R-TQ-s1" else None
    runs2 = []
    assert TR.run_all(_ctx(g2), runs2, stage=stage2) == "complete: 6 runs"
    assert seen == ["M-KL-s1", "R-TQ-s1", "R-T-s1", "M-KL-s2", "R-T-s2"]
    r = {x["run"]: x for x in runs2}
    assert r["R-TQ-s2"]["status"] == TR.NOT_RUN and "ended NEVER" in r["R-TQ-s2"]["end"]
    # the 55-minute rule
    c.t = 0.0
    g3 = TR.Guard(now=c.now, watchdog=False)
    g3.start()

    def stage3(ctx, rd, out, start=None):
        c.t += 1700.0
        out.update(status=TR.DONE, outcome=T.REACHED, gpu_seconds=1700.0)
        return {"run": rd.name} if rd.number == 1 else None
    runs3 = []
    end3 = TR.run_all(_ctx(g3), runs3, stage=stage3)
    assert [x["status"] for x in runs3] == [TR.DONE, TR.DONE] + [TR.NOT_RUN] * 4
    assert "no new run" in end3 and "no new run" in runs3[2]["end"]


def _sim_stage(rows):
    """A stand-in for run_stage that performs its operations (no model) on the guard: load, the N check (first run),
    restore (stage 2), every step and its check (coarse every 6 up to the switch, then every step), the OTHER
    check, the evaluation and the snapshot (stage 1); a TimeLimit makes the run CUT as in run_stage."""
    def stage(ctx, rd, out, start=None):
        number, sw, ss = rows[rd.name]
        g = ctx.guard
        out["gpu_seconds_start"] = g.seconds()
        try:
            with g.op("load", "load"):
                pass
            if not ctx.n_verified:
                with g.op("verify_n", "n"):
                    pass
                ctx.n_verified = True
            if number == 2:
                with g.op("restore", "r"):
                    pass
            for s in range(1, ss + 1):
                with g.op("step_%s" % rd.recipe, "s"):
                    pass
                kind = ("check_coarse" if s % 6 == 0 else None) if s <= sw else "check_fine"
                if kind:
                    with g.op(kind, "c"):
                        pass
            with g.op("check_other", "o"):
                pass
            with g.op("evaluation", "e"):
                pass
            if number == 1:
                with g.op("snapshot", "p"):
                    pass
            out.update(status=TR.DONE, outcome=T.REACHED, s_star=ss)
            return {"run": rd.name} if number == 1 else None
        except TR.TimeLimit as e:
            out.update(status=TR.CUT, end=str(e))
            raise
        finally:
            out["gpu_seconds_end"] = g.seconds()
    return stage


@pytest.mark.parametrize("scenario", RUN.SIM_SCENARIOS)
def test_sim_scenarios_under_the_time_rules(contract, scenario):
    """The designs of the simulated-clock smoke: hard (estimate_gpu_time LATEST): R-T-s1 is CUT by the 60-minute rule,
    every stage 2 NOT_RUN; soft: the three stage-1 runs finish, R-T-s1 ends between 55 and 60 minutes, so every stage
    2 is NOT_RUN by the 55-minute rule. The designed values cross the levels at the scenario's steps (stage 1 from
    a_0 = 0.30, stage 2 from 0.10: stage 1's other batch)."""
    rows = RUN.sim_rows(scenario)
    clock = TR.SimClock(EST.SIM_COSTS)
    g = TR.Guard(now=clock.now, sim=clock, watchdog=False)
    g.start()
    runs = []
    end = TR.run_all(_ctx(g), runs, stage=_sim_stage(rows))
    st = [r["status"] for r in runs]
    if scenario == "hard":
        assert st == [TR.DONE, TR.DONE, TR.CUT] + [TR.NOT_RUN] * 3 and "time limit during R-T-s1" in end
    else:
        assert st == [TR.DONE] * 3 + [TR.NOT_RUN] * 3 and "no new run" in end
        assert TR.SOFT_SECONDS <= runs[2]["gpu_seconds_end"] < TR.HARD_SECONDS
    design = RUN.sim_design(rows)
    for name, (number, sw, ss) in rows.items():
        tgt = "batch%d" % number
        sched = T.CheckSchedule(contract.checks, number, TR.MESSAGE_S_MAX[number], F(30 if number == 1 else 10, 100))
        q = 0
        while not sched.stopped:
            q += 1
            k = sched.kind(q)
            if k:
                sched.record(q, k, F(design[name][tgt](q), 100))
            sched.after_step(q)
        assert (sched.switch_step, sched.s_star, sched.outcome) == (sw, ss, T.REACHED), name


def test_sim_costs_cover_the_estimates():
    m = EST.measured()
    step, _ = EST.step_model(m)
    lens = [125] * 4
    for kind, key in (("load", "load"), ("restore", "restore"), ("snapshot", "snapshot"), ("check_coarse", None),
                      ("check_fine", None), ("check_other", None), ("evaluation", None)):
        assert EST.SIM_COSTS[kind] >= m[key or kind]["mean"], kind
    assert EST.SIM_COSTS["load"] >= m["load"]["max"] + m["base_copy"]["max"]
    assert EST.SIM_COSTS["verify_n"] >= EST.VERIFY_N
    for r in TR.RECIPES:
        assert EST.SIM_COSTS["step_%s" % r] >= step(r, lens), r


# ------------------------------------------------------------------------------------------------ analysis

def test_n_formal_record():
    units, acq1, sha, src = RUN.n_formal()
    assert acq1 == F(11, 48) and sha.startswith("ecf6f12a") and len(units["d1"]) == 400 and len(units["d2"]) == 700
    assert "n_dev_record.json" in src


def test_baselines_from_the_e2b_records():
    b = {k: AN.baseline(v) for k, v in AN.BASELINES.items()}
    assert (b[("F", 1)]["s_star"], b[("A", 1)]["s_star"], b[("F", 2)]["s_star"], b[("A", 2)]["s_star"]) == (
        65, 52, 49, 43)
    assert b[("F", 1)]["values"]["acq1"] == F(4, 5) and b[("F", 2)]["values"]["acq1"] == F(13, 24)
    assert b[("A", 2)]["values"]["acc_d2"] == F(57, 140)
    n = AN.n_values()
    assert n["acc_d2"] == F(391, 700) and n["acq1"] == F(11, 48)
    with pytest.raises(ValueError):
        AN.n_values(run_n={"state_sha256": "0" * 64})


@needs_data
@pytest.mark.parametrize("name", ["F-stage1-101", "A-stage1-101", "F-seq-101", "A-seq-101"])
def test_damage_reference_reproduces_the_e2b_baselines(fz, contract, name):
    """The A100 path of the stop evaluation's summary (run_sb3: the E2B DEV data, the evaluated facts and batches,
    N's units from n_dev_record.json; sb3_train.run_stage: pipeline.eval_summary with n = those units), applied to
    the recorded units of an E2B baseline, gives exactly the summary E2B recorded for it."""
    from metrix_e2b import evaluate as E
    from metrix_e2b import pipeline as P
    import json
    rows = SD.load_rows(DATA)
    batches = D.batches(fz, rows["facts.jsonl"])
    ev_rows = E.smoke_subset(rows, M.FORMAL_MODE, contract.v1b.evaluation)
    keep = {f["fact_id"] for f in ev_rows["facts.jsonl"]}
    eb = {k: [f for f in v if f in keep] for k, v in batches.items()}
    units = RUN.n_formal()[0]
    rec = json.loads((SD.E2B_RESULTS / "runs" / ("%s.json" % name)).read_text(encoding="utf-8"))
    u = rec["evaluation"]["units"]
    summ, _ = P.eval_summary(contract, ev_rows["facts.jsonl"], eb, {"qa": u["qa"], "d1": u["d1"], "d2": u["d2"]},
                             n=units)
    got, want = AN.values_of(_as_recorded(summ)), AN.values_of(rec["evaluation"]["summary"])
    assert got == want


def _as_recorded(summ):
    """The summary as the result file holds it (Fractions as 'p/q' strings; run_sb3.plain)."""
    import json
    return json.loads(json.dumps(RUN.plain(summ)))


def _fake_eval(acq1, acq2, acc_d2):
    dmg = {k: {"dnll": 0.01} for k in ("D1-all", "D1-diff", "D1-same", "D1-books")}
    dmg["D2"] = {"damage": float(F(391, 700) - acc_d2)}
    return {"summary": {"acq1": acq1, "acq2": acq2, "acc_unread": F(1, 4), "acc_d2": acc_d2, "acc_c": 0.5,
                        "d2c": 0.0, "damage": dmg}}


def test_analysis_retention_flags_and_summary():
    runs = [{"run": "M-KL-s1", "recipe": "M-KL", "number": 1, "status": TR.DONE, "outcome": T.REACHED, "s_star": 60,
             "stop_step": 60, "steps_run": 60, "switch_step": 48, "stop_value": F(4, 5), "start": {"a0": F(11, 48)},
             "step_seconds": {"n": 60, "mean": 0.7, "max": 0.9}, "gpu_seconds": 600.0, "end": "REACHED",
             "evaluation": _fake_eval(F(4, 5), F(1, 80), F(380, 700)), "seconds": {"evaluation": 113.0},
             "memory": {"evaluation": {"max_memory_reserved": 53_000_000_000, "max_memory_allocated": 1}},
             "log": [{"step": q, "kl_text": 0.01 * q, "kl_ans": 0.001 * q, "kl": 0.011 * q} for q in range(1, 61)]},
            {"run": "R-TQ-s1", "recipe": "R-TQ", "number": 1, "status": TR.DONE, "outcome": T.COARSE_JUMP,
             "s_star": None, "stop_step": 12, "steps_run": 12, "switch_step": None, "stop_value": F(5, 6),
             "start": {"a0": F(11, 48)}, "gpu_seconds": 100.0, "end": "COARSE_JUMP",
             "evaluation": _fake_eval(F(5, 6), F(1, 40), F(400, 700)), "seconds": {"evaluation": 113.0}},
            {"run": "R-T-s1", "recipe": "R-T", "number": 1, "status": TR.CUT, "end": "time limit"},
            {"run": "M-KL-s2", "recipe": "M-KL", "number": 2, "status": TR.DONE, "outcome": T.REACHED, "s_star": 40,
             "stop_step": 40, "steps_run": 40, "switch_step": 12, "stop_value": F(4, 5), "start": {"a0": F(1, 80)},
             "gpu_seconds": 500.0, "end": "REACHED", "evaluation": _fake_eval(F(1, 2), F(4, 5), F(370, 700))},
            {"run": "R-TQ-s2", "recipe": "R-TQ", "number": 2, "status": TR.NOT_RUN, "end": "no new run"},
            {"run": "R-T-s2", "recipe": "R-T", "number": 2, "status": TR.NOT_RUN, "end": "its stage 1 ..."}]
    res = {"runs": runs, "end_reason": "time limit during R-T-s1", "gpu_seconds": 3600.0, "device": {"name": "x"}}
    an = AN.analyze(res)
    assert an["retention"]["M-KL"]["retention"] == F(4, 5) - F(1, 2)
    assert an["retention"]["R-TQ"]["retention"] is None and "NOT_RUN" in an["retention"]["R-TQ"]["why"]
    assert an["retention"]["baseline_F"]["retention"] == F(4, 5) - F(13, 24)
    assert [f["run"] for f in an["rtq_d2_flags"]] == ["R-TQ-s1"]          # 400/700 > N's 391/700
    md = AN.summary_md(res, an, None)
    assert md.startswith(SD.SANDBOX_LABEL) and "| R-T-s1 | CUT |" in md and "R-TQ-s1" in md.split("## R-TQ 的 D2")[1]
    assert "| N | metrix/e2b/results/n_dev_record.json |" in md and "53.0" in md
    k = an["rows"][0]["kl_last10"]                    # M-KL: the means over steps 51-60 (the 10 steps up to the stop)
    assert k["steps"] == [51, 60] and k["n"] == 10
    assert k["kl_text"] == pytest.approx(0.555) and k["kl_ans"] == pytest.approx(0.0555)
    row = [ln for ln in md.splitlines() if ln.startswith("| 1 | M-KL-s1 |")]
    assert len(row) == 1 and row[0].endswith("| 0.555 / 0.0555（第 51–60 步） |")
    assert all(r["kl_last10"] is None for r in an["rows"][1:])
    smoke_n = {"smoke_values": {"acq1": F(1, 5), "acq2": F(1, 5), "acc_unread": F(1, 4), "acc_d2": F(1, 6),
                                "acc_c": 0.5}, "state_sha256": "ab"}
    an2 = AN.analyze(dict(res, n=smoke_n))
    assert an2["n"]["source"].startswith("the smoke model") and an2["n"]["acc_d2"] == F(1, 6)
