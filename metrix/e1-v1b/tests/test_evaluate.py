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
from metrix_e1v1b import damage_data as DD
from metrix_e1v1b import evaluate as EV
from metrix_e1v1b import mode as M
from metrix_e1v1b.errors import Halted, ImplementationFail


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


# ------------------------------------------------------- Review Gate ruling 2026-12-02, items 3c, 3d, 3e and 5
#
# The former functions of evaluate.py (commit 731195d54f2532b903b029128f6ab37e31d152f0, before stage D), copied
# verbatim -- _no_autocast and _batches included, so that the former path uses none of the new module code. Item 3d:
# every output of the new next_token_logprobs must be equal to the former one (torch.equal and exact equality of the
# Python floats); otherwise item 3c is not adopted. Item 3e: sequence_logprobs is unchanged in its mathematics.

def _no_autocast(device):
    return torch.autocast(device_type=torch.device(device).type, enabled=False)


def _batches(items, pad_id, device, batch_size):
    for b in range(0, len(items), batch_size):
        chunk = items[b:b + batch_size]
        n = max(len(ids) for ids, _ in chunk)
        x = torch.full((len(chunk), n), pad_id, dtype=torch.long)
        m = torch.zeros((len(chunk), n), dtype=torch.long)
        for i, (ids, _) in enumerate(chunk):
            x[i, :len(ids)] = torch.tensor(ids)
            m[i, :len(ids)] = 1
        yield chunk, x.to(device), m.to(device)


def sequence_logprobs(model, items, pad_id, device, batch_size):
    """items: (ids, start). Returns [sum_{t >= start} log p(ids[t] | ids[<t])] (float32 log-probabilities, float64
    sums); right padding; float32, no autocast."""
    out = []
    model.eval()
    with torch.no_grad(), _no_autocast(device):
        for chunk, x, m in _batches(items, pad_id, device, batch_size):
            logp = torch.log_softmax(model(input_ids=x, attention_mask=m).logits.float(), dim=-1)
            for i, (ids, start) in enumerate(chunk):
                pos = torch.arange(start - 1, len(ids) - 1, device=logp.device)
                tgt = torch.tensor(ids[start:], device=logp.device)
                out.append(float(logp[i, pos, tgt].to(torch.float64).sum()))
    return out


def next_token_logprobs(model, contexts, token_ids, pad_id, device, batch_size):
    """For each context (id list) the float32 log-probabilities of the next token for every id in `token_ids`
    (D2: the four letters). Right padding; float32, no autocast."""
    out = []
    model.eval()
    tid = torch.tensor(list(token_ids))
    with torch.no_grad(), _no_autocast(device):
        for chunk, x, m in _batches([(c, None) for c in contexts], pad_id, device, batch_size):
            logp = torch.log_softmax(model(input_ids=x, attention_mask=m).logits.float(), dim=-1)
            for i, (ids, _) in enumerate(chunk):
                out.append([float(v) for v in logp[i, len(ids) - 1, tid.to(logp.device)].to(torch.float64)])
    return out


def _same(new, old):
    """Exact equality of two lists of floats (or of lists of floats), also as float64 tensors with torch.equal."""
    return new == old and torch.equal(torch.tensor(new, dtype=torch.float64), torch.tensor(old, dtype=torch.float64))


def _d2_contexts(tok, contract, data_rows, n=7):
    """D2 contexts of the DEV items, and two made-up contexts of very different lengths (padding in every batch)."""
    ev = contract.evaluation
    ctx = [EV.d2_context(tok, it["prompt"], ev) for it in data_rows["d2_dev.jsonl"][:n]]
    return ctx[:3] + [ctx[3][:5], data_rows["general_dev.jsonl"][0]["ids"][:300]] + ctx[3:]


@pytest.mark.parametrize("seed", [0, 1])
def test_3d_d2_last_position_log_softmax_is_bitwise_the_former_computation(seed, tok, contract, data_rows):
    """Item 3d: for every batch size (1, several with padding, all in one batch) every D2 letter score of the new
    next_token_logprobs is bitwise the former one; score_d2 (the new path) gives the same scores; the scored
    positions differ between contexts (the comparison is not vacuous)."""
    ev = contract.evaluation
    m = tiny_model(seed=seed)
    contexts = _d2_contexts(tok, contract, data_rows)
    assert len({len(c) for c in contexts}) >= 5
    for bs in (1, 2, 3, 4, len(contexts)):
        new = EV.next_token_logprobs(m, contexts, ev.d2_letter_ids, ev.endoftext_id, "cpu", bs)
        old = next_token_logprobs(m, contexts, ev.d2_letter_ids, ev.endoftext_id, "cpu", bs)
        assert _same(new, old), bs
        assert len(new) == len(contexts) and all(len(s) == 4 for s in new)
    # also the whole vocabulary row of one context (not only the 4 letters)
    every = list(range(0, 151936, 997))
    assert _same(EV.next_token_logprobs(m, contexts, every, ev.endoftext_id, "cpu", 4),
                 next_token_logprobs(m, contexts, every, ev.endoftext_id, "cpu", 4))
    items = data_rows["d2_dev.jsonl"][:5]
    rows = EV.score_d2(m, tok, items, ev, "cpu", batch_size=2)
    old = next_token_logprobs(m, [EV.d2_context(tok, it["prompt"], ev) for it in items], ev.d2_letter_ids,
                              ev.endoftext_id, "cpu", 2)
    assert _same([r["scores"] for r in rows], old)


def test_3e_sequence_logprobs_is_the_former_computation(tok, contract, data_rows):
    """Item 3e: D1, QA and CB keep their mathematics (only the batch's tensors are released): every value is bitwise
    the former one, for D1 windows and QA candidate inputs, with padding."""
    ev = contract.evaluation
    m = tiny_model(seed=2)
    windows = [(w["ids"], 1) for w in data_rows["general_dev.jsonl"][:5]] + [(data_rows["general_dev.jsonl"][5]["ids"][:7], 1)]
    answer = {f["fact_id"]: f["answer"] for f in data_rows["facts.jsonl"]}
    qa = [x for q in data_rows["dev_qa.jsonl"][:3]
          for x in EV._qa_unit(tok, q, data_rows["candidates.json"][q["fact_id"]], answer[q["fact_id"]], ev)["inputs"]]
    for items, bs in ((windows, 1), (windows, 4), (qa, 5), (qa, 12)):
        assert _same(EV.sequence_logprobs(m, items, ev.endoftext_id, "cpu", bs),
                     sequence_logprobs(m, items, ev.endoftext_id, "cpu", bs))


def test_batch_token_load_counts_the_batches_the_evaluation_forms(tok, contract, fz, data_rows):
    """Item 5: batch_token_load(part_sequences(...)) is the largest batch size x padded length of the inputs that
    evaluate_model actually passes to the model, part by part (recorded by a forward hook), with the batch sizes of
    part_batch_sizes."""
    ev = contract.evaluation
    small = dict(data_rows, **{"dev_qa.jsonl": data_rows["dev_qa.jsonl"][:9],
                               "general_dev.jsonl": data_rows["general_dev.jsonl"][:5],
                               "d2_dev.jsonl": data_rows["d2_dev.jsonl"][:7]})
    m = tiny_model()
    shapes = []
    m.register_forward_pre_hook(lambda mod, args, kw: shapes.append(tuple(kw["input_ids"].shape)), with_kwargs=True)
    bs = EV.part_batch_sizes(8)
    assert bs == {"qa": 8, "cb": 8, "d1": 2, "d2": 4, "em": 4} and EV.part_batch_sizes() == EV.part_batch_sizes(64)
    for part in ("qa", "d1", "d2"):
        shapes.clear()
        EV.evaluate_model(m, tok, small, fz.templates, ev, M.smoke_mode(2), "cpu", parts=(part,), batch_size=8)
        want = max(b * t for b, t in shapes)
        seqs = EV.part_sequences(tok, small, "dev", part, ev)
        assert EV.batch_token_load(seqs, bs[part]) == want, part
        assert len(shapes) == -(-len(seqs) // bs[part])
    assert EV.batch_token_load([], 4) == 0
    assert EV.batch_token_load([[1] * 3, [1] * 5, [1] * 9], 2) == max(2 * 5, 1 * 9)


def _made_up_test_rows(data_rows, longer_d2=0):
    """TEST rows made up from DEV rows (no TEST data exists in these tests): test_qa = some DEV questions,
    general_test = some DEV windows, d2_test = some DEV items, the first one's prompt optionally longer."""
    d2 = [dict(it) for it in data_rows["d2_dev.jsonl"][:6]]
    if longer_d2:
        d2[0]["prompt"] = d2[0]["prompt"] + " filler" * longer_d2
    return {"test_qa.jsonl": data_rows["dev_qa.jsonl"][:9], "general_test.jsonl": data_rows["general_dev.jsonl"][:5],
            "d2_test.jsonl": d2}


def test_test_load_check_against_dev(tok, contract, data_rows, monkeypatch):
    """Item 5: TEST and DEV are counted in the same way; a TEST part above 1.5 x DEV is over, exactly 1.5 x is not."""
    ev = contract.evaluation
    small = dict(data_rows, **{"dev_qa.jsonl": data_rows["dev_qa.jsonl"][:9],
                               "general_dev.jsonl": data_rows["general_dev.jsonl"][:5],
                               "d2_dev.jsonl": data_rows["d2_dev.jsonl"][:6]})
    same = EV.test_load_check(tok, dict(small, **_made_up_test_rows(data_rows)), ev, batch_size=8)
    assert set(same) == {"qa", "d1", "d2"}
    assert all(x["dev"] == x["test"] > 0 and not x["over"] for x in same.values())
    longer = EV.test_load_check(tok, dict(small, **_made_up_test_rows(data_rows, longer_d2=400)), ev, batch_size=8)
    assert longer["d2"]["over"] and longer["d2"]["test"] > 1.5 * longer["d2"]["dev"]
    assert not longer["qa"]["over"] and not longer["d1"]["over"]
    for n, over in ((15, False), (16, True)):                          # the bound is exact: 1.5 x is within
        monkeypatch.setattr(EV, "part_sequences", lambda tok_, data, split, part, ev_, n=n:
                            [[1] * (10 if split == "dev" else n)] * 4)
        got = EV.test_load_check(tok, {}, ev, batch_size=8)
        assert {p: (x["dev"], x["test"], x["over"]) for p, x in got.items()} == {
            "qa": (40, 4 * n, over), "d1": (20, 2 * n, over), "d2": (40, 4 * n, over)}
