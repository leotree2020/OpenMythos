"""SANDBOX：不是证据

The module of SKEL-1 (metrix/skeleton/OWNER_MESSAGE.md part A1, A3): a set of low-rank differences (LoRA) that is
hung on the base model N and taken off again without writing to any parameter tensor of N.

Form (A1). For every target matrix W (a torch.nn.Linear of N; the list comes from the configuration
module_config.json: by default q_proj, k_proj, v_proj, o_proj of every layer's self_attn and gate_proj, up_proj,
down_proj of every layer's mlp, rank 64) the module holds A (rank x in_features) and B (out_features x rank),
float32. Hung on, the Linear's output y = W x becomes y + (alpha / rank) * B (A x): a forward hook on that Linear adds
the difference to its output. The hook reads the Linear's input and output; W itself is never read by the module and
never written. alpha = alpha_per_rank * rank (2 * rank: the E1-V1B convention, contract.training.lora_alpha_per_rank);
dropout 0; B starts at zero (the module starts as the zero module); A starts uniform(-b, b), b = 1 / sqrt(in_features)
(E1-V1B's B5 distribution; the values come from a torch generator seeded by frozen.rng_rule(seed,
'skel:lora_A:<path>'), not from B5's Python stream: 70 million values).

Where the tensors live. The module's parameters are in a LoraModule object outside N's module tree, so N's
state_dict (and train.state_sha256(N)) has the same names and tensors with and without the module. attach() registers
the hooks and sets requires_grad False on every parameter of N (the flags it found are put back by detach()); no
parameter tensor of N is assigned, replaced or written in place.

Bit-for-bit properties (tested in test_skel.py; checked again on the real model by run_skel.py):
  (a) train.state_sha256(N) is the same before attach, while attached, after training the module, after detach;
  (b) after detach() N has no hook of the module left: its logits are those of N bit for bit;
  (c) with the zero module attached and gradients disabled (every evaluation, check and generation runs under
      torch.no_grad) the logits are N's bit for bit: the hook returns torch.where(d != 0, y + d, y), so a coordinate
      whose difference is 0 keeps N's value (y + 0.0 would turn -0.0 into +0.0). With gradients enabled (training
      steps only) the hook returns y + d (the gradient must reach B while B is zero).

The module file (A3; save_module / load_module): torch.save of {kind, format, config (rank, alpha, targets, the
paths and shapes), tensors {"<path>.A", "<path>.B"} (float32, CPU), module_state_sha256 (train.state_sha256 of the
LoraModule), base_state_sha256 (train.state_sha256 of N at training time), base_model (repo, revision),
train_data (the hashes of the training sentences and the streams used), training (what the caller records)}.
Files are written to a temporary name and renamed, never overwritten. load_module computes train.state_sha256 of the
base it is given and REFUSES (ModuleRefused) unless it equals the file's base_state_sha256; it also checks the kind,
the format, every path and shape against the base, and the loaded tensors' module_state_sha256.
"""
import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as Fn

_HERE = Path(__file__).resolve().parent
_SB6 = _HERE.parent / "sandbox" / "sb6"
if str(_SB6) not in sys.path:
    sys.path.insert(0, str(_SB6))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
from metrix_e2b import frozen as FZ          # noqa: E402
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
CONFIG_FILE = _HERE / "module_config.json"
CONFIG_KIND = "skel_lora_module_config"
FILE_KIND = "skel_lora_module"
FILE_FORMAT = 1
ATTN_TARGETS = ("q_proj", "k_proj", "v_proj", "o_proj")
MLP_TARGETS = ("gate_proj", "up_proj", "down_proj")
ALL_TARGETS = ATTN_TARGETS + MLP_TARGETS
ATTACHED_ATTR = "_skel_module_attached"
DTYPE = torch.float32


class ModuleRefused(Exception):
    """A module file is not loaded: the base model is not the one it was trained on, or the file is not a module
    file of this format, or it does not fit the base."""


@dataclass(frozen=True)
class ModuleConfig:
    rank: int
    alpha_per_rank: int
    targets: tuple
    lr_multiple: int            # the LoRA learning rate = lr_multiple x E2B's frozen F learning rate (A2; unverified)
    dropout: float = 0.0

    @property
    def alpha(self):
        return self.alpha_per_rank * self.rank

    @property
    def scaling(self):
        return self.alpha / self.rank

    def record(self):
        return {"rank": self.rank, "alpha_per_rank": self.alpha_per_rank, "alpha": self.alpha,
                "scaling": self.scaling, "targets": list(self.targets), "dropout": self.dropout,
                "learning_rate_multiple_of_F": self.lr_multiple}


def config_from(d):
    """A ModuleConfig from a configuration dict (module_config.json or a module file's config), checked."""
    cfg = ModuleConfig(rank=d["rank"], alpha_per_rank=d["alpha_per_rank"], targets=tuple(d["targets"]),
                       lr_multiple=d["learning_rate_multiple_of_F"], dropout=float(d.get("dropout", 0.0)))
    if type(cfg.rank) is not int or cfg.rank < 1 or type(cfg.alpha_per_rank) is not int or cfg.alpha_per_rank < 1:
        raise ImplementationFail("module configuration: rank %r, alpha_per_rank %r" % (cfg.rank, cfg.alpha_per_rank))
    if not cfg.targets or len(set(cfg.targets)) != len(cfg.targets) or any(t not in ALL_TARGETS for t in cfg.targets):
        raise ImplementationFail("module configuration: targets %r are not distinct names of %r" % (
            cfg.targets, ALL_TARGETS))
    if cfg.dropout != 0.0:
        raise ImplementationFail("module configuration: only dropout 0 is implemented (got %r)" % cfg.dropout)
    if type(cfg.lr_multiple) is not int or cfg.lr_multiple < 1:
        raise ImplementationFail("module configuration: learning_rate_multiple_of_F %r" % (cfg.lr_multiple,))
    return cfg


def load_config(path=CONFIG_FILE):
    """(ModuleConfig, the file's sha256) of the configuration file (the defaults of A1 / A2 are written there)."""
    raw = Path(path).read_bytes()
    d = json.loads(raw.decode("utf-8"))
    if d.get("kind") != CONFIG_KIND or d.get("format") != 1 or d.get("layers") != "all":
        raise ImplementationFail("%s is not a module configuration of format 1 on all layers" % path)
    return config_from(d), hashlib.sha256(raw).hexdigest()


def target_linears(base, targets):
    """[(path, the torch.nn.Linear)] of the target matrices of `base`, in layer order then `targets` order."""
    out = []
    for li, layer in enumerate(base.model.layers):
        for name in targets:
            part = "self_attn" if name in ATTN_TARGETS else "mlp"
            lin = getattr(getattr(layer, part), name)
            if type(lin) is not nn.Linear:
                raise ImplementationFail("model.layers.%d.%s.%s is %s, not torch.nn.Linear" % (
                    li, part, name, type(lin).__name__))
            out.append(("model.layers.%d.%s.%s" % (li, part, name), lin))
    return out


def _key(path):
    return path.replace(".", "__")          # a ParameterDict key cannot hold "."


def _a_init(rank, in_features, seed, path):
    g = torch.Generator(device="cpu")
    g.manual_seed(FZ.rng_rule(seed, "skel:lora_A:%s" % path).getrandbits(62))
    b = 1.0 / math.sqrt(in_features)
    return (torch.rand((rank, in_features), generator=g, dtype=torch.float64) * (2 * b) - b).to(DTYPE)


class LoraModule(nn.Module):
    """The module: A and B of every target matrix (module docstring). `shapes`: {path: (out_features, in_features)}
    in attach order. B is zero and A is zero until init_a() or load: a new LoraModule is the zero module."""

    def __init__(self, config, shapes, device="cpu"):
        super().__init__()
        self.config = config
        self.shapes = {p: (int(o), int(i)) for p, (o, i) in shapes.items()}
        self.A = nn.ParameterDict({_key(p): nn.Parameter(torch.zeros((config.rank, i), dtype=DTYPE, device=device))
                                   for p, (o, i) in self.shapes.items()})
        self.B = nn.ParameterDict({_key(p): nn.Parameter(torch.zeros((o, config.rank), dtype=DTYPE, device=device))
                                   for p, (o, i) in self.shapes.items()})
        self._set_link([], None, None)

    def _set_link(self, handles, base, flags):
        # plain attributes (object.__setattr__): the base model must not become a submodule of the module, nor the
        # module a submodule of the base model (its state_dict must stay N's)
        for k, v in (("_handles", handles), ("_base", base), ("_flags", flags)):
            object.__setattr__(self, k, v)

    @classmethod
    def for_base(cls, base, config):
        """The zero module shaped for `base` (on the base's device); not attached."""
        shapes = {p: (lin.out_features, lin.in_features) for p, lin in target_linears(base, config.targets)}
        return cls(config, shapes, device=next(base.parameters()).device)

    def init_a(self, seed):
        """A of every target from its seeded generator (module docstring); B stays as it is (zero for a new one)."""
        with torch.no_grad():
            for p, (o, i) in self.shapes.items():
                a = self.A[_key(p)]
                a.copy_(_a_init(self.config.rank, i, seed, p).to(a.device))
        return self

    def paths(self):
        return list(self.shapes)

    def n_parameters(self):
        return sum(p.numel() for p in self.parameters())

    def is_zero(self):
        """True when every difference is zero (every B is zero)."""
        return all(not bool(b.any()) for b in self.B.values())

    def tensors(self):
        """{"<path>.A" / "<path>.B": a float32 CPU copy} (the difference tensors of the module file)."""
        out = {}
        for p in self.shapes:
            out["%s.A" % p] = self.A[_key(p)].detach().to("cpu", copy=True)
            out["%s.B" % p] = self.B[_key(p)].detach().to("cpu", copy=True)
        return out

    def state_sha256(self):
        return T.state_sha256(self)

    # ---- hanging on and taking off
    @property
    def attached(self):
        return self._base is not None

    def _hook(self, path):
        a, b, scaling = self.A[_key(path)], self.B[_key(path)], self.config.scaling

        def hook(module, args, output):
            d = Fn.linear(Fn.linear(args[0], a), b) * scaling
            if torch.is_grad_enabled():
                return output + d
            return torch.where(d != 0, output + d, output)
        return hook

    def attach(self, base):
        """Hang the module on `base` (module docstring). One module per base at a time."""
        if self.attached:
            raise ImplementationFail("this module is already attached")
        if attached_module(base) is not None:
            raise ImplementationFail("the base model already has a module attached (detach it first)")
        lins = target_linears(base, self.config.targets)
        got = {p: (lin.out_features, lin.in_features) for p, lin in lins}
        if got != self.shapes:
            raise ImplementationFail("the module's matrices do not fit the base model (paths or shapes differ)")
        dev = next(base.parameters()).device
        if any(p.device != dev for p in self.parameters()):
            raise ImplementationFail("the module is not on the base model's device %s" % dev)
        flags = [(p, p.requires_grad) for p in base.parameters()]
        for p, _ in flags:
            p.requires_grad_(False)
        self._set_link([lin.register_forward_hook(self._hook(path)) for path, lin in lins], base, flags)
        object.__setattr__(base, ATTACHED_ATTR, self)
        return self

    def detach(self):
        """Take the module off: its hooks removed, the requires_grad flags of the base put back. The module keeps
        its tensors and can be attached again."""
        if not self.attached:
            raise ImplementationFail("this module is not attached")
        for h in self._handles:
            h.remove()
        for p, flag in self._flags:
            p.requires_grad_(flag)
        object.__setattr__(self._base, ATTACHED_ATTR, None)
        self._set_link([], None, None)
        return self


def attached_module(base):
    """The module attached to `base`, or None."""
    return base.__dict__.get(ATTACHED_ATTR)


# ------------------------------------------------------------------------------------------------ the module file

def file_sha256(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def data_sha256(obj):
    """SHA-256 of the canonical JSON of `obj` (frozen.canonical_bytes)."""
    return FZ.sha256_hex(FZ.canonical_bytes(obj))


def train_data_record(batch_rows, seqs):
    """The hashes of the training data of a module (A3): per batch the sha256 of its training sentences (fact_id and
    text, train_F order) and of their token id sequences (train.encode_batches), and the row counts."""
    out = {}
    for b in ("batch1", "batch2"):
        out[b] = {"rows": len(batch_rows[b]),
                  "sentences_sha256": data_sha256([[r["fact_id"], r["text"]] for r in batch_rows[b]]),
                  "token_ids_sha256": data_sha256([list(s) for s in seqs[b]])}
    return out


def save_module(module, path, base_state_sha256, base_model, train_data, training):
    """Write the module file (module docstring). `base_state_sha256`: train.state_sha256 of N at training time (the
    caller computed it on the base the module was trained on); `base_model`: {"repo", "revision"} or a smoke note;
    `train_data`: train_data_record plus what the caller adds (seed, stages, stop steps); `training`: free record
    (JSON-ready). Returns {path, sha256 (of the file), bytes, module_state_sha256, base_state_sha256}."""
    path = Path(path)
    if path.exists():
        raise ImplementationFail("module file %s exists; module files are not overwritten" % path)
    if not isinstance(base_state_sha256, str) or len(base_state_sha256) != 64:
        raise ImplementationFail("a module file needs the state_sha256 of its base model")
    path.parent.mkdir(parents=True, exist_ok=True)
    msha = module.state_sha256()
    payload = {"kind": FILE_KIND, "format": FILE_FORMAT, "label": SD.SANDBOX_LABEL,
               "config": dict(module.config.record(), paths=module.paths(),
                              shapes={p: list(s) for p, s in module.shapes.items()}),
               "tensors": module.tensors(), "module_state_sha256": msha,
               "base_state_sha256": base_state_sha256, "base_model": json.loads(json.dumps(base_model)),
               "train_data": json.loads(json.dumps(train_data)), "training": json.loads(json.dumps(training))}
    tmp = Path(str(path) + ".tmp")
    torch.save(payload, tmp)
    os.replace(tmp, path)
    return {"path": str(path), "sha256": file_sha256(path), "bytes": path.stat().st_size,
            "module_state_sha256": msha, "base_state_sha256": base_state_sha256}


def read_payload(path):
    """The content of a module file of either form (a dict with its "kind": this LoRA form, or skel_delta's
    "delta_bits"; SKEL-2: skel_modes.open_mode reads the file once and dispatches on the kind). No base model
    involved; the kind is not checked here."""
    try:
        payload = torch.load(path, map_location="cpu", weights_only=True)
    except Exception as e:                       # noqa: BLE001 -- any unreadable file is refused
        raise ModuleRefused("%s cannot be read as a module file (%s: %s)" % (path, type(e).__name__, e)) from e
    if not isinstance(payload, dict):
        raise ModuleRefused("%s is not a module file (no dictionary)" % path)
    return payload


def read_module_file(path, payload=None):
    """The payload of a LoRA module file (kind and format checked; no base model involved). `payload`: the file's
    content when the caller has read it already (read_payload)."""
    if payload is None:
        payload = read_payload(path)
    if payload.get("kind") != FILE_KIND or payload.get("format") != FILE_FORMAT:
        raise ModuleRefused("%s is not a module file of kind %s, format %d" % (path, FILE_KIND, FILE_FORMAT))
    return payload


def load_module(path, base, payload=None):
    """Load a module file for `base` (module docstring): REFUSES (ModuleRefused) unless train.state_sha256(base)
    equals the file's base_state_sha256. `payload`: as read_module_file. Returns (the LoraModule on the base's
    device, not attached; the record {path, sha256, bytes, base_state_sha256, module_state_sha256, config,
    train_data, training, base_model})."""
    if attached_module(base) is not None:
        raise ImplementationFail("the base model has a module attached: its state is checked without one")
    payload = read_module_file(path, payload)
    want = payload.get("base_state_sha256")
    got = T.state_sha256(base)
    if got != want:
        raise ModuleRefused("%s was trained on a base model with state_sha256 %s; this base model has %s: the "
                            "module is not loaded (a module belongs to one base model; a new base needs a new "
                            "module)" % (path, want, got))
    cfg = config_from(dict(payload["config"], learning_rate_multiple_of_F=payload["config"][
        "learning_rate_multiple_of_F"]))
    shapes = {p: tuple(payload["config"]["shapes"][p]) for p in payload["config"]["paths"]}
    fit = {p: (lin.out_features, lin.in_features) for p, lin in target_linears(base, cfg.targets)}
    if fit != shapes or list(fit) != list(shapes):
        raise ModuleRefused("%s: the module's paths or shapes are not the base model's target matrices" % path)
    module = LoraModule(cfg, shapes, device=next(base.parameters()).device)
    tensors = payload["tensors"]
    if sorted(tensors) != sorted("%s.%s" % (p, x) for p in shapes for x in ("A", "B")):
        raise ModuleRefused("%s: the tensors are not A and B of every path" % path)
    with torch.no_grad():
        for p in shapes:
            for x, table in (("A", module.A), ("B", module.B)):
                t, dst = tensors["%s.%s" % (p, x)], table[_key(p)]
                if t.dtype != DTYPE or tuple(t.shape) != tuple(dst.shape):
                    raise ModuleRefused("%s: tensor %s.%s is %s %s" % (path, p, x, t.dtype, tuple(t.shape)))
                dst.copy_(t.to(dst.device))
    msha = module.state_sha256()
    if msha != payload.get("module_state_sha256"):
        raise ModuleRefused("%s: the loaded tensors have module_state_sha256 %s, the file records %s" % (
            path, msha, payload.get("module_state_sha256")))
    rec = {"path": str(path), "sha256": file_sha256(path), "bytes": Path(path).stat().st_size,
           "base_state_sha256": want, "base_state_sha256_now": got, "module_state_sha256": msha,
           "config": payload["config"],
           "train_data": payload["train_data"], "training": payload["training"],
           "base_model": payload["base_model"]}
    return module, rec
