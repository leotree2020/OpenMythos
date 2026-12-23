"""SANDBOX：不是证据

Tests of SKEL-3 (CPU only; fake models; no model weights, no tokenizer files, nothing downloaded;
metrix/skeleton/OWNER_MESSAGE_3.md part E). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/skeleton/test_skel3.py

- the checkpoint steps (40, 80, 120) and the order in which the 84 sentences are taken (E2B's stream of seed 101,
  recomputed here from the rule itself), on a fake model trained by run_skel3.segment_train; the light checks come
  after steps 40 and 80, the training goes on and its result is bit for bit the one without the checks; a check
  that changes a parameter is caught;
- every branch of the reading lines: the gain lines at their boundaries on the 120 / 360 grids, the damage lines
  (strictly above) on the rulers' grids, the words with and without the _LIGHT suffix, the missing measurements,
  the rag word, the delta word, the two marks; the words from a result file read back;
- the clock and the order of the segments: no new segment from 55 minutes, the watchdog at 60, the same clock for
  a second command, a RUNNING segment on disk, errors, skips and stops;
- the exam scoring is base_select's own score_model (the same function object, called with one prompt kind);
- the flow on a fake model: DONE; BASE_MISMATCH and RAG_MISMATCH are recorded and do not stop; a different second
  N stops the delta segment; N that is not N's record stops the run;
- the data of exam_v1 (360 / 84 / 84), E2B's retrieval against exam_v1's records, base4b's N record and the D1-diff
  reference recomputed from base4b's per-window record, base_select's rows;
- the checks before the run (determinism first, the disk rule), the smoke outputs, the runbook, README section 11;
- no TEST file is opened.
"""
import dataclasses
import hashlib
import json
import os
import random
import re
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_skel3 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import base_select                               # noqa: E402
import skel3_logic as S3                         # noqa: E402
import skel3_smoke as SMK                        # noqa: E402
from metrix_e2b import contract_e2 as CE         # noqa: E402
from metrix_e2b import frozen_e2 as FE           # noqa: E402
from metrix_e2b import mode as M                 # noqa: E402
from metrix_e2b import rag as RG                 # noqa: E402
from metrix_e2b import stats as S                # noqa: E402
from metrix_e2b import train as T                # noqa: E402

B4, L, R4, SD = RUN.B4, RUN.L, RUN.R4, RUN.SD
F = Fraction
VOCAB, EOT = 3000, 7                             # the fakes' vocabulary and end-of-text id


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(RUN.REPO))


@pytest.fixture(scope="module")
def exam():
    return RUN.load_exam()


# ------------------------------------------------------------------------------------------------ fakes

class FakeLM(torch.nn.Module):
    """An embedding and an output layer over the stand-in tokenizer's ids."""

    def __init__(self, seed=0):
        super().__init__()
        torch.manual_seed(seed)
        self.emb = torch.nn.Embedding(VOCAB, 16)
        self.out = torch.nn.Linear(16, VOCAB)
        self.is_gradient_checkpointing = False

    def gradient_checkpointing_enable(self):
        self.is_gradient_checkpointing = True

    def gradient_checkpointing_disable(self):
        self.is_gradient_checkpointing = False

    def forward(self, input_ids, attention_mask=None):
        return SimpleNamespace(logits=self.out(self.emb(input_ids)))


class Tok(SMK.SmokeTokenizer):
    pad_token_id = 0


def small(contract):
    """The frozen contract with the fakes' end-of-text id (the only value changed: the fake model has 3000 ids)."""
    tr = dataclasses.replace(contract.v1b.training, endoftext_id=EOT)
    return dataclasses.replace(contract, v1b=dataclasses.replace(contract.v1b, training=tr))


class Rulers:
    """The rulers' stand-in of the tests: scripted values, the calls recorded."""

    def __init__(self, env_holder, values=None, spoil_at=None):
        self.calls, self.h, self.spoil_at = [], env_holder, spoil_at
        self.values = values or {"d1_diff": S3.REFERENCE_NLL, "d2prime": S3.N_BASELINE["d2prime"],
                                 "gsm8k": S3.N_BASELINE["gsm8k"], "ifeval_loose": S3.N_BASELINE["ifeval_loose"]}

    def __call__(self, model, wanted, who, op, values, detail):
        self.calls.append((who, tuple(wanted), len(self.h["env"].loss_rows), model.training))
        if who == self.spoil_at:
            with torch.no_grad():
                next(model.parameters()).add_(1.0)
        for k in wanted:
            values[k] = self.values[k]
            detail[k] = {"fake": True}


def make_run(tmp_path, contract, exam, n_questions=36, rulers=None, load_base=None, n_sha="auto", reference=None,
             now=None, spoil_at=None, values=None):
    """(env, res, things) for run_skel3.run_segments on the fake model with a subset of the real questions."""
    questions, rules, train_rows = exam
    contract = small(contract)
    step = len(questions) // n_questions
    qs = [dict(q) for q in questions[::step]][:n_questions]
    tok = Tok(VOCAB)
    seqs = T.encode_corpus(tok, train_rows, contract.v1b.training.endoftext_id)
    holder, commits = {}, []
    clock = L.Clock(tmp_path / "work" / "clock.json", **({} if now is None else {"now": now}))
    load_base = load_base or (lambda: FakeLM(0))
    env = RUN.Env(contract=contract, mode=M.smoke_mode(8), device="cpu", clock=clock, load_base=load_base, tok=tok,
                  questions=qs, rules=rules, seqs=seqs,
                  rulers=rulers or Rulers(holder, values=values, spoil_at=spoil_at),
                  module_dir=tmp_path / "work" / "modules", commit=lambda seg: commits.append(seg) or "committed (fake)",
                  n_sha=T.state_sha256(FakeLM(0)) if n_sha == "auto" else n_sha, base_reference=reference,
                  base_model={"fake": True}, train_data={"fake": True}, log=lambda msg: None)
    holder["env"] = env
    res = RUN.new_result({"run_commit": "0" * 40})
    env.write = RUN.writer(env, res, tmp_path / "out", "test")
    return env, res, SimpleNamespace(commits=commits, out=tmp_path / "out", questions=qs)


def stream_order(contract, n_steps):
    """The sentence numbers of steps 1..n_steps, from the rule itself (protocol 5.3): the permutations of
    random.Random(sha256('101:e2:stage1:order:<k>')[:8]) over range(84), k = 1, 2, ..., joined, 8 a step."""
    purpose = contract.streams.purposes[S3.STREAM_KEY]
    assert purpose == "e2:stage1:order:<k>"
    seq, k = [], 1
    while len(seq) < n_steps * S3.PER_STEP:
        order = list(range(S3.N_SENTENCES))
        seed = int.from_bytes(hashlib.sha256(("%d:%s" % (S3.SEED, purpose.replace("<k>", str(k)))).encode()).digest()[:8],
                              "big")
        random.Random(seed).shuffle(order)
        seq += order
        k += 1
    return [seq[S3.PER_STEP * s:S3.PER_STEP * (s + 1)] for s in range(n_steps)]


# ================================================================================================ A: the recipe

def test_fixed_numbers_and_recipe(contract):
    assert (S3.MODEL_REPO, S3.MODEL_REVISION) == ("Qwen/Qwen3-4B", "1cfa9a7208912126459214e8b04321603b3df60c")
    assert S3.CHECKPOINTS == (40, 80, 120) and S3.STEPS == 120 and S3.LIGHT == (40, 80)
    assert (S3.SEED, S3.PER_STEP, S3.N_SENTENCES, S3.RECIPE_KEY) == (101, 8, 84, "B")
    r = S3.RECIPE
    assert r["optimizer_kind"] == "adamw8bit" and r["gradient_checkpointing"] is True
    assert (r["learning_rate_peak"], r["warmup_steps"], r["grad_clip_norm"], r["seed"]) == (3e-05, 30, 1.0, 101)
    assert r["sentences_per_step"] == 8 and r["steps"] == 120 and r["checkpoints"] == [40, 80, 120]
    assert "stage2" not in r and "stage1" not in r and "steps_per_stage" not in r
    assert L.BITSANDBYTES_VERSION == "0.51.0"
    plan = RUN.check_plan(contract)
    assert plan["steps"] == 120 and plan["parts"] == [["stage1", 8]] and plan["rag_top_k"] == 4
    spec = RUN.stage_spec(contract)
    assert (spec.steps, spec.seed, spec.method, spec.learning_rate) == (120, 101, "F", 3e-05)
    assert S3.SEGMENTS == ("base", "rag", "train", "delta", "module")
    assert [n for n, _ in RUN.SEGMENT_FNS] == list(S3.SEGMENTS)
    assert S3.DISK_NEEDED == 2 * 4022468096 * 4 + 10 ** 9 == 33179744768 and S3.DELTA_BYTES == 16089872384
    assert RUN.OWNER_REL.endswith("OWNER_MESSAGE_3.md") and RUN.RESULTS_DIR == HERE / "results" / "3"
    assert RUN.SMOKE_DIR == HERE / "smoke" / "3"


def test_sentence_order_is_the_seeds_stream(contract):
    order = stream_order(contract, S3.STEPS)
    flat = [i for step in order for i in step]
    assert len(flat) == 960
    for k in range(11):                                  # every full round holds every sentence once
        assert sorted(flat[84 * k:84 * (k + 1)]) == list(range(84))
    assert flat[:84] != flat[84:168]                     # a new permutation every round
    assert len(set(flat[924:])) == 36                    # the 12th round is cut after 36 sentences
    counts = [flat.count(i) for i in range(84)]
    assert set(counts) == {11, 12} and counts.count(12) == 36
    assert order[10] == flat[80:88] and set(order[10][:4]) <= set(flat[:84])    # step 11 spans two rounds


def test_training_takes_the_stream_and_checks_at_40_and_80(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam)
    v = RUN.run_segments(env, res)
    segs = res["segments"]
    assert [segs[k]["status"] for k in S3.SEGMENTS] == [S3.DONE] * 5, {k: segs[k]["why"] for k in segs}
    tr = segs["train"]
    assert tr["steps_run"] == tr["steps_planned"] == 120 and len(tr["loss"]) == 120 == len(env.loss_rows)
    assert [r["step"] for r in env.loss_rows] == list(range(1, 121))
    assert [r["sentences"] for r in env.loss_rows] == stream_order(contract, 120)
    for r in env.loss_rows:                              # the step's tokens are those of its 8 sentences
        assert r["fact_tokens"] == sum(len(env.seqs[i]) for i in r["sentences"])
        assert r["lr"] == pytest.approx(3e-05 * min(r["step"], 30) / 30)
    assert tr["loss"][-1] < tr["loss"][0]
    # the light checks: after steps 40 and 80 (in eval mode), D2' only; the full check after 120 with the module on
    assert env.rulers.calls == [("step40", S3.RULERS_LIGHT, 40, False), ("step80", S3.RULERS_LIGHT, 80, False),
                                ("module", S3.RULERS_FULL, 120, False)]
    assert sorted(tr["checkpoints"]) == ["40", "80"]
    assert all(tr["checkpoints"][k]["exam"]["cells"]["ALL"]["n"] == 36 for k in ("40", "80"))
    assert sorted(env.per_question) == ["base", "module", "rag", "step40", "step80"]
    assert th.commits == list(S3.SEGMENTS)
    assert v["delta"]["word"] == S3.DELTA_OK and v["marks"] == []
    assert tr["gradient_checkpointing"] is True
    # the outputs: every file starts with the label
    names = sorted(p.name for p in th.out.iterdir())
    assert names == sorted(["exam_base.jsonl", "exam_rag.jsonl", "exam_step40.jsonl", "exam_step80.jsonl",
                            "exam_module.jsonl", "rulers_step40.json", "rulers_step80.json", "rulers_module.json",
                            "skel3_result.json", "skel3_summary.md", "train_loss.jsonl"])
    for p in th.out.iterdir():
        assert S3.LABEL in p.read_text(encoding="utf-8").splitlines()[1 if p.suffix == ".json" else 0], p.name
    back = json.loads((th.out / "skel3_result.json").read_text(encoding="utf-8"))
    assert list(back)[0] == "label" and back["verdicts"]["delta"]["word"] == S3.DELTA_OK
    again = S3.verdicts(back["segments"])                # the words from the file read back are the same
    assert R4.plain(again) == back["verdicts"]
    loss = (th.out / "train_loss.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(loss) == 121 and json.loads(loss[1])["step"] == 1
    # the difference file is outside the repository and holds what the record says
    df = segs["delta"]["delta_file"]
    assert Path(df["path"]).stat().st_size == df["bytes"] and R4.outside_repo(df["path"])
    assert RUN.SM.file_sha256(df["path"]) == df["sha256"] == df["reloaded"]["sha256"]
    assert segs["delta"]["checks"] == {"detached_equals_n": True, "reattached_equals_trained": True}
    assert segs["module"]["checks"] == {S3.CLOSED_CHECK: True} and segs["module"]["closed_without_module"]
    h = segs["delta"]["hashes"]
    assert h["detached"] == h["n"] == env.n_sha != h["trained"] == h["reattached"]
    assert segs["module"]["hashes"]["closed"] == env.n_sha


def test_light_checks_do_not_change_the_training(tmp_path, contract, exam, monkeypatch):
    def trained(sub, light):
        monkeypatch.setattr(S3, "LIGHT", light)
        env, res, _ = make_run(tmp_path / sub, contract, exam, n_questions=12)
        rec, shared = {"seconds": {}, "memory_peaks": {}}, {}
        RUN.segment_train(env, rec, shared, env.operation(env.clock, "cpu", rec["seconds"], rec["memory_peaks"]))
        return T.state_sha256(shared["model"]), rec, shared
    with_checks, rec, shared = trained("a", (40, 80))
    without, rec0, _ = trained("b", ())
    assert with_checks == without and rec["loss"] == rec0["loss"]
    assert sorted(rec["checkpoints"]) == ["40", "80"] and rec0["checkpoints"] == {}
    assert shared["state"] == RUN.TRAINED_STATE and shared["model"].is_gradient_checkpointing is False
    assert not shared["model"].training and all(not p.requires_grad for p in shared["model"].parameters())
    assert T.make_optimizer.__module__ == T.__name__     # train's own optimizer function is back in place


def test_a_check_that_changes_a_parameter_is_caught(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12, spoil_at="step40")
    v = RUN.run_segments(env, res)
    segs = res["segments"]
    assert segs["train"]["status"] == S3.ERROR and "changed a parameter" in segs["train"]["why"]
    assert segs["train"]["steps_run"] == 40
    assert segs["delta"]["status"] == segs["module"]["status"] == S3.NOT_RUN
    assert v["delta"]["word"] == S3.DELTA_FAIL and len(v["delta"]["incomplete"]) == 2
    assert v["module"]["40"]["word"] == S3.MODULE_NO_GAIN + "_LIGHT"
    assert v["module"]["80"]["word"] is None and v["module"]["120"]["word"] is None
    assert th.commits == list(S3.SEGMENTS)               # every segment's record is committed, also NOT_RUN


# ================================================================================================ C: the lines

def cells(layer, conflict, match, n=120):
    out = {"LAYER": {"n": n, "correct": layer, "ties": 0}, "CONFLICT": {"n": n, "correct": conflict, "ties": 0},
           "MATCH": {"n": n, "correct": match, "ties": 0}}
    out["ALL"] = {"n": 3 * n, "correct": layer + conflict + match, "ties": 0}
    return out


BASE = cells(44, 50, 56)                                 # base_select's 4B (a): 150 / 360


def test_gain_lines_at_the_boundaries():
    assert S3.GAIN_LINES == {"type": F(7, 100), "all": F(4, 100)}
    g = S3.gain_record(BASE, cells(52, 50, 56))          # +8/120 = 0.0667 < 0.07; all +8/360 = 0.0222 < 0.04
    assert not g["has_gain"] and g["scopes"]["LAYER"]["reading"] == S3.NO_GAIN
    g = S3.gain_record(BASE, cells(53, 50, 56))          # +9/120 = 0.075 >= 0.07
    assert g["has_gain"] and g["scopes_with_gain"] == ["LAYER"] and g["scopes"]["LAYER"]["reading"] == S3.HAS_GAIN
    assert g["scopes"]["LAYER"]["difference"] == F(9, 120) and g["scopes"]["ALL"]["reading"] == S3.NO_GAIN
    g = S3.gain_record(BASE, cells(49, 55, 60))          # no type reaches 0.07; all +14/360 = 0.0389 < 0.04
    assert not g["has_gain"]
    g = S3.gain_record(BASE, cells(49, 55, 61))          # all +15/360 = 0.0417 >= 0.04, no single type
    assert g["has_gain"] and g["scopes_with_gain"] == ["ALL"]
    g = S3.gain_record(BASE, cells(100, 100, 100))
    assert g["scopes_with_gain"] == ["LAYER", "CONFLICT", "MATCH", "ALL"]
    g = S3.gain_record(BASE, cells(30, 50, 56))          # lower: read as 分不出, listed
    assert not g["has_gain"] and g["scopes_lower"] == ["LAYER"] and g["scopes"]["LAYER"]["reading"] == S3.NO_GAIN
    g = S3.gain_record(BASE, cells(35, 59, 56))          # one type up, one down: the checkpoint has a gain
    assert g["scopes_with_gain"] == ["CONFLICT"] and g["scopes_lower"] == ["LAYER"]
    assert S3.gain_record(BASE, BASE)["has_gain"] is False
    # the exact lines on a grid where they can be hit: 7/100 of 100 and 4/100 of 300
    b = cells(10, 10, 10, n=100)
    assert S3.gain_record(b, cells(17, 10, 10, n=100))["scopes_with_gain"] == ["LAYER"]       # exactly 0.07
    assert S3.gain_record(b, cells(16, 10, 10, n=100))["scopes_with_gain"] == []
    assert S3.gain_record(b, cells(14, 14, 14, n=100))["scopes_with_gain"] == ["ALL"]         # exactly 0.04
    with pytest.raises(S3.Stop):
        S3.gain_record(BASE, cells(1, 1, 1, n=100))


def test_damage_lines_are_strict_and_start_at_base4bs_n():
    assert {k: float(v) for k, v in S3.NOISE_LINES.items()} == {"d1_diff": 0.0555, "d2prime": 0.03, "gsm8k": 0.05,
                                                                "ifeval_loose": 0.06}
    assert S3.N_BASELINE == {"d2prime": F(17, 25), "gsm8k": F(93, 100), "ifeval_loose": F(113, 150)}
    assert [round(float(v), 3) for v in S3.N_BASELINE.values()] == [0.68, 0.93, 0.753]
    ok = {"d1_diff": S3.REFERENCE_NLL + 0.0555, "d2prime": F(476 - 21, 700), "gsm8k": F(186 - 10, 200),
          "ifeval_loose": F(113 - 9, 150)}                # each exactly at its line: not damaged
    d = S3.damage_record(ok, S3.RULERS_FULL)
    assert d["damaged"] == [] and d["missing"] == [] and d["rulers"]["d2prime"]["worsening"] == F(3, 100)
    assert d["rulers"]["gsm8k"]["worsening"] == F(1, 20) and d["rulers"]["ifeval_loose"]["worsening"] == F(3, 50)
    for k, v in (("d1_diff", S3.REFERENCE_NLL + 0.0556), ("d2prime", F(476 - 22, 700)), ("gsm8k", F(186 - 11, 200)),
                 ("ifeval_loose", F(113 - 10, 150))):     # one step past the line: damaged
        d = S3.damage_record(dict(ok, **{k: v}), S3.RULERS_FULL)
        assert d["damaged"] == [k], k
    better = {"d1_diff": 2.9, "d2prime": F(3, 4), "gsm8k": F(19, 20), "ifeval_loose": F(4, 5)}
    assert S3.damage_record(better, S3.RULERS_FULL)["damaged"] == []
    d = S3.damage_record({"d2prime": "17/25", "gsm8k": None}, S3.RULERS_FULL)       # from a file; some not measured
    assert d["missing"] == ["d1_diff", "gsm8k", "ifeval_loose"] and d["rulers"]["d2prime"]["damaged"] is False
    assert S3.damage_record(None, S3.RULERS_LIGHT)["missing"] == ["d2prime"]
    with pytest.raises(S3.Stop):
        S3.damage_record({"d2prime": 0.68}, S3.RULERS_LIGHT)                        # exact values only
    # the message's rounded 0.753 and the record's 113/150 give the same reading for every possible count
    for k in range(151):
        assert (F("0.753") - F(k, 150) > F("0.06")) == (F(113, 150) - F(k, 150) > F("0.06"))
    assert S3.rulers_of(40) == S3.rulers_of(80) == ("d2prime",) and S3.rulers_of(120) == S3.RULERS_FULL


def test_checkpoint_words_every_branch():
    gain = S3.gain_record(BASE, cells(60, 50, 56))
    none = S3.gain_record(BASE, BASE)
    full_ok = S3.damage_record({"d1_diff": 3.07, "d2prime": F(17, 25), "gsm8k": F(93, 100),
                                "ifeval_loose": F(113, 150)}, S3.RULERS_FULL)
    full_bad = S3.damage_record({"d1_diff": 3.2, "d2prime": F(17, 25), "gsm8k": F(80, 100),
                                 "ifeval_loose": F(113, 150)}, S3.RULERS_FULL)
    light_ok = S3.damage_record({"d2prime": F(17, 25)}, S3.RULERS_LIGHT)
    light_bad = S3.damage_record({"d2prime": F(15, 25)}, S3.RULERS_LIGHT)
    v = S3.checkpoint_verdict(120, gain, full_ok)
    assert v["word"] == v["shown"] == "MODULE_GAIN_NO_DAMAGE" and v["scopes_with_gain"] == ["LAYER", "ALL"]
    v = S3.checkpoint_verdict(120, gain, full_bad)
    assert v["word"] == "MODULE_GAIN_WITH_DAMAGE" and v["damaged"] == ["D1-diff", "GSM8K"]
    assert v["shown"] == "MODULE_GAIN_WITH_DAMAGE (D1-diff, GSM8K)"
    assert S3.checkpoint_verdict(120, none, full_bad)["word"] == "MODULE_NO_GAIN"
    assert S3.checkpoint_verdict(120, none, full_bad)["damaged"] == ["D1-diff", "GSM8K"]    # still listed
    assert S3.checkpoint_verdict(40, gain, light_ok)["word"] == "MODULE_GAIN_NO_DAMAGE_LIGHT"
    v = S3.checkpoint_verdict(80, gain, light_bad)
    assert v["word"] == "MODULE_GAIN_WITH_DAMAGE_LIGHT" and v["shown"] == "MODULE_GAIN_WITH_DAMAGE_LIGHT (D2')"
    assert S3.checkpoint_verdict(40, none, light_bad)["word"] == "MODULE_NO_GAIN_LIGHT"
    # not measured: no word
    v = S3.checkpoint_verdict(120, None, full_ok)
    assert v["word"] is None and v["incomplete"] == ["exam (a) of step 120 or of base"]
    part = S3.damage_record({"d2prime": F(17, 25)}, S3.RULERS_FULL)
    v = S3.checkpoint_verdict(120, gain, part)
    assert v["word"] is None and v["incomplete"] == ["D1-diff at step 120", "GSM8K at step 120",
                                                     "IFEval loose at step 120"]
    assert S3.checkpoint_verdict(120, none, part)["word"] == "MODULE_NO_GAIN"     # needs the exam only
    assert S3.rag_verdict(gain)["word"] == "RAG_GAIN" and S3.rag_verdict(none)["word"] == "RAG_NO_GAIN"
    assert S3.rag_verdict(None)["word"] is None and S3.rag_verdict(None)["incomplete"]


def test_delta_word_every_branch():
    both = {"detached_equals_n": True, "reattached_equals_trained": True}
    assert S3.delta_verdict(both)["word"] == S3.delta_verdict(both, True)["word"] == "DELTA_OK_4B"
    v = S3.delta_verdict(both, False)                    # taken off after the full check is not N
    assert v["word"] == "DELTA_FAIL_4B" and v["failed"] == ["closed_equals_n"]
    v = S3.delta_verdict(dict(both, detached_equals_n=False))
    assert v["word"] == "DELTA_FAIL_4B" and v["failed"] == ["detached_equals_n"] and v["incomplete"] == []
    v = S3.delta_verdict(dict(both, reattached_equals_trained=False))
    assert v["word"] == "DELTA_FAIL_4B" and v["failed"] == ["reattached_equals_trained"]
    v = S3.delta_verdict({"detached_equals_n": True, "reattached_equals_trained": None})
    assert v["word"] == "DELTA_FAIL_4B" and v["failed"] == [] and v["incomplete"] == ["reattached_equals_trained"]
    v = S3.delta_verdict(None)
    assert v["word"] == "DELTA_FAIL_4B" and len(v["incomplete"]) == 2
    assert (S3.DELTA_OK, S3.DELTA_FAIL) == ("DELTA_OK_4B", "DELTA_FAIL_4B")


def test_words_of_a_whole_run():
    def seg(c, **kw):
        return dict({"exam": {"cells": c}}, **kw)
    segs = {"base": seg(BASE, compare={"equal": False}), "rag": seg(cells(80, 80, 80), retrieval={"equal": True}),
            "train": {"checkpoints": {"40": seg(BASE, rulers={"d2prime": "17/25"}),
                                      "80": seg(cells(60, 50, 56), rulers={"d2prime": "3/5"})}},
            "delta": {"checks": {"detached_equals_n": True, "reattached_equals_trained": True}},
            "module": seg(cells(70, 60, 60), rulers={"d1_diff": 3.05, "d2prime": "17/25", "gsm8k": "93/100",
                                                     "ifeval_loose": "113/150"}, checks={"closed_equals_n": True})}
    v = S3.verdicts(segs)
    assert [v["module"][k]["shown"] for k in ("40", "80", "120")] == [
        "MODULE_NO_GAIN_LIGHT", "MODULE_GAIN_WITH_DAMAGE_LIGHT (D2')", "MODULE_GAIN_NO_DAMAGE"]
    assert v["rag"]["word"] == "RAG_GAIN" and v["delta"]["word"] == "DELTA_OK_4B"
    assert v["base_mismatch"] == "BASE_MISMATCH" and v["rag_mismatch"] is None and v["marks"] == ["BASE_MISMATCH"]
    segs["rag"]["retrieval"]["equal"], segs["base"]["compare"]["equal"] = False, True
    assert S3.verdicts(segs)["marks"] == ["RAG_MISMATCH"]
    v = S3.verdicts({})                                  # nothing measured
    assert all(v["module"][k]["word"] is None for k in ("40", "80", "120")) and v["rag"]["word"] is None
    assert v["delta"]["word"] == "DELTA_FAIL_4B" and v["marks"] == []
    v = S3.verdicts({"base": seg(BASE), "train": {"checkpoints": {"40": seg(cells(60, 50, 56), rulers={})}}})
    assert v["module"]["40"]["word"] is None and v["module"]["40"]["incomplete"] == ["D2' at step 40"]
    rec = S3.lines_record()
    assert rec["gain"] == dict(rec["gain"], one_type_120="7/100", all_360="1/25")
    assert rec["damage"]["noise_lines"] == {"D1-diff": 0.0555, "D2'": 0.03, "GSM8K": 0.05, "IFEval loose": 0.06}
    assert rec["no_new_segment_after_seconds"] == 3300 and rec["hard_stop_seconds"] == 3600


# ================================================================================================ B6: the clock

def test_clock_watchdog_and_no_new_segment(tmp_path, contract, exam):
    assert (S3.SOFT_SECONDS, S3.HARD_SECONDS, S3.HARD_EXIT) == (3300, 3600, 3)
    t = [1000.0]
    c = L.Clock(tmp_path / "c" / "clock.json", now=lambda: t[0])
    t[0] = 1000.0 + 3299
    assert c.may_start_segment()
    t[0] = 1000.0 + 3300
    assert not c.may_start_segment()
    assert L.Clock(tmp_path / "c" / "clock.json", now=lambda: t[0]).start == 1000.0     # a command sent again
    t[0] = 1000.0 + 3600
    fired = []
    S3.start_watchdog(c, exit_fn=fired.append).join(5)
    assert fired == [3]
    # the run: the clock passes 55 minutes while the segment rag runs -> train, delta, module are NOT_RUN
    now = [0.0]
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12, now=lambda: now[0])
    real = RUN.segment_rag

    def slow_rag(e, rec, shared, op):
        real(e, rec, shared, op)
        now[0] += 3300
    try:
        RUN.SEGMENT_FNS = tuple((n, slow_rag if n == "rag" else f) for n, f in RUN.SEGMENT_FNS)
        v = RUN.run_segments(env, res)
    finally:
        RUN.SEGMENT_FNS = tuple((n, real if n == "rag" else f) for n, f in RUN.SEGMENT_FNS)
    segs = res["segments"]
    assert [segs[k]["status"] for k in S3.SEGMENTS] == [S3.DONE, S3.DONE, S3.NOT_RUN, S3.NOT_RUN, S3.NOT_RUN]
    assert "no new segment" in segs["train"]["why"] and th.commits == ["base", "rag"]
    assert v["rag"]["word"] in (S3.RAG_GAIN, S3.RAG_NO_GAIN) and v["module"]["120"]["word"] is None
    assert v["delta"]["word"] == S3.DELTA_FAIL and len(v["delta"]["incomplete"]) == 2
    back = json.loads((th.out / "skel3_result.json").read_text(encoding="utf-8"))
    assert back["segments"]["train"]["status"] == S3.NOT_RUN


def test_segment_order_and_running_on_disk(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12)
    seen, real_write = [], env.write

    def write():
        v = real_write()
        seen.append([res["segments"][k]["status"] for k in S3.SEGMENTS])
        return v
    env.write = write
    RUN.run_segments(env, res)
    firsts = [next(i for i, s in enumerate(seen) if s[n] == S3.RUNNING) for n in range(5)]
    assert firsts == sorted(firsts) and len(set(firsts)) == 5          # base, rag, train, delta, module in order
    for n, i in enumerate(firsts):                                      # when one starts, the earlier ones are DONE
        assert seen[i][:n] == [S3.DONE] * n and seen[i][n + 1:] == [S3.NOT_RUN] * (4 - n)
    assert seen[-1] == [S3.DONE] * 5


def test_an_error_in_a_segment_is_recorded_and_the_rest_decides(tmp_path, contract, exam):
    calls = []

    def rulers(model, wanted, who, op, values, detail):
        calls.append(who)
        if who == "module":
            values["d2prime"] = F(17, 25)
            raise RuntimeError("the generation failed (fake)")
        values["d2prime"] = F(17, 25)
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12, rulers=rulers)
    v = RUN.run_segments(env, res)
    segs = res["segments"]
    assert segs["module"]["status"] == S3.ERROR and "generation failed" in segs["module"]["why"]
    assert segs["module"]["checks"] == {S3.CLOSED_CHECK: True}           # the module is still taken off and checked
    assert v["delta"]["word"] == S3.DELTA_OK
    assert v["module"]["120"]["word"] in (None, S3.MODULE_NO_GAIN)       # the exam was scored; the rulers were not


# ================================================================================================ the exam scoring

def test_exam_scoring_is_base_selects_function(tmp_path, contract, exam, monkeypatch):
    assert RUN.BS is base_select and RUN.BS.score_model is base_select.score_model
    src = (HERE / "run_skel3.py").read_text(encoding="utf-8")
    assert "BS.score_model(" in src and "import base_select as BS" in src
    for name in ("def letter_logits", "def judge", "def context_ids", "def score_model", "def template_parts"):
        assert name not in src, name                                    # nothing of the scoring is copied
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12)
    seen = []

    def spy(model, tok, key, family, questions, device, **kw):
        seen.append((key, family, tuple(base_select.KINDS), len(questions), torch.is_autocast_enabled("cpu")))
        return real(model, tok, key, family, questions, device, **kw)
    real = base_select.score_model
    monkeypatch.setattr(base_select, "score_model", spy)
    op = env.operation(env.clock, "cpu", {}, {})
    model = FakeLM(0)
    a = RUN.score_exam(env, model, "a", "base", op)
    c = RUN.score_exam(env, model, "c", "rag", op)
    assert seen == [("base", "qwen3", ("a",), 12, True), ("rag", "qwen3", ("c",), 12, True)]
    assert base_select.KINDS == ("a", "b")                               # put back
    assert base_select.CHAT_KWARGS["qwen3"] == {"enable_thinking": False}
    rows = env.per_question["base"]
    assert [r["id"] for r in rows] == [q["id"] for q in env.questions] and {r["prompt"] for r in rows} == {"a"}
    assert {r["prompt"] for r in env.per_question["rag"]} == {"c"}
    assert a["cells"]["ALL"]["n"] == 12 and a["info"]["recheck"]["identical"] and c["info"]["recheck"]["identical"]
    assert a["info"]["template_tail"].endswith("</think>\n\n") and a["info"]["template_head"].endswith("user\n")
    # each row is judged by base_select.judge on the letters of its type
    for r in rows:
        assert set(r["logits"]) == set(base_select.LETTERS[r["type"]])
        assert (r["choice"], r["correct"]) == base_select.judge(r["logits"], r["letters"], r["answer"])
    # prompt (c) is longer than prompt (a) by the four retrieved sections
    assert all(c_["n_tokens"] > a_["n_tokens"] for a_, c_ in zip(rows, env.per_question["rag"]))
    with pytest.raises(RuntimeError):                                    # KINDS is put back after an error too
        with RUN.exam_kind("c"):
            raise RuntimeError("x")
    assert base_select.KINDS == ("a", "b")


def test_exam_cells():
    rows = [{"type": "LAYER", "correct": True, "choice": "A"}, {"type": "LAYER", "correct": False, "choice": "tie"},
            {"type": "MATCH", "correct": False, "choice": "B"}]
    c = S3.exam_cells(rows)
    assert c["LAYER"] == {"n": 2, "correct": 1, "ties": 1} and c["CONFLICT"]["n"] == 0
    assert c["ALL"] == {"n": 3, "correct": 1, "ties": 1} and S3.accuracy(c["LAYER"]) == F(1, 2)


# ================================================================================================ marks and stops

def test_base_mismatch_is_recorded_and_the_run_goes_on(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12)
    op = env.operation(env.clock, "cpu", {}, {})
    RUN.score_exam(env, FakeLM(0), "a", "base", op)
    same = [dict(r) for r in env.per_question["base"]]
    cmp = RUN.compare_base(env.per_question["base"], same)
    assert cmp["equal"] and cmp["mark"] is None and cmp["questions_with_equal_logits"] == 12
    other = [dict(r) for r in same]
    other[3]["choice"] = "tie" if other[3]["choice"] != "tie" else "A"
    other[5]["logits"] = {k: v + 1 for k, v in other[5]["logits"].items()}        # logits alone: not a mismatch
    cmp = RUN.compare_base(env.per_question["base"], other)
    assert not cmp["equal"] and cmp["mark"] == "BASE_MISMATCH" and cmp["differing_choices"] == 1
    assert cmp["differing"][0]["id"] == other[3]["id"] and cmp["questions_with_equal_logits"] == 11
    with pytest.raises(S3.Stop):
        RUN.compare_base(env.per_question["base"], other[:-1])
    env, res, th = make_run(tmp_path / "run", contract, exam, n_questions=12, reference=other)
    v = RUN.run_segments(env, res)
    assert res["segments"]["base"]["status"] == S3.DONE and res["segments"]["base"]["compare"]["equal"] is False
    assert v["marks"] == ["BASE_MISMATCH"] and [res["segments"][k]["status"] for k in S3.SEGMENTS] == [S3.DONE] * 5


def test_retrieval_is_e2bs_and_equals_exam_v1s_records(contract, exam):
    questions, rules, _ = exam
    lib = RG.Library(rules, contract.rag)
    assert (lib.k, lib.pattern, len(lib.rows)) == (4, "[0-9a-z]+", 84)
    got = RUN.check_retrieval(lib, questions, rules)
    assert got["equal"] and got["questions"] == 360 and got["mark"] is None
    assert got["differing_retrievals"] == got["differing_prompts"] == 0
    changed = [dict(q) for q in questions[:6]]
    changed[2] = dict(changed[2], retrieval=dict(changed[2]["retrieval"], retrieved=["VQ-R001"] * 4))
    changed[4] = dict(changed[4], prompt_c=changed[4]["prompt_c"] + " ")
    got = RUN.check_retrieval(lib, changed, rules)
    assert not got["equal"] and got["mark"] == "RAG_MISMATCH"
    assert got["differing_retrievals"] == 1 and got["differing_prompt_ids"] == [changed[4]["id"]]


def test_rag_mismatch_is_recorded_and_the_run_goes_on(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12)
    env.questions[0]["retrieval"] = dict(env.questions[0]["retrieval"], retrieved=["VQ-R084"] * 4)
    v = RUN.run_segments(env, res)
    segs = res["segments"]
    assert segs["rag"]["status"] == S3.DONE and segs["rag"]["retrieval"]["mark"] == "RAG_MISMATCH"
    assert segs["rag"]["mode"]["mode"] == "rag" and segs["base"]["mode"]["mode"] == "base"
    assert segs["module"]["mode"]["mode"] == "module" and segs["module"]["mode"]["module"]["kind"] == "delta_bits"
    assert v["marks"] == ["RAG_MISMATCH"] and [segs[k]["status"] for k in S3.SEGMENTS] == [S3.DONE] * 5


def test_n_that_is_not_ns_record_stops_the_run(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12, n_sha="f" * 64)
    with pytest.raises(S3.Stop, match="state_sha256"):
        RUN.run_segments(env, res)
    segs = res["segments"]
    assert segs["base"]["status"] == S3.ERROR and segs["rag"]["status"] == S3.NOT_RUN and th.commits == ["base"]


def test_a_different_second_n_stops_the_delta_segment(tmp_path, contract, exam):
    n = [0]

    def load():
        n[0] += 1
        return FakeLM(0 if n[0] == 1 else 1)             # the second load is not N
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12, load_base=load)
    v = RUN.run_segments(env, res)
    segs = res["segments"]
    assert segs["delta"]["status"] == S3.ERROR and "second N" in segs["delta"]["why"]
    assert segs["module"]["status"] == S3.NOT_RUN and "no module hung on" in segs["module"]["why"]
    assert v["delta"]["word"] == S3.DELTA_FAIL and v["module"]["120"]["word"] is None
    assert not (env.module_dir / RUN.DELTA_NAME).exists()


def test_wrong_parameter_count_and_dtype_are_refused(tmp_path, contract, exam):
    env, res, th = make_run(tmp_path, contract, exam, n_questions=12)
    env.expected_parameters = 5
    with pytest.raises(S3.Stop, match="parameters"):
        RUN.run_segments(env, res)
    env, res, th = make_run(tmp_path / "b", contract, exam, n_questions=12, load_base=lambda: FakeLM(0).double())
    with pytest.raises(S3.Stop, match="float32"):
        RUN.run_segments(env, res)


# ================================================================================================ records read

def test_exam_data(exam):
    questions, rules, train = exam
    assert len(questions) == 360 and len(rules) == 84 and len(train) == 84
    assert [r["fact_id"] for r in train] == [r["id"] for r in rules]
    assert all(q["prompt_c"].startswith(RUN.PROMPT_C_HEAD) and q["retrieval"]["k"] == 4 for q in questions)
    assert sorted(set(q["type"] for q in questions)) == ["CONFLICT", "LAYER", "MATCH"]
    base_select.check_exam_data()
    assert set(base_select.exam_data_hashes()) >= {"data/dev_questions.jsonl", "data/train_rules.jsonl"}
    assert RUN.TRAIN_FILE.name == "train_rules.jsonl" and "exam_v1" in str(RUN.TRAIN_FILE)


def test_base4bs_n_record_and_reference_nll(contract):
    n = RUN.n_baseline_record()
    assert n["reference_nll"] == S3.REFERENCE_NLL == 3.0678612525822118
    assert n["state_sha256"] == "dd1f10e08239268598946851b5a4b1ea9adf8d6c13f4ae9a899c49e6ef140be7"
    assert n["baselines"] == {"d2prime": "17/25", "gsm8k": "93/100", "ifeval_loose": "113/150"}
    # the reference is the D1-diff level e2b_rulers computes: recomputed from base4b's per-window record
    d = json.loads(RUN.N_BASELINE.read_text(encoding="utf-8"))
    rows = d["units"]["d1"]
    cev = contract.v1b.evaluation
    level = S.d1_statistic(S.window_nll(rows), [w["domain"] for w in rows], S.metric_domains("D1-diff", cev))
    assert level == S3.REFERENCE_NLL
    assert S3.damage_record({"d1_diff": level}, ("d1_diff",))["rulers"]["d1_diff"]["worsening"] == 0.0


def test_base_selects_rows():
    rows = RUN.base_select_reference()
    assert len(rows) == 360 and {r["prompt"] for r in rows} == {"a"} and {r["model"] for r in rows} == {"qwen3-4b"}
    c = S3.exam_cells(rows)
    assert [c[s]["correct"] for s in S3.SCOPES] == [44, 50, 56, 150]


# ================================================================================================ before the run

def test_determinism_first_and_the_checks(monkeypatch, tmp_path, contract):
    from metrix_e2b import compute as CP
    assert S3.CUBLAS == ":4096:8" == contract.v1b.compute.cublas_workspace_config
    for argv in (["--inputs", "i", "--work", "w", "--preflight"], ["--inputs", "i", "--work", "w"], ["--smoke"]):
        calls = []
        monkeypatch.setattr(B4, "DETERMINISM", {})
        monkeypatch.delenv(CP.DETERMINISM_ENV, raising=False)

        def fake(*a, **k):
            calls.append((dict(B4.DETERMINISM), os.environ.get(CP.DETERMINISM_ENV)))
            raise S3.Stop("end of the test")
        monkeypatch.setattr(RUN, "checks_before", fake)
        monkeypatch.setattr(SMK, "run", fake)
        assert RUN.main(argv) == 2
        assert len(calls) == 1 and calls[0][1] == ":4096:8" and calls[0][0]["settings"][CP.DETERMINISM_ENV] == ":4096:8"
    src = (HERE / "run_skel3.py").read_text(encoding="utf-8")
    body = src[src.index("def main("):]
    assert body.index("set_determinism_first()") < body.index("skel3_smoke.run(") < body.index("checks_before(")
    checks = src[src.index("def checks_before("):src.index("def train_data_record(")]
    assert checks.index("DETERMINISM_ENV") < checks.index("B4.gpu_record()")      # the variable, then the first CUDA call
    assert checks.index("check_exam_data") < checks.index("B4.gpu_record()")
    for word in ("check_rules_line", "reference_model", "n_baseline_record", "check_disk", "check_bitsandbytes",
                 "rev-parse", "outside_repo"):
        assert word in checks, word


def test_checks_before_refuses_without_the_variable(monkeypatch, tmp_path):
    from metrix_e2b import compute as CP
    monkeypatch.setenv(CP.DETERMINISM_ENV, ":16:8")
    with pytest.raises(S3.Stop, match="CUBLAS_WORKSPACE_CONFIG"):
        RUN.checks_before(tmp_path)
    monkeypatch.setenv(CP.DETERMINISM_ENV, ":4096:8")
    with pytest.raises(S3.Stop, match="inside the repository"):
        RUN.checks_before(HERE / "x")


def test_disk_rule(monkeypatch, tmp_path):
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=S3.DISK_NEEDED))
    assert RUN.check_disk(tmp_path) == 33179744768
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=S3.DISK_NEEDED - 1))
    with pytest.raises(S3.Stop, match="33179744768"):
        RUN.check_disk(tmp_path)


def test_commit_adds_only_the_result_files():
    src = (HERE / "run_skel3.py").read_text(encoding="utf-8")
    body = src[src.index("def commit_and_push("):src.index("def log_words(")]
    assert '"add", "--", *paths' in body and '"push", "origin", BRANCH' in body
    assert "--force" not in src and "push -f" not in src and "--tags" not in src and "add -A" not in src


# ================================================================================================ the smoke run

def test_smoke_tokenizer_meets_base_selects_checks():
    tok = SMK.SmokeTokenizer(151936)
    ids = base_select.check_letter_tokens(tok)
    assert sorted(ids.values()) == list(range(10, 17))
    head, tail = base_select.template_parts(tok, "qwen3")
    assert head == "<|im_start|>user\n" and tail == "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
    ctx = base_select.context_ids(tok, "qwen3", "Question?\nA. x\nB. y\n", ids, "AB")
    assert max(ctx) < 151000 and tok.encode("a b") == tok.encode("a  b") and tok.encode("a\nb") != tok.encode("a b")


def test_smoke_model_is_e2bs_smoke_model():
    cfg, rec = SMK.smoke_config()
    from metrix_e2b import models as MD
    m = MD.smoke_model(cfg, "cpu")
    assert T.state_sha256(m) == rec["n_state_sha256_recorded"]           # SKEL-2's smoke N, bit for bit
    assert T.count_parameters(m) == 9798016


def test_smoke_outputs_when_present():
    d = RUN.SMOKE_DIR
    if not (d / RUN.RESULT_JSON).exists():
        pytest.skip("no smoke outputs")
    res = json.loads((d / RUN.RESULT_JSON).read_text(encoding="utf-8"))
    assert list(res)[0] == "label" and res["label"] == S3.LABEL and res["smoke"] is True
    assert [res["segments"][k]["status"] for k in S3.SEGMENTS] == [S3.DONE] * 5
    assert res["verdicts"]["delta"]["word"] == S3.DELTA_OK and res["segments"]["rag"]["retrieval"]["equal"] is True
    assert res["segments"]["train"]["steps_run"] == 120 and sorted(res["segments"]["train"]["checkpoints"]) == ["40", "80"]
    assert res["segments"]["base"]["exam"]["cells"]["ALL"]["n"] == 360
    assert res["test_guard_refused"] == [] and "stand_ins" in res
    names = {p.name for p in d.iterdir()}
    assert names >= {"skel3_summary.md", "train_loss.jsonl", "exam_base.jsonl", "exam_rag.jsonl", "exam_step40.jsonl",
                     "exam_step80.jsonl", "exam_module.jsonl", "rulers_module.json"}
    for p in d.iterdir():
        if p.suffix in (".json", ".jsonl", ".md"):
            assert S3.LABEL in "\n".join(p.read_text(encoding="utf-8").splitlines()[:2]), p.name
    assert len((d / "train_loss.jsonl").read_text(encoding="utf-8").splitlines()) == 121
    assert S3.verdicts(res["segments"])["delta"]["word"] == S3.DELTA_OK


# ================================================================================================ documents

PLACEHOLDER = re.compile(r"<[^<>\n'\"|&;$()]*[A-Za-z\u4e00-\u9fff][^<>\n'\"|&;$()]*>|\bYOUR_|\bTODO\b|\bXXX\b|"
                         r"\.\.\.|…|替换为|填入|占位")


def test_runbook_commands_have_no_placeholders():
    p = HERE / "RUN_ON_A100_3.md"
    if not p.exists():
        pytest.skip("no runbook yet")
    text = p.read_text(encoding="utf-8")
    assert text.splitlines()[0] == S3.LABEL
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.DOTALL)
    assert len(blocks) >= 10
    for b in blocks:
        for line in b.splitlines():
            assert not PLACEHOLDER.search(line.replace("<<'EOF'", "")), line
    joined = "\n".join(blocks)
    assert "run_skel3.py --inputs \"$INPUTS\" --work \"$WORK/skel3\"" in joined and "--preflight" in joined
    assert "requirements_base4b.lock" in joined and "OWNER_RUN_APPROVAL_3.md" in joined
    assert "metrix/skeleton/results/3" in joined
    assert "push --force" not in joined and "push -f" not in joined and "--tags" not in joined
    assert "git add ." not in joined and "git add -A" not in joined and "git add -u" not in joined
    for word in (S3.MODEL_REVISION, "55 分钟", "60 分钟", "33,179,744,768", "不在机器上改代码", "推算", "实测"):
        assert word in text, word


def test_readme_section_11_holds_the_lines():
    text = (HERE / "README.md").read_text(encoding="utf-8")
    if "## 11." not in text:
        pytest.skip("README section 11 not written yet")
    sec = text[text.index("## 11."):]
    for word in ("0.07", "0.04", "0.0555", "0.03", "0.05", "0.06", "0.68", "0.93", "0.753", "3.0678612525822118",
                 "MODULE_GAIN_NO_DAMAGE", "MODULE_GAIN_WITH_DAMAGE", "MODULE_NO_GAIN", "_LIGHT", "RAG_GAIN",
                 "RAG_NO_GAIN", "DELTA_OK_4B", "DELTA_FAIL_4B", "BASE_MISMATCH", "RAG_MISMATCH", "运行日不得改",
                 "40、80、120", S3.MODEL_REVISION, "有增益", "分不出", "有损伤"):
        assert word in sec, word
    assert "推荐" not in sec.replace("不写推荐", "")


def test_no_test_file_was_opened():
    assert SD._GUARD["refused"] == []
