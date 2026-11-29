"""Evaluation (protocol v1 sections 0, 5, 7.1; evaluate.py) with the protocol tokenizer and random-initialisation
models on the CPU.

Owner / Review Gate stage B requirement 7: the tokenizer confirms that ' A', ' B', ' C', ' D' are single tokens with
the ids 362, 425, 356, 422 (printed); otherwise HALTED. Also: the D2 scoring input (chat(p) + 'The answer is' + ' ' +
letter adds exactly the letter's token), the letter scores against an independent computation, correct with ties
wrong, the DEV evaluation contents (no EM), the TEST refusal of this version, the smoke reduction, EM normalization.
"""
import torch
import pytest

from conftest import tiny_model
from metrix_e1v1 import damage_data as DD
from metrix_e1v1 import evaluate as EV
from metrix_e1v1 import mode as M
from metrix_e1v1.errors import Halted, ImplementationFail


def test_requirement_7_d2_letters_are_single_tokens(tok, contract, fz):
    ev = contract.evaluation
    got = EV.check_d2_letters(tok, ev)
    ids = {x: tok.encode(" " + x, add_special_tokens=False) for x in "ABCD"}
    print("D2 letter token ids:", {x: v for x, v in ids.items()})
    assert ids == {"A": [362], "B": [425], "C": [356], "D": [422]}
    assert got == {"A": 362, "B": 425, "C": 356, "D": 422} == fz.damage_manifest["d2"]["letter_token_ids"]
    assert got == DD.check_letter_tokens(DD.damage_params(fz), tok)


class _SplitLetters:
    """A tokenizer whose ' B' is two tokens."""

    def __init__(self, tok):
        self.tok = tok

    def encode(self, text, add_special_tokens=False):
        ids = self.tok.encode(text, add_special_tokens=add_special_tokens)
        return ids[:-1] + [1, 2] if text.endswith(" B") else ids

    def apply_chat_template(self, *a, **k):
        return self.tok.apply_chat_template(*a, **k)


def test_requirement_7_not_single_tokens_is_halted(tok, contract, data_rows):
    with pytest.raises(Halted, match="HALTED: D2 letters are not the single tokens"):
        EV.check_d2_letters(_SplitLetters(tok), contract.evaluation)
    with pytest.raises(Halted, match="does not add the single token 425"):
        EV.d2_context(_SplitLetters(tok), data_rows["d2_dev.jsonl"][0]["prompt"], contract.evaluation)


def test_d2_scores_are_the_next_token_log_probabilities(tok, contract, data_rows):
    ev = contract.evaluation
    m = tiny_model()
    items = data_rows["d2_dev.jsonl"][:3]
    rows = EV.score_d2(m, tok, items, ev, "cpu", batch_size=2)
    for it, r in zip(items, rows):
        ctx = EV.encode(tok, EV.chat_prompt(tok, it["prompt"]) + "The answer is")
        assert EV.encode(tok, EV.chat_prompt(tok, it["prompt"]) + "The answer is " + it["answer"]) == ctx + \
            [ev.d2_letter_ids[ev.d2_letters.index(it["answer"])]]
        with torch.no_grad():
            logp = torch.log_softmax(m(input_ids=torch.tensor([ctx])).logits.float()[0, -1], -1)
        assert r["scores"] == pytest.approx([float(logp[i]) for i in (362, 425, 356, 422)], abs=1e-5)
        ai = "ABCD".index(it["answer"])
        assert r["answer_index"] == ai and r["correct"] == (r["scores"][ai] > max(s for i, s in enumerate(r["scores"]) if i != ai))
        assert r["item"] == it["item"] and r["context_ids"] == len(ctx)


def test_judge_ties_are_wrong():
    assert EV.judge([-1.0, -1.0, -2.0, -3.0], 0) == {"correct": False, "prediction": "tie", "top2_gap": 0.0}
    assert EV.judge([-1.0, -1.5, -2.0, -3.0], 0)["correct"] is True


def test_dev_evaluation_contents(tok, contract, fz, data_rows):
    mode = M.smoke_mode(2, eval_units=1)
    out = EV.evaluate_model(tiny_model(), tok, data_rows, fz.templates, contract.evaluation, mode, "cpu")
    assert out["parts"] == ["qa", "cb", "d1", "d2"] and "em" not in out
    small = EV.smoke_subset(data_rows, mode, contract.evaluation)
    assert len(small["facts.jsonl"]) == 4 and {(f["exposure"], f["stratum"]) for f in small["facts.jsonl"]} == \
        {("learned", "natural"), ("learned", "random"), ("unread", "natural"), ("unread", "random")}
    assert len(out["qa"]) == 8 and len(out["cb"]) == 2 and len(out["d1"]) == 4 and len(out["d2"]) == 1
    assert [w["domain"] for w in out["d1"]] == ["books", "c4", "fineweb", "wikitext"]
    assert all(len(r["scores"]) == 4 for r in out["qa"] + out["cb"] + out["d2"])
    with pytest.raises(ValueError, match="DEV has no EM"):
        EV.evaluate_model(tiny_model(), tok, data_rows, fz.templates, contract.evaluation, mode, "cpu",
                          parts=("qa", "em"))
    assert EV.smoke_subset(data_rows, M.FORMAL_MODE, contract.evaluation) is data_rows


def test_test_split_needs_formal_mode_and_the_test_session(tok, contract, fz, data_rows):
    """TEST is evaluated in formal mode only, after the authorization and the TEST session (protocol 9.5; the
    gate itself is test 12, tests/test_testgate.py); every refusal comes before any model or row is used."""
    args = (tiny_model(), tok, data_rows, fz.templates, contract.evaluation)
    with pytest.raises(ImplementationFail, match="TEST is evaluated in formal mode only"):
        EV.evaluate_model(*args, M.smoke_mode(2), "cpu", split="test")
    with pytest.raises(ImplementationFail, match="the TEST session are needed"):
        EV.evaluate_model(*args, M.FORMAL_MODE, "cpu", split="test")
    with pytest.raises(ImplementationFail, match="no TestAuthorization"):
        EV.evaluate_model(*args, M.FORMAL_MODE, "cpu", split="test", test={"fz": fz})


def test_general_nll_definition(tok, contract, data_rows):
    m = tiny_model()
    w = data_rows["general_dev.jsonl"][0]
    row = EV.general_nll(m, [w], contract.evaluation, "cpu")[0]
    with torch.no_grad():
        logp = torch.log_softmax(m(input_ids=torch.tensor([w["ids"]])).logits.float()[0], -1)
    want = -sum(float(logp[t - 1, w["ids"][t]]) for t in range(1, len(w["ids"]))) / (len(w["ids"]) - 1)
    assert row["nll"] == pytest.approx(want, rel=1e-6) and row["n_w"] == len(w["ids"])


def test_em_normalization_b8():
    assert EV.em_normalize("<think>x</think>\n  The Zorbax.\nmore") == "zorbax"
    assert EV.em_normalize("the the end!") == "the end"
