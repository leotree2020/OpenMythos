"""SANDBOX：不是证据

Tests of the GROW recipe and of SB9 (CPU only; no model weights: a randomly initialised Qwen3 of the real
architecture class with 28 layers and a small hidden size, or E2B's smoke model). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb9/test_sb9.py
SB9_INPUTS (SB3's non-TEST inputs, SB4's inputs and qwen_model/config.json, as the smokes') enables the tests of the
evaluation and generation paths on the smoke data (A5 e); without it they are skipped.

metrix/sandbox/sb9/OWNER_MESSAGE.md part F item 2 for the recipe and SB9:
- A5 (a) N's state_sha256 and every parameter of N unchanged by a GROW stage (train_stage_grow), no parameter of N
  requires a gradient; (b) zero tables: logits bit for bit N's (right and left padding); (c) after training, an input
  that hits no trained row gives N's logits bit for bit, an input that hits trained rows does not; (d) greedy
  generation with the key-value cache injects at every position exactly what one forward over the whole sequence
  injects (left padding, rows and values); (e) every path carries the injection: E2B's full DEV evaluation, the
  acquisition check, D2' (method 4) and the GSM8K / IFEval generation give N's results with zero tables and other
  results with non-zero tables, through GrowModel.forward (a layer called without it raises);
- the hash: the tensor form equals the written integer form, pinned values, position 0 and unigrams never addressed,
  padding does not change the addresses; a layer number beyond the model's stops (LayerOutOfRange);
- RowAdam equals torch.optim.SparseAdam step by step (duplicated rows, rows without gradient); rows updated = rows
  changed; the table files (save, load, never overwritten, refused when of other layers); the trigger rate;
- no TEST file: the sources of sb9 / sb10 / sb11 name none (SB4's static patterns), the guard refuses E2B's TEST files
  also after the RAG record is allowed, and lets the records the runs read through;
- every branch of the selection rule (SELECTED, a tie, D1 over the limit, NEVER, NO_CONFIG, INCOMPLETE) on
  artificial values; the time-rule replays of the estimate and the simulated-clock smokes' designed outcomes; the
  smoke outputs when present (first line, the analysis recomputed by the script); the RUN_ON_A100.md commands.
"""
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import grow_run as GR                           # noqa: E402  (installs SB4's TEST guard in this process)
import grow as G                                # noqa: E402
import run_sb9 as RUN                           # noqa: E402
import sb9_analysis as AN                       # noqa: E402
import sb9_estimate as EST                      # noqa: E402

torch = GR.torch
SD, T, E, P, M, DT, LM = GR.SD, GR.T, GR.E, GR.P, GR.M, GR.DT, GR.LM
CE, FE = GR.CE, GR.FE
F = Fraction
INPUTS = os.environ.get("SB9_INPUTS")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB9_INPUTS not set")
SD.install_test_guard()
SANDBOX = HERE.parent
CODE = [p for d in ("sb9", "sb10", "sb11") for p in sorted((SANDBOX / d).glob("*.py"))
        if not p.name.startswith("test_")]
# SB4's static patterns (metrix/sandbox/sb4/test_sb4.py FORBIDDEN), repeated here so that this file runs alone
FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")
MODE = M.smoke_mode(1000)
VOCAB = 151936                                  # the real vocabulary: E2B pads with endoftext 151643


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


def batch(rows, pad=0, left=False):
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


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb9"] == ("G1", "G2", "G3", "G4")
    assert [(c[0], c[1], c[2]) for c in G.CONFIGS] == [("G1", (0,), 1e-3), ("G2", (0,), 1e-2),
                                                       ("G3", (0, 7, 14, 21), 1e-3), ("G4", (0, 7, 14, 21), 1e-2)]
    s1 = G.grow_spec(contract, 1, 101, 1e-3)
    s2 = G.grow_spec(contract, 2, 101, 1e-2)
    assert (s1.weight_decay, s1.learning_rate, tuple(s1.parts), s1.steps, s1.target) == \
        (0.0, 1e-3, (("stage1", 8),), 160, "Acq1")
    assert (s2.weight_decay, s2.learning_rate, tuple(s2.parts), s2.steps, s2.target) == \
        (0.0, 1e-2, (("stage2", 8), ("replay", 4)), 200, "Acq2")
    assert G.ROWS == 1 << 18 and G.NGRAMS == (2, 3) and G.TABLE_DTYPE == torch.float32


# ------------------------------------------------------------------------------------------------ the hash (A1)

def test_hash_tensor_form_equals_the_integer_form():
    g = torch.Generator().manual_seed(3)
    ids = torch.randint(0, VOCAB, (3, 17), generator=g)
    for layer in (0, 7, 14, 21):
        for n in (2, 3):
            r = G.ngram_rows(ids, layer, n)
            for b in range(3):
                assert r[b].tolist() == [G.row_of(ids[b, t - n + 1:t + 1].tolist(), layer) for t in range(n - 1, 17)]
    assert int(ids.max()) < G.HASH_P and G.HASH_P * G.HASH_A + VOCAB < 2 ** 63


def test_hash_pinned_values():
    """The hash written in the code (A1) does not drift: values computed once and written here."""
    assert [G.row_of(t, x) for t, x in (((1, 2), 0), ((1, 2), 7), ((1, 2, 3), 0), ((151643, 9707), 21),
                                         ((2, 1), 0))] == PINNED
    assert len({G.row_of((5, 6), x) for x in (0, 7, 14, 21)}) == 4               # salted by the layer
    assert G.row_of((5, 6), 0) != G.row_of((0, 5, 6), 0)                         # and by n
    h = 20261211                                                                 # the docstring's formula, by hand
    for v in (7, 2, 1, 2):
        h = (h * 1103515245 + v + 1) % (2 ** 31 - 1)
    assert (h * 2013265921) % (2 ** 31 - 1) % 2 ** 18 == G.row_of((1, 2), 7) == 94674


PINNED = [90265, 94674, 100468, 144888, 104588]          # computed once (2026-12-11) and written here


def test_addresses_skip_position_0_and_padding():
    seq = [11, 22, 33, 44, 55]
    for left in (False, True):
        ids, mask = batch([seq, [7, 8]], pad=151643, left=left)
        got = G.addresses(ids, mask, 7)
        (n2, r2, v2), (n3, r3, v3) = got
        assert (n2, n3) == (2, 3)
        off = ids.shape[1] - len(seq) if left else 0
        assert v2[0].tolist() == [False] * off + [False, True, True, True, True]
        assert v3[0].tolist() == [False] * off + [False, False, True, True, True]
        assert [int(r2[0, off + t]) for t in range(1, 5)] == [G.row_of(seq[t - 1:t + 1], 7) for t in range(1, 5)]
        assert [int(r3[0, off + t]) for t in range(2, 5)] == [G.row_of(seq[t - 2:t + 1], 7) for t in range(2, 5)]
        off1 = ids.shape[1] - 2 if left else 0
        assert int(v2[1].sum()) == 1 and int(v3[1].sum()) == 0 and bool(v2[1, off1 + 1])


def test_layer_out_of_range(base):
    with pytest.raises(G.LayerOutOfRange):
        G.GrowModel(base, (0, 28))
    assert issubclass(G.LayerOutOfRange, GR.ImplementationFail)
    short = tiny(n_layers=20)
    with pytest.raises(G.LayerOutOfRange, match=r"\[21\]"):
        G.GrowModel(short, G.CONFIG["G3"]["layers"])
    g = G.GrowModel(base, G.CONFIG["G3"]["layers"])
    try:
        with pytest.raises(GR.ImplementationFail, match="already has a GrowModel"):
            G.GrowModel(base, (0,))
    finally:
        g.close()


def test_a_layer_called_outside_grow_forward_raises(base):
    g = G.GrowModel(base, (0,))
    try:
        ids, mask = batch([[1, 2, 3]])
        with pytest.raises(GR.ImplementationFail, match="outside GrowModel.forward"):
            logits(base, ids, mask)
    finally:
        g.close()
    logits(base, ids, mask)                     # closed: N alone again


# ------------------------------------------------------------------------------------------------ A5

def _seqs(n_rows, lo, hi, seed):
    g = torch.Generator().manual_seed(seed)
    return [torch.randint(lo, hi, (int(torch.randint(6, 12, (1,), generator=g)),), generator=g).tolist()
            for _ in range(n_rows)]


def _train(grow, contract, steps=3, lr=1e-2, number=1):
    seqs = {"batch1": _seqs(12, 1, 500, 5), "batch2": _seqs(12, 1, 500, 6)}
    spec = G.grow_spec(contract, number, 101, lr, run="t", steps=steps)
    return G.train_stage_grow(grow, seqs, spec, contract, MODE, "cpu", None, None, streams_n=12), seqs


def test_a5_a_n_unchanged_by_training(contract, base):
    sha0 = T.state_sha256(base)
    vers0 = [(n, p._version) for n, p in base.named_parameters()]
    g = G.GrowModel(base, (0, 7, 14, 21))
    try:
        res, _ = _train(g, contract)
        assert res["steps_run"] == 3 and all(v > 0 for v in res["rows_updated"].values())
        assert all(int(G.nonzero_rows(g.table(x)).sum()) == res["rows_updated"][str(x)] for x in g.layers)
        assert not any(p.requires_grad for p in base.parameters()) and T.trainable_parameters(g) == []
        assert [(n, p._version) for n, p in base.named_parameters()] == vers0
        res["optimizer"].free()
    finally:
        g.close()
    assert T.state_sha256(base) == sha0


def test_a5_b_zero_tables_give_n_bit_for_bit(base):
    rows = [[5, 17, 300, 17, 300, 9, 11], [7, 8, 9]]
    for left in (False, True):
        ids, mask = batch(rows, pad=151643, left=left)
        ref = logits(base, ids, mask)
        g = G.GrowModel(base, (0, 7, 14, 21))
        try:
            assert torch.equal(logits(g, ids, mask), ref)
            g.trace = []
            logits(g, ids, mask)
            assert len(g.trace) == 4 and all(not bool(t["inj"].any()) for t in g.trace)
        finally:
            g.close()


def _hits(g, ids, mask):
    nz = {x: G.nonzero_rows(g.table(x)) for x in g.layers}
    return sum(int((valid & nz[x][rows]).sum()) for x in g.layers for _, rows, valid in G.addresses(ids, mask, x))


def test_a5_c_untrained_input_gives_n_bit_for_bit(contract, base):
    """After training: an input whose addressed rows are all zero gives N's logits bit for bit; the training input
    (hitting trained rows) does not. N's logits are taken with the GrowModel closed (N unchanged by training: A5 a)."""
    g = G.GrowModel(base, (0, 7, 14, 21))
    try:
        res, seqs = _train(g, contract, steps=4)
        res["optimizer"].free()
        k, ids, mask = 0, None, None
        while ids is None or _hits(g, ids, mask) > 0:              # an input hitting no trained row
            k += 1
            ids, mask = batch(_seqs(3, 1000, 2000, 100 + k))
        tids, tmask = batch(seqs["batch1"][:4])
        assert k < 20 and _hits(g, tids, tmask) > 0
        got_u, got_t = logits(g, ids, mask), logits(g, tids, tmask)
    finally:
        g.close()
    assert torch.equal(got_u, logits(base, ids, mask))
    assert not torch.equal(got_t, logits(base, tids, tmask))


def test_a5_d_generation_with_the_cache_injects_as_the_whole_forward(base):
    g = G.GrowModel(base, (0, 7, 14, 21))
    try:
        fill(g)
        ev = SimpleNamespace(stop_ids=(), endoftext_id=151643, max_new_tokens=6)
        contexts = [[5, 17, 300, 17, 300, 9, 11], [7, 8, 9], [42, 43, 44, 45]]
        g.trace = []
        calls0 = g.calls
        gen = E.greedy_generate(g, contexts, ev, "cpu", batch_size=3)
        assert g.calls - calls0 == 6 and all(len(x) == 6 for x in gen)
        kv = g.trace
        fed = [c + x[:5] for c, x in zip(contexts, gen)]           # the last token is never fed back
        n = max(len(c) for c in contexts)
        ids = torch.full((3, n + 5), 151643, dtype=torch.long)
        mask = torch.zeros((3, n + 5), dtype=torch.long)
        for i, (c, f) in enumerate(zip(contexts, fed)):
            ids[i, n - len(c):] = torch.tensor(f)
            mask[i, n - len(c):] = 1
        g.trace = []
        logits(g, ids, mask)
        whole = {t["layer"]: t for t in g.trace}
        for x in g.layers:
            parts = [t for t in kv if t["layer"] == x]
            assert [t["start"] for t in parts] == [0] + list(range(n, n + 5))
            inj = torch.cat([t["inj"] for t in parts], dim=1)
            assert torch.equal(inj, whole[x]["inj"]) and bool(inj.any())
            for nn_ in G.NGRAMS:
                rk = torch.cat([t["rows"][nn_][0][:, -t["inj"].shape[1]:] for t in parts], dim=1)
                vk = torch.cat([t["rows"][nn_][1][:, -t["inj"].shape[1]:] for t in parts], dim=1)
                rw, vw = whole[x]["rows"][nn_]
                assert torch.equal(vk, vw) and torch.equal(rk[vk], rw[vw])
    finally:
        g.close()


def test_a5_d_a_cache_without_its_history_is_refused(base):
    g = G.GrowModel(base, (0,))
    try:
        ids, mask = batch([[1, 2, 3]])
        with torch.no_grad():
            cache = g(input_ids=ids, attention_mask=mask, use_cache=True).past_key_values
            assert getattr(cache, G.HIST_ATTR)[0].tolist() == [[1, 2, 3]]
            delattr(cache, G.HIST_ATTR)
            with pytest.raises(GR.ImplementationFail, match="without its GROW token history"):
                g(input_ids=ids[:, :1], attention_mask=torch.ones((1, 4), dtype=torch.long), past_key_values=cache,
                  use_cache=True)
    finally:
        g.close()


# ------------------------------------------------------------------------------------------------ A5 e (the paths)

@pytest.fixture(scope="module")
def smoke(tmp_path_factory):
    if not INPUTS:
        pytest.skip("SB9_INPUTS not set")
    a = SimpleNamespace(smoke=True, sim_clock=None, work=str(tmp_path_factory.mktemp("work")), inputs=INPUTS)
    st = GR.setup(a, RUN.OWNER_REL, "SB9-test", HERE / "no_results", tmp_path_factory.mktemp("out"),
                  tmp_path_factory.mktemp("sim"), ("x.json",), "%s")
    load_base, *_ = GR.base_loader(st)
    ctx = GR.make_context(st, None, None, load_base, None, None, None, None)
    return st, ctx, load_base()


def _paths(model, st, ctx, contract):
    """The results of every evaluation and generation path on `model` (A5 e)."""
    ev = E.evaluate_model(model, st["tok"], st["rows"], st["fz"].v1b.templates, st["ev"], st["mode"], "cpu",
                          parts=P.EVAL_PARTS)
    spec = G.grow_spec(contract, 1, 101, 1e-3, run="t")
    chk = GR.TR.acquisition_check(ctx, spec, {"check_kind": T.COARSE, "model": model, "step": 6})
    d2 = GR.EV.score_method(model, st["tok"], ctx.d2_items, GR.R6.D2PRIME, st["ev"], ctx.dp, "cpu")
    gen = {p: GR.EV.generate(model, st["gen"][p]["contexts"][:3], st["ev"], "cpu", 8, 3) for p in ("gsm8k", "ifeval")}
    return {"evaluation": P.unit_rows(ev), "check": {k: chk[k] for k in ("acq1", "acq2", "scores")},
            "d2prime": [(r["correct"], r["letter_mass"]) for r in d2], "gen": gen}


@needs_inputs
def test_a5_e_every_path_carries_the_injection(smoke, contract):
    st, ctx, n = smoke
    ref = _paths(n, st, ctx, contract)
    g = G.GrowModel(n, (0, 7, 14, 21))
    try:
        c0 = g.calls
        assert _paths(g, st, ctx, contract) == ref                   # zero tables: N's results
        assert g.calls > c0
        fill(g, scale=3.0)
        got = _paths(g, st, ctx, contract)
        for k in ref:
            assert got[k] != ref[k], k                               # the injection reaches every path
    finally:
        g.close()


# ------------------------------------------------------------------------------------------------ RowAdam (A4)

def test_rowadam_equals_sparseadam():
    R, H = 50, 6
    emb = torch.nn.Embedding(R, H, sparse=True)
    with torch.no_grad():
        emb.weight.copy_(torch.randn(R, H, generator=torch.Generator().manual_seed(0)))
    W = emb.weight.detach().clone()
    sparse = torch.optim.SparseAdam(emb.parameters(), lr=0.01, betas=(0.9, 0.999), eps=1e-8)
    holder = SimpleNamespace(layers=(0,), rows=R, table=lambda x: W)
    row = G.RowAdam(holder, 0.01, (0.9, 0.999), 1e-8)
    g = torch.Generator().manual_seed(1)
    for _ in range(12):
        first = torch.randperm(R, generator=g)[:10]
        idx = torch.cat([first, first[:5]])                         # 5 rows twice (a sum of two: order-free)
        grad = torch.randn(15, H, generator=g)
        sparse.zero_grad()
        (emb(idx) * grad).sum().backward()
        sparse.step()
        u, inv = torch.unique(idx, sorted=True, return_inverse=True)
        w = W.index_select(0, u).requires_grad_(True)
        (w.index_select(0, inv) * grad).sum().backward()
        row.step([(0, u, w)])
        assert torch.equal(W, emb.weight.detach())


def test_rowadam_counts_changed_rows_only():
    W = torch.zeros(10, 3)
    holder = SimpleNamespace(layers=(0,), rows=10, table=lambda x: W)
    opt = G.RowAdam(holder, 0.1, (0.9, 0.999), 1e-8)
    u = torch.tensor([1, 4, 7])
    w = W.index_select(0, u).requires_grad_(True)
    w.grad = torch.tensor([[1.0, 0, 0], [0, 0, 0], [0, -2.0, 0]])
    got = opt.step([(0, u, w)])
    assert got == {0: {"hit": 3, "changed": 2}} and opt.updated[0].nonzero().squeeze(1).tolist() == [1, 7]
    assert not bool(W[4].any()) and bool(W[1].any())
    opt.free()
    assert opt.state[0] == {"step": 1}


# ------------------------------------------------------------------------------------------------ files, A6

def test_table_files(base, tmp_path):
    g = G.GrowModel(base, (0, 7))
    try:
        fill(g, seed=4)
        rec = G.save_tables(g, "GROW-s1-101", 15, tmp_path)
        assert Path(rec["path"]).name == "GROW-s1-101-step015.pt" and rec["bytes"] == Path(rec["path"]).stat().st_size
        assert not list(tmp_path.glob("*.tmp"))
        with pytest.raises(GR.ImplementationFail, match="not overwritten"):
            G.save_tables(g, "GROW-s1-101", 15, tmp_path)
        sha = G.file_sha256(rec["path"])
        assert sha == hashlib.sha256(Path(rec["path"]).read_bytes()).hexdigest()
        want = [g.table(x).clone() for x in g.layers]
        with torch.no_grad():
            for x in g.layers:
                g.table(x).zero_()
        assert G.load_tables(g, rec["path"]) == rec["tables_sha256"] == G.tables_sha256(g)
        assert all(torch.equal(g.table(x), w) for x, w in zip(g.layers, want))
    finally:
        g.close()
    g1 = G.GrowModel(base, (0,))
    try:
        with pytest.raises(GR.ImplementationFail, match="not a table file of layers"):
            G.load_tables(g1, rec["path"])
    finally:
        g1.close()


def test_trigger_rate_counts_positions_hitting_trained_rows(base):
    g = G.GrowModel(base, (0, 7))
    try:
        windows = [{"ids": [10, 11, 12, 13]}, {"ids": [20, 21]}]
        with torch.no_grad():
            g.table(0)[G.row_of((11, 12), 0)] = 1.0                    # position 2 of window 1, layer 0
            g.table(7)[G.row_of((11, 12, 13), 7)] = 1.0                # position 3 of window 1, layer 7
            g.table(7)[G.row_of((20, 21), 7)] = 1.0                    # position 1 of window 2, layer 7
        tr = G.trigger_rate(g, windows, 151643, "cpu")
        assert (tr["positions"], tr["addressed_positions"]) == (6, 4)
        assert tr["per_layer"]["0"]["hits"] == 1 and tr["per_layer"]["7"]["hits"] == 2
        assert tr["any_layer"]["hits"] == 3 and tr["any_layer"]["rate"] == 3 / 6
        assert tr["any_layer"]["rate_addressed"] == 3 / 4
        st = G.stats(g, windows, 151643, "cpu", {"0": 1, "7": 2})
        assert st["tables"]["7"] == {"rows_updated": 2, "nonzero_rows": 2, "nonzero_fraction": 2 / G.ROWS,
                                     "rows": G.ROWS}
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
    assert hits == [] and len(CODE) >= 8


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
    rag = GR.read_rag()
    assert (rag["acq1"], rag["acq2"]) == (F(233, 240), F(77, 80))


def test_trace_check_allows_the_rag_record_only(tmp_path, capsys):
    import sb9_check_trace as CT9
    inputs = (tmp_path / "inputs").resolve()
    inputs.mkdir()

    def run(paths):
        trace = tmp_path / ("t%d.txt" % len(list(tmp_path.glob("t*.txt"))))
        trace.write_text("".join('1 openat(AT_FDCWD, "%s", O_RDONLY|O_CLOEXEC) = 3\n' % p for p in paths))
        code = CT9.main([str(trace), "--inputs", str(inputs)])
        return code, capsys.readouterr().out
    code, out = run([SD.E2B_RESULTS / GR.RAG_RECORD, SD.E2B_RESULTS / "runs" / "F-rep4-101.json"])
    assert code == 0 and out.rstrip().endswith("RESULT: PASS")
    code, out = run([SD.E2B_RESULTS / SD.TEST_GUARD_NAMES[0]])
    assert code == 1 and "RESULT: FAIL" in out


# ------------------------------------------------------------------------------------------------ the selection (B)

def _u(name, outcome, reach=None, d1=None, last=None, status="DONE"):
    """A unit entry as run_sb9 writes it (d1: the designed D1-diff the rule reads; None: no evaluation)."""
    top = last if last is not None else (reach or 120)
    checks = [{"step": s, "acq1": "3/10"} for s in range(6, top + 1, 6)]
    u = {"name": name, "status": status, "outcome": outcome, "reach_step": reach, "checks": checks,
         "parts_done": ["train"] if outcome else [], "config": {"name": name, "number": int(name[1]),
                                                                "layers": list(G.CONFIG[name]["layers"]),
                                                                "lr": G.CONFIG[name]["lr"]}}
    if d1 is not None:
        u["evaluation"] = {"summary": {"damage": {"D1-diff": {"dnll": d1}}}}
        u["d1_diff_designed"] = d1
    return u


def _sel(*units):
    return AN.select(list(units))


def test_selection_fewest_steps_and_ties():
    s = _sel(_u("G1", AN.SCAN_REACHED, 12, 0.01), _u("G2", AN.SCAN_REACHED, 6, 0.01),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", AN.SCAN_REACHED, 6, 0.01))
    assert (s["word"], s["selected"]) == (AN.SELECTED, "G2")              # 6 = 6: the lower number
    assert s["config"]["reach"] == 6 and s["config"]["layers"] == [0]
    s = _sel(_u("G1", AN.SCAN_REACHED, 18, 0.01), _u("G2", AN.SCAN_REACHED, 12, 0.01),
             _u("G3", AN.SCAN_REACHED, 6, 0.01), _u("G4", AN.SCAN_REACHED, 6, 0.01))
    assert s["selected"] == "G3"


def test_selection_d1_limit_and_never():
    s = _sel(_u("G1", AN.SCAN_REACHED, 12, 0.0555), _u("G2", AN.SCAN_REACHED, 6, 0.05551),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", AN.NEVER, None, 0.0))
    assert (s["word"], s["selected"]) == (AN.SELECTED, "G1")              # equal to the limit qualifies
    rows = {r["name"]: r for r in s["rows"]}
    assert rows["G2"]["qualified"] is False and rows["G3"]["qualified"] is False


def test_selection_no_config():
    s = _sel(_u("G1", AN.NEVER, None, 0.0), _u("G2", AN.SCAN_REACHED, 6, 0.2),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", AN.SCAN_REACHED, 12, 0.06))
    assert (s["word"], s["selected"], s["config"]) == (AN.NO_CONFIG, None, None)


def test_selection_incomplete():
    # G4 cut before its first scan: it could still reach at 6 < G2's 12 -> undecided
    s = _sel(_u("G1", AN.NEVER, None, 0.0), _u("G2", AN.SCAN_REACHED, 12, 0.01),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", None, None, None, last=0, status="CUT"))
    assert s["word"] == AN.INCOMPLETE
    # G4 cut after scans up to 18 without 0.80: it can reach at 24 at the earliest > 12 -> G2 selected
    s = _sel(_u("G1", AN.NEVER, None, 0.0), _u("G2", AN.SCAN_REACHED, 12, 0.01),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", None, None, None, last=18, status="CUT"))
    assert (s["word"], s["selected"]) == (AN.SELECTED, "G2")
    # reached but its evaluation cut (D1 missing): undecided, and it reached first -> INCOMPLETE
    s = _sel(_u("G1", AN.SCAN_REACHED, 6, None, status="CUT"), _u("G2", AN.SCAN_REACHED, 12, 0.01),
             _u("G3", AN.NEVER, None, 0.0), _u("G4", AN.NEVER, None, 0.0))
    assert s["word"] == AN.INCOMPLETE
    # nothing qualified and one undecided: INCOMPLETE (not NO_CONFIG)
    s = _sel(_u("G1", AN.NEVER, None, 0.0), _u("G2", AN.NEVER, None, 0.0), _u("G3", AN.NEVER, None, 0.0),
             _u("G4", None, None, None, last=0, status="NOT_RUN"))
    assert s["word"] == AN.INCOMPLETE


def test_scan_schedule():
    sch = RUN.ScanSchedule()
    assert [q for q in range(1, 130) if sch.kind(q)] == list(range(6, 121, 6))
    sch.record(6, T.FINE, F(3, 10))
    sch.record(12, T.FINE, F(4, 5))
    assert (sch.outcome, sch.s_star, sch.stopped) == (AN.SCAN_REACHED, 12, True)
    sch = RUN.ScanSchedule()
    for q in range(6, 121, 6):
        sch.record(q, T.FINE, F(79, 100))
    sch.after_step(120)
    assert (sch.outcome, sch.s_star) == (AN.NEVER, None)
    with pytest.raises(GR.ImplementationFail):
        RUN.ScanSchedule().record(7, T.FINE, F(1, 2))


# ------------------------------------------------------------------------------------------------ the estimate

def test_first_estimates_cover_every_kind():
    kinds = {k for run in ("sb9", "sb10", "sb11") for name in EST.SIM_COSTS[run]
             for ops in EST.sim_ops(run, name).values() for k, *_ in ops}
    assert kinds <= set(EST.FIRST_ESTIMATE) and {"check_scan", "save_tables", "load_tables", "grow_stats",
                                                  "state_sha_n"} <= kinds


@pytest.mark.parametrize("run", ["sb9", "sb10", "sb11"])
def test_sim_designs_meet_their_outcomes(run):
    for name in EST.SIM_COSTS[run]:
        res, _ = EST.simulate(EST.sim_ops(run, name), run)
        assert {r["model"]: r["status"] for r in res} == EST.SIM_EXPECT[run][name]


def test_estimate_cases():
    m, _ = EST.measured()
    for run in ("sb9", "sb10", "sb11"):
        for case in ("EXPECTED", "SLOW"):
            res, _ = EST.simulate(EST.run_ops(run, case, m), run)
            assert all(r["status"] == "DONE" for r in res), (run, case)
    res, _ = EST.simulate(EST.run_ops("sb10", "LATEST", m), "sb10")
    assert [r["status"] for r in res] == ["DONE", "CUT"]
    assert "stage-1 step cap 160 -> " in EST.suggest("sb10", "LATEST", m)
    assert EST.table_bytes(4) == 4 * (1 << 18) * 2048 * 4


# ------------------------------------------------------------------------------------------------ smoke outputs

def _load(p):
    if not p.exists():
        pytest.skip("%s not present" % p)
    text = p.read_text(encoding="utf-8")
    return text, json.loads(text)


def test_smoke_output_when_present():
    text, res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    assert text.split("\n", 1)[0] == '{"label": "SANDBOX：不是证据", "selected": "G4",'
    assert res["for_sb10"]["selection"]["word"] == AN.SELECTED and res["test_guard_refused"] == []
    by = {u["name"]: u for u in res["units"]}
    assert [by[n]["status"] for n in RUN.UNITS] == ["DONE"] * 4
    assert (by["G1"]["reach_step"], by["G2"]["reach_step"], by["G3"]["outcome"], by["G4"]["reach_step"]) == \
        (12, 6, AN.NEVER, 6)
    assert all(by[n]["n_check"]["equal"] for n in RUN.UNITS)
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith("SANDBOX：不是证据 · 选中：G4")


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb9"][name]


def test_analysis_script_recomputes_the_smoke_outputs():
    for p in [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb9_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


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
    for cmd in ("metrix/sandbox/sb9/run_sb9.py --inputs \"$INPUTS\" --work \"$WORK/sb9\"",
                "sb11_analysis.py --no-config metrix/sandbox/sb9/results/sb9_result.json",
                "metrix/sandbox/sb10/RUN_ON_A100.md", "metrix/sandbox/sb11/RUN_ON_A100.md",
                "git pull --no-rebase origin metrix-e2", "不得删除或移动"):
        assert cmd in text, cmd
    others = {n: (SANDBOX / n / "RUN_ON_A100.md").read_text(encoding="utf-8") for n in ("sb10", "sb11")
              if (SANDBOX / n / "RUN_ON_A100.md").exists()}
    for n, t in others.items():                                # the run of each, on the same $WORK, after SB9's
        assert "metrix/sandbox/%s/run_%s.py --inputs \"$INPUTS\" --work \"$WORK/%s\"" % (n, n, n) in t
        assert "不得删除或移动" in t and "metrix/sandbox/sb9/RUN_ON_A100.md" in t
