"""Training of METRIX E1-V1: the curves F, L, A and the controls S, Y, Z0, P+.

Protocol v1 section 4 (arms; arm A loss and base copy, interpretation B6; LoRA of arm L with A initialised per B5),
6.3 (dose = passes; constant learning rate after the warmup; one run per (method, seed) to the largest dose, DEV
evaluation in place at every dose point under model.eval() / torch.no_grad() without changing parameters, gradients,
optimizer state or any random stream), 6.7 (checkpoint saving decided in place from the DEV acquisitions; the always
saved checkpoints; L stores only its adapter and the base state_sha256), 11 (training contract), 10 steps 4, 6, 8
(order of the 21 runs), 13 ST6 (a non-finite value; every run is "used": IMPLEMENTATION_FAIL), ST18 (disk before a
save, compute.check_disk). Interpretations B1 (steps numbered 1..), B3 (order per pass), B4 (token-weighted CE), B5,
B6, B7 (weight decay on 2-D parameters), B25 (state_sha256). Every number comes from metrix_e1v1.contract.

  method  corpus          batch  passes  trainable                      loss
  F       train_F.jsonl   8      32      all parameters                 CE
  L       train_F.jsonl   8      32      LoRA A, B only (base frozen)   CE
  A       train_F.jsonl   8      32      all parameters                 CE + lambda * KL(p_base || p_theta), 4 anchor docs
  S       train_S.jsonl   8      11      all parameters (F's config)    CE
  Y       train_Y.jsonl   16     11      all parameters (F's config)    CE
  Z0      train_F.jsonl   8      2       all parameters, lr 0           CE (F's code path)
  P+      train_F.jsonl   8      11      all parameters, lr 1e-4, wd .1 CE (F's code path)
learning rate lr(s) = peak * s / 30 for s <= 30, then peak (no decay); AdamW; global-norm clipping; bf16 autocast with
float32 master weights. F, L, A are evaluated at the 10 dose points; the controls at their last step.

Modes (mode.py): formal trains only on the GPU with the contract's steps; smoke takes fewer steps per pass (the first
steps_per_pass x batch rows of the corpus form each pass; the warmup is the first pass, as in formal mode); preflight
runs exactly the first contract.preflight_steps steps of F, L or A (timing; with a callback, one DEV evaluation after
them on the dose-point code path, for the memory measurement of Review Gate ruling 2026-12-02 item 4), and so does the
smoke test's step 2 (mode.smoke_preflight_mode; mode.timing_only covers both).

Ported from metrix/e1-pilot/src/metrix_e1/train.py (PROVENANCE.md): run plan, schedule, dose points, checkpoints are
those of E1-V1.
"""
import copy
import hashlib
import math
import os
import time
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import torch
import torch.nn.functional as Fn

from . import frozen as FZ
from . import iso as ISO
from . import stops as STP
from .errors import ImplementationFail, ProtocolStop

ANCHOR_FILE = "anchor_text.jsonl"
CURVES = ("F", "L", "A")
CONTROLS = ("S", "Y", "Z0", "P+")
STEP6_METHODS = ("F", "S", "Y", "L", "A")    # protocol 10 steps 6 and 8: trained only after the MARGIN_RECORD (ST15)
LORA_KEYS = ("lora_A", "lora_B")


class NonFinite(ProtocolStop):
    """Protocol 13 ST6 with section 11: a non-finite value in a training run or an evaluation stops that run; every
    curve and control is a used run, so the status is IMPLEMENTATION_FAIL."""

    def __init__(self, message, values=()):
        super().__init__("ST6", "IMPLEMENTATION_FAIL", message)
        self.values = list(values)


# ------------------------------------------------------------------------------------------------ run plan (10)

@dataclass(frozen=True)
class RunSpec:
    method: str
    seed: int

    @property
    def name(self):
        return "%s-seed%d" % (self.method, self.seed)


def run_plan(contract):
    """The 21 training runs in the order of protocol section 10: step 4 Z0 and P+ (3 seeds each); step 6 F seed 101
    (ST3), F 202, 303, S, Y; step 8 L and A (3 seeds each). Its length must be DOSE_SPACE counts.total_training_runs."""
    seeds = contract.training_seeds
    plan = [RunSpec(m, s) for m in ("Z0", "P+") for s in contract.methods[m].seeds]
    plan += [RunSpec("F", s) for s in seeds] + [RunSpec(m, s) for m in ("S", "Y") for s in seeds]
    plan += [RunSpec(m, s) for m in ("L", "A") for s in seeds]
    return plan


def check_plan_count(plan, fz):
    if len(plan) != fz.dose_space["counts"]["total_training_runs"]:
        raise ImplementationFail("run plan has %d runs, DOSE_SPACE counts.total_training_runs is %d" % (
            len(plan), fz.dose_space["counts"]["total_training_runs"]))
    return plan


# ------------------------------------------------------------------------------- schedule (11; B1, B3; 6.3)

def pass_batches(n_rows, batch_size, seed, k, purpose_template):
    """B3: one permutation of the n_rows rows per pass k (k from 1) from rng_rule(seed, 'order:<k>') with
    r.shuffle(list(range(n_rows))); consecutive slices of batch_size."""
    if n_rows % batch_size:
        raise ImplementationFail("%d rows are not a whole number of batches of %d" % (n_rows, batch_size))
    r = FZ.rng_rule(seed, purpose_template.replace("<k>", str(k)))
    p = list(range(n_rows))
    r.shuffle(p)
    return [p[i:i + batch_size] for i in range(0, n_rows, batch_size)]


def schedule(n_rows, batch_size, seed, passes, purpose_template):
    """[(step, pass, row indices)] for steps 1..passes * n_rows / batch_size (B1: steps numbered from 1)."""
    out, s = [], 0
    for k in range(1, passes + 1):
        for b in pass_batches(n_rows, batch_size, seed, k, purpose_template):
            s += 1
            out.append((s, k, b))
    return out


def lr_at(step, peak, warmup_steps):
    """Protocol 0 / 11 (replaces B2): lr(s) = peak * s / warmup for s <= warmup, peak afterwards."""
    if step < 1:
        raise ValueError("steps are numbered from 1 (B1)")
    return peak * step / warmup_steps if step <= warmup_steps else peak


def anchor_docs(step, tr):
    """B1: documents (mul * s + i) mod n, i = 0..i_max, for step s."""
    mul, mod, imax = tr.anchor_schedule
    return [(mul * step + i) % mod for i in range(imax + 1)]


def dose_points(method, contract):
    """{pass k: dose index j (1-based)} of the evaluations: the 10 dose points for F, L, A; the last pass (index
    None) for a control."""
    m = contract.methods[method]
    if m.curve:
        return {k: j for j, k in enumerate(contract.dose.passes, 1)}
    return {m.passes: None}


# ------------------------------------------------------------------------------------------------------ tensors

def encode_corpus(tok, rows, endoftext_id):
    """Training input (protocol 0): statement ids (no special tokens added) followed by <|endoftext|>."""
    return [tok.encode(r["text"], add_special_tokens=False) + [endoftext_id] for r in rows]


def pad_right(seqs, pad_id, device):
    n = max(len(s) for s in seqs)
    ids = torch.full((len(seqs), n), pad_id, dtype=torch.long)
    mask = torch.zeros((len(seqs), n), dtype=torch.long)
    for i, s in enumerate(seqs):
        ids[i, :len(s)] = torch.tensor(s, dtype=torch.long)
        mask[i, :len(s)] = 1
    return ids.to(device), mask.to(device)


def token_ce(logits, input_ids, attention_mask):
    """B4: token-weighted cross entropy over every non-padding target position (t >= 2); float32."""
    logp = torch.log_softmax(logits[:, :-1].float(), dim=-1)
    tgt = input_ids[:, 1:]
    m = attention_mask[:, 1:].to(logp.dtype)
    nll = -logp.gather(-1, tgt.unsqueeze(-1)).squeeze(-1)
    return (nll * m).sum() / m.sum()


def anchor_kl(logits_theta, logits_base, attention_mask):
    """Protocol 4 (Pilot section 4), arm A: [sum_x sum_{t=2..n_x} KL(p_base || p_theta)] / [sum_x (n_x - 1)],
    float32 log_softmax (B6)."""
    lt = torch.log_softmax(logits_theta[:, :-1].float(), dim=-1)
    lb = torch.log_softmax(logits_base[:, :-1].float(), dim=-1)
    kl_pos = (lb.exp() * (lb - lt)).sum(-1)
    m = attention_mask[:, 1:].to(kl_pos.dtype)
    return (kl_pos * m).sum() / m.sum()


# --------------------------------------------------------------------------------------------- LoRA (arm L)

def lora_a_init(rank, in_features, rng):
    """B5: LoRA A (rank x in_features), every value rng.uniform(-b, b), b = 1/sqrt(in_features), row by row; float32."""
    bound = 1.0 / math.sqrt(in_features)
    vals = [rng.uniform(-bound, bound) for _ in range(rank * in_features)]
    return torch.tensor(vals, dtype=torch.float64).reshape(rank, in_features).to(torch.float32)


class LoRALinear(torch.nn.Module):
    """y = W x (+ b) + (alpha / r) * B (A x); the base Linear frozen; B starts at 0; dropout 0 (no module)."""

    def __init__(self, base, rank, alpha, rng):
        super().__init__()
        if not isinstance(base, torch.nn.Linear):
            raise TypeError("LoRA wraps torch.nn.Linear, got %s" % type(base).__name__)
        self.base = base
        for p in base.parameters():
            p.requires_grad_(False)
        self.rank, self.alpha, self.scaling = rank, alpha, alpha / rank
        dev = base.weight.device
        self.lora_A = torch.nn.Parameter(lora_a_init(rank, base.in_features, rng).to(dev))
        self.lora_B = torch.nn.Parameter(torch.zeros((base.out_features, rank), dtype=torch.float32, device=dev))

    def forward(self, x):
        return self.base(x) + Fn.linear(Fn.linear(x, self.lora_A), self.lora_B) * self.scaling


def apply_lora(model, tr, rank, alpha, seed, expect_layers):
    """Freeze the model and wrap the target modules of every decoder layer (protocol 4). `expect_layers`: the
    protocol's 28 in formal and preflight mode; None in smoke mode (the small model has fewer). Returns the paths."""
    if tr.lora_dropout != 0.0:
        raise ImplementationFail("LoRA dropout %r: only dropout 0 is implemented" % tr.lora_dropout)
    if alpha != tr.lora_alpha_per_rank * rank:
        raise ImplementationFail("LoRA alpha %r is not %d * rank" % (alpha, tr.lora_alpha_per_rank))
    layers = model.model.layers
    if expect_layers is not None and len(layers) != expect_layers:
        raise ImplementationFail("model has %d decoder layers; the protocol puts LoRA on all %d" % (len(layers), expect_layers))
    model.requires_grad_(False)
    paths = []
    for li, layer in enumerate(layers):
        for name in tr.lora_modules:
            attn = name in ("q_proj", "k_proj", "v_proj", "o_proj")
            parent = layer.self_attn if attn else layer.mlp
            path = "model.layers.%d.%s.%s" % (li, "self_attn" if attn else "mlp", name)
            setattr(parent, name, LoRALinear(getattr(parent, name), rank, alpha, FZ.rng_rule(seed, "lora_A:%s" % path)))
            paths.append(path)
    return paths


def trainable_parameters(model):
    return [p for p in model.parameters() if p.requires_grad]


def count_parameters(model, trainable_only=False):
    """Number of scalars (parameters() lists a tied embedding / lm_head once)."""
    return sum(p.numel() for p in model.parameters() if p.requires_grad or not trainable_only)


def make_optimizer(params, tr, peak_lr, weight_decay):
    """AdamW (betas, eps of the contract); weight decay only on 2-D parameters (B7)."""
    groups = [{"params": [p for p in params if p.ndim == 2], "weight_decay": weight_decay},
              {"params": [p for p in params if p.ndim != 2], "weight_decay": 0.0}]
    return torch.optim.AdamW(groups, lr=peak_lr, betas=tr.betas, eps=tr.eps)


def state_sha256(module):
    """B25: SHA-256 over the state dict (sorted names; name, dtype, shape and the raw bytes of each tensor)."""
    h = hashlib.sha256()
    sd = module.state_dict()
    for name in sorted(sd):
        t = sd[name].detach().to("cpu").contiguous()
        h.update(name.encode("utf-8") + b"\0" + str(t.dtype).encode() + b"\0" + str(tuple(t.shape)).encode() + b"\0")
        h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def tensors_sha256(tensors):
    """SHA-256 of a {name: tensor} dict with the state_sha256 layout (the adapter of an L checkpoint)."""
    class _M:
        def state_dict(self):
            return tensors
    return state_sha256(_M())


def params_sha256(named_params):
    h = hashlib.sha256()
    for name, t in sorted(named_params, key=lambda x: x[0]):
        h.update(name.encode("utf-8") + b"\0" + t.detach().to("cpu").contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def make_base_copy(model):
    """Arm A's frozen base copy: a deep copy of the model before training, no trainable parameter, eval mode."""
    base = copy.deepcopy(model)
    base.requires_grad_(False)
    base.eval()
    if count_parameters(base, trainable_only=True):
        raise ImplementationFail("the base copy has trainable parameters")
    return base


def prepare(model, spec, contract, mode):
    """Set what is trainable: every parameter (F, A, S, Y, Z0, P+), or the LoRA adapter (L). Returns notes."""
    m = contract.methods[spec.method]
    notes = []
    if spec.method == "L":
        expect = None if mode.smoke else contract.training.lora_layers
        if expect is None:
            notes.append("smoke: LoRA layer-count check (all %d layers) skipped; the small model has %d layers" % (
                contract.training.lora_layers, len(model.model.layers)))
        apply_lora(model, contract.training, m.lora_rank, m.lora_alpha, spec.seed, expect)
    else:
        model.requires_grad_(True)
    return notes


# ------------------------------------------------------------------------------------------------- checkpoints (6.7)

def save_reasons(spec, contract, k, j, acqs):
    """Protocol 6.7 at the dose point of pass k (index j for a curve; None for a control's last pass), with acqs =
    a_1..a_j of the curve so far: the reasons to save, empty when the checkpoint is not saved. Curves: the targets of
    iso.should_save; F also at d0 (G0.8, T1). Controls: always at their last pass."""
    out = []
    if contract.methods[spec.method].curve:
        out += ["6.7 t=%s" % t for t in ISO.should_save(acqs, j, contract.dose.targets, contract.dose.tau_dev)]
        if spec.method == "F" and k == contract.dose.d0:
            out.append("always: F at d0")
    else:
        out.append("always: %s final" % spec.method)
    return out


def dose_point_handler(spec, contract, evaluate, acquisition, ckpt_dir, base_state_sha256=None, disk_check=None):
    """The on_dose_point callback of one run (protocol 6.3, 6.7): evaluate(model) gives the DEV evaluation of the dose
    point, acquisition(evaluation) its Acq (exact); the decision of 6.7 is made in place from a_1..a_j of this run
    (save_reasons) and the checkpoint saved when there is a reason (save_checkpoint; disk_check is ST18). Each call
    returns {"evaluation", "acq", "save_reasons", "checkpoint"}; the callback's attribute `acquisitions` holds the
    curve so far."""
    acqs = []

    def handle(event):
        ev = evaluate(event["model"])
        a = acquisition(ev)
        if type(a) is not Fraction and type(a) is not int:          # protocol 6.4 2a: Acq is exact (no float)
            raise ImplementationFail("%s: Acq %r is not an exact fraction (protocol 6.4 2a)" % (spec.name, a))
        a = Fraction(a)
        j = event["dose_index"]
        if j is not None:
            acqs.append(a)
            if len(acqs) != j:
                raise ImplementationFail("%s: dose point %d evaluated out of order" % (spec.name, j))
        reasons = save_reasons(spec, contract, event["pass"], j, acqs)
        ck = (save_checkpoint(event["model"], spec, event["pass"], ckpt_dir, base_state_sha256=base_state_sha256,
                              disk_check=disk_check) if reasons else None)
        return {"evaluation": ev, "acq": str(a), "save_reasons": reasons, "checkpoint": ck}

    handle.acquisitions = acqs
    return handle


def checkpoint_name(spec, k):
    return "%s-pass%02d" % (spec.name, k)


def adapter_state(model):
    """The LoRA adapter tensors of an L model ({state_dict name: tensor}, names ending in lora_A / lora_B)."""
    sd = model.state_dict()
    out = {n: t.detach().to("cpu").clone() for n, t in sd.items() if n.rsplit(".", 1)[-1] in LORA_KEYS}
    if not out:
        raise ImplementationFail("the model has no LoRA adapter")
    return out


def save_checkpoint(model, spec, k, ckpt_dir, base_state_sha256=None, disk_check=None):
    """Save the checkpoint of pass k (protocol 6.7): L -> {"adapter": the LoRA tensors, "base_state_sha256"}; every
    other method -> {"state_dict": the full float32 state dict}. Written to a temporary file and renamed. disk_check
    (compute.check_disk, ST18) runs before. Returns {name, path, state_sha256 (B25, of the whole model), and for L
    adapter_sha256, base_state_sha256}. Nothing is deleted."""
    if disk_check is not None:
        disk_check(ckpt_dir)
    d = Path(ckpt_dir)
    d.mkdir(parents=True, exist_ok=True)
    name = checkpoint_name(spec, k)
    path = d / ("%s.pt" % name)
    if path.exists():
        raise ImplementationFail("checkpoint %s exists; checkpoints are not overwritten" % path)
    t0 = time.perf_counter()
    info = {"name": name, "path": str(path), "method": spec.method, "seed": spec.seed, "pass": k}
    if spec.method == "L":
        if not isinstance(base_state_sha256, str) or not FZ.HEX64.fullmatch(base_state_sha256):
            raise ImplementationFail("an L checkpoint needs the base state_sha256")
        adapter = adapter_state(model)
        payload = {"kind": "lora_adapter", "adapter": adapter, "base_state_sha256": base_state_sha256}
        info.update(adapter_sha256=tensors_sha256(adapter), base_state_sha256=base_state_sha256)
    else:
        # the state dict as it is: tensors that share storage (the tied embedding and lm_head) stay shared, so
        # torch.save writes them once (a per-key copy would write the 151936 x 2048 embedding twice)
        sd = model.state_dict()
        if any(t.dtype != torch.float32 for t in sd.values() if t.is_floating_point()):
            raise ImplementationFail("a full checkpoint is float32 (protocol 6.7)")
        payload = {"kind": "full", "state_dict": sd}
    tmp = path.with_suffix(".pt.tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)
    info["state_sha256"] = state_sha256(model)
    info["bytes"] = path.stat().st_size
    info["seconds"] = time.perf_counter() - t0
    return info


def reload_checkpoint(path, load_base, contract, spec, mode):
    """Rebuild the model of a checkpoint: load_base() returns a fresh base model (N). Full checkpoints load their
    state dict (strict). L: the base must have the stored base_state_sha256; the LoRA modules are applied as in
    training and the adapter loaded (exactly the adapter keys). Returns (model in eval mode, state_sha256)."""
    payload = torch.load(path, map_location="cpu", weights_only=True)
    model = load_base()
    if payload["kind"] == "full":
        if spec.method == "L":
            raise ImplementationFail("%s: an L checkpoint holds only the adapter" % path)
        model.load_state_dict(payload["state_dict"], strict=True)
    elif payload["kind"] == "lora_adapter":
        if spec.method != "L":
            raise ImplementationFail("%s: an adapter checkpoint for method %s" % (path, spec.method))
        got = state_sha256(model)
        if got != payload["base_state_sha256"]:
            raise ImplementationFail("%s: the base model has state_sha256 %s, the checkpoint was trained on %s" % (
                path, got, payload["base_state_sha256"]))
        prepare(model, spec, contract, mode)
        keys = set(adapter_state(model))
        if keys != set(payload["adapter"]):
            raise ImplementationFail("%s: adapter keys differ from the model's LoRA keys" % path)
        missing, unexpected = model.load_state_dict(payload["adapter"], strict=False)
        if unexpected or set(missing) & keys:
            raise ImplementationFail("%s: adapter does not load (%s, %s)" % (path, unexpected, sorted(set(missing) & keys)))
    else:
        raise ImplementationFail("%s: unknown checkpoint kind %r" % (path, payload.get("kind")))
    model.eval()
    return model, state_sha256(model)


# --------------------------------------------------------------------------------------------- one training run

@dataclass
class RunResult:
    spec: RunSpec
    mode: str
    steps_run: int
    trainable: int
    params_forward: int
    warmup_steps: int
    steps_per_pass: int
    log: list = field(default_factory=list)          # one dict per step
    dose_points: list = field(default_factory=list)  # one dict per evaluation (the callback's return value + accounting)
    frozen_sha256_before: str = None                 # L: frozen base parameters; A: the base copy
    frozen_sha256_after: str = None
    fact_tokens: int = 0
    anchor_tokens: int = 0
    wall_seconds: float = 0.0
    notes: list = field(default_factory=list)


def _finite(x, what, spec, step):
    if not math.isfinite(x):
        raise NonFinite("%s: %s is %r at step %d" % (spec.name, what, x, step), [x])
    return x


def _sync(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)


def _rng_state(device):
    st = {"cpu": torch.get_rng_state()}
    if torch.device(device).type == "cuda":
        st["cuda"] = torch.cuda.get_rng_state(device)
    return st


def _same_rng(a, b):
    return a.keys() == b.keys() and all(torch.equal(a[k], b[k]) for k in a)


def release_gradients(params, device):
    """Review Gate ruling 2026-12-02, item 3b: before a dose-point evaluation, the gradients of the last step are set
    to None (the next step sets them to None before its backward pass anyway, so they are never read again) and the
    device cache is released (torch.cuda.empty_cache). The parameters, the optimizer state and the random streams are
    not touched."""
    for p in params:
        p.grad = None
    if torch.device(device).type == "cuda":
        torch.cuda.empty_cache()


def _versions(params, opt):
    """The identity and in-place version counter of every trainable parameter and every optimizer state tensor: an
    in-place change of any of them during the evaluation changes this (checked around every dose point)."""
    out = [(id(p), p._version) for p in params]
    for p in params:
        for k, t in sorted(opt.state.get(p, {}).items()):
            if torch.is_tensor(t):
                out.append((id(p), k, id(t), t._version))
    return out


def accounting(contract, result, params_forward, step):
    """Protocol 11 (Pilot section 10, B18): cumulative fact and anchor tokens, steps, FLOPs and training wall-clock
    (the dose-point evaluations excluded; their seconds are recorded with each dose point)."""
    c = contract.compute
    out = {"steps": step, "fact_tokens": result.fact_tokens, "params_forward": params_forward,
           "train_flops": c.train_flops * params_forward * result.fact_tokens, "wall_seconds": result.wall_seconds}
    if spec_has_anchor(result.spec):
        out["anchor_tokens"] = result.anchor_tokens
        out["anchor_flops"] = (c.forward_flops + c.train_flops) * params_forward * result.anchor_tokens
    return out


def spec_has_anchor(spec):
    return spec.method == "A"


def train_run(model, tok, data, spec, contract, mode, device, on_dose_point=None, log_fn=None, margin=None):
    """Train `model` in place for one run. `data`: {file name: rows} of the data directory. At every dose point
    (after the last step of pass k) on_dose_point(event) is called with the model in eval mode inside
    torch.no_grad(); event = {"spec", "pass", "dose_index", "step", "model", "accounting"}; its return value (a dict)
    is stored in RunResult.dose_points with the accounting. The call must not change any random stream, parameter or
    optimizer state tensor (checked: the random states, and the identity and in-place version of every trainable
    parameter and optimizer state tensor) and returns the model to training mode. Before the call the last step's
    tensors and gradients are released and the device cache emptied, after it the cache is emptied again (Review Gate
    ruling 2026-12-02, item 3b; release_gradients). In preflight mode (mode.timing_only) with a callback, it is called
    once after the last preflight step, on the same code path, with dose_index None (ruling item 4, V1-I34). Raises
    NonFinite (ST6) on a non-finite loss, KL or gradient norm. A run of
    section 10 step 6 or later (F, S, Y, L, A; not the preflight, mode.timing_only) needs `margin`, the stops.MarginGuard of the
    committed and pushed MARGIN_RECORD (stops.require_margin_record); without it the run is refused before anything is
    trained (prevents ST15; V1-I18)."""
    tr, m = contract.training, contract.methods[spec.method]
    if spec.method in STEP6_METHODS and not mode.timing_only and not isinstance(margin, STP.MarginGuard):
        raise ProtocolStop(None, "BLOCKED", "%s refused (prevents ST15): training from section 10 step 6 needs the "
                           "committed and pushed MARGIN_RECORD (stops.require_margin_record)" % spec.name)
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU (protocol section 0)" % mode.name)
    if mode.timing_only and spec.method not in CURVES:
        raise ImplementationFail("preflight runs F, L and A only (protocol 10 step 2), not %s" % spec.method)
    if spec.seed not in m.seeds:
        raise ImplementationFail("%s: seed %d is not a seed of %s" % (spec.name, spec.seed, spec.method))
    spp = mode.pass_steps(tr.steps_per_pass)
    warm = tr.warmup_steps if not mode.smoke else spp
    rows_all = data[m.corpus]
    if len(rows_all) != tr.corpus_rows[m.corpus]:
        raise ImplementationFail("%s: %s has %d rows, the protocol %d" % (spec.name, m.corpus, len(rows_all),
                                                                         tr.corpus_rows[m.corpus]))
    rows = rows_all[:spp * m.batch]
    notes = prepare(model, spec, contract, mode)
    if mode.smoke:
        notes.append("smoke: %d steps per pass (first %d rows of %s), warmup %d steps" % (spp, len(rows), m.corpus, warm))
    params = trainable_parameters(model)
    result = RunResult(spec=spec, mode=mode.name, steps_run=0, trainable=count_parameters(model, True),
                       params_forward=count_parameters(model), warmup_steps=warm, steps_per_pass=spp, notes=notes)
    if spec.method == "L":
        result.frozen_sha256_before = params_sha256([(n, p) for n, p in model.named_parameters() if not p.requires_grad])
    base = None
    if spec.method == "A":
        base = make_base_copy(model)
        result.frozen_sha256_before = state_sha256(base)
        anchors = [r["ids"] for r in data[ANCHOR_FILE]]
        if len(anchors) != tr.anchor_n_docs:
            raise ImplementationFail("anchor_text.jsonl has %d documents, the protocol %d" % (len(anchors), tr.anchor_n_docs))
    seqs = encode_corpus(tok, rows, tr.endoftext_id)
    plan = schedule(len(seqs), m.batch, spec.seed, m.passes, tr.order_purpose)
    if mode.timing_only:
        plan = plan[:mode.preflight_steps]
    if not mode.timing_only:
        points = dose_points(spec.method, contract)
    else:
        # Review Gate ruling 2026-12-02, item 4 (V1-I34): with a callback, the preflight evaluates once after its last
        # step, on the code path of a dose point (index None: not a dose point of the curve)
        points = {plan[-1][1]: None} if on_dose_point is not None else {}
    opt = make_optimizer(params, tr, m.learning_rate, m.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    _sync(device)
    t0 = time.perf_counter()
    paused = 0.0                                     # seconds spent in on_dose_point (not training wall-clock)
    last_of_pass = {k: s for s, k, _ in plan}
    for s, k, idx in plan:
        lr = lr_at(s, m.learning_rate, warm)
        for g in opt.param_groups:
            g["lr"] = lr
        ids, mask = pad_right([seqs[i] for i in idx], tr.endoftext_id, device)
        with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
            logits = model(input_ids=ids, attention_mask=mask).logits
        ce = token_ce(logits, ids, mask)
        loss = ce
        entry = {"step": s, "pass": k, "lr": lr, "rows": list(idx), "fact_tokens": int(mask.sum())}
        if base is not None:
            docs = anchor_docs(s, tr)
            a_ids, a_mask = pad_right([anchors[d] for d in docs], tr.endoftext_id, device)
            with torch.no_grad(), torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                lb = base(input_ids=a_ids, attention_mask=a_mask).logits
            with torch.autocast(device_type=dev_type, dtype=torch.bfloat16):
                lt = model(input_ids=a_ids, attention_mask=a_mask).logits
            kl = anchor_kl(lt, lb, a_mask)
            loss = ce + m.anchor_lambda * kl
            entry.update({"anchor_docs": docs, "anchor_tokens": int(a_mask.sum()), "kl": _finite(kl.item(), "KL", spec, s)})
            result.anchor_tokens += entry["anchor_tokens"]
        entry["ce"] = _finite(ce.item(), "CE", spec, s)
        entry["loss"] = _finite(loss.item(), "loss", spec, s)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        gn = torch.nn.utils.clip_grad_norm_(params, tr.grad_clip_norm)
        entry["grad_norm"] = _finite(float(gn), "gradient norm", spec, s)
        opt.step()
        _sync(device)
        entry["seconds"] = time.perf_counter() - t0 - paused
        result.fact_tokens += entry["fact_tokens"]
        result.log.append(entry)
        result.steps_run = s
        result.wall_seconds = entry["seconds"]
        if log_fn is not None:
            log_fn(entry)
        if k in points and s == last_of_pass[k]:
            acct = accounting(contract, result, result.params_forward, s)
            record = {"pass": k, "dose_index": points[k], "step": s, "accounting": acct}
            if on_dose_point is not None:
                p0 = time.perf_counter()
                before = _rng_state(device)
                # Review Gate ruling 2026-12-02, item 3b: the last step's tensors and gradients are not kept during the
                # evaluation (the next step recomputes all of them); the cache is released before and after it
                logits = ce = loss = lb = lt = kl = None
                release_gradients(params, device)
                versions = _versions(params, opt)
                model.eval()
                with torch.no_grad():
                    out = on_dose_point({"spec": spec, "pass": k, "dose_index": points[k], "step": s, "model": model,
                                         "accounting": acct})
                model.train()
                if torch.device(device).type == "cuda":
                    torch.cuda.empty_cache()
                if not _same_rng(before, _rng_state(device)):
                    raise ImplementationFail("%s: the evaluation at pass %d changed a random stream (protocol 6.3)" % (
                        spec.name, k))
                if _versions(params, opt) != versions:
                    raise ImplementationFail("%s: the evaluation at pass %d changed a parameter or the optimizer state "
                                             "(protocol 6.3)" % (spec.name, k))
                record.update(out or {})
                _sync(device)
                paused += time.perf_counter() - p0
                record["evaluation_seconds"] = time.perf_counter() - p0
            result.dose_points.append(record)
    result.wall_seconds = time.perf_counter() - t0 - paused
    model.eval()
    if spec.method == "L":
        result.frozen_sha256_after = params_sha256([(n, p) for n, p in model.named_parameters() if not p.requires_grad])
    if base is not None:
        result.frozen_sha256_after = state_sha256(base)
        del base
    if result.frozen_sha256_after != result.frozen_sha256_before:
        raise ImplementationFail("%s: frozen parameters changed during training" % spec.name)
    return result


# ------------------------------------------------------------------------------------------- model loading

def load_model(model_dir, device):
    """The pinned model in float32 from a local snapshot directory (formal mode, on the A100; stage C);
    attn_implementation='eager' (B21)."""
    from transformers import AutoModelForCausalLM
    m = AutoModelForCausalLM.from_pretrained(str(model_dir), dtype=torch.float32, attn_implementation="eager",
                                             local_files_only=True)
    return m.to(device).eval()
