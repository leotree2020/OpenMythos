"""SANDBOX：不是证据

The GROW recipe of SB9 / SB10 / SB11 (metrix/sandbox/sb9/OWNER_MESSAGE.md part A; SB10 and SB11 import this module).
Every parameter of N stays frozen (requires_grad False, never in an optimizer); only added tables are trained.

A1 addressing. At every position t >= 1 of a sequence the bigram (x[t-1], x[t]) and, at t >= 2, the trigram
  (x[t-2], x[t-1], x[t]) are each mapped to a row in [0, 2^18) by a fixed integer hash (row_of; ngram_rows is the same
  hash on tensors), salted with the injection layer's number and n:
      h = HASH_C; for v in (layer, n, token_1, ..., token_n): h = (h * HASH_A + v + 1) mod HASH_P
      row = ((h * HASH_B) mod HASH_P) mod 2^18                          HASH_P = 2^31 - 1 (prime)
  Every product stays below 2^62 (int64 exact). Position 0 is not addressed; no unigram. Only n-grams of real tokens
  are addressed (every one of their tokens has attention mask 1), and positions count the real tokens, so left
  padding (generation) and right padding (training, scoring) address the same n-grams as the unpadded sequence.
A2 tables. One independent table per injection layer: 2^18 rows x hidden_size, float32, initialised to zero. The
  injection at position t is the sum of the rows it hits (the bigram row, plus the trigram row from t = 2; one row at
  t = 1).
A3 injection. A forward pre-hook on base.model.layers[L] adds the injection to that layer's input (the residual
  stream, float32), before the layer's first sub-layer (input_layernorm). GrowModel.forward computes the addresses of
  the call's new positions and calls N; a layer called outside GrowModel.forward raises (no path without the
  injection), and every injection layer must have been applied exactly once per call. With gradients disabled
  (every evaluation, check and generation) the sum is torch.where(inj != 0, h + inj, h): a position or coordinate
  whose injection is 0 keeps N's value bit for bit (A5 b, c). During training it is h + inj (the gradient reaches
  every hit row, zero ones too).
  Key-value cache: the token history travels with the cache object (attribute HIST_ATTR: the ids and mask of every
  position already in the cache). A call with a cache of length P > 0 checks that the history has P positions and
  that the call's mask starts with the history's mask, then addresses its new positions with the last two history
  tokens in front: generation token by token addresses exactly what one forward over the whole sequence addresses
  (A5 d). A call without a cache (or with an empty one) starts a new history.
A4 training. Only the tables. The optimizer is Adam applied by rows (RowAdam): in each step only the rows the step's
  forward pass hit are read and updated, with torch.optim.SparseAdam's update rule (exp_avg / exp_avg_sq of those rows,
  bias corrections with the table's step count, step_size = lr * sqrt(1 - beta2^k) / (1 - beta1^k), update =
  -step_size * m / (sqrt(v) + eps)); betas and eps of the frozen contract; no weight decay; a constant learning rate,
  no warmup. The gradient of a step is taken on a leaf holding the step's distinct hit rows (one per layer), so it is
  the table gradient restricted to the rows it is not zero on (duplicates summed); gradient clipping 1.0
  (torch.nn.utils.clip_grad_norm_ over these leaves: the norm of the tables' gradient). Dense index operations only
  (index_select, index_copy_), all deterministic under torch.use_deterministic_algorithms(True); no sparse tensor.
  The batches and the loss are F's: stage 1 = 8 batch-1 fact sentences per step (E2B's F-stage1 stream of the seed),
  stage 2 = 8 batch-2 + 4 batch-1 sentences (E2B's stage-2 stream 8 per step and the replay stream F-rep4 takes 4 per
  step: sb6_train.STAGE_PARTS, as DIET); loss = train.token_ce (F's token mean, bf16 autocast, float32 residual
  stream and tables). No review material. train_stage_grow is the body of metrix_e2b.train.train_stage's step loop
  with these changes and E2B's event guard around every check (the random streams, every table and optimizer state
  tensor unchanged by a check), plus N's guard: no parameter of N requires a gradient and no parameter's in-place
  version changes during the stage.
A6 records (stats): per layer the rows updated in the stage (the distinct rows whose value RowAdam changed in some
  step; a row hit only where no loss term reads it -- the last real token of a sentence -- has a zero gradient and does
  not change), the fraction of non-zero rows of the table, and the trigger rate: the fraction of the
  positions of the plain text of E2B's D1 DEV evaluation (general_dev.jsonl windows, their stored ids) whose addressed
  rows include a non-zero row (per layer and for any layer; position 0 counts in the denominator and never hits; the
  counts are kept, so the rate over the addressed positions t >= 1 is in the record too).
"""
import hashlib
import math
import os
import sys
import time
from pathlib import Path

import torch
import torch.nn as nn

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import sb3_train as TR                       # noqa: E402
import sb6_train as DT                       # noqa: E402
from metrix_e2b import streams as SS         # noqa: E402
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
ROWS = 1 << 18                               # A2: 2^18 rows per table
NGRAMS = (2, 3)                              # A1: bigram, trigram (no unigram)
HASH_P = (1 << 31) - 1                       # A1: the fixed hash (module docstring)
HASH_A = 1103515245
HASH_B = 2013265921
HASH_C = 20261211
HIST_ATTR = "_grow_history"                  # the token history on the key-value cache object (A3)
LAYERS_G1 = (0,)
LAYERS_G3 = (0, 7, 14, 21)
CONFIGS = (("G1", LAYERS_G1, 1e-3), ("G2", LAYERS_G1, 1e-2), ("G3", LAYERS_G3, 1e-3), ("G4", LAYERS_G3, 1e-2))
CONFIG = {name: {"name": name, "number": i + 1, "layers": layers, "lr": lr} for i, (name, layers, lr) in
          enumerate(CONFIGS)}
STAGE_NAME = {1: "GROW.stage1", 2: "GROW.stage2"}
STEP_KIND = "step_GROW"
TABLE_DTYPE = torch.float32
FILE_KIND = "grow_tables"


class LayerOutOfRange(ImplementationFail):
    """B: an injection layer number is not a layer of the model (the run stops and reports)."""


# ------------------------------------------------------------------------------------------------ the hash (A1)

def row_of(tokens, layer):
    """The table row of the n-gram `tokens` (n = len(tokens)) in the table of `layer` (pure Python reference)."""
    h = HASH_C
    for v in (layer, len(tokens)) + tuple(int(x) for x in tokens):
        if v < 0:
            raise ImplementationFail("negative value %d in the hash" % v)
        h = (h * HASH_A + v + 1) % HASH_P
    return (h * HASH_B) % HASH_P % ROWS


def ngram_rows(ids, layer, n):
    """row_of on tensors: ids (B, L) int64 -> the rows (B, L - n + 1) of the n-grams ending at positions n-1 .. L-1."""
    B, L = ids.shape
    m = L - n + 1
    if m <= 0:
        return torch.zeros((B, 0), dtype=torch.long, device=ids.device)
    ids = ids.to(torch.long)
    if bool((ids < 0).any()) or bool((ids >= HASH_P).any()):
        raise ImplementationFail("token id outside [0, 2^31 - 1) in the hash")
    h = torch.full((B, m), HASH_C, dtype=torch.long, device=ids.device)
    for v in (layer, n):
        h = torch.remainder(h * HASH_A + (v + 1), HASH_P)
    for k in range(n):
        h = torch.remainder(h * HASH_A + ids[:, k:k + m] + 1, HASH_P)
    return torch.remainder(torch.remainder(h * HASH_B, HASH_P), ROWS)


def addresses(ids, mask, layer, start=0):
    """A1 for the positions start .. L-1 of ids (B, L) with mask (B, L): [(n, rows (B, T), valid (B, T))], T = L - start.
    An n-gram is addressed (valid) where it ends at a position >= n - 1 of `ids` and all its n tokens have mask 1.
    `ids` may be a window of a longer history: its first `start` positions are context only (the caller keeps two of
    them, enough for a trigram)."""
    B, L = ids.shape
    T_ = L - start
    if T_ < 0:
        raise ImplementationFail("addresses: start %d beyond %d positions" % (start, L))
    m = mask.to(torch.bool)
    out = []
    for n in NGRAMS:
        rows = torch.zeros((B, T_), dtype=torch.long, device=ids.device)
        valid = torch.zeros((B, T_), dtype=torch.bool, device=ids.device)
        if L >= n and T_ > 0:
            r = ngram_rows(ids, layer, n)                       # positions n-1 .. L-1
            v = m[:, 0:L - n + 1]
            for k in range(1, n):
                v = v & m[:, k:k + L - n + 1]
            j0 = max(start - n + 1, 0)                          # the first n-gram ending at a position >= start
            p0 = j0 + n - 1
            rows[:, p0 - start:] = r[:, j0:]
            valid[:, p0 - start:] = v[:, j0:]
        out.append((n, rows, valid))
    return out


# ------------------------------------------------------------------------------------------------ the model (A2, A3)

class GrowModel(nn.Module):
    """N with the GROW tables (module docstring A2, A3). `base` (N) is frozen here; tables are nn.Parameters with
    requires_grad False (trained by RowAdam through per-step leaves, never by autograd on the table itself)."""

    def __init__(self, base, layers, rows=ROWS):
        super().__init__()
        n_layers = int(base.config.num_hidden_layers)
        layers = tuple(int(x) for x in layers)
        bad = [x for x in layers if not 0 <= x < n_layers]
        if bad:
            raise LayerOutOfRange("injection layers %s are not layers of the model (it has %d: 0..%d)" % (
                bad, n_layers, n_layers - 1))
        if len(set(layers)) != len(layers) or list(layers) != sorted(layers):
            raise ImplementationFail("injection layers %r: not distinct and increasing" % (layers,))
        if getattr(base, "_grow_attached", False):
            raise ImplementationFail("N already has a GrowModel attached (close it first)")
        self.base = base
        self.layers = layers
        self.rows = rows
        self.hidden = int(base.config.hidden_size)
        dev = next(base.parameters()).device
        base.requires_grad_(False)
        self.tables = nn.ParameterDict({str(x): nn.Parameter(torch.zeros(rows, self.hidden, dtype=TABLE_DTYPE,
                                                                         device=dev), requires_grad=False)
                                        for x in layers})
        self.config = base.config
        self._pending = None
        self._leaves = None
        self.trace = None                      # tests: a list receiving every injection (layer, start, rows, inj)
        self.calls = 0
        self._handles = [base.model.layers[x].register_forward_pre_hook(self._hook(x), with_kwargs=True)
                         for x in layers]
        base._grow_attached = True

    # ---- the frozen base and the tables
    def base_parameters(self):
        return list(self.base.parameters())

    def table(self, layer):
        return self.tables[str(layer)]

    def close(self):
        """Remove the hooks and free the tables (N stays as it was)."""
        for h in self._handles:
            h.remove()
        self._handles = []
        self.base._grow_attached = False
        for k in list(self.tables.keys()):
            del self.tables[k]

    # ---- the injection
    def _hook(self, layer):
        def hook(module, args, kwargs):
            p = self._pending
            if p is None:
                raise ImplementationFail("layer %d of N was called outside GrowModel.forward (no injection)" % layer)
            h = args[0] if args else kwargs["hidden_states"]
            if h.dtype != TABLE_DTYPE:
                raise ImplementationFail("layer %d input is %s, not the float32 residual stream" % (layer, h.dtype))
            if tuple(h.shape[:2]) != p["shape"]:
                raise ImplementationFail("layer %d input %s, the call has %s new positions" % (
                    layer, tuple(h.shape), p["shape"]))
            inj = self._injection(layer, p)
            new = h + inj if torch.is_grad_enabled() else torch.where(inj != 0, h + inj, h)
            p["applied"].append(layer)
            if args:
                return (new,) + tuple(args[1:]), kwargs
            return args, dict(kwargs, hidden_states=new)
        return hook

    def _injection(self, layer, p):
        B, T_ = p["shape"]
        table = self.table(layer)
        parts = []
        for n, rows, valid in p["addr"][layer]:
            pos = valid.reshape(-1).nonzero().squeeze(1)
            parts.append((n, pos, rows.reshape(-1).index_select(0, pos)))
        if torch.is_grad_enabled():
            if self._leaves is None:
                raise ImplementationFail("a forward pass with gradients outside a training step (begin_step)")
            allr = torch.cat([r for _, _, r in parts])
            u, inv = torch.unique(allr, sorted=True, return_inverse=True)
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
                                        for n, rows, valid in p["addr"][layer]}})
        return inj

    def forward(self, input_ids, attention_mask=None, past_key_values=None, **kw):
        if self._pending is not None:
            raise ImplementationFail("GrowModel.forward re-entered")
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
        w_ids, w_mask = full_ids[:, past - keep:], full_mask[:, past - keep:]
        addr = {x: addresses(w_ids, w_mask, x, keep) for x in self.layers}
        self._pending = {"shape": (B, T_), "addr": addr, "applied": [], "start": past}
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

    # ---- a training step's leaves (A4)
    def begin_step(self):
        self._leaves = []

    def take_leaves(self):
        leaves, self._leaves = self._leaves, None
        if leaves is None or sorted(x for x, _, _ in leaves) != list(self.layers):
            raise ImplementationFail("a training step without exactly one leaf per injection layer")
        return leaves


# ------------------------------------------------------------------------------------------------ the optimizer (A4)

class RowAdam:
    """Adam by rows with torch.optim.SparseAdam's update (module docstring A4). State per table: the step count and
    dense exp_avg / exp_avg_sq; only the rows of a step's leaves are read and written."""

    def __init__(self, grow, lr, betas, eps):
        self.grow, self.lr, self.betas, self.eps = grow, float(lr), tuple(betas), float(eps)
        self.state = {x: {"step": 0, "exp_avg": torch.zeros_like(grow.table(x)),
                          "exp_avg_sq": torch.zeros_like(grow.table(x))} for x in grow.layers}
        self.updated = {x: torch.zeros(grow.rows, dtype=torch.bool, device=grow.table(x).device) for x in grow.layers}

    @torch.no_grad()
    def step(self, leaves):
        b1, b2 = self.betas
        rows = {}
        for layer, u, w in leaves:
            g = w.grad
            if g is None:
                raise ImplementationFail("layer %d: no gradient on the step's rows" % layer)
            st = self.state[layer]
            st["step"] += 1
            k = st["step"]
            m_old = st["exp_avg"].index_select(0, u)
            v_old = st["exp_avg_sq"].index_select(0, u)
            m_upd = g.sub(m_old).mul_(1 - b1)
            st["exp_avg"].index_copy_(0, u, m_old + m_upd)
            v_upd = g.pow(2).sub_(v_old).mul_(1 - b2)
            st["exp_avg_sq"].index_copy_(0, u, v_old + v_upd)
            numer = m_upd.add_(m_old)
            denom = v_upd.add_(v_old).sqrt_().add_(self.eps)
            step_size = self.lr * math.sqrt(1 - b2 ** k) / (1 - b1 ** k)
            table = self.grow.table(layer)
            old = table.index_select(0, u)
            new = old + (-step_size * numer.div_(denom))
            table.index_copy_(0, u, new)
            changed = u[(new != old).any(dim=1)]
            self.updated[layer].index_fill_(0, changed, True)
            rows[layer] = {"hit": int(u.numel()), "changed": int(changed.numel())}
        return rows

    def tensors(self):
        """(name, tensor) of every state tensor (the event guard's versions)."""
        return [("%d.%s" % (x, k), t) for x in self.grow.layers for k, t in sorted(self.state[x].items())
                if torch.is_tensor(t)]

    def free(self):
        """Drop exp_avg / exp_avg_sq (device memory) once the stage has ended; the step counts stay."""
        for x in list(self.state):
            self.state[x] = {"step": self.state[x]["step"]}


def guard_versions(grow, opt):
    """E2B's _versions for GROW: identity and in-place version of every table and optimizer state tensor."""
    out = [(x, id(grow.table(x)), grow.table(x)._version) for x in grow.layers]
    out += [(n, id(t), t._version) for n, t in opt.tensors()]
    return out


def base_versions(grow):
    """N's guard: (name, requires_grad, in-place version) of every parameter of N."""
    return [(n, p.requires_grad, p._version) for n, p in grow.base.named_parameters()]


# ------------------------------------------------------------------------------------------------ the stage (A4)

def grow_spec(contract, number, seed, lr, run=None, steps=None):
    """The StageSpec of GROW stage `number` for `seed`: DIET's (sb6_train.stage_spec: E2B's F-stage1 / F-rep4.stage2
    stage, its target and S_max, the parts of module docstring A4) with the configuration's learning rate and no
    weight decay; `steps` replaces S_max (SB9: 120)."""
    import dataclasses
    spec = DT.stage_spec(contract, number, seed, run=run or "%s-%d" % (STAGE_NAME[number], seed), steps=steps)
    return dataclasses.replace(spec, stage=STAGE_NAME[number], learning_rate=float(lr), weight_decay=0.0)


def check_plan(contract):
    """sb6_train.check_plan (E2B's frozen check rule, F-stage1 and F-rep4.stage2 as the message's) and the
    configurations of part B."""
    DT.check_plan(contract)
    if [c[0] for c in CONFIGS] != ["G1", "G2", "G3", "G4"] or CONFIG["G3"]["layers"] != (0, 7, 14, 21) or \
            [c[2] for c in CONFIGS] != [1e-3, 1e-2, 1e-3, 1e-2] or CONFIG["G1"]["layers"] != (0,):
        raise ImplementationFail("the configurations are not part B's")
    tr = contract.v1b.training
    if tuple(tr.betas) != (0.9, 0.999) or tr.grad_clip_norm != 1.0:
        raise ImplementationFail("betas %r / clipping %r are not the contract's (0.9, 0.999) / 1.0" % (
            tr.betas, tr.grad_clip_norm))
    return True


def train_stage_grow(grow, seqs, spec, contract, mode, device, sched, on_event, op=TR.timed, log_fn=None,
                     streams_n=None, progress=None):
    """Train the tables of `grow` in place for one stage (module docstring A4). `sched`: the check schedule
    (train.CheckSchedule, or SB9's scan schedule) or None (no checks; tests). `on_event`, `op`, `log_fn`, `progress`
    as sb6_train.train_stage_diet. Returns a dict (steps_run, log, checks, events, outcome, s_star, stop_step,
    switch_step, rows_updated, ...); the optimizer is res["optimizer"] (the caller frees it)."""
    tr = contract.v1b.training
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU" % mode.name)
    n_rows = streams_n or contract.streams.rows
    for k in ("batch1", "batch2"):
        if len(seqs[k]) != n_rows:
            raise ImplementationFail("%s: %s has %d training sentences, expected %d" % (spec.run, k, len(seqs[k]),
                                                                                      n_rows))
    if spec.weight_decay != 0.0:
        raise ImplementationFail("%s: GROW has no weight decay" % spec.run)
    base_before = base_versions(grow)
    if any(rg for _, rg, _ in base_before) or T.trainable_parameters(grow):
        raise ImplementationFail("%s: a parameter requires a gradient (N frozen, tables trained by RowAdam)" %
                                 spec.run)
    streams = SS.StageStreams(spec.seed, spec.parts, contract.streams.purposes, n_rows)
    if progress is not None:
        progress.update(schedule=sched, trained=0)
    res = {"steps_run": 0, "log": [], "checks": [], "events": [], "outcome": None, "s_star": None,
           "stop_step": None, "switch_step": None, "fact_tokens": 0, "wall_seconds": 0.0,
           "trainable": len(grow.layers) * grow.rows * grow.hidden, "learning_rate": spec.learning_rate}
    opt = RowAdam(grow, spec.learning_rate, tr.betas, tr.eps)
    res["optimizer"] = opt
    grow.train()
    dev_type = torch.device(device).type
    T._sync(device)
    t0 = time.perf_counter()
    paused = [0.0]

    def event(kind, s, **extra):
        """train.train_stage's event guard with the tables and RowAdam's state as the parameters and states."""
        p0 = time.perf_counter()
        before = T._rng_state(device)
        versions = guard_versions(grow, opt)
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        grow.eval()
        with torch.no_grad():
            out = on_event(dict(extra, kind=kind, spec=spec, step=s, model=grow))
        grow.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not T._same_rng(before, T._rng_state(device)):
            raise ImplementationFail("%s: the %s event at step %d changed a random stream" % (spec.run, kind, s))
        if guard_versions(grow, opt) != versions:
            raise ImplementationFail("%s: the %s event at step %d changed a table or the optimizer state" % (
                spec.run, kind, s))
        T._sync(device)
        sec = time.perf_counter() - p0
        paused[0] += sec
        record = dict(extra, kind=kind, step=s)
        record.update(out or {})
        record["event_seconds"] = sec
        return record

    for s in range(1, spec.steps + 1):
        with op(STEP_KIND, "%s step %d" % (spec.run, s)) as t:
            # ---- the body of metrix_e2b.train.train_stage's step loop (F), for the tables only
            lr = spec.learning_rate                          # constant, no warmup (A4)
            rows = streams.step(s)
            ids, mask = T.pad_right([seqs[b][i] for b, i in rows], tr.endoftext_id, device)
            grow.begin_step()
            with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                logits = grow(input_ids=ids, attention_mask=mask).logits
            ce = T.token_ce(logits, ids, mask)
            entry = {"step": s, "lr": lr, "rows": [[b, i] for b, i in rows], "fact_tokens": int(mask.sum())}
            entry["ce"] = entry["loss"] = T._finite(ce.item(), "CE", spec, s)
            ce.backward()
            logits = ce = None
            leaves = grow.take_leaves()
            gn = torch.nn.utils.clip_grad_norm_([w for _, _, w in leaves], tr.grad_clip_norm)
            entry["grad_norm"] = T._finite(float(gn), "gradient norm", spec, s)
            entry["table_rows"] = opt.step(leaves)
            leaves = None
            T._sync(device)
            # ---- end of the step body
            if progress is not None:
                progress["trained"] = s
        entry["step_seconds"] = t["seconds"]
        for k in ("memory", "real_seconds"):
            if k in t:
                entry[k] = t[k]
        entry["seconds"] = time.perf_counter() - t0 - paused[0]
        res["fact_tokens"] += entry["fact_tokens"]
        res["log"].append(entry)
        res["steps_run"] = s
        if log_fn is not None:
            log_fn(entry)
        if sched is not None and T.checks_after_step(sched, spec, s, event, res["checks"], res["events"]):
            break
    res["wall_seconds"] = time.perf_counter() - t0 - paused[0]
    if sched is not None:
        if not sched.stopped:
            raise ImplementationFail("%s: training ended at step %d without its stop" % (spec.run, res["steps_run"]))
        res.update(switch_step=sched.switch_step, s_star=sched.s_star, outcome=sched.outcome,
                   stop_step=res["steps_run"])
    else:
        res["stop_step"] = res["steps_run"]
    grow.eval()
    if base_versions(grow) != base_before:
        raise ImplementationFail("%s: a parameter of N changed or requires a gradient after the stage" % spec.run)
    res["rows_updated"] = {str(x): int(opt.updated[x].sum()) for x in grow.layers}
    return res


# ------------------------------------------------------------------------------------------------ records (A6)

@torch.no_grad()
def nonzero_rows(table, chunk=1 << 14):
    """bool (rows,): the rows with any non-zero entry."""
    out = torch.zeros(table.shape[0], dtype=torch.bool, device=table.device)
    for a in range(0, table.shape[0], chunk):
        out[a:a + chunk] = (table[a:a + chunk] != 0).any(dim=1)
    return out


@torch.no_grad()
def trigger_rate(grow, windows, pad_id, device, batch=64):
    """A6: over the windows' stored ids (E2B's D1 DEV text), the positions whose addressed rows include a non-zero
    row, per layer and for any layer (module docstring)."""
    nz = {x: nonzero_rows(grow.table(x)) for x in grow.layers}
    hits = {x: 0 for x in grow.layers}
    any_hits, positions, addressed = 0, 0, 0
    for a in range(0, len(windows), batch):
        ids, mask = T.pad_right([w["ids"] for w in windows[a:a + batch]], pad_id, device)
        real = mask.to(torch.bool)
        positions += int(real.sum())
        addressed += int(real.sum()) - int(real[:, 0].sum())
        hit_any = torch.zeros_like(real)
        for x in grow.layers:
            hit = torch.zeros_like(real)
            for _, rows, valid in addresses(ids, mask, x, 0):
                hit |= valid & nz[x][rows]
            hits[x] += int((hit & real).sum())
            hit_any |= hit
        any_hits += int((hit_any & real).sum())
    rate = lambda h: h / positions if positions else None                     # noqa: E731
    rate_a = lambda h: h / addressed if addressed else None                   # noqa: E731
    return {"windows": len(windows), "positions": positions, "addressed_positions": addressed,
            "per_layer": {str(x): {"hits": hits[x], "rate": rate(hits[x]), "rate_addressed": rate_a(hits[x])}
                          for x in grow.layers},
            "any_layer": {"hits": any_hits, "rate": rate(any_hits), "rate_addressed": rate_a(any_hits)}}


@torch.no_grad()
def table_stats(grow, rows_updated=None):
    """Per layer: the rows updated in the stage (RowAdam), the non-zero rows and their fraction of the table."""
    out = {}
    for x in grow.layers:
        nz = int(nonzero_rows(grow.table(x)).sum())
        out[str(x)] = {"rows_updated": None if rows_updated is None else rows_updated.get(str(x)),
                       "nonzero_rows": nz, "nonzero_fraction": nz / grow.rows, "rows": grow.rows}
    return out


def stats(grow, windows, pad_id, device, rows_updated=None):
    t0 = time.perf_counter()
    out = {"tables": table_stats(grow, rows_updated), "trigger": trigger_rate(grow, windows, pad_id, device)}
    out["seconds"] = time.perf_counter() - t0
    return out


# ------------------------------------------------------------------------------------------------ table files

def tables_sha256(grow):
    """train.state_sha256 over the tables (names = layer numbers)."""
    return T.state_sha256(grow.tables)


def file_name(run, step):
    return "%s-step%03d.pt" % (run, step)


def save_tables(grow, run, step, directory):
    """The tables at the stop: {"kind", "layers", "rows", "hidden", "tables": {layer: float32 CPU tensor}} written to
    a temporary file and renamed; never overwritten. Returns {path, bytes, tables_sha256, seconds}."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    path = d / file_name(run, step)
    if path.exists():
        raise ImplementationFail("table file %s exists; table files are not overwritten" % path)
    t0 = time.perf_counter()
    payload = {"kind": FILE_KIND, "layers": list(grow.layers), "rows": grow.rows, "hidden": grow.hidden,
               "tables": {str(x): grow.table(x).detach().to("cpu") for x in grow.layers}}
    tmp = path.with_suffix(".pt.tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)
    return {"path": str(path), "bytes": path.stat().st_size, "tables_sha256": tables_sha256(grow),
            "seconds": time.perf_counter() - t0}


def load_tables(grow, path):
    """Copy a table file into `grow` (its layers, rows and hidden size must be the file's). Returns tables_sha256."""
    payload = torch.load(path, map_location="cpu", weights_only=True)
    if payload.get("kind") != FILE_KIND or tuple(payload.get("layers") or ()) != grow.layers or \
            payload.get("rows") != grow.rows or payload.get("hidden") != grow.hidden:
        raise ImplementationFail("%s: not a table file of layers %s (%d x %d)" % (path, grow.layers, grow.rows,
                                                                                  grow.hidden))
    with torch.no_grad():
        for x in grow.layers:
            src = payload["tables"][str(x)]
            if tuple(src.shape) != (grow.rows, grow.hidden) or src.dtype != TABLE_DTYPE:
                raise ImplementationFail("%s: table %d is %s %s" % (path, x, tuple(src.shape), src.dtype))
            grow.table(x).copy_(src)
    return tables_sha256(grow)


def file_sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def table_bytes(layers, hidden, rows=ROWS):
    """The float32 bytes of the tables (the file adds a small header)."""
    return len(layers) * rows * hidden * 4
