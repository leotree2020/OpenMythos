"""SANDBOX：不是证据

The GROW2 recipe of SB12 / SB13 / SB14 (metrix/sandbox/sb12/OWNER_MESSAGE.md part A; SB13 and SB14 import this
module). It is SB9's GROW (metrix/sandbox/sb9/grow.py, imported read only: the frozen N, one independent zero table
per injection layer added to that layer's input residual stream, RowAdam, the batches, the loss, the clipping,
train_stage_grow) with the addressing replaced:

A1 addressing: an exact dictionary, no hash. A key is the token-id bigram or trigram itself. The injection at
  position t is the sum of the rows of those of the two n-grams ending at t -- (x[t-1], x[t]) and (x[t-2], x[t-1],
  x[t]) -- that are keys of the dictionary; an n-gram that is not a key injects nothing and has no row. Only n-grams
  of real tokens (attention mask 1) are looked up, so padding on either side changes nothing. On tensors a key is the
  integer code sum(token_i * 2^(20 * (n - i))) (token ids < 2^20: the codes of trigrams stay below 2^60), looked up
  by torch.searchsorted in the sorted codes of the keys of its n (bigrams and trigrams are separate lists).
A2 the keys (build): the n-grams of the stage's training sequences (stage 1: batch 1's sentences; stage 2: batch 1's
  and batch 2's) -- the sequences as trained, i.e. the sentence's ids followed by <|endoftext|>
  (metrix_e2b.train.encode_corpus) -- without
    (a) those that occur in a document of anchor_text.jsonl encoded the same way (encode_corpus on its text), and
    (b) those that occur in the sentences of >= 4 different facts among the sentences of both batches (also for the
        stage-1 dictionary: the count is over all 240 sentences).
  Every layer has the same keys and its own rows. Row order: the stage-1 keys sorted by (n, tokens) are rows
  0 .. K1-1; the keys stage 2 adds, sorted the same way, are rows K1 .. K2-1. The stage-1 dictionary is therefore a
  prefix of the stage-2 dictionary, and extending the tables for stage 2 appends zero rows: the trained rows keep
  their numbers and values (A4 f).
A3 records (records / stats): the keys (bigrams, trigrams), the candidates excluded by (a), by (b) and by both; per
  fact the number of distinct keys in its sentences (min / median / max, the facts with 0; beside it the same count
  without the n-grams that end at the final <|endoftext|>, whose rows never get a gradient); after training, per
  layer the mean L2 norm of the rows (all rows, and the non-zero rows) and its ratio to the mean L2 norm of that
  layer's input residual stream over the real positions of the stage's training sequences (the input before this
  layer's injection, the trained tables of the lower layers active); the trigger rate (positions with at least one
  dictionary key / all real positions) on the D1 DEV text, the GSM8K prompts and the IFEval prompts.
A4 properties (tests): N unchanged (a); zero tables give N bit for bit (b); an input without a dictionary key gives
  N's logits bit for bit after training (c: such a call returns the layer input object itself); generation with the
  key-value cache injects what the whole forward injects (d); every evaluation path carries the injection (e); the
  stage-2 extension leaves the stage-1 rows as they were (f).
"""
import hashlib
import json
import os
import statistics
import sys
import time
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
_SB9 = _HERE.parent / "sb9"
for _p in (_HERE, _SB9):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import grow as G                             # noqa: E402  (SB9's GROW, read only; puts sb6, sb4, sb3, e2b on sys.path)

SD, T, TR, DT = G.SD, G.T, G.TR, G.DT
ImplementationFail = G.ImplementationFail
NGRAMS = (2, 3)                              # A1: bigram, trigram
BASE_BITS = 20                               # A1: token ids < 2^20
BASE = 1 << BASE_BITS
COMMON_FACTS = 4                             # A2 (b): in the sentences of >= 4 different facts
S_MAX = 240                                  # parts B, C, D: at most 240 steps
ALL = "all"                                  # part B: every decoder layer of the model
LAYERS_4 = (0, 7, 14, 21)
CONFIGS = (("H1", ALL, 1e-2), ("H2", ALL, 3e-3), ("H3", ALL, 3e-2), ("H4", LAYERS_4, 1e-2), ("H5", LAYERS_4, 3e-2),
           ("H6", (0,), 1e-2), ("H7", (0,), 3e-2))
CONFIG = {name: {"name": name, "number": i + 1, "layers": layers, "lr": lr} for i, (name, layers, lr) in
          enumerate(CONFIGS)}
STAGE_NAME = {1: "GROW2.stage1", 2: "GROW2.stage2"}
STAGE_BATCHES = {1: ("batch1",), 2: ("batch1", "batch2")}
TABLE_DTYPE = G.TABLE_DTYPE
FILE_KIND = "grow2_tables"
HIST_ATTR = G.HIST_ATTR


def config_layers(cfg, n_layers):
    """The injection layers of a configuration for a model of n_layers decoder layers (ALL: every one)."""
    return tuple(range(int(n_layers))) if cfg["layers"] == ALL else tuple(cfg["layers"])


def shown_layers(layers):
    return "全部层" if layers == ALL else "{%s}" % ", ".join(str(x) for x in layers)


# ------------------------------------------------------------------------------------------------ the dictionary (A2)

def ngrams(seq):
    """The set of bigrams and trigrams (tuples of token ids) of one sequence."""
    seq = [int(x) for x in seq]
    return {tuple(seq[i:i + n]) for n in NGRAMS for i in range(len(seq) - n + 1)}


def _order(key):
    return (len(key), key)


class Dictionary:
    """The keys in row order (row i = keys[i])."""

    def __init__(self, keys):
        self.keys = [tuple(int(t) for t in k) for k in keys]
        self.row = {k: i for i, k in enumerate(self.keys)}
        if len(self.row) != len(self.keys):
            raise ImplementationFail("a dictionary key occurs twice")
        for k in self.keys:
            if len(k) not in NGRAMS or any(not 0 <= t < BASE for t in k):
                raise ImplementationFail("%r is not a bigram or trigram of token ids below 2^%d" % (k, BASE_BITS))

    def __len__(self):
        return len(self.keys)

    def count(self, n):
        return sum(1 for k in self.keys if len(k) == n)

    def is_prefix_of(self, other):
        return self.keys == other.keys[:len(self.keys)]

    def sha256(self):
        return hashlib.sha256(json.dumps([list(k) for k in self.keys], separators=(",", ":")).encode()).hexdigest()

    def tensors(self, device):
        """{n: (the sorted codes of the keys of n, their rows)} (int64)."""
        out = {}
        for n in NGRAMS:
            pairs = sorted((code_of(k), i) for i, k in enumerate(self.keys) if len(k) == n)
            out[n] = (torch.tensor([c for c, _ in pairs], dtype=torch.long, device=device),
                      torch.tensor([i for _, i in pairs], dtype=torch.long, device=device))
        return out


def code_of(key):
    """The integer code of a key (module docstring A1; pure Python reference)."""
    c = 0
    for t in key:
        c = c * BASE + int(t)
    return c


def _dist(counts):
    return {"facts": len(counts), "min": min(counts) if counts else None,
            "median": statistics.median(counts) if counts else None, "max": max(counts) if counts else None,
            "zero_facts": sum(1 for c in counts if c == 0)}


def build(seqs, fact_ids, anchor_seqs, common_facts=COMMON_FACTS):
    """A2. seqs: {"batch1": [ids], "batch2": [ids]} (the training sequences); fact_ids: the fact of every sequence, in
    the same layout; anchor_seqs: the anchor documents encoded the same way. Returns {1: Dictionary, 2: Dictionary,
    "record": {...}} (the dictionaries of stage 1 and stage 2; A3's records that need no model). common_facts: the
    count of rule (b) (4; only the CPU smoke passes another value: grow2_run.SMOKE_COMMON_FACTS)."""
    for b in ("batch1", "batch2"):
        if len(seqs[b]) != len(fact_ids[b]):
            raise ImplementationFail("%s: %d sequences, %d fact ids" % (b, len(seqs[b]), len(fact_ids[b])))
    anchor = set()
    for a in anchor_seqs:
        anchor |= ngrams(a)
    facts_of = {}
    for b in ("batch1", "batch2"):
        for s, f in zip(seqs[b], fact_ids[b]):
            for k in ngrams(s):
                facts_of.setdefault(k, set()).add(f)
    common = {k for k, f in facts_of.items() if len(f) >= common_facts}
    cand = {b: set().union(*[ngrams(s) for s in seqs[b]]) if seqs[b] else set() for b in ("batch1", "batch2")}
    keys1 = sorted(cand["batch1"] - anchor - common, key=_order)
    new2 = sorted(cand["batch2"] - anchor - common - set(keys1), key=_order)
    dicts = {1: Dictionary(keys1), 2: Dictionary(keys1 + new2)}

    def stage_record(number):
        batches = STAGE_BATCHES[number]
        c = set().union(*[cand[b] for b in batches])
        d = dicts[number]
        left, trainable = {}, {}
        for b in batches:
            for s, f in zip(seqs[b], fact_ids[b]):
                left.setdefault(f, set()).update(k for k in ngrams(s) if k in d.row)
                trainable.setdefault(f, set()).update(k for k in ngrams(s[:-1]) if k in d.row)
        by_batch = {}
        for b in batches:
            fs = sorted(set(fact_ids[b]))
            by_batch[b] = {"keys_per_fact": _dist([len(left[f]) for f in fs]),
                           "trainable_keys_per_fact": _dist([len(trainable[f]) for f in fs])}
        return {"batches": list(batches), "sentences": sum(len(seqs[b]) for b in batches),
                "candidates": {"all": len(c), "bigrams": sum(1 for k in c if len(k) == 2),
                               "trigrams": sum(1 for k in c if len(k) == 3)},
                "excluded_a_anchor": len(c & anchor), "excluded_b_common": len(c & common),
                "excluded_by_both": len(c & anchor & common), "excluded": len(c & (anchor | common)),
                "keys": {"all": len(d), "bigrams": d.count(2), "trigrams": d.count(3)},
                "keys_per_fact": _dist([len(v) for v in left.values()]),
                "trainable_keys_per_fact": _dist([len(v) for v in trainable.values()]),
                "by_batch": by_batch, "zero_key_facts": sorted(f for f, v in left.items() if not v),
                "dictionary_sha256": d.sha256()}
    rec = {"ngrams": list(NGRAMS), "common_facts": common_facts,
           "anchor": {"documents": len(anchor_seqs), "tokens": sum(len(a) for a in anchor_seqs),
                      "ngrams": len(anchor)},
           "common_ngrams": len(common), "stage1": stage_record(1), "stage2": stage_record(2),
           "stage2_new_keys": len(new2), "stage1_is_prefix_of_stage2": dicts[1].is_prefix_of(dicts[2])}
    return {1: dicts[1], 2: dicts[2], "record": rec}


# ------------------------------------------------------------------------------------------------ addressing (A1)

def codes(ids, n):
    """code_of on tensors: ids (B, L) int64 -> the codes (B, L - n + 1) of the n-grams ending at n-1 .. L-1."""
    B, L = ids.shape
    m = L - n + 1
    if m <= 0:
        return torch.zeros((B, 0), dtype=torch.long, device=ids.device)
    ids = ids.to(torch.long)
    c = ids[:, 0:m].clone()
    for k in range(1, n):
        c = c * BASE + ids[:, k:k + m]
    return c


def lookup(ids, mask, tensors, start=0):
    """A1 for the positions start .. L-1 of ids (B, L) with mask (B, L): [(n, rows (B, T), valid (B, T))], T = L -
    start. valid: the n-gram ending there has n real tokens and is a key; rows: its row (0 where not valid). The
    first `start` positions of `ids` are context only (the caller keeps two: enough for a trigram)."""
    B, L = ids.shape
    T_ = L - start
    if T_ < 0:
        raise ImplementationFail("lookup: start %d beyond %d positions" % (start, L))
    m = mask.to(torch.bool)
    if bool(((ids < 0) | (ids >= BASE))[m].any()):
        raise ImplementationFail("token id outside [0, 2^%d)" % BASE_BITS)
    out = []
    for n in NGRAMS:
        rows = torch.zeros((B, T_), dtype=torch.long, device=ids.device)
        valid = torch.zeros((B, T_), dtype=torch.bool, device=ids.device)
        sorted_codes, key_rows = tensors[n]
        if L >= n and T_ > 0 and sorted_codes.numel():
            c = codes(torch.where(m, ids, torch.zeros_like(ids)), n)              # positions n-1 .. L-1
            v = m[:, 0:L - n + 1]
            for k in range(1, n):
                v = v & m[:, k:k + L - n + 1]
            i = torch.searchsorted(sorted_codes, c).clamp_(max=sorted_codes.numel() - 1)
            v = v & (sorted_codes[i] == c)
            j0 = max(start - n + 1, 0)                                            # the first n-gram ending >= start
            p0 = j0 + n - 1
            rows[:, p0 - start:] = torch.where(v, key_rows[i], torch.zeros_like(i))[:, j0:]
            valid[:, p0 - start:] = v[:, j0:]
        out.append((n, rows, valid))
    return out


# ------------------------------------------------------------------------------------------------ the model

class Grow2Model(G.GrowModel):
    """N with the GROW2 tables: SB9's GrowModel (frozen N, one zero float32 table per injection layer, the hooks, the
    leaves of a training step, the cache's token history) with the dictionary's rows (len(dictionary) rows per
    table) and the dictionary lookup, computed once per call for all layers (the keys are the same in every layer).
    A call none of whose new positions has a key leaves every layer input untouched (the same tensor object)."""

    def __init__(self, base, layers, dictionary):
        if len(dictionary) == 0:
            raise ImplementationFail("an empty dictionary")
        super().__init__(base, layers, rows=len(dictionary))
        self.dictionary = dictionary
        self._lookup = dictionary.tensors(next(base.parameters()).device)
        self.norms = None                      # A3: {layer: [sum of L2 norms, positions]} while recording

    def _hook(self, layer):
        def hook(module, args, kwargs):
            p = self._pending
            if p is None:
                raise ImplementationFail("layer %d of N was called outside Grow2Model.forward (no injection)" % layer)
            h = args[0] if args else kwargs["hidden_states"]
            if h.dtype != TABLE_DTYPE:
                raise ImplementationFail("layer %d input is %s, not the float32 residual stream" % (layer, h.dtype))
            if tuple(h.shape[:2]) != p["shape"]:
                raise ImplementationFail("layer %d input %s, the call has %s new positions" % (
                    layer, tuple(h.shape), p["shape"]))
            if self.norms is not None:
                acc = self.norms.setdefault(layer, [0.0, 0])
                acc[0] += float(h.detach().norm(dim=-1)[p["real"]].double().sum())
                acc[1] += int(p["real"].sum())
            p["applied"].append(layer)
            grad = torch.is_grad_enabled()
            if not grad and p["hits"] == 0 and self.trace is None:
                return None                                         # no key in this call: the input as it is
            inj = self._injection(layer, p)
            new = h + inj if grad else torch.where(inj != 0, h + inj, h)
            if args:
                return (new,) + tuple(args[1:]), kwargs
            return args, dict(kwargs, hidden_states=new)
        return hook

    def _injection(self, layer, p):
        B, T_ = p["shape"]
        table = self.table(layer)
        parts = p["parts"]
        if torch.is_grad_enabled():
            if self._leaves is None:
                raise ImplementationFail("a forward pass with gradients outside a training step (begin_step)")
            u, inv = p["unique"]
            w = table.detach().index_select(0, u).requires_grad_(True)
            self._leaves.append((layer, u, w))
            e_all = w.index_select(0, inv)
            es, o = [], 0
            for _, pos, _ in parts:
                es.append(e_all[o:o + pos.numel()])
                o += pos.numel()
        else:
            es = [table.index_select(0, r) for _, _, r in parts]
        inj = None
        for (_, pos, _), e in zip(parts, es):
            x = torch.zeros((B * T_, self.hidden), dtype=TABLE_DTYPE, device=table.device).index_copy(0, pos, e)
            inj = x if inj is None else inj + x
        inj = inj.view(B, T_, self.hidden)
        if self.trace is not None:
            self.trace.append({"layer": layer, "start": p["start"], "inj": inj.detach().to("cpu").clone(),
                               "rows": {n: (rows.to("cpu").clone(), valid.to("cpu").clone())
                                        for n, rows, valid in p["addr"]}})
        return inj

    def forward(self, input_ids, attention_mask=None, past_key_values=None, **kw):
        """SB9's GrowModel.forward with the dictionary lookup (the token history on the cache object: A4 d)."""
        if self._pending is not None:
            raise ImplementationFail("Grow2Model.forward re-entered")
        B, T_ = input_ids.shape
        new_mask_given = attention_mask is not None
        past = 0 if past_key_values is None else int(past_key_values.get_seq_length())
        if new_mask_given and attention_mask.shape[1] != past + T_:
            raise ImplementationFail("attention mask of %d positions for a cache of %d and %d new tokens" % (
                attention_mask.shape[1], past, T_))
        mask = attention_mask if new_mask_given else torch.ones((B, past + T_), dtype=torch.long,
                                                                device=input_ids.device)
        if past == 0:
            full_ids, full_mask = input_ids, mask
        else:
            hist = getattr(past_key_values, HIST_ATTR, None)
            if hist is None or hist[0].shape != (B, past):
                raise ImplementationFail("a key-value cache of %d positions without its GROW token history" % past)
            if not torch.equal(mask[:, :past].to(hist[1].dtype), hist[1]):
                raise ImplementationFail("the attention mask does not continue the cache's history")
            full_ids = torch.cat([hist[0], input_ids], dim=1)
            full_mask = torch.cat([hist[1], mask[:, past:].to(hist[1].dtype)], dim=1)
        keep = min(past, max(NGRAMS) - 1)
        addr = lookup(full_ids[:, past - keep:], full_mask[:, past - keep:], self._lookup, keep)
        parts = []
        for n, rows, valid in addr:
            pos = valid.reshape(-1).nonzero().squeeze(1)
            parts.append((n, pos, rows.reshape(-1).index_select(0, pos)))
        pending = {"shape": (B, T_), "addr": addr, "parts": parts, "applied": [], "start": past,
                   "hits": sum(int(pos.numel()) for _, pos, _ in parts),
                   "real": full_mask[:, past:].to(torch.bool)}
        if torch.is_grad_enabled():
            pending["unique"] = torch.unique(torch.cat([r for _, _, r in parts]), sorted=True, return_inverse=True)
        self._pending = pending
        try:
            out = self.base(input_ids=input_ids, attention_mask=attention_mask, past_key_values=past_key_values, **kw)
        finally:
            p, self._pending = self._pending, None
        if sorted(p["applied"]) != list(self.layers):
            raise ImplementationFail("injection applied at layers %s, expected %s once each" % (p["applied"],
                                                                                              self.layers))
        cache = getattr(out, "past_key_values", None)
        if cache is not None:
            setattr(cache, HIST_ATTR, (full_ids, full_mask))
        self.calls += 1
        return out


# ------------------------------------------------------------------------------------------------ the stage

def grow2_spec(contract, number, seed, lr, run=None, steps=S_MAX):
    """The StageSpec of GROW2 stage `number`: SB9's grow_spec (E2B's F-stage1 / F-rep4.stage2 streams with GROW's
    parts, no weight decay, the configuration's constant learning rate) with at most `steps` steps (240)."""
    import dataclasses
    spec = G.grow_spec(contract, number, seed, lr, run=run or "%s-%d" % (STAGE_NAME[number], seed), steps=steps)
    return dataclasses.replace(spec, stage=STAGE_NAME[number])


def check_plan(contract):
    """SB9's plan check (E2B's frozen check rule and streams, betas, clipping) and part B's configurations."""
    G.check_plan(contract)
    want = [("H1", ALL, 1e-2), ("H2", ALL, 3e-3), ("H3", ALL, 3e-2), ("H4", (0, 7, 14, 21), 1e-2),
            ("H5", (0, 7, 14, 21), 3e-2), ("H6", (0,), 1e-2), ("H7", (0,), 3e-2)]
    if list(CONFIGS) != want or [CONFIG[n]["number"] for n, _, _ in CONFIGS] != list(range(1, 8)):
        raise ImplementationFail("the configurations are not part B's")
    if (S_MAX, COMMON_FACTS, NGRAMS) != (240, 4, (2, 3)):
        raise ImplementationFail("S_max / the exclusion count / the n-grams are not part A's and B's")
    s1, s2 = grow2_spec(contract, 1, 101, 1e-2), grow2_spec(contract, 2, 101, 1e-2)
    if (s1.steps, tuple(s1.parts), s1.target, s2.steps, tuple(s2.parts), s2.target, s1.weight_decay) != \
            (240, (("stage1", 8),), "Acq1", 240, (("stage2", 8), ("replay", 4)), "Acq2", 0.0):
        raise ImplementationFail("the stage specifications are not the message's")
    return True


# ------------------------------------------------------------------------------------------------ records (A3)

@torch.no_grad()
def trigger_rate(tensors, seqs, pad_id, device, batch=64):
    """A3: over the sequences (lists of token ids), the real positions with at least one dictionary key."""
    positions, hits, by_n = 0, 0, {n: 0 for n in NGRAMS}
    for a in range(0, len(seqs), batch):
        ids, mask = T.pad_right(seqs[a:a + batch], pad_id, device)
        real = mask.to(torch.bool)
        positions += int(real.sum())
        any_ = torch.zeros_like(real)
        for n, _, valid in lookup(ids, mask, tensors, 0):
            by_n[n] += int(valid.sum())
            any_ |= valid
        hits += int(any_.sum())
    return {"sequences": len(seqs), "positions": positions, "hits": hits,
            "rate": hits / positions if positions else None, "bigram_hits": by_n[2], "trigram_hits": by_n[3]}


def trigger_rates(dictionary, texts, pad_id, device):
    """{name: trigger_rate} for texts = {name: [ids]} (D1 DEV text, GSM8K prompts, IFEval prompts)."""
    tensors = dictionary.tensors(device)
    return {name: trigger_rate(tensors, seqs, pad_id, device) for name, seqs in texts.items()}


@torch.no_grad()
def residual_norms(grow, seqs, pad_id, device, batch=32):
    """A3: per injection layer the mean L2 norm of the layer's input (before this layer's injection) over the real
    positions of `seqs`, with the tables as they are (bf16 autocast as in training; the stream is float32)."""
    if grow.norms is not None:
        raise ImplementationFail("the norms are already being recorded")
    grow.norms = {}
    try:
        for a in range(0, len(seqs), batch):
            ids, mask = T.pad_right(seqs[a:a + batch], pad_id, device)
            with torch.autocast(device_type=torch.device(device).type, dtype=torch.bfloat16):
                grow(input_ids=ids, attention_mask=mask)
        got = grow.norms
    finally:
        grow.norms = None
    return {str(x): {"mean_l2": got[x][0] / got[x][1], "positions": got[x][1]} for x in grow.layers}


@torch.no_grad()
def table_stats(grow, rows_updated=None):
    """Per layer: rows, the rows updated in the stage (RowAdam), the non-zero rows, the mean L2 norm of all rows and
    of the non-zero rows, the largest."""
    out = {}
    for x in grow.layers:
        norms = grow.table(x).double().norm(dim=1)
        nz = norms > 0
        k = int(nz.sum())
        out[str(x)] = {"rows": grow.rows, "rows_updated": None if rows_updated is None else rows_updated.get(str(x)),
                       "nonzero_rows": k, "mean_l2_all_rows": float(norms.mean()),
                       "mean_l2_nonzero_rows": float(norms[nz].mean()) if k else 0.0, "max_l2": float(norms.max())}
    return out


def stats(grow, rows_updated, train_seqs, texts, pad_id, device):
    """A3's records after a training (module docstring)."""
    t0 = time.perf_counter()
    tables = table_stats(grow, rows_updated)
    resid = residual_norms(grow, train_seqs, pad_id, device)
    for k, v in tables.items():
        r = resid[k]["mean_l2"]
        v["residual_mean_l2"] = r
        v["residual_positions"] = resid[k]["positions"]
        v["ratio_nonzero_rows"] = v["mean_l2_nonzero_rows"] / r if r else None
        v["ratio_all_rows"] = v["mean_l2_all_rows"] / r if r else None
    out = {"tables": tables, "train_sequences": len(train_seqs),
           "trigger": trigger_rates(grow.dictionary, texts, pad_id, device),
           "dictionary": {"keys": len(grow.dictionary), "bigrams": grow.dictionary.count(2),
                          "trigrams": grow.dictionary.count(3), "sha256": grow.dictionary.sha256()}}
    out["seconds"] = time.perf_counter() - t0
    return out


# ------------------------------------------------------------------------------------------------ table files

def tables_sha256(tables):
    """train.state_sha256's rule over {layer: tensor} (sorted names; name, dtype, shape, raw bytes)."""
    h = hashlib.sha256()
    for name in sorted(tables):
        t = tables[name].detach().to("cpu").contiguous()
        h.update(name.encode("utf-8") + b"\0" + str(t.dtype).encode() + b"\0" + str(tuple(t.shape)).encode() + b"\0")
        h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def model_tables(grow, rows=None):
    return {str(x): grow.table(x).detach()[:rows] for x in grow.layers}


def save_tables(grow, run, step, directory):
    """The tables and the dictionary at the stop: {"kind", "layers", "rows", "hidden", "keys": [[token ids]] in row
    order, "tables": {layer: float32 CPU tensor}}, written to a temporary file and renamed; never overwritten.
    Returns {path, bytes, tables_sha256, dictionary_sha256, keys, seconds}."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    path = d / G.file_name(run, step)
    if path.exists():
        raise ImplementationFail("table file %s exists; table files are not overwritten" % path)
    t0 = time.perf_counter()
    tables = {k: v.to("cpu") for k, v in model_tables(grow).items()}
    payload = {"kind": FILE_KIND, "layers": list(grow.layers), "rows": grow.rows, "hidden": grow.hidden,
               "keys": [list(k) for k in grow.dictionary.keys], "tables": tables}
    tmp = path.with_suffix(".pt.tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)
    return {"path": str(path), "bytes": path.stat().st_size, "tables_sha256": tables_sha256(tables),
            "dictionary_sha256": grow.dictionary.sha256(), "keys": len(grow.dictionary),
            "seconds": time.perf_counter() - t0}


def load_tables(grow, path):
    """Copy a table file into `grow`, whose tables must be all zero: the file's layers and hidden size are the
    model's, and its dictionary is a prefix of the model's (the same keys in the same rows; A4 f), so its rows are
    copied to the same row numbers and the model's further rows stay zero. Returns {tables_sha256 (of the file's
    tables), dictionary_sha256 (of the file's keys), rows, prefix_rows_equal}."""
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload.get("kind") != FILE_KIND or tuple(payload.get("layers") or ()) != grow.layers or \
            payload.get("hidden") != grow.hidden:
        raise ImplementationFail("%s: not a GROW2 table file of layers %s (hidden %d)" % (path, grow.layers,
                                                                                         grow.hidden))
    file_dict = Dictionary(payload["keys"])
    k = len(file_dict)
    if payload.get("rows") != k or not file_dict.is_prefix_of(grow.dictionary):
        raise ImplementationFail("%s: its dictionary (%d keys) is not a prefix of the model's (%d keys)" % (
            path, k, len(grow.dictionary)))
    with torch.no_grad():
        for x in grow.layers:
            src = payload["tables"][str(x)]
            if tuple(src.shape) != (k, grow.hidden) or src.dtype != TABLE_DTYPE:
                raise ImplementationFail("%s: table %d is %s %s" % (path, x, tuple(src.shape), src.dtype))
            if bool(grow.table(x).any()):
                raise ImplementationFail("layer %d: the model's table is not zero before the load" % x)
            grow.table(x)[:k].copy_(src)
        equal = all(torch.equal(grow.table(x)[:k].to("cpu"), payload["tables"][str(x)]) and
                    not bool(grow.table(x)[k:].any()) for x in grow.layers)
    return {"tables_sha256": tables_sha256(payload["tables"]), "dictionary_sha256": file_dict.sha256(), "rows": k,
            "model_rows": grow.rows, "prefix_rows_equal": equal}


file_sha256 = G.file_sha256


def table_bytes(n_layers, hidden, rows):
    return n_layers * rows * hidden * 4
