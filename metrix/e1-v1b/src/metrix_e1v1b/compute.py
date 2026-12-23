"""Compute of METRIX E1-V1B: device, determinism, GPU time, preflight estimate (ST11), FLOPs, disk (ST18), the GPU
trial's per-part memory (ST20).

v1b protocol section 0 (one NVIDIA A100 80GB, PCIe or SXM4; determinism settings and the device-name rule; ST8, ST9),
section 10 step 2 (preflight: F, L, A each 20 steps; t_chk = the largest of the three checks after step 20; t_ev,
t_load, t_save, t_reload; the in-training full DEV evaluation's memory, V1-I34 with the bound 0.80 x total memory of
TARGET_SPACE.json gpu), step T (the GPU trial: per part max_memory_allocated / max_memory_reserved / seconds; ST20),
section 11 (compute accounting), section 12 (H = 12 hours; the ST11 formula E with its frozen constants, the 836 t_chk
term included; E > 0.875 x H -> ST11), section 13 (ST7, ST11, ST18, ST20). Every number comes from
metrix_e1v1b.contract (the ST11 terms are parsed from the protocol line).

The device ledger and the GPU clock are JSON files kept in <work> so that the recorded device name and the
accumulated GPU time survive process restarts within one formal run; copies are committed at every segment end
(results/gpu_clock.json, results/device_ledger.json). The GPU trial keeps its own clock (not counted in H).

Copied from metrix/e1-v1/src/metrix_e1v1/compute.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: the
preflight memory check (every window of a method, the bound from the contract), trial_memory_check.
"""
import json
import os
import shutil
import time
from fractions import Fraction
from pathlib import Path

import torch

from . import stops as STP
from .mode import SMOKE_DEVICE_NOTE

DETERMINISM_ENV = "CUBLAS_WORKSPACE_CONFIG"


# ------------------------------------------------------------------------------------------ determinism (0)

def set_determinism(contract):
    """torch.use_deterministic_algorithms(True), TF32 off, CUBLAS_WORKSPACE_CONFIG as frozen. Must run before CUDA is
    initialised. Returns determinism_settings()."""
    want = contract.compute.cublas_workspace_config
    if torch.cuda.is_available() and torch.cuda.is_initialized() and os.environ.get(DETERMINISM_ENV) != want:
        raise RuntimeError("CUDA already initialised without %s=%s" % (DETERMINISM_ENV, want))
    os.environ[DETERMINISM_ENV] = want
    torch.use_deterministic_algorithms(True)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.set_float32_matmul_precision("highest")
    got = determinism_settings()
    if not (got["deterministic_algorithms"] and got[DETERMINISM_ENV] == want and not got["cuda_matmul_allow_tf32"]
            and not got["cudnn_allow_tf32"]):
        raise RuntimeError("determinism settings did not take effect: %r" % got)
    return got


def determinism_settings():
    return {"deterministic_algorithms": torch.are_deterministic_algorithms_enabled(),
            DETERMINISM_ENV: os.environ.get(DETERMINISM_ENV),
            "cuda_matmul_allow_tf32": torch.backends.cuda.matmul.allow_tf32,
            "cudnn_allow_tf32": torch.backends.cudnn.allow_tf32, "cudnn_benchmark": torch.backends.cudnn.benchmark,
            "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "float32_matmul_precision": torch.get_float32_matmul_precision()}


# ------------------------------------------------------------------------------------------ device (ST8, ST9)

def device_info():
    if not torch.cuda.is_available():
        return None
    return {"name": torch.cuda.get_device_name(0), "total_memory": torch.cuda.get_device_properties(0).total_memory}


def check_device(fz, contract, mode, info=None):
    """ST8 (formal and preflight mode). Smoke mode skips it and returns the note to record. `info` overrides
    device_info() (tests)."""
    if mode.smoke:
        return SMOKE_DEVICE_NOTE
    info = device_info() if info is None else info
    STP.st8(fz, contract, None if info is None else info["name"], 0 if info is None else info["total_memory"])
    return info


class DeviceLedger:
    """The full device name read at the first model load is recorded; every later training or evaluation run compares
    the name read at its start with it (ST9)."""

    def __init__(self, path):
        self.path = Path(path)

    def recorded(self):
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text(encoding="utf-8"))["device_name"]

    def record_first(self, name):
        if self.path.exists():
            raise RuntimeError("device name already recorded in %s" % self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps({"device_name": name, "recorded_at_unix": time.time()}) + "\n", encoding="utf-8")
        return name

    def check(self, fz, contract, current_name):
        recorded = self.recorded()
        if recorded is None:
            raise RuntimeError("no device name recorded in %s; record_first() at the first model load" % self.path)
        STP.st9(fz, contract, recorded, current_name)
        return current_name


# ------------------------------------------------------------------------------------------ GPU clock (ST7)

class GpuClock:
    """Cumulative GPU time from the first model load to the end of the TEST evaluation (protocol 12), kept in a JSON
    file {"segments": [[start, end], ...], "open": start or null}. A segment of a process that died is counted up to
    now by the next process (over-counts, never under-counts: ST7 stays on the safe side)."""

    def __init__(self, path, now=time.time):
        self.path = Path(path)
        self.now = now

    def _state(self):
        if not self.path.exists():
            return {"segments": [], "open": None}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, state):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(state) + "\n", encoding="utf-8")

    def open(self):
        st = self._state()
        if st["open"] is not None:
            raise RuntimeError("GPU clock segment already open since %r" % st["open"])
        st["open"] = self.now()
        self._write(st)

    def close(self):
        st = self._state()
        if st["open"] is None:
            raise RuntimeError("no GPU clock segment open")
        st["segments"].append([st["open"], self.now()])
        st["open"] = None
        self._write(st)

    def used(self):
        st = self._state()
        return sum(b - a for a, b in st["segments"]) + (self.now() - st["open"] if st["open"] is not None else 0.0)

    def check(self, fz, contract, next_seconds=0.0):
        """ST7 before a step: stop if H is exceeded or the next step would exceed it."""
        STP.st7(fz, contract, self.used(), next_seconds)
        return self.used()


# ------------------------------------------------------------------------------------------ FLOPs (11; B18)

def flops(contract, params, tokens, kind):
    c = contract.compute
    return {"train": c.train_flops, "forward": c.forward_flops}[kind] * params * tokens


# ------------------------------------------------------------------------------------ preflight and ST11 (12)

def step_seconds(log):
    """Per-step seconds of a preflight run (train.RunResult.log carries cumulative seconds) and t_X = the mean of
    steps 2..n (the first step is warm-up, protocol 12)."""
    t = [e["seconds"] for e in log]
    per_step = [t[0]] + [b - a for a, b in zip(t, t[1:])]
    if len(per_step) < 2:
        raise ValueError("a preflight run needs at least 2 steps")
    return per_step, sum(per_step[1:]) / len(per_step[1:])


def st11_estimate(contract, measured):
    """Protocol 12: E (hours) = [sum over the frozen terms of coefficient x measured quantity] / 3600, the terms and
    coefficients read from the frozen formula (contract.compute.st11_terms). `measured`: {G, t_load, t_F, t_L, t_A,
    t_chk, t_ev, t_save, t_reload} in seconds (section 10 step 2). Returns (E, {"terms": [[coefficient, quantity, seconds]],
    "bound_hours", "exceeds"})."""
    missing = sorted({q for _, q in contract.compute.st11_terms} - set(measured))
    if missing:
        raise ValueError("ST11 estimate needs %s" % missing)
    terms = [[k, q, k * float(measured[q])] for k, q in contract.compute.st11_terms]
    e = sum(x for _, _, x in terms) / 3600.0
    bound = contract.compute.st11_fraction * contract.compute.gpu_hours_limit
    return e, {"terms": terms, "estimate_hours": e, "bound_hours": bound, "exceeds": e > bound,
               "measured": dict(measured)}


def peak_memory_bytes(device):
    if torch.device(device).type == "cuda":
        return torch.cuda.max_memory_allocated(device)
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


# ------------------------------------------------------------- preflight memory of the in-training evaluation

# Review Gate ruling 2026-12-02, item 4 (V1-I34), adopted by v1b 10 step 2 with the value of TARGET_SPACE.json
# (contract.compute.preflight_memory_fraction, checked equal to this): the preflight stops (BLOCKED, no stop code)
# when for F, L or A the max_memory_reserved of its preflight run exceeds this fraction of the device's total memory.
PREFLIGHT_MEMORY_FRACTION = Fraction(4, 5)


def memory_peaks(device):
    """{"max_memory_allocated", "max_memory_reserved"} (bytes) of a CUDA device since the last reset of its peak
    counters; None on the CPU (not measured)."""
    if torch.device(device).type != "cuda":
        return None
    return {"max_memory_allocated": torch.cuda.max_memory_allocated(device),
            "max_memory_reserved": torch.cuda.max_memory_reserved(device)}


def reset_memory_peaks(device):
    if torch.device(device).type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)


def total_memory(device):
    """The total memory of a CUDA device (bytes); None on the CPU."""
    if torch.device(device).type != "cuda":
        return None
    return torch.cuda.get_device_properties(device).total_memory


def preflight_memory_check(windows, total, fraction=PREFLIGHT_MEMORY_FRACTION):
    """V1-I34 as v1b 10 step 2 states it. `windows`: {method: {window: peaks}} -- the memory_peaks of a preflight
    run's model load and 20 steps ("steps"), of its learning-quantity check after step 20 ("check") and of its full DEV
    evaluation on the s_t code path ("evaluation"); None on the CPU. A method's max_memory_reserved is the largest of
    its windows; it is over when it exceeds fraction x total (exact). Returns {"total_memory", "fraction",
    "bound_bytes", "methods": {method: {"max_memory_allocated", "max_memory_reserved", "over", "windows"}}, "over":
    [methods], "measured": bool}; not measured (CPU, smoke): nothing is over."""
    measured = total is not None and all(v is not None for w in windows.values() for v in w.values())
    out = {"total_memory": total, "fraction": str(fraction), "measured": measured,
           "bound_bytes": float(fraction * total) if total is not None else None, "methods": {}, "over": []}
    if not measured:
        return out
    for m, w in windows.items():
        peak = {k: max(x[k] for x in w.values()) for k in ("max_memory_allocated", "max_memory_reserved")}
        peak["over"] = peak["max_memory_reserved"] > fraction * total
        peak["windows"] = dict(w)
        out["methods"][m] = peak
        if peak["over"]:
            out["over"].append(m)
    return out


def trial_memory_check(parts, total, fraction):
    """v1b 10 step T / ST20: every part whose max_memory_reserved exceeds fraction x total (exact). `parts`: the
    trial's part records ({"part", "memory": peaks or None}). Returns the names of the parts over the bound; on the
    CPU (total None) nothing is measured and nothing is over."""
    if total is None:
        return []
    return [p["part"] for p in parts if p.get("memory") is not None and
            p["memory"]["max_memory_reserved"] > fraction * total]


# ------------------------------------------------------------------------------------------------ disk (ST18)

def check_disk(fz, contract, path):
    """ST18 before a checkpoint save: the free disk of the file system holding `path` must be at least 2 x 6.88 GB
    (V1-I16). Returns the free bytes."""
    p = Path(path)
    while not p.exists():
        p = p.parent
    free = shutil.disk_usage(p).free
    STP.st18(fz, contract, free)
    return free
