"""SANDBOX：不是证据

Tests of the GROW2 recipe and of SB12 (CPU only; no model weights: a randomly initialised Qwen3 of the real
architecture class with 28 layers and a small hidden size, or E2B's smoke model). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb12/test_sb12.py
SB12_INPUTS (SB3's non-TEST inputs, SB4's inputs and qwen_model/config.json, as the smokes') enables the tests on the
smoke data (A4 e; the refusal of the run when a fact keeps no key); without it they are skipped.

metrix/sandbox/sb12/OWNER_MESSAGE.md part F item 2 for the recipe and SB12:
- the dictionary (A2): a small example computed by hand for each exclusion ((a) the anchor documents' n-grams, (b)
  the n-grams of the sentences of >= 4 different facts, counted over both batches), the row order, stage 2's
  dictionary as an extension of stage 1's, the per-fact key counts, a fact left without a key reported (and the
  refusal text of the run); the lookup equals a pure-Python reference (padding on either side, a cache's context);
- A4 (a) N's state_sha256 and every parameter of N unchanged by a GROW2 stage, no parameter of N requires a
  gradient; (b) zero tables: logits bit for bit N's (right and left padding); (c) after training, an input without
  any dictionary key gives N's logits bit for bit (alone and as a row of a batch with inputs that have keys), an
  input with keys does not; (d) greedy generation with the key-value cache injects at every position exactly what
  one forward over the whole sequence injects; (e) every path carries the injection: E2B's full DEV evaluation, the
  acquisition check, D2' (method 4) and the GSM8K / IFEval generation give N's results with zero tables and other
  results with non-zero tables; (f) the stage-2 extension leaves batch 1's trained rows unchanged (bit for bit, in
  the same rows; the new rows zero; the logits of the stage-1 model and of the extended model equal bit for bit);
- A3's records (row norms against the residual stream's, the trigger rate) on hand-made values; the table files;
- no TEST file: the sources of sb12 / sb13 / sb14 name none (SB4's static patterns), the guard refuses E2B's TEST
  files also after the RAG record is allowed;
- every branch of the selection rule (SELECTED, a tie, D1 over the limit, NEVER, NO_CONFIG, INCOMPLETE, SELECTED
  with configurations that did not run) on artificial values; the scan schedule; the time-rule replays of the
  estimate and the simulated-clock smokes' designed outcomes; the smoke outputs when present; RUN_ON_A100.md.
"""
import json
import os
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import grow2_run as GR2                         # noqa: E402  (installs SB4's TEST guard in this process)
import grow2 as G2                              # noqa: E402
import run_sb12 as RUN                          # noqa: E402
import sb12_analysis as AN                      # noqa: E402
import sb12_estimate as EST                     # noqa: E402

GR, G = GR2.GR, G2.G
torch = GR.torch
SD, T, E, P, M, DT, LM = GR.SD, GR.T, GR.E, GR.P, GR.M, GR.DT, GR.LM
CE, FE = GR.CE, GR.FE
F = Fraction
INPUTS = os.environ.get("SB12_INPUTS")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB12_INPUTS not set")
SD.install_test_guard()
SANDBOX = HERE.parent
CODE = [p for d in ("sb12", "sb13", "sb14") for p in sorted((SANDBOX / d).glob("*.py"))
        if not p.name.startswith("test_")]
# SB4's static patterns (metrix/sandbox/sb4/test_sb4.py FORBIDDEN), repeated here so that this file runs alone
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")
MODE = M.smoke_mode(1000)
VOCAB = 151936                                  # the real vocabulary: E2B pads with endoftext 151643
EOT = 151643
L4 = (0, 7, 14, 21)


@pytest.fixture(scope="module")
def contract():
    return CE.load(FE.load(SD.REPO_ROOT))


def tiny(n_layers=28, seed=0):
    """A randomly initialised Qwen3ForCausalLM (the real architecture class; hidden 32), float32, eager attention."""
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(seed)
    cfg = Qwen3Config(vocab_size=VOCAB, hidden_size=32, intermediate_size=64, num_hidden_layers=n_layers,
                      num_attention_heads=4, num_key_value_heads=2, head_dim=8, max_position_embeddings=512,
                      tie_word_embeddings=True)
    cfg._attn_implementation = "eager"
    return Qwen3ForCausalLM(cfg).float().eval()


@pytest.fixture(scope="module")
def base():
    return tiny()


def batch(rows, pad=EOT, left=False):
    n = max(len(r) for r in rows)
    ids = torch.full((len(rows), n), pad, dtype=torch.long)
    mask = torch.zeros((len(rows), n), dtype=torch.long)
    for i, r in enumerate(rows):
        sl = slice(n - len(r), n) if left else slice(0, len(r))
        ids[i, sl] = torch.tensor(r)
        mask[i, sl] = 1
    return ids, mask


def logits(model, ids, mask):
    with torch.no_grad():
        return model(input_ids=ids, attention_mask=mask).logits


def fill(grow, seed=1, scale=0.5):
    g = torch.Generator().manual_seed(seed)
    with torch.no_grad():
        for x in grow.layers:
            grow.table(x).copy_(torch.randn(grow.table(x).shape, generator=g) * scale)


def _seqs(n_rows, lo, hi, seed):
    """Random sentences as trained: token ids and the final <|endoftext|>."""
    g = torch.Generator().manual_seed(seed)
    return [torch.randint(lo, hi, (int(torch.randint(6, 12, (1,), generator=g)),), generator=g).tolist() + [EOT]
            for _ in range(n_rows)]


def _data(seed=5):
    seqs = {"batch1": _seqs(12, 1, 500, seed), "batch2": _seqs(12, 500, 1000, seed + 1)}
    facts = {b: ["%s-%02d" % (b, i) for i in range(12)] for b in seqs}
    return seqs, facts, G2.build(seqs, facts, [])


def _train(grow, seqs, contract, steps=3, lr=1e-2, number=1):
    spec = G2.grow2_spec(contract, number, 101, lr, run="t", steps=steps)
    return G.train_stage_grow(grow, seqs, spec, contract, MODE, "cpu", None, None, streams_n=12)


def test_plan(contract):
    assert RUN.check_plan(contract) and GR2.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb12"] == ("H1", "H2", "H3", "H4", "H5", "H6", "H7")
    assert [(c[0], c[1], c[2]) for c in G2.CONFIGS] == [
        ("H1", "all", 1e-2), ("H2", "all", 3e-3), ("H3", "all", 3e-2), ("H4", L4, 1e-2), ("H5", L4, 3e-2),
        ("H6", (0,), 1e-2), ("H7", (0,), 3e-2)]
    assert G2.config_layers(G2.CONFIG["H1"], 28) == tuple(range(28)) and G2.config_layers(G2.CONFIG["H4"], 28) == L4
    assert GR2.config_record(G2.CONFIG["H2"], 3) == {"name": "H2", "number": 2, "layers": "all",
                                                     "layers_resolved": [0, 1, 2], "lr": 3e-3}
    s1 = G2.grow2_spec(contract, 1, 101, 1e-2)
    s2 = G2.grow2_spec(contract, 2, 101, 3e-2)
    assert (s1.weight_decay, s1.learning_rate, tuple(s1.parts), s1.steps, s1.target, s1.stage) == \
        (0.0, 1e-2, (("stage1", 8),), 240, "Acq1", "GROW2.stage1")
    assert (s2.weight_decay, s2.learning_rate, tuple(s2.parts), s2.steps, s2.target, s2.stage) == \
        (0.0, 3e-2, (("stage2", 8), ("replay", 4)), 240, "Acq2", "GROW2.stage2")
    assert (AN.S_MAX, AN.SCAN_EVERY, AN.D1_MAX, AN.STOP) == (240, 12, F("0.0555"), F(4, 5))
    assert G2.TABLE_DTYPE == torch.float32 and G2.COMMON_FACTS == 4 and G2.NGRAMS == (2, 3)


# ------------------------------------------------------------------------------------------------ the dictionary (A2)

def _hand():
    """Six facts (four in batch 1, two in batch 2), one sentence each; 99 stands for <|endoftext|>.
       batch 1  A [1, 2, 3, 99]    B [1, 2, 4, 99]    C [5, 6, 99]    D [7, 8, 9, 99]
       batch 2  E [1, 2, 10, 99]   F [11, 2, 12, 99]
       anchor   [8, 9, 20] and [5, 6, 99]
    By hand: (b) n-grams in the sentences of >= 4 facts: only if both batches are counted -- (1,2) is in A, B, E
    (3 facts: stays); with threshold 3 it goes. (a) the anchor's n-grams: (8,9), (9,20), (8,9,20), (5,6), (6,99),
    (5,6,99) -- all of C's n-grams, so C keeps no key."""
    seqs = {"batch1": [[1, 2, 3, 99], [1, 2, 4, 99], [5, 6, 99], [7, 8, 9, 99]],
            "batch2": [[1, 2, 10, 99], [11, 2, 12, 99]]}
    facts = {"batch1": ["A", "B", "C", "D"], "batch2": ["E", "F"]}
    anchor = [[8, 9, 20], [5, 6, 99]]
    return seqs, facts, anchor


def test_dictionary_exclusion_a_by_hand():
    seqs, facts, anchor = _hand()
    b = G2.build(seqs, facts, anchor)
    # batch 1's n-grams (13 bigrams/trigrams of A, B; 3 of C; 5 of D): by hand
    cand1 = {(1, 2), (2, 3), (3, 99), (1, 2, 3), (2, 3, 99), (2, 4), (4, 99), (1, 2, 4), (2, 4, 99),
             (5, 6), (6, 99), (5, 6, 99), (7, 8), (8, 9), (9, 99), (7, 8, 9), (8, 9, 99)}
    out_a = {(5, 6), (6, 99), (5, 6, 99), (8, 9)}                 # those of them the anchor documents hold
    keys1 = sorted(cand1 - out_a, key=lambda k: (len(k), k))
    assert b[1].keys == keys1 and len(keys1) == 13
    r = b["record"]["stage1"]
    assert r["candidates"] == {"all": 17, "bigrams": 10, "trigrams": 7}
    assert (r["excluded_a_anchor"], r["excluded_b_common"], r["excluded_by_both"], r["excluded"]) == (4, 0, 0, 4)
    assert r["keys"] == {"all": 13, "bigrams": 7, "trigrams": 6}
    assert b["record"]["anchor"] == {"documents": 2, "tokens": 6, "ngrams": 6}
    # C keeps nothing; A: (1,2),(2,3),(3,99),(1,2,3),(2,3,99) = 5; B 5; D: (7,8),(9,99),(7,8,9),(8,9,99) = 4
    assert r["zero_key_facts"] == ["C"]
    assert r["keys_per_fact"] == {"facts": 4, "min": 0, "median": 4.5, "max": 5, "zero_facts": 1}
    # without the n-grams ending at the sentence's last token (never trained: no target after it): A 3, B 3, C 0, D 2
    assert r["trainable_keys_per_fact"] == {"facts": 4, "min": 0, "median": 2.5, "max": 3, "zero_facts": 1}
    text = GR2.zero_key_refusal(b["record"])
    assert text.startswith("REFUSED: after the exclusions stage1: 1 facts (C); stage2: 1 facts (C) have no")
    assert GR2.zero_key_refusal(G2.build(seqs, facts, [[8, 9, 20]])["record"]) is None


def test_dictionary_exclusion_b_by_hand():
    seqs, facts, anchor = _hand()
    b3 = G2.build(seqs, facts, [], common_facts=3)                # the hand example's (b) with 3 facts
    # (1,2) is in A, B (batch 1) and E (batch 2): 3 different facts over both batches -> excluded from stage 1 too;
    # (2,) alone is no n-gram; (11,2), (2,12) are in one fact
    assert (1, 2) not in b3[1].row and (1, 2) not in b3[2].row
    assert (1, 2, 3) in b3[1].row and (1, 2, 10) in b3[2].row
    r = b3["record"]
    assert (r["common_ngrams"], r["stage1"]["excluded_b_common"], r["stage2"]["excluded_b_common"]) == (1, 1, 1)
    assert r["stage1"]["keys"]["all"] == 16 and r["stage1"]["excluded_a_anchor"] == 0
    # the message's threshold 4: three facts are not enough
    b4 = G2.build(seqs, facts, [])
    assert (1, 2) in b4[1].row and b4["record"]["common_ngrams"] == 0 and b4["record"]["common_facts"] == 4
    # a fourth fact with (1, 2) -- in batch 2 only -- removes it from the stage-1 dictionary as well
    seqs4 = {"batch1": seqs["batch1"], "batch2": seqs["batch2"] + [[13, 1, 2, 99]]}
    facts4 = {"batch1": facts["batch1"], "batch2": facts["batch2"] + ["G"]}
    b = G2.build(seqs4, facts4, [])
    assert (1, 2) not in b[1].row and (1, 2) not in b[2].row and (13, 1, 2) in b[2].row
    # two sentences of the same fact count once: 4 sentences, 3 facts -> stays
    facts_same = {"batch1": facts["batch1"], "batch2": ["E", "F", "E"]}
    assert (1, 2) in G2.build(seqs4, facts_same, [])[1].row
    # (a) and (b) together: an n-gram in both is counted in each and once in "both"
    r = G2.build(seqs4, facts4, [[1, 2]])["record"]["stage2"]
    assert (r["excluded_a_anchor"], r["excluded_b_common"], r["excluded_by_both"]) == (1, 1, 1)


def test_dictionary_rows_and_stage2_extension():
    seqs, facts, anchor = _hand()
    b = G2.build(seqs, facts, anchor)
    d1, d2 = b[1], b[2]
    assert d1.keys == sorted(d1.keys, key=lambda k: (len(k), k)) and [d1.row[k] for k in d1.keys] == list(range(13))
    assert d1.is_prefix_of(d2) and d2.keys[:13] == d1.keys and b["record"]["stage1_is_prefix_of_stage2"]
    new = d2.keys[13:]
    # batch 2's n-grams not in batch 1, not in the anchor ((1,2) is already a stage-1 key)
    assert new == sorted({(2, 10), (10, 99), (1, 2, 10), (2, 10, 99), (11, 2), (2, 12), (12, 99), (11, 2, 12),
                          (2, 12, 99)}, key=lambda k: (len(k), k))
    assert b["record"]["stage2_new_keys"] == 9 and b["record"]["stage2"]["keys"]["all"] == 22
    assert b["record"]["stage2"]["by_batch"]["batch2"]["keys_per_fact"]["min"] == 5       # E: (1,2) + 4; F: 5
    assert d1.sha256() != d2.sha256() and G2.Dictionary(d1.keys).sha256() == d1.sha256()
    assert not G2.Dictionary(d1.keys[1:]).is_prefix_of(d2)
    with pytest.raises(GR.ImplementationFail, match="twice"):
        G2.Dictionary([(1, 2), (1, 2)])
    with pytest.raises(GR.ImplementationFail, match="not a bigram or trigram"):
        G2.Dictionary([(1,)])
    with pytest.raises(GR.ImplementationFail, match="not a bigram or trigram"):
        G2.Dictionary([(1, G2.BASE)])
    assert G2.code_of((3, 5)) == 3 * G2.BASE + 5 and G2.code_of((1, 2, 3)) == (G2.BASE + 2) * G2.BASE + 3
    assert VOCAB < G2.BASE and G2.BASE ** 3 < 2 ** 63


def _reference(ids, mask, d, start):
    """A1 in plain Python: per row and position t >= start, the rows of the dictionary keys among the bigram and the
    trigram ending at t (all their tokens real)."""
    out = []
    for r, m in zip(ids.tolist(), mask.tolist()):
        row = []
        for t in range(start, len(r)):
            hit = []
            for n in G2.NGRAMS:
                if t - n + 1 >= 0 and all(m[t - n + 1:t + 1]):
                    k = tuple(r[t - n + 1:t + 1])
                    if k in d.row:
                        hit.append((n, d.row[k]))
            row.append(hit)
        out.append(row)
    return out


def test_lookup_equals_the_python_reference():
    g = torch.Generator().manual_seed(3)
    rows = [torch.randint(0, 6, (int(n),), generator=g).tolist() for n in (17, 9, 2, 1, 13)]
    keys = sorted({k for r in rows[:3] for k in G2.ngrams(r)} | {(EOT, 1), (0, EOT, 0)}, key=lambda k: (len(k), k))
    d = G2.Dictionary(keys[::2])                                    # half of them are keys
    tensors = d.tensors("cpu")
    for left in (False, True):
        ids, mask = batch(rows, pad=EOT, left=left)
        for start in (0, 1, 2, 5):
            got = G2.lookup(ids, mask, tensors, start)
            want = _reference(ids, mask, d, start)
            assert [n for n, _, _ in got] == [2, 3]
            for n, r, v in got:
                assert tuple(r.shape) == tuple(v.shape) == (len(rows), ids.shape[1] - start)
                for b in range(len(rows)):
                    for t in range(ids.shape[1] - start):
                        w = [x for x in want[b][t] if x[0] == n]
                        assert bool(v[b, t]) == bool(w) and (not w or int(r[b, t]) == w[0][1])
                        assert bool(v[b, t]) or int(r[b, t]) == 0
    # padding never makes a key: (EOT, 1) is a key, but a padded EOT before a real 1 is not real
    ids, mask = batch([[1, 2], [7, 7, 7, 7]], pad=EOT, left=True)
    d2 = G2.Dictionary([(EOT, 1), (EOT, EOT, 1)])
    assert not any(bool(v.any()) for _, _, v in G2.lookup(ids, mask, d2.tensors("cpu"), 0))
    ids, mask = batch([[EOT, 1]])
    assert [int(v.sum()) for _, _, v in G2.lookup(ids, mask, d2.tensors("cpu"), 0)] == [1, 0]
    with pytest.raises(GR.ImplementationFail, match="token id outside"):
        G2.lookup(torch.tensor([[G2.BASE, 1]]), torch.ones((1, 2), dtype=torch.long), tensors, 0)


def test_layer_out_of_range_and_empty_dictionary(base):
    d = G2.Dictionary([(1, 2)])
    with pytest.raises(G.LayerOutOfRange):
        G2.Grow2Model(base, (0, 28), d)
    with pytest.raises(GR.ImplementationFail, match="empty dictionary"):
        G2.Grow2Model(base, (0,), G2.Dictionary([]))
    g = G2.Grow2Model(base, tuple(range(28)), d)                    # "all": every decoder layer
    try:
        assert g.layers == tuple(range(28)) and g.rows == 1 and tuple(g.table(27).shape) == (1, 32)
        ids, mask = batch([[1, 2, 3]])
        with pytest.raises(GR.ImplementationFail, match="outside Grow2Model.forward"):
            logits(base, ids, mask)
    finally:
        g.close()
    logits(base, ids, mask)                                         # closed: N alone again


# ------------------------------------------------------------------------------------------------ A4

@pytest.mark.parametrize("layers", [L4, tuple(range(28))])
def test_a4_a_n_unchanged_by_training(contract, base, layers):
    sha0 = T.state_sha256(base)
    vers0 = [(n, p._version) for n, p in base.named_parameters()]
    seqs, _, b = _data()
    g = G2.Grow2Model(base, layers, b[1])
    try:
        res = _train(g, seqs, contract)
        assert res["steps_run"] == 3 and all(v > 0 for v in res["rows_updated"].values())
        st = G2.table_stats(g, res["rows_updated"])
        assert all(st[str(x)]["nonzero_rows"] == res["rows_updated"][str(x)] for x in g.layers)
        assert not any(p.requires_grad for p in base.parameters()) and T.trainable_parameters(g) == []
        assert [(n, p._version) for n, p in base.named_parameters()] == vers0
        res["optimizer"].free()
    finally:
        g.close()
    assert T.state_sha256(base) == sha0


def test_a4_b_zero_tables_give_n_bit_for_bit(base):
    seqs, _, b = _data()
    rows = seqs["batch1"][:3] + [[7, 8, 9]]
    for left in (False, True):
        ids, mask = batch(rows, left=left)
        ref = logits(base, ids, mask)
        for layers in (L4, tuple(range(28))):
            g = G2.Grow2Model(base, layers, b[1])
            try:
                assert torch.equal(logits(g, ids, mask), ref)
                g.trace = []
                assert torch.equal(logits(g, ids, mask), ref)
                assert len(g.trace) == len(layers) and all(not bool(t["inj"].any()) for t in g.trace)
                assert sum(int(v.sum()) for _, v in g.trace[0]["rows"].values()) > 0       # keys hit, rows zero
            finally:
                g.close()


def _keys_hit(d, ids, mask):
    return sum(int(v.sum()) for _, _, v in G2.lookup(ids, mask, d.tensors("cpu"), 0))


@pytest.mark.parametrize("layers", [L4, tuple(range(28))])
def test_a4_c_input_without_a_key_gives_n_bit_for_bit(contract, base, layers):
    """After training: an input none of whose bigrams / trigrams is a dictionary key gives N's logits bit for bit --
    alone, and as a row of a batch whose other rows have keys; the training input does not. N's logits are taken
    with the Grow2Model closed (N unchanged by training: A4 a)."""
    seqs, _, b = _data()
    g = G2.Grow2Model(base, layers, b[1])
    try:
        res = _train(g, seqs, contract, steps=4)
        res["optimizer"].free()
        free = _seqs(3, 1000, 2000, 100)                           # other tokens: no key
        # a sentence made of the dictionary's own tokens in another order, without any key
        toks = [t for k in b[1].keys[:40] for t in k]
        mixed = [t for t in reversed(toks) if True][:10]
        while _keys_hit(b[1], *batch([mixed])) > 0:
            mixed = mixed[1:]
        assert len(mixed) >= 4
        ids, mask = batch(free + [mixed])
        assert _keys_hit(b[1], ids, mask) == 0
        tids, tmask = batch(seqs["batch1"][:4])
        assert _keys_hit(b[1], tids, tmask) > 0
        both_ids, both_mask = batch(seqs["batch1"][:2] + free[:2])
        got_u, got_t, got_b = logits(g, ids, mask), logits(g, tids, tmask), logits(g, both_ids, both_mask)
        lids, lmask = batch(free + [mixed], left=True)
        got_l = logits(g, lids, lmask)
    finally:
        g.close()
    assert torch.equal(got_u, logits(base, ids, mask)) and torch.equal(got_l, logits(base, lids, lmask))
    assert not torch.equal(got_t, logits(base, tids, tmask))
    ref_b = logits(base, both_ids, both_mask)
    assert torch.equal(got_b[2:], ref_b[2:]) and not torch.equal(got_b[:2], ref_b[:2])


def test_a4_c_no_key_leaves_the_layer_input_untouched(base):
    """A call without any key: every injection layer gets the very tensor the layer below produced."""
    d = G2.Dictionary([(1, 2), (1, 2, 3)])
    g = G2.Grow2Model(base, L4, d)
    seen = {}
    hooks = [base.model.layers[x].register_forward_pre_hook(
        (lambda x_: lambda mod, args, kwargs: seen.__setitem__(x_, args[0] if args else kwargs["hidden_states"]))(x),
        with_kwargs=True) for x in (7,)]
    hooks += [base.model.layers[6].register_forward_hook(
        lambda mod, args, out: seen.__setitem__("below", out[0] if isinstance(out, tuple) else out))]
    try:
        fill(g)
        logits(g, *batch([[5, 6, 7, 8]]))
        assert seen[7] is seen["below"]
        logits(g, *batch([[1, 2, 3, 8]]))
        assert seen[7] is not seen["below"]
    finally:
        for h in hooks:
            h.remove()
        g.close()


def test_a4_d_generation_with_the_cache_injects_as_the_whole_forward(base):
    ev = SimpleNamespace(stop_ids=(), endoftext_id=EOT, max_new_tokens=6)
    contexts = [[5, 17, 300, 17, 300, 9, 11], [7, 8, 9], [42, 43, 44, 45]]
    d0 = G2.Dictionary(sorted({k for c in contexts for k in G2.ngrams(c)}, key=lambda k: (len(k), k)))
    g = G2.Grow2Model(base, L4, d0)
    try:
        fill(g)
        gen0 = E.greedy_generate(g, contexts, ev, "cpu", batch_size=3)
        t0 = {x: g.table(x).clone() for x in g.layers}
    finally:
        g.close()
    # the dictionary extended by the n-grams of what was generated: the generated positions have keys too
    more = sorted({k for c, x in zip(contexts, gen0) for k in G2.ngrams(c + x)} - set(d0.keys),
                  key=lambda k: (len(k), k))
    d1 = G2.Dictionary(d0.keys + more)
    g = G2.Grow2Model(base, L4, d1)
    try:
        fill(g, seed=2)
        with torch.no_grad():
            for x in g.layers:
                g.table(x)[:len(d0)].copy_(t0[x])
        g.trace = []
        calls0 = g.calls
        gen = E.greedy_generate(g, contexts, ev, "cpu", batch_size=3)
        assert g.calls - calls0 == 6 and all(len(x) == 6 for x in gen)
        assert [x[0] for x in gen] == [x[0] for x in gen0]          # the first call sees the contexts only
        kv = g.trace
        fed = [c + x[:5] for c, x in zip(contexts, gen)]            # the last token is never fed back
        n = max(len(c) for c in contexts)
        ids = torch.full((3, n + 5), EOT, dtype=torch.long)
        mask = torch.zeros((3, n + 5), dtype=torch.long)
        for i, (c, f) in enumerate(zip(contexts, fed)):
            ids[i, n - len(c):] = torch.tensor(f)
            mask[i, n - len(c):] = 1
        g.trace = []
        logits(g, ids, mask)
        whole = {t["layer"]: t for t in g.trace}
        want = _reference(ids, mask, d1, 0)
        for x in g.layers:
            parts = [t for t in kv if t["layer"] == x]
            assert [t["start"] for t in parts] == [0] + list(range(n, n + 5))
            inj = torch.cat([t["inj"] for t in parts], dim=1)
            assert torch.equal(inj, whole[x]["inj"])
            assert bool(inj[:, n:].any()) and bool(inj[:, :n].any())     # keys in the cached steps, too
            for nn_ in G2.NGRAMS:
                rk = torch.cat([t["rows"][nn_][0] for t in parts], dim=1)
                vk = torch.cat([t["rows"][nn_][1] for t in parts], dim=1)
                rw, vw = whole[x]["rows"][nn_]
                assert torch.equal(vk, vw) and torch.equal(rk, rw)
                for b_ in range(3):
                    for t_ in range(n + 5):
                        w = [r for m_, r in want[b_][t_] if m_ == nn_]
                        assert bool(vw[b_, t_]) == bool(w) and (not w or int(rw[b_, t_]) == w[0])
            # the injection is the sum of the rows of the keys ending at the position (A1)
            tab = g.table(x)
            for b_ in range(3):
                for t_ in range(n + 5):
                    s = torch.zeros(32)
                    for _, r in want[b_][t_]:
                        s = s + tab[r]
                    assert torch.equal(whole[x]["inj"][b_, t_], s)
    finally:
        g.close()


def test_a4_d_a_cache_without_its_history_is_refused(base):
    g = G2.Grow2Model(base, (0,), G2.Dictionary([(1, 2)]))
    try:
        ids, mask = batch([[1, 2, 3]])
        with torch.no_grad():
            cache = g(input_ids=ids, attention_mask=mask, use_cache=True).past_key_values
            assert getattr(cache, G2.HIST_ATTR)[0].tolist() == [[1, 2, 3]]
            delattr(cache, G2.HIST_ATTR)
            with pytest.raises(GR.ImplementationFail, match="without its GROW token history"):
                g(input_ids=ids[:, :1], attention_mask=torch.ones((1, 4), dtype=torch.long), past_key_values=cache,
                  use_cache=True)
    finally:
        g.close()


def test_a4_f_the_stage2_extension_keeps_batch1_rows(contract, base, tmp_path):
    seqs, _, b = _data()
    d1, d2 = b[1], b[2]
    assert len(d2) > len(d1) > 0 and d1.is_prefix_of(d2)
    ids1, mask1 = batch(seqs["batch1"][:4])
    ids2, mask2 = batch(seqs["batch2"][:4] + seqs["batch1"][4:6])
    g = G2.Grow2Model(base, L4, d1)
    try:
        res = _train(g, seqs, contract, steps=4)
        res["optimizer"].free()
        rec = G2.save_tables(g, "GROW2-s1-101", 4, tmp_path)
        trained = {x: g.table(x).clone() for x in g.layers}
        want1, want2 = logits(g, ids1, mask1), logits(g, ids2, mask2)
        assert rec["keys"] == len(d1) and rec["dictionary_sha256"] == d1.sha256()
        assert rec["tables_sha256"] == G2.tables_sha256(G2.model_tables(g))
        assert Path(rec["path"]).name == G.file_name("GROW2-s1-101", 4)
        with pytest.raises(GR.ImplementationFail, match="not overwritten"):
            G2.save_tables(g, "GROW2-s1-101", 4, tmp_path)
    finally:
        g.close()
    g = G2.Grow2Model(base, L4, d2)
    try:
        got = G2.load_tables(g, rec["path"])
        assert got == {"tables_sha256": rec["tables_sha256"], "dictionary_sha256": d1.sha256(), "rows": len(d1),
                       "model_rows": len(d2), "prefix_rows_equal": True}
        for x in g.layers:
            assert torch.equal(g.table(x)[:len(d1)], trained[x]) and not bool(g.table(x)[len(d1):].any())
            assert [d2.row[k] for k in d1.keys] == list(range(len(d1)))          # the same keys in the same rows
        # the extended model is the stage-1 model bit for bit, also on batch 2's sentences (their new keys: zero rows)
        assert torch.equal(logits(g, ids1, mask1), want1) and torch.equal(logits(g, ids2, mask2), want2)
        assert _keys_hit(d2, ids2, mask2) > _keys_hit(d1, ids2, mask2)
        with pytest.raises(GR.ImplementationFail, match="not zero before the load"):
            G2.load_tables(g, rec["path"])
        # stage 2 trains the new rows and may go on training batch 1's rows
        res2 = _train(g, seqs, contract, steps=3, number=2)
        res2["optimizer"].free()
        assert all(bool(g.table(x)[len(d1):].any()) for x in g.layers)
        assert any(not torch.equal(g.table(x)[:len(d1)], trained[x]) for x in g.layers)
    finally:
        g.close()
    # a file is refused by a model of other layers, and by a model whose dictionary does not extend the file's
    for layers, d in (((0, 7), d2), (L4, G2.Dictionary(d2.keys[1:]))):
        g = G2.Grow2Model(base, layers, d)
        try:
            with pytest.raises(GR.ImplementationFail, match="not a GROW2 table file of layers|is not a prefix"):
                G2.load_tables(g, rec["path"])
        finally:
            g.close()
    assert G2.file_sha256(rec["path"]) == G.file_sha256(rec["path"]) and rec["bytes"] == Path(
        rec["path"]).stat().st_size
    assert G2.table_bytes(4, 32, len(d1)) == 4 * len(d1) * 32 * 4


# ------------------------------------------------------------------------------------------------ A4 e (the paths)

@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    if not INPUTS:
        pytest.skip("SB12_INPUTS not set")
    a = SimpleNamespace(smoke=True, sim_clock=None, work=str(tmp_path_factory.mktemp("work")), inputs=INPUTS)
    st = GR2.setup(a, RUN.OWNER_REL, "SB12-test", HERE / "no_results", tmp_path_factory.mktemp("out"),
                   tmp_path_factory.mktemp("sim"), ("x.json",), "%s")
    load_base, *_ = GR.base_loader(st)
    ctx = GR2.make_context(st, None, None, load_base, None, None, None, None)
    return st, ctx, load_base()


def _paths(model, st, ctx, contract):
    """The results of every evaluation and generation path on `model` (A4 e)."""
    ev = E.evaluate_model(model, st["tok"], st["rows"], st["fz"].v1b.templates, st["ev"], st["mode"], "cpu",
                          parts=P.EVAL_PARTS)
    spec = G2.grow2_spec(contract, 1, 101, 1e-2, run="t")
    chk = GR.TR.acquisition_check(ctx, spec, {"check_kind": T.COARSE, "model": model, "step": 6})
    d2 = GR.EV.score_method(model, st["tok"], ctx.d2_items, GR.R6.D2PRIME, st["ev"], ctx.dp, "cpu")
    gen = {p: GR.EV.generate(model, st["gen"][p]["contexts"][:3], st["ev"], "cpu", 8, 3) for p in ("gsm8k", "ifeval")}
    return {"evaluation": P.unit_rows(ev), "check": {k: chk[k] for k in ("acq1", "acq2", "scores")},
            "d2prime": [(r["correct"], r["letter_mass"]) for r in d2], "gen": gen}


@needs_inputs
def test_a4_e_every_path_carries_the_injection(smoke, contract):
    """The training sentences' dictionary has no key in the smoke's evaluation texts, so the paths are tested with a
    dictionary of the paths' own inputs: recorded from the calls of one pass with zero tables."""
    st, ctx, n = smoke
    ref = _paths(n, st, ctx, contract)
    g = G2.Grow2Model(n, L4, st["dict"][1])
    seen = set()
    try:
        inner = g.forward

        def recording(input_ids, attention_mask=None, **kw):
            m = attention_mask[:, -input_ids.shape[1]:] if attention_mask is not None else torch.ones_like(input_ids)
            for r, mm in zip(input_ids.tolist(), m.tolist()):
                real = [t for t, k in zip(r, mm) if k]
                if len(real) == len(r) or not any(mm[:1]):          # contiguous real tokens (right- or left-padded)
                    seen.update(G2.ngrams(real))
            return inner(input_ids, attention_mask=attention_mask, **kw)
        g.forward = recording
        c0 = g.calls
        assert _paths(g, st, ctx, contract) == ref                  # zero tables: N's results
        assert g.calls > c0 and len(seen) > 100
    finally:
        g.close()
    g = G2.Grow2Model(n, L4, G2.Dictionary(sorted(seen, key=lambda k: (len(k), k))))
    try:
        assert _paths(g, st, ctx, contract) == ref                  # zero tables, keys everywhere: N's results
        fill(g, scale=3.0)
        got = _paths(g, st, ctx, contract)
        for k in ref:
            assert got[k] != ref[k], k                              # the injection reaches every path
    finally:
        g.close()


@needs_inputs
def test_run_refuses_when_a_fact_keeps_no_key(smoke):
    """Part G: with the message's rule (4 facts) the smoke's synthetic sentences leave facts without a key: the run
    stops and reports the count (the smoke itself counts 6 facts, grow2_run.SMOKE_COMMON_FACTS; the A100 run 4)."""
    st, _, _ = smoke
    assert st["dict_record"]["common_facts"] == GR2.SMOKE_COMMON_FACTS == 6 and "smoke_note" in st["dict_record"]
    assert st["dict_record"]["stage1"]["zero_key_facts"] == [] == st["dict_record"]["stage2"]["zero_key_facts"]
    real = dict(st, smoke=False)
    with pytest.raises(SystemExit, match=r"REFUSED: after the exclusions stage1: \d+ facts .* have no dictionary key"):
        GR2.add_dictionary(real)
    assert "dict" not in real or real["dict"] is st["dict"]         # nothing was built for the refused run


# ------------------------------------------------------------------------------------------------ A3's records

def test_a3_table_and_residual_norms(base):
    d = G2.Dictionary([(1, 2), (2, 3), (1, 2, 3), (8, 9)])
    g = G2.Grow2Model(base, (0, 7), d)
    try:
        with torch.no_grad():
            g.table(7)[0, 0] = 3.0
            g.table(7)[0, 1] = 4.0                                   # row 0: L2 5
            g.table(7)[2, 0] = 1.0                                   # row 2: L2 1
        seqs = [[1, 2, 3, 4], [5, 6]]
        st = G2.stats(g, {"0": 0, "7": 2}, seqs, {"x": [[1, 2, 3], [9, 9]], "y": [[7]]}, EOT, "cpu")
        t7, t0 = st["tables"]["7"], st["tables"]["0"]
        assert (t7["rows"], t7["rows_updated"], t7["nonzero_rows"]) == (4, 2, 2)
        assert t7["mean_l2_nonzero_rows"] == pytest.approx(3.0) and t7["mean_l2_all_rows"] == pytest.approx(1.5)
        assert t7["max_l2"] == pytest.approx(5.0)
        assert (t0["nonzero_rows"], t0["mean_l2_nonzero_rows"], t0["ratio_nonzero_rows"]) == (0, 0.0, 0.0)
        assert t7["residual_positions"] == t0["residual_positions"] == 6          # the real positions
        assert t7["ratio_nonzero_rows"] == pytest.approx(3.0 / t7["residual_mean_l2"])
        assert t7["ratio_all_rows"] == pytest.approx(1.5 / t7["residual_mean_l2"])
        # layer 0's input is the embedding (nothing injected below it): its mean L2 by hand
        ids, mask = batch(seqs)
        with torch.no_grad():
            emb = base.get_input_embeddings()(ids).norm(dim=-1)[mask.bool()].double().mean()
        assert t0["residual_mean_l2"] == pytest.approx(float(emb), rel=1e-6)
        # trigger: positions with a key / all positions. x: [1,2,3] -> (1,2) at 1; (2,3) and (1,2,3) at 2 -> 2 of 5
        assert st["trigger"]["x"] == {"sequences": 2, "positions": 5, "hits": 2, "rate": 0.4, "bigram_hits": 2,
                                      "trigram_hits": 1}
        assert st["trigger"]["y"]["hits"] == 0 and st["trigger"]["y"]["rate"] == 0.0
        assert st["dictionary"] == {"keys": 4, "bigrams": 3, "trigrams": 1, "sha256": d.sha256()}
        assert g.norms is None
        row = AN.a3_row(st)
        assert row["layers"] == 2 and row["rows"] == 4 and row["nonzero_rows"] == [0, 2]
        assert row["rows_updated"] == [0, 2] and row["trigger"]["x"]["rate"] == 0.4
    finally:
        g.close()


# ------------------------------------------------------------------------------------------------ no TEST

def test_sources_name_no_test():
    hits = []
    for p in CODE:
        text = p.read_text(encoding="utf-8")
        for i, ln in enumerate(text.splitlines(), 1):
            hits += [(p.name, i, pat) for pat in FORBIDDEN if re.search(pat, ln)]
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (p.name, m.group(0))
        assert text.startswith('"""%s' % SD.SANDBOX_LABEL), p.name
    assert hits == [] and len(CODE) >= 9


def test_guard_refuses_test_files_also_with_the_rag_record_allowed():
    GR.allow_rag_record()
    assert GR.RAG_RECORD in SD.RESULTS_ALLOWED
    for name in SD.TEST_GUARD_NAMES:
        assert SD.is_test_path(SD.E2B_RESULTS / name)
        p = SD.E2B_RESULTS / name
        if p.exists():
            with pytest.raises(PermissionError, match="SB4 TEST guard"):
                open(p, "rb").close()
    for name in FE.TEST_FILES:
        assert SD.is_test_path(Path("/x") / name)
    assert SD.is_test_path(SD.E2B_RESULTS / "runs" / "F-rep4-404.json")
    for p in (SD.E2B_RESULTS / GR.RAG_RECORD, SD.E2B_RESULTS / "n_dev_record.json",
              SD.E2B_RESULTS / "runs" / "F-stage1-101.json"):
        assert not SD.is_test_path(p)
        open(p, "rb").close()


# ------------------------------------------------------------------------------------------------ the selection (B)

def _u(name, outcome, reach=None, d1=None, last=None, status="DONE"):
    """A unit entry as run_sb12 writes it (d1: the designed D1-diff the rule reads; None: no evaluation)."""
    top = last if last is not None else (reach or 240)
    checks = [{"step": s, "acq1": "3/10"} for s in range(12, top + 1, 12)]
    u = {"name": name, "status": status, "outcome": outcome, "reach_step": reach, "checks": checks,
         "parts_done": ["train"] if outcome else []}
    if d1 is not None:
        u["evaluation"] = {"summary": {"damage": {"D1-diff": {"dnll": d1}}}}
        u["d1_diff_designed"] = d1
    return u


def _all(**over):
    """Seven entries: NEVER unless given (name=(outcome, reach, d1[, status]))."""
    out = []
    for n in RUN.UNITS:
        if n in over:
            if over[n] is None:
                continue                                            # no entry at all
            o = over[n]
            out.append(_u(n, o[0], o[1], o[2], status=o[3] if len(o) > 3 else "DONE"))
        else:
            out.append(_u(n, AN.NEVER, None, 0.0))
    return out


R = AN.SCAN_REACHED


def test_selection_fewest_steps_and_ties():
    s = AN.select(_all(H1=(R, 24, 0.01), H2=(R, 12, 0.01), H4=(R, 12, 0.01), H6=(R, 36, 0.0)))
    assert (s["word"], s["selected"], s["not_run"]) == (AN.SELECTED, "H2", [])       # 12 = 12: the lower number
    assert s["config"] == {"name": "H2", "number": 2, "layers": "all", "lr": 3e-3, "reach": 12, "d1_diff": 0.01}
    s = AN.select(_all(H1=(R, 36, 0.01), H5=(R, 12, 0.01), H7=(R, 12, 0.01)))
    assert s["selected"] == "H5" and s["config"]["layers"] == [0, 7, 14, 21]
    s = AN.select(_all(H7=(R, 240, 0.0555)))                         # reached at the last step, D1 at the limit
    assert (s["word"], s["selected"]) == (AN.SELECTED, "H7")


def test_selection_d1_limit_and_never():
    s = AN.select(_all(H1=(R, 24, 0.0555), H2=(R, 12, 0.05551), H3=(R, 12, 0.2)))
    assert (s["word"], s["selected"]) == (AN.SELECTED, "H1")         # equal to the limit qualifies
    rows = {r["name"]: r for r in s["rows"]}
    assert rows["H2"]["qualified"] is False and rows["H3"]["qualified"] is False and rows["H4"]["qualified"] is False
    assert all(r["decided"] for r in s["rows"])


def test_selection_no_config():
    s = AN.select(_all(H2=(R, 12, 0.2), H4=(R, 24, 0.06)))
    assert (s["word"], s["selected"], s["config"], s["not_run"]) == (AN.NO_CONFIG, None, None, [])
    assert AN.select(_all())["word"] == AN.NO_CONFIG                 # all seven NEVER


def test_selection_with_configurations_without_a_result():
    # H6, H7 not run (time rule), a qualified one among the completed: selected there, the others recorded
    s = AN.select(_all(H4=(R, 24, 0.01), H6=(None, None, None, "CUT"), H7=(None, None, None, "NOT_RUN")))
    assert (s["word"], s["selected"], s["not_run"]) == (AN.SELECTED, "H4", ["H6", "H7"])
    assert "H6" in s["why"] and "H7" in s["why"]
    # none qualified among the completed and one without a result: INCOMPLETE (not NO_CONFIG)
    s = AN.select(_all(H2=(R, 12, 0.2), H7=(None, None, None, "NOT_RUN")))
    assert (s["word"], s["selected"], s["not_run"]) == (AN.INCOMPLETE, None, ["H7"])
    # reached, but its full evaluation was cut (no D1-diff): no result
    s = AN.select(_all(H3=(R, 12, None, "CUT")))
    assert (s["word"], s["not_run"]) == (AN.INCOMPLETE, ["H3"])
    s = AN.select(_all(H3=(R, 12, None, "CUT"), H5=(R, 36, 0.0)))
    assert (s["word"], s["selected"], s["not_run"]) == (AN.SELECTED, "H5", ["H3"])
    # an entry missing altogether counts as no result
    s = AN.select(_all(H1=None))
    assert (s["word"], s["not_run"]) == (AN.INCOMPLETE, ["H1"])
    # for_sb13 carries the selection and the configurations that did not run
    res = {"units": _all(H4=(R, 24, 0.01), H7=(None, None, None, "NOT_RUN")), "code_commit": "c", "smoke": None,
           "dictionary": {"stage1": {"dictionary_sha256": "a"}, "stage2": {"dictionary_sha256": "b"}}}
    f = AN.for_sb13(res, AN.analyze(res))
    assert f["selection"]["selected"] == "H4" and f["selection"]["not_run"] == ["H7"]
    assert f["dictionary_sha256"] == {"stage1": "a", "stage2": "b"}
    assert AN.headline(AN.analyze(res)["selection"])


def test_scan_schedule():
    sch = RUN.scan_schedule()
    assert [q for q in range(1, 260) if sch.kind(q)] == list(range(12, 241, 12))
    sch.record(12, T.FINE, F(3, 10))
    sch.record(24, T.FINE, F(4, 5))
    assert (sch.outcome, sch.s_star, sch.stopped) == (AN.SCAN_REACHED, 24, True)
    sch = RUN.scan_schedule()
    for q in range(12, 241, 12):
        sch.record(q, T.FINE, F(79, 100))
    sch.after_step(239)
    assert not sch.stopped
    sch.after_step(240)
    assert (sch.outcome, sch.s_star) == (AN.NEVER, None)
    with pytest.raises(GR.ImplementationFail):
        RUN.scan_schedule().record(6, T.FINE, F(1, 2))


def test_smoke_designs_select_h4():
    units = []
    for n in RUN.UNITS:
        r = RUN.SMOKE_REACH[n]
        units.append(_u(n, R if r else AN.NEVER, r, RUN.SMOKE_D1[n]))
    s = AN.select(units)
    assert (s["word"], s["selected"]) == (AN.SELECTED, "H4")         # H2 reaches at 12 too, but its D1 is over
    assert {r["name"]: r["qualified"] for r in s["rows"]} == {"H1": True, "H2": False, "H3": False, "H4": True,
                                                              "H5": True, "H6": True, "H7": True}


# ------------------------------------------------------------------------------------------------ the estimate

RUNS = ("sb12", "sb13", "sb14")


def test_first_estimates_cover_every_kind():
    kinds = {k for run in RUNS for name in EST.SIM_COSTS[run]
             for ops in EST.sim_ops(run, name).values() for k, *_ in ops}
    assert kinds <= set(EST.FIRST_ESTIMATE) and {"check_scan", "save_tables", "load_tables", "grow_stats",
                                                  "state_sha_n", "hash_file"} <= kinds


@pytest.mark.parametrize("run", RUNS)
def test_sim_designs_meet_their_outcomes(run):
    for name in EST.SIM_COSTS[run]:
        res, _ = EST.simulate(EST.sim_ops(run, name), run)
        assert {r["model"]: r["status"] for r in res} == EST.SIM_EXPECT[run][name]
        assert list(EST.SIM_EXPECT[run][name].values())[-1] == {"hard": "CUT", "soft": "NOT_RUN"}[name]


def test_estimate_cases():
    m, _ = EST.measured()
    for run in RUNS:
        res, _ = EST.simulate(EST.run_ops(run, "EXPECTED", m), run)
        assert all(r["status"] == "DONE" for r in res), run
    for run in RUNS:                                                  # every unit finishes in every case
        for case in ("SLOW", "LATEST"):
            res, _ = EST.simulate(EST.run_ops(run, case, m), run)
            assert all(r["status"] == "DONE" for r in res), (run, case)
    # SB13 (OWNER_MESSAGE_PATCH.md item 1): after the switch a check every 3 steps, as SB14's stage 2
    assert EST.FINE == {1: 3, 2: 3}
    fine = {case: [sum(1 for o in ops if o[0] == "check_fine") for ops in EST.run_ops("sb13", case, m).values()]
            for case in EST.CASES}
    assert fine == {"EXPECTED": [20, 20], "SLOW": [40, 40], "LATEST": [64, 64]}
    assert EST.table_bytes(28, 1) == 28 * EST.DICT_KEYS[1] * 2048 * 4
    assert EST.LAYERS == {n: len(G2.config_layers(G2.CONFIG[n], 28)) for n in RUN.UNITS}


# ------------------------------------------------------------------------------------------------ smoke outputs

def _load(p):
    if not p.exists():
        pytest.skip("%s not present" % p)
    text = p.read_text(encoding="utf-8")
    return text, json.loads(text)


def test_smoke_output_when_present():
    text, res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    assert text.split("\n", 1)[0] == AN.first_line(res["analysis"]["selection"])
    assert text.startswith('{"label": "SANDBOX：不是证据"')
    sel = res["for_sb13"]["selection"]
    assert (sel["word"], sel["selected"]) == (AN.SELECTED, "H4") and res["test_guard_refused"] == []
    by = {u["name"]: u for u in res["units"]}
    assert [by[n]["status"] for n in RUN.UNITS] == ["DONE"] * 7
    assert {n: by[n]["reach_step"] for n in RUN.UNITS} == RUN.SMOKE_REACH
    assert by["H3"]["outcome"] == AN.NEVER and by["H3"]["steps_run"] == 240
    assert all(by[n]["n_check"]["equal"] for n in RUN.UNITS)
    assert res["model_layers"] == 28
    assert set(by["H1"]["stats"]["tables"]) == {str(x) for x in range(28)}       # "all": every decoder layer
    assert set(by["H4"]["stats"]["tables"]) == {"0", "7", "14", "21"} and set(by["H6"]["stats"]["tables"]) == {"0"}
    for n in RUN.UNITS:
        for v in by[n]["stats"]["tables"].values():
            assert v["rows"] == res["dictionary"]["stage1"]["keys"]["all"] and v["residual_mean_l2"] > 0
            assert v["rows_updated"] == v["nonzero_rows"] > 0
    assert res["dictionary"]["common_facts"] == 6 and "smoke_note" in res["dictionary"]
    assert res["dictionary"]["stage1"]["zero_key_facts"] == []
    assert set(res["trigger"]) == {"stage1", "stage2"} and set(res["trigger"]["stage1"]) == {
        "d1_dev", "gsm8k_prompts", "ifeval_prompts"}
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith("SANDBOX：不是证据 · ")


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb12"][name]
    sel = res["for_sb13"]["selection"]
    assert sel["not_run"] == ["H7"] and sel["word"] in (AN.SELECTED, AN.INCOMPLETE)


def test_analysis_script_recomputes_the_smoke_outputs():
    for p in [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb12_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


ALLOWED_AFTER = ("metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md", "metrix/sandbox/sb12/results/",
                 "metrix/sandbox/sb13/results/", "metrix/sandbox/sb14/results/", "metrix/sandbox/sb8/")


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert 'git config user.name "leotree2020"' in text and 'git config user.email "useki303@gmail.com"' in text
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", "").replace("< /dev/null", ""), (
                bad, block[:80])
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for cmd in ("metrix/sandbox/sb12/run_sb12.py --inputs \"$INPUTS\" --work \"$WORK/sb12\"",
                "sb14_analysis.py --no-config metrix/sandbox/sb12/results/sb12_result.json",
                "metrix/sandbox/sb13/RUN_ON_A100.md", "metrix/sandbox/sb14/RUN_ON_A100.md",
                "git pull --no-rebase origin metrix-e2", "不得删除或移动", "git merge-base --is-ancestor",
                "git diff --name-only"):
        assert cmd in text, cmd
    for path in ALLOWED_AFTER:                                  # the content-based check names every allowed path
        assert path in text, path
    assert "git log -1" not in text                             # no check by the latest commit's position
    others = {n: (SANDBOX / n / "RUN_ON_A100.md").read_text(encoding="utf-8") for n in ("sb13", "sb14")
              if (SANDBOX / n / "RUN_ON_A100.md").exists()}
    for n, t in others.items():                                 # the run of each, on the same $WORK, after SB12's
        assert "metrix/sandbox/%s/run_%s.py --inputs \"$INPUTS\" --work \"$WORK/%s\"" % (n, n, n) in t
        assert "不得删除或移动" in t and "metrix/sandbox/sb12/RUN_ON_A100.md" in t
        assert "git merge-base --is-ancestor" in t and all(path in t for path in ALLOWED_AFTER)
