"""Training of METRIX E1-V1B: the main runs F, A, L, F@d0, the L selection, the controls S, Y, Z0, P+ and the GPU
trial arms.

v1b protocol 4 (arms; L's learning rate selected by 6.9), 6.3 (warmup then constant learning rate; two-stage
learning-quantity checks after the optimizer update of the check step, under model.eval() / torch.no_grad() in float32
without autocast, changing no parameter, gradient, optimizer state or random stream; at every s_t a checkpoint and a
full DEV evaluation in place; stop after the first check with a_q >= 0.80 or after the check at S_max = 240; F@d0:
330 steps, no checks, a full DEV evaluation and a checkpoint at the end), 6.7 (checkpoints: every s_t of a main run,
F@d0, S, Y, P+, Z0 final; none for the L selection; L stores only its adapter and the base state_sha256), 6.9 (L
selection: seed 404, the two candidates, checks only), 10 step T (GPU trial: seed 909, 12 steps, checks at 3, 6, 9,
12, a forced save and full DEV evaluation after the check at 6), 11 (training contract), 13 ST6 (a non-finite value:
IMPLEMENTATION_FAIL), ST18 (disk before a save, compute.check_disk). v1 interpretations B1 (steps numbered 1..), B3
(order per pass), B4 (token-weighted CE), B5, B6, B7 (weight decay on 2-D parameters), B25 (state_sha256). Every
number comes from metrix_e1v1b.contract; the check schedule and the s_t decisions from metrix_e1v1b.iso.

  arm       code  corpus          batch  length                       trainable / loss
  F         F     train_F.jsonl   8      to a_q >= 0.80, <= 240       all parameters / CE
  A         A     train_F.jsonl   8      to a_q >= 0.80, <= 240       all parameters / CE + lambda KL (4 anchor docs)
  L         L     train_F.jsonl   8      to a_q >= 0.80, <= 240       LoRA A, B (base frozen) / CE
  L_select  L     train_F.jsonl   8      to a_q >= 0.80, <= 240       as L, seed 404, lr 1e-4 or 3e-4, checks only
  F_d0      F     train_F.jsonl   8      330 (11 passes)              as F, no checks
  S, Y      F     train_S / _Y    8, 16  330 (11 passes)              as F
  Z0, P+    F     train_F.jsonl   8      60 (2 passes), 330 (11)      lr 0 / lr 1e-4, wd 0.1
  trial_*   F/L/A train_F.jsonl   8      12                           the trial arms of 10 step T, seed 909

Events of a run (train_run's on_event, each inside the guard of event_window): "check" (returns {"a_q": exact}),
"s_t" (after a check that first crosses some t: save + full DEV evaluation), "forced" (GPU trial: after the check at
step 6), "end" (F@d0, S, Y, Z0, P+: after the last step), and in preflight mode one "check" and one "s_t" (memory,
V1-I34) after the last preflight step.

Modes (mode.py): formal trains only on the GPU with the contract's steps; smoke reads fewer rows per pass (the first
steps_per_pass x batch rows of the corpus form each pass; the warmup is the first pass, as in formal mode); its F@d0,
S, Y, Z0, P+ run their passes of steps_per_pass steps, its checked runs keep the protocol's check steps and S_max;
preflight runs exactly the first contract.preflight_steps steps of F, L or A.

Copied from metrix/e1-v1/src/metrix_e1v1/train.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: the run plan,
the length and the events of a run; the tensors, LoRA, optimizer, hashing, checkpoint and reload code are v1's.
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

from . import contract as C
from . import frozen as FZ
from . import iso as ISO
from . import stops as STP
from .errors import ImplementationFail, ProtocolStop

ANCHOR_FILE = "anchor_text.jsonl"
MAIN = C.MAIN                                # F, A, L in the order of protocol 10 a
CONTROLS = ("S", "Y", "Z0", "P+")
TRIAL = ("trial_F", "trial_L", "trial_A")
PREFLIGHT_METHODS = ("F", "L", "A")          # protocol 10 step 2
# protocol 10 steps 6, 7a, 8: trained only after the MARGIN_RECORD (ST15)
STEP6_METHODS = ("F_d0", "S", "Y", "L_select", "F", "A", "L")
LORA_KEYS = ("lora_A", "lora_B")


class NonFinite(ProtocolStop):
    """Protocol 13 ST6 with section 11: a non-finite value in a training run or an evaluation stops that run; every
    curve and control is a used run, so the status is IMPLEMENTATION_FAIL."""

    def __init__(self, message, values=()):
        super().__init__("ST6", "IMPLEMENTATION_FAIL", message)
        self.values = list(values)


# ------------------------------------------------------------------------------------------------ run plan (10)

def lr_label(lr):
    return "%g" % lr


@dataclass(frozen=True)
class RunSpec:
    method: str                     # the arm (contract.methods)
    seed: int
    lr: float = None                # L (the rate selected by 6.9), L_select and trial_L (the candidate)

    @property
    def code(self):
        return C.CODE[self.method]

    @property
    def name(self):
        if self.method in ("L_select", "trial_L"):    # two runs of one method that differ only in the rate
            return "%s-lr%s-seed%d" % (self.method, lr_label(self.lr), self.seed)
        return "%s-seed%d" % (self.method, self.seed)


def learning_rate(spec, contract):
    """The peak learning rate of a run: the contract's (spec.lr None or equal to it); L and L_select: spec.lr, an L
    candidate of protocol 6.9 (L: the selected one); the GPU trial arms: spec.lr, the rate of 10 step T for the code."""
    m = contract.methods[spec.method]
    if spec.method in TRIAL:
        allowed = tuple(lr for code, lr in contract.gpu_trial.arms if code == spec.code)
    elif m.learning_rate is None:
        allowed = contract.l_selection.candidates
    else:
        allowed = (m.learning_rate,)
    lr = spec.lr if spec.lr is not None else m.learning_rate
    if lr is None or lr not in allowed:
        raise ImplementationFail("%s: learning rate %r is not one of %r" % (spec.name, lr, allowed))
    return lr


def run_plan(contract):
    """The training runs of the formal run in the order of v1b section 10 (upper bound 26): step 4 Z0, P+ (3 seeds
    each); step 6 F@d0 seed 101 (ST3), 202, 303, S, Y; step 7a the L selection (1e-4, then 3e-4, seed 404); step 8 the
    main F, A, L (seeds 101, 202, 303; L with the rate of 6.9, set when its runs start; none when L is EXCLUDED)."""
    seeds = contract.training_seeds
    plan = [RunSpec(m, s) for m in ("Z0", "P+") for s in contract.methods[m].seeds]
    plan += [RunSpec("F_d0", s) for s in contract.methods["F_d0"].seeds] + [RunSpec(m, s) for m in ("S", "Y")
                                                                            for s in seeds]
    plan += [RunSpec("L_select", contract.l_selection.seed, lr) for lr in contract.l_selection.candidates]
    plan += [RunSpec(m, s) for m in MAIN for s in seeds]
    return plan


def trial_plan(contract):
    """The 4 GPU trial runs (protocol 10 step T) in their order: F 3e-5, L 1e-4, L 3e-4, A 1e-4, seed 909."""
    return [RunSpec("trial_%s" % code, contract.gpu_trial.seed, lr) for code, lr in contract.gpu_trial.arms]


def check_plan_count(plan, fz):
    n = fz.target_space["counts"]["total_training_runs"]
    if len(plan) != n:
        raise ImplementationFail("run plan has %d runs, TARGET_SPACE counts.total_training_runs is %d" % (len(plan), n))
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


def run_length(spec, contract, mode):
    """(steps, passes) of the order schedule of a run: the check arms (main, L selection) and the GPU trial their
    contract length in every mode (S_max 240; 12); F@d0, S, Y, Z0, P+ their passes of the mode's steps per pass
    (formal: 330, 330, 330, 60, 330). Preflight: the first contract.preflight_steps steps."""
    m = contract.methods[spec.method]
    spp = mode.pass_steps(contract.training.steps_per_pass)
    steps = m.max_steps if (m.checks is not None or not mode.smoke) else m.passes * spp
    if mode.timing_only:
        steps = mode.preflight_steps
    return steps, -(-steps // spp)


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
    if spec.code == "L":
        expect = None if mode.smoke else contract.training.lora_layers
        if expect is None:
            notes.append("smoke: LoRA layer-count check (all %d layers) skipped; the small model has %d layers" % (
                contract.training.lora_layers, len(model.model.layers)))
        apply_lora(model, contract.training, m.lora_rank, m.lora_alpha, spec.seed, expect)
    else:
        model.requires_grad_(True)
    return notes


# ------------------------------------------------------------------------------------------------- checkpoints (6.7)

def checkpoint_name(spec, step):
    return "%s-step%03d" % (spec.name, step)


def adapter_state(model):
    """The LoRA adapter tensors of an L model ({state_dict name: tensor}, names ending in lora_A / lora_B)."""
    sd = model.state_dict()
    out = {n: t.detach().to("cpu").clone() for n, t in sd.items() if n.rsplit(".", 1)[-1] in LORA_KEYS}
    if not out:
        raise ImplementationFail("the model has no LoRA adapter")
    return out


def save_checkpoint(model, spec, step, ckpt_dir, base_state_sha256=None, disk_check=None):
    """Save the checkpoint of step `step` (protocol 6.7): L -> {"adapter": the LoRA tensors, "base_state_sha256"}; every
    other method -> {"state_dict": the full float32 state dict}. Written to a temporary file and renamed. disk_check
    (compute.check_disk, ST18) runs before. Returns {name, path, state_sha256 (B25, of the whole model), and for L
    adapter_sha256, base_state_sha256}. Nothing is deleted."""
    if disk_check is not None:
        disk_check(ckpt_dir)
    d = Path(ckpt_dir)
    d.mkdir(parents=True, exist_ok=True)
    name = checkpoint_name(spec, step)
    path = d / ("%s.pt" % name)
    if path.exists():
        raise ImplementationFail("checkpoint %s exists; checkpoints are not overwritten" % path)
    t0 = time.perf_counter()
    info = {"name": name, "path": str(path), "method": spec.method, "seed": spec.seed, "step": step}
    if spec.code == "L":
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
        if spec.code == "L":
            raise ImplementationFail("%s: an L checkpoint holds only the adapter" % path)
        model.load_state_dict(payload["state_dict"], strict=True)
    elif payload["kind"] == "lora_adapter":
        if spec.code != "L":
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
    learning_rate: float
    steps_run: int
    trainable: int
    params_forward: int
    warmup_steps: int
    steps_per_pass: int
    log: list = field(default_factory=list)          # one dict per step
    checks: list = field(default_factory=list)       # one dict per learning-quantity check (6.3): step, a_q, ...
    events: list = field(default_factory=list)       # one dict per save / full DEV evaluation (s_t, forced, end, ...)
    q0: int = None                                   # the step of the first check with a_q >= 0.50 (6.3)
    stop_step: int = None
    stop_reason: str = None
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
    """Review Gate ruling 2026-12-02, item 3b (v1 stage D; kept, Task Order 1.2b): before an evaluation inside the
    training loop, the gradients of the last step are set to None (the next step sets them to None before its backward
    pass anyway, so they are never read again) and the device cache is released (torch.cuda.empty_cache). The
    parameters, the optimizer state and the random streams are not touched."""
    for p in params:
        p.grad = None
    if torch.device(device).type == "cuda":
        torch.cuda.empty_cache()


def _versions(params, opt):
    """The identity and in-place version counter of every trainable parameter and every optimizer state tensor: an
    in-place change of any of them during an evaluation changes this (checked around every event)."""
    out = [(id(p), p._version) for p in params]
    for p in params:
        for k, t in sorted(opt.state.get(p, {}).items()):
            if torch.is_tensor(t):
                out.append((id(p), k, id(t), t._version))
    return out


def _memory_start(device):
    if torch.device(device).type == "cuda":
        torch.cuda.synchronize(device)
        torch.cuda.reset_peak_memory_stats(device)


def _memory_end(device):
    if torch.device(device).type != "cuda":
        return None
    torch.cuda.synchronize(device)
    return {"max_memory_allocated": int(torch.cuda.max_memory_allocated(device)),
            "max_memory_reserved": int(torch.cuda.max_memory_reserved(device))}


def accounting(contract, result, params_forward, step):
    """Protocol 6.3 / 11 (Pilot section 10, B18): cumulative fact and anchor tokens, steps, FLOPs and training
    wall-clock (the checks and evaluations excluded; their seconds are recorded with each of them)."""
    c = contract.compute
    out = {"steps": step, "fact_tokens": result.fact_tokens, "params_forward": params_forward,
           "train_flops": c.train_flops * params_forward * result.fact_tokens, "wall_seconds": result.wall_seconds}
    if spec_has_anchor(result.spec):
        out["anchor_tokens"] = result.anchor_tokens
        out["anchor_flops"] = (c.forward_flops + c.train_flops) * params_forward * result.anchor_tokens
    return out


def spec_has_anchor(spec):
    return spec.code == "A"


def check_schedule(spec, contract, mode):
    """The check schedule of a run (protocol 6.3; 10 step T): two-stage for the main runs and the L selection, the
    trial's fixed steps for the GPU trial, none for F@d0, S, Y, Z0, P+ and the preflight."""
    m = contract.methods[spec.method]
    if mode.timing_only or m.checks is None:
        return None
    if m.checks == "two_stage":
        return ISO.CheckSchedule(contract.iso)
    if m.checks == "trial":
        return ISO.CheckSchedule(contract.iso, fixed=contract.gpu_trial.check_steps)
    raise ImplementationFail("%s: unknown check kind %r" % (spec.name, m.checks))


def train_run(model, tok, data, spec, contract, mode, device, on_event=None, log_fn=None, margin=None,
              step_memory=False):
    """Train `model` in place for one run. `data`: {file name: rows} of the data directory.

    Events: on_event(event) is called with the model in eval mode inside torch.no_grad(), event = {"kind", "spec",
    "step", "pass", "model", "accounting"} (+ "targets" for "s_t"); its return value (a dict) is stored with the
    accounting and the event's seconds. Kinds:
      "check"      after the optimizer update of every check step q (6.3; the trial's 3, 6, 9, 12): must return
                   {"a_q": the exact check value, ...}; it goes into the run's iso.CheckSchedule, which decides the
                   next check steps, q0 and the stop; stored in RunResult.checks;
      "s_t"        main runs (full_eval "s_t"): right after a check that is the first with a_q >= t for one or more t
                   (event["targets"]): the checkpoint of this step and one full DEV evaluation (6.3, 6.7);
      "forced"     GPU trial: after the check at contract.gpu_trial.forced_after (10 step T);
      "end"        F@d0, S, Y, Z0, P+: after the last step (6.3, 6.7);
      "preflight"  preflight (mode.timing_only): after the last preflight step, "check" first, then this event, on the
                   code path of an s_t (10 step 2; V1-I34).
    The checked runs stop after the check that stops their schedule (a_q >= 0.80, or the check at S_max; the trial's
    last check step). Around every event (one guard per event; Review Gate ruling 2026-12-02 item 3b kept): the last
    step's tensors and gradients released and the device cache emptied before, the cache emptied after; the random
    states and the identity and in-place version of every trainable parameter and optimizer state tensor must be
    unchanged, else IMPLEMENTATION_FAIL (protocol 6.3). The decisions of the schedule read only the a_q values.

    step_memory (GPU trial, 10 step T): reset the CUDA peak counters before each step and record its peaks.
    Raises NonFinite (ST6) on a non-finite loss, KL or gradient norm. A run of section 10 step 6 or later (F@d0, S, Y,
    L_select, F, A, L; not the preflight, mode.timing_only) needs `margin`, the stops.MarginGuard of the committed and
    pushed MARGIN_RECORD (stops.require_margin_record); without it the run is refused before anything is trained
    (prevents ST15; V1-I18)."""
    tr, m = contract.training, contract.methods[spec.method]
    if spec.method in STEP6_METHODS and not mode.timing_only and not isinstance(margin, STP.MarginGuard):
        raise ProtocolStop(None, "BLOCKED", "%s refused (prevents ST15): training from section 10 step 6 needs the "
                           "committed and pushed MARGIN_RECORD (stops.require_margin_record)" % spec.name)
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode trains only on the GPU (protocol section 0)" % mode.name)
    if mode.timing_only and spec.method not in PREFLIGHT_METHODS:
        raise ImplementationFail("preflight runs F, L and A only (protocol 10 step 2), not %s" % spec.method)
    if spec.seed not in m.seeds:
        raise ImplementationFail("%s: seed %d is not a seed of %s" % (spec.name, spec.seed, spec.method))
    sched = check_schedule(spec, contract, mode)
    if (sched is not None or mode.timing_only or m.full_eval is not None) and on_event is None:
        raise ImplementationFail("%s: its checks and evaluations need on_event" % spec.name)
    peak = learning_rate(spec, contract)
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
    result = RunResult(spec=spec, mode=mode.name, learning_rate=peak, steps_run=0, trainable=count_parameters(model, True),
                       params_forward=count_parameters(model), warmup_steps=warm, steps_per_pass=spp, notes=notes)
    if spec.code == "L":
        result.frozen_sha256_before = params_sha256([(n, p) for n, p in model.named_parameters() if not p.requires_grad])
    base = None
    if spec.code == "A":
        base = make_base_copy(model)
        result.frozen_sha256_before = state_sha256(base)
        anchors = [r["ids"] for r in data[ANCHOR_FILE]]
        if len(anchors) != tr.anchor_n_docs:
            raise ImplementationFail("anchor_text.jsonl has %d documents, the protocol %d" % (len(anchors), tr.anchor_n_docs))
    seqs = encode_corpus(tok, rows, tr.endoftext_id)
    steps, passes = run_length(spec, contract, mode)
    plan = schedule(len(seqs), m.batch, spec.seed, passes, tr.order_purpose)[:steps]
    if len(plan) != steps:
        raise ImplementationFail("%s: order schedule has %d steps, the run %d" % (spec.name, len(plan), steps))
    opt = make_optimizer(params, tr, peak, m.weight_decay)
    model.train()
    dev_type = torch.device(device).type
    _sync(device)
    t0 = time.perf_counter()
    paused = [0.0]                                   # seconds spent in events (not training wall-clock)

    def event(kind, s, k, **extra):
        acct = accounting(contract, result, result.params_forward, s)
        p0 = time.perf_counter()
        before = _rng_state(device)
        release_gradients(params, device)
        versions = _versions(params, opt)
        model.eval()
        with torch.no_grad():
            out = on_event(dict(extra, kind=kind, spec=spec, step=s, model=model, accounting=acct, **{"pass": k}))
        model.train()
        if dev_type == "cuda":
            torch.cuda.empty_cache()
        if not _same_rng(before, _rng_state(device)):
            raise ImplementationFail("%s: the %s event at step %d changed a random stream (protocol 6.3)" % (
                spec.name, kind, s))
        if _versions(params, opt) != versions:
            raise ImplementationFail("%s: the %s event at step %d changed a parameter or the optimizer state "
                                     "(protocol 6.3)" % (spec.name, kind, s))
        _sync(device)
        sec = time.perf_counter() - p0
        paused[0] += sec
        record = dict(extra, kind=kind, step=s, accounting=acct)
        record.update(out or {})
        record["event_seconds"] = sec
        return record

    for s, k, idx in plan:
        if step_memory:
            _memory_start(device)
        s0 = time.perf_counter()
        lr = lr_at(s, peak, warm)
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
        # Review Gate ruling 2026-12-02, item 3b: the last step's tensors are not kept into an event (the next step
        # recomputes all of them)
        logits = ce = loss = lb = lt = kl = None
        entry["step_seconds"] = time.perf_counter() - s0
        entry["seconds"] = time.perf_counter() - t0 - paused[0]
        if step_memory:
            entry["memory"] = _memory_end(device)
        result.fact_tokens += entry["fact_tokens"]
        result.log.append(entry)
        result.steps_run = s
        result.wall_seconds = entry["seconds"]
        if log_fn is not None:
            log_fn(entry)
        last = s == plan[-1][0]
        if mode.timing_only:
            if last and on_event is not None:
                result.checks.append(event("check", s, k))
                result.events.append(event("preflight", s, k))
            continue
        if sched is not None and sched.is_check(s):
            rec = event("check", s, k)
            a = rec.get("a_q")
            if type(a) is not Fraction:
                raise ImplementationFail("%s: the check at step %d returned no exact a_q (fractions.Fraction; protocol "
                                         "6.4 rule 9): %r" % (spec.name, s, a))
            crossed = sched.record(s, rec["a_q"])
            rec["first_crossed"] = [ISO.t_label(t) for t in crossed]
            result.checks.append(rec)
            if crossed and m.full_eval == "s_t":
                result.events.append(event("s_t", s, k, targets=[ISO.t_label(t) for t in crossed]))
            if m.full_eval == "trial" and s == contract.gpu_trial.forced_after:
                result.events.append(event("forced", s, k))
            if sched.stopped:
                break
        elif sched is None and m.full_eval == "end" and last:
            result.events.append(event("end", s, k))
    result.wall_seconds = time.perf_counter() - t0 - paused[0]
    if sched is not None:
        if not sched.stopped:
            raise ImplementationFail("%s: training ended at step %d without the stop of protocol 6.3" % (
                spec.name, result.steps_run))
        result.q0 = sched.q0
        result.stop_step = result.steps_run
        q, a = sched.checks[-1]
        result.stop_reason = ("trial steps" if sched.fixed is not None else
                              "a_q >= %s" % ISO.t_label(contract.iso.stop_level) if a >= contract.iso.stop_level else
                              "S_max")
    model.eval()
    if spec.code == "L":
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
