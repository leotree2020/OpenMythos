"""SANDBOX：不是证据

The module of SKEL-2 (metrix/skeleton/OWNER_MESSAGE_2.md part A; the definition of the difference is the one of
metrix/skeleton/OWNER_MESSAGE_2_RULING.md item 1): a full-parameter difference between a trained model and the base
model N, kept as BIT PATTERNS.

Form. For every parameter tensor of the model (torch.nn.Module.named_parameters: a tensor that the model holds under
two names -- the tied lm_head.weight / embed_tokens.weight -- is listed, and handled, once) the module holds one
int32 tensor of the same shape:
    d = (the trained tensor's bits read as int32) - (N's tensor's bits read as int32)      (int32, wrapping)
  hang on  (attach):  the tensor's bits, read as int32, += d   in place (wrapping)
  take off (detach):  the tensor's bits, read as int32, -= d   in place (wrapping)
Addition modulo 2^32 is a group: N + d is the trained tensor bit for bit and (N + d) - d is N bit for bit, for every
value (also -0.0, NaN payloads, infinities), with no copy of N kept. This is why the difference is not the float32
difference trained - N of the first message: float32 N + (trained - N) is not the trained tensor for about 1.5 % of
the values (skel2_reversibility_probe.py; acceptance/2/reversibility_probe_stdout.txt), and no float32 difference
repairs that. The price (accepted by the ruling): d is not a readable numerical difference. A numerical difference
is computed from N's and the trained weights when it is needed (numeric_difference: after attach, the tensor minus
N's tensor).

Where the tensors live. The module's tensors are int32 CPU tensors outside the model (6.9 GB for Qwen3-1.7B: 4 bytes
per value, as a float32 checkpoint); attach / detach move one tensor at a time to the model's device. Unlike the LoRA
module (skel_module.py), this module WRITES the base model's parameter tensors: while it is hung on, the model object
is the trained model (its state_dict and train.state_sha256 are the trained model's); after detach they are N's.

Properties (tested in test_skel2.py on the small random model and on small tensors; checked on the real model by
run_skel2.py with train.state_sha256):
  (a) after attach the model's state_sha256 is the trained model's;
  (b) after detach it is N's;
  (c) with the all-zero difference hung on it is unchanged (also for a tensor holding -0.0: adding the int32 0 keeps
      every bit; float32 x + 0.0 would turn -0.0 into +0.0);
  (d) after three rounds of attach / detach it is N's.

Shared tensors (ruling item 2 i). parameter_tensors() takes named_parameters() (each Parameter object once) and
refuses a model in which two listed parameters share memory (they would be added twice); the names the state_dict
holds beyond the parameters must be other names of a listed parameter (recorded as `aliases`) or buffers, and a
difference is only made between two models whose buffers are bitwise equal (a buffer is not part of the difference).

The module file (A3: the LoRA module file's shell; save_delta / load_delta): torch.save of {kind "delta_bits",
format, label, config (form, dtype, the parameter names and shapes in order, the aliases, the number of values),
tensors {name: int32 CPU tensor}, module_state_sha256 (train.state_sha256 over the difference tensors),
base_state_sha256 (train.state_sha256 of N), trained_state_sha256 (of the trained model), base_model, train_data,
training}. Written and read the way E2B's checkpoints are (metrix_e2b.train.save_checkpoint / reload_checkpoint:
torch.save to a temporary name, os.replace, never overwritten; torch.load(map_location="cpu", weights_only=True)):
those two functions themselves write only {"kind": "full", "state_dict"} and cannot carry the shell, so the same
calls are made here. load_delta computes train.state_sha256 of the base it is given and REFUSES (ModuleRefused)
unless it equals the file's base_state_sha256; it also checks kind, format, names, shapes, dtype and the loaded
tensors' module_state_sha256.
"""
import json
import os
import sys
from pathlib import Path

import torch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import skel_module as SM                     # noqa: E402  (puts sb6, sb4, sb3 and metrix/e2b/src on sys.path)
from metrix_e2b import train as T            # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SM.SD
FILE_KIND = "delta_bits"
FILE_FORMAT = 1
FORM = "int32 bit-pattern difference (trained - N, wrapping) of every parameter tensor"
BITS = torch.int32
VALUE = torch.float32
ModuleRefused = SM.ModuleRefused
ATTACHED_ATTR = SM.ATTACHED_ATTR             # one attribute for both module forms: one module per base at a time


def _bits(t):
    """The tensor's memory read as int32 (a view: writing it writes the tensor)."""
    return t.detach().view(BITS)


def parameter_tensors(model):
    """({name: parameter} in named_parameters order, {other state_dict name: the parameter name it is another name
    of}, [buffer names]) of `model` (module docstring: shared tensors). Refuses a parameter that is not float32 and
    two listed parameters that share memory."""
    params = dict(model.named_parameters())
    seen = {}
    for name, p in params.items():
        if p.dtype != VALUE:
            raise ImplementationFail("parameter %s is %s: the bit-pattern difference is defined on float32" % (
                name, p.dtype))
        if p.numel() == 0:
            continue
        key = p.untyped_storage().data_ptr()
        if key in seen:
            raise ImplementationFail("parameters %s and %s share memory: the difference would be added twice" % (
                seen[key], name))
        seen[key] = name
    by_id = {id(p): name for name, p in params.items()}
    aliases, buffers = {}, []
    owner = dict(model.named_parameters(remove_duplicate=False))
    for name in model.state_dict():
        if name in params:
            continue
        if name in owner and id(owner[name]) in by_id:
            aliases[name] = by_id[id(owner[name])]
        else:
            buffers.append(name)
    return params, aliases, buffers


class DeltaModule:
    """The difference (module docstring). `tensors`: {parameter name: int32 CPU tensor} in the model's
    named_parameters order; `aliases`: {state_dict name: parameter name} of the tied tensors."""

    KIND = FILE_KIND

    def __init__(self, tensors, aliases=None):
        for name, t in tensors.items():
            if t.dtype != BITS or t.device.type != "cpu":
                raise ImplementationFail("difference tensor %s is %s on %s, not int32 on the CPU" % (
                    name, t.dtype, t.device))
        self.tensors = dict(tensors)
        self.aliases = dict(aliases or {})
        self.shapes = {name: tuple(t.shape) for name, t in self.tensors.items()}
        self._base = None

    # ---- making one
    @classmethod
    def between(cls, trained, base):
        """The difference trained - `base` (two models with the same parameters; both left as they are)."""
        tp, t_alias, t_buf = parameter_tensors(trained)
        bp, b_alias, b_buf = parameter_tensors(base)
        if list(tp) != list(bp) or t_alias != b_alias or t_buf != b_buf or \
                any(tp[k].shape != bp[k].shape for k in tp):
            raise ImplementationFail("the two models do not have the same parameters (names, order, shapes, tied "
                                     "names or buffers differ)")
        ts, bs = trained.state_dict(), base.state_dict()
        for name in t_buf:
            x, y = ts[name], bs[name].to(ts[name].device)
            if x.dtype != y.dtype or x.shape != y.shape or not torch.equal(
                    torch.view_as_real(x) if x.is_complex() else x, torch.view_as_real(y) if y.is_complex() else y):
                raise ImplementationFail("buffer %s differs between the two models: a buffer is not part of the "
                                         "difference" % name)
        with torch.no_grad():
            tensors = {k: (_bits(tp[k]) - _bits(bp[k]).to(tp[k].device)).to("cpu") for k in tp}
        return cls(tensors, t_alias)

    @classmethod
    def zeros_for(cls, base):
        """The all-zero difference shaped for `base` (property (c))."""
        params, aliases, _ = parameter_tensors(base)
        return cls({k: torch.zeros(tuple(p.shape), dtype=BITS) for k, p in params.items()}, aliases)

    # ---- what it holds
    def names(self):
        return list(self.tensors)

    def n_parameters(self):
        """The number of values (one int32 per parameter value of the model)."""
        return sum(t.numel() for t in self.tensors.values())

    def nbytes(self):
        return 4 * self.n_parameters()

    def n_changed(self):
        """The number of values whose bits differ between the trained model and N."""
        return sum(int(torch.count_nonzero(t)) for t in self.tensors.values())

    def is_zero(self):
        return all(not bool(t.any()) for t in self.tensors.values())

    def state_dict(self):
        return dict(self.tensors)

    def state_sha256(self):
        """train.state_sha256 over the difference tensors (names, dtype, shape, bytes)."""
        return T.state_sha256(self)

    def config_record(self):
        return {"form": FORM, "dtype": "int32", "names": self.names(),
                "shapes": {k: list(s) for k, s in self.shapes.items()}, "aliases": dict(self.aliases),
                "values": self.n_parameters()}

    # ---- hanging on and taking off
    @property
    def attached(self):
        return self._base is not None

    def _fit(self, base):
        params, aliases, _ = parameter_tensors(base)        # refuses parameters that share memory
        if list(params) != self.names() or aliases != self.aliases or \
                any(tuple(params[k].shape) != self.shapes[k] for k in params):
            raise ImplementationFail("the difference does not fit the base model (parameter names, order, shapes or "
                                     "tied names differ)")
        return params

    def _apply(self, base, sign):
        params = self._fit(base)
        done = set()
        with torch.no_grad():
            for name, p in params.items():
                if id(p) in done:                           # each Parameter object once (named_parameters does it)
                    raise ImplementationFail("parameter %s is listed twice" % name)
                done.add(id(p))
                d = self.tensors[name].to(p.device)
                if sign > 0:
                    _bits(p).add_(d)
                else:
                    _bits(p).sub_(d)
        return len(done)

    def attach(self, base):
        """Hang the difference on `base`: every parameter tensor's bits += d, in place. One module per base at a
        time. The caller checks the state_sha256 (expensive on the real model)."""
        if self.attached:
            raise ImplementationFail("this module is already attached")
        if SM.attached_module(base) is not None:
            raise ImplementationFail("the base model already has a module attached (detach it first)")
        self._apply(base, +1)
        self._base = base
        object.__setattr__(base, ATTACHED_ATTR, self)
        return self

    def adopt(self, trained):
        """Mark `trained` as the hung-on state without writing it: for the model the difference was just made from
        (between(trained, N)): it IS N + d. detach() then takes the difference off it."""
        if self.attached:
            raise ImplementationFail("this module is already attached")
        if SM.attached_module(trained) is not None:
            raise ImplementationFail("the model already has a module attached")
        self._fit(trained)
        self._base = trained
        object.__setattr__(trained, ATTACHED_ATTR, self)
        return self

    def detach(self):
        """Take the difference off: every parameter tensor's bits -= d, in place. The module keeps its tensors and
        can be attached again."""
        if not self.attached:
            raise ImplementationFail("this module is not attached")
        self._apply(self._base, -1)
        object.__setattr__(self._base, ATTACHED_ATTR, None)
        self._base = None
        return self


def numeric_difference(hung_on, base):
    """{name: float32 tensor} hung_on - base per parameter: the readable numerical difference, computed when it is
    needed (the file does not hold it). `hung_on`: the model with the difference attached; `base`: another N."""
    hp, _, _ = parameter_tensors(hung_on)
    bp, _, _ = parameter_tensors(base)
    with torch.no_grad():
        return {k: (hp[k].detach() - bp[k].detach().to(hp[k].device)).to("cpu") for k in hp}


# ------------------------------------------------------------------------------------------------ the module file

def save_delta(module, path, base_state_sha256, trained_state_sha256, base_model, train_data, training):
    """Write the module file (module docstring). `base_state_sha256`, `trained_state_sha256`: train.state_sha256 of
    N and of the trained model (computed by the caller on the models). Returns {path, bytes, module_state_sha256,
    base_state_sha256, trained_state_sha256} (the file's own sha256 is the caller's: a second pass over the file)."""
    path = Path(path)
    if path.exists():
        raise ImplementationFail("module file %s exists; module files are not overwritten" % path)
    for what, sha in (("base", base_state_sha256), ("trained", trained_state_sha256)):
        if not isinstance(sha, str) or len(sha) != 64:
            raise ImplementationFail("a difference file needs the state_sha256 of its %s model" % what)
    path.parent.mkdir(parents=True, exist_ok=True)
    msha = module.state_sha256()
    payload = {"kind": FILE_KIND, "format": FILE_FORMAT, "label": SD.SANDBOX_LABEL,
               "config": module.config_record(), "tensors": dict(module.tensors), "module_state_sha256": msha,
               "base_state_sha256": base_state_sha256, "trained_state_sha256": trained_state_sha256,
               "base_model": json.loads(json.dumps(base_model)), "train_data": json.loads(json.dumps(train_data)),
               "training": json.loads(json.dumps(training))}
    tmp = Path(str(path) + ".tmp")
    torch.save(payload, tmp)                    # as train.save_checkpoint: a temporary file, then renamed
    os.replace(tmp, path)
    return {"path": str(path), "bytes": path.stat().st_size, "module_state_sha256": msha,
            "base_state_sha256": base_state_sha256, "trained_state_sha256": trained_state_sha256}


def load_delta(path, base, payload=None):
    """Load a difference file for `base` (module docstring): REFUSES (ModuleRefused) unless train.state_sha256(base)
    equals the file's base_state_sha256. `payload`: the file's content when the caller has read it already
    (skel_module.read_payload). Returns (the DeltaModule, not attached; the record {path, sha256, bytes, kind,
    base_state_sha256, base_state_sha256_now, trained_state_sha256, module_state_sha256, config, train_data,
    training, base_model})."""
    if SM.attached_module(base) is not None:
        raise ImplementationFail("the base model has a module attached: its state is checked without one")
    if payload is None:
        payload = SM.read_payload(path)
    if payload.get("kind") != FILE_KIND or payload.get("format") != FILE_FORMAT:
        raise ModuleRefused("%s is not a module file of kind %s, format %d" % (path, FILE_KIND, FILE_FORMAT))
    want = payload.get("base_state_sha256")
    got = T.state_sha256(base)
    if got != want:
        raise ModuleRefused("%s was made on a base model with state_sha256 %s; this base model has %s: the "
                            "difference is not loaded (it belongs to one base model)" % (path, want, got))
    cfg, tensors = payload.get("config") or {}, payload.get("tensors")
    params, aliases, _ = parameter_tensors(base)
    if not isinstance(tensors, dict) or cfg.get("names") != list(params) or list(tensors) != list(params) or \
            cfg.get("aliases") != aliases:
        raise ModuleRefused("%s: the difference's parameter names are not the base model's" % path)
    for name, p in params.items():
        t = tensors[name]
        if not isinstance(t, torch.Tensor) or t.dtype != BITS or tuple(t.shape) != tuple(p.shape) or \
                list(cfg["shapes"].get(name, ())) != list(p.shape):
            raise ModuleRefused("%s: tensor %s is not int32 of the parameter's shape %s" % (path, name,
                                                                                         tuple(p.shape)))
    module = DeltaModule({k: tensors[k] for k in params}, aliases)
    msha = module.state_sha256()
    if msha != payload.get("module_state_sha256"):
        raise ModuleRefused("%s: the loaded tensors have module_state_sha256 %s, the file records %s" % (
            path, msha, payload.get("module_state_sha256")))
    tsha = payload.get("trained_state_sha256")
    if not isinstance(tsha, str) or len(tsha) != 64:
        raise ModuleRefused("%s: no trained_state_sha256" % path)
    rec = {"path": str(path), "sha256": SM.file_sha256(path), "bytes": Path(path).stat().st_size, "kind": FILE_KIND,
           "base_state_sha256": want, "base_state_sha256_now": got, "trained_state_sha256": tsha,
           "module_state_sha256": msha, "config": cfg, "train_data": payload["train_data"],
           "training": payload["training"], "base_model": payload["base_model"]}
    return module, rec
