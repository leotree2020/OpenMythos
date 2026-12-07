"""Compute of METRIX E2B: device, determinism, GPU time (ST7), the preflight estimate (ST11), disk (ST18), the per-part
memory of the GPU trial and of the preflight (ST20; the in-training full evaluation's memory, V1-I34).

E2B protocol 0 (v1b 0 kept: one NVIDIA A100 80GB, determinism settings, device-name rule; ST8, ST9), 12 (segment T:
per part max_memory_allocated / max_memory_reserved / seconds, the line 0.80 x total memory; step 2: F and A each the
first 20 steps, then one coarse check and one per-step check each: t_coarse and t_fine = the larger of the F and A
measurements of each kind, t_ev, t_load, t_save, t_reload, the in-training full evaluation's memory), 13 (the formula
E with the measured constants and the frozen upper counts; E > 0.875 x H -> ST11; H = 12.0 h -> ST7), 11.2 (ST7, ST11,
ST18, ST20). The numbers come from contract_e2 (ARM_SPACE.json compute,
gpu) and, where E2 keeps v1b's, from the v1b contract (CUBLAS_WORKSPACE_CONFIG, the device check, the disk bound).

The device ledger and the GPU clock are JSON files in <work>, so that the device name and the GPU time survive process
restarts within one formal run; copies are committed at every segment end (results/gpu_clock.json,
results/device_ledger.json). The GPU trial keeps its own clock (not counted in H).

Copied from metrix/e2/src/metrix_e2/compute.py (commit 45a0c52; SUBMISSION_NOTE.md); changed for E2B: the formula's
check term split into n_coarse t_coarse + n_fine t_fine (FORMULA, TERMS, MEASURED, st11_estimate's docstring). E2's
copy note: copied from metrix/e1-v1b/src/metrix_e1v1b/compute.py (commit b76a77d); changed: the E2 stops module, the
E2 estimate (st11_estimate: the protocol 13 formula, its terms checked against ARM_SPACE.json compute.formula_hours),
the preflight memory check over F and A; FLOPs removed (E2 reports no FLOPs).
"""
import json
import os
import shutil
import time
from pathlib import Path

import torch

from . import stops as STP
from .errors import ImplementationFail
from .mode import SMOKE_DEVICE_NOTE

DETERMINISM_ENV = "CUBLAS_WORKSPACE_CONFIG"
# Protocol 13 / ARM_SPACE.json compute.formula_hours, term by term: (count key of upper_counts, measured constant,
# factor name). The formula string is checked equal to FORMULA (st11_estimate).
FORMULA = ("[G + n_load*t_load + n_reload*t_reload + n_save*t_save + n_F*t_F + n_A*t_A + n_coarse*t_coarse + "
           "n_fine*t_fine + n_ev*t_ev + n_rag_dev*kappa*t_ev + n_test*1.26*t_ev + n_rag_test*1.5*kappa*t_ev] / 3600; "
           "n_fine = per-step checks + other-batch scorings")
TERMS = (("G", "G", None), ("load", "t_load", None), ("reload", "t_reload", None), ("save", "t_save", None),
         ("F", "t_F", None), ("A", "t_A", None), ("coarse", "t_coarse", None), ("fine", "t_fine", None),
         ("ev", "t_ev", None), ("rag_dev", "t_ev", "kappa"), ("test", "t_ev", "test_ratio"),
         ("rag_test", "t_ev", "rag_test"))
MEASURED = ("G", "t_load", "t_reload", "t_save", "t_F", "t_A", "t_coarse", "t_fine", "t_ev")


# ------------------------------------------------------------------------------------------ determinism (0)

def set_determinism(contract):
    """torch.use_deterministic_algorithms(True), TF32 off, CUBLAS_WORKSPACE_CONFIG as frozen (v1b 0). Must run before
    CUDA is initialised. Returns determinism_settings()."""
    want = contract.v1b.compute.cublas_workspace_config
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
    """ST8 (formal and preflight mode). Smoke mode skips it and returns the note to record."""
    if mode.smoke:
        return SMOKE_DEVICE_NOTE
    info = device_info() if info is None else info
    STP.st8(fz, contract, None if info is None else info["name"], 0 if info is None else info["total_memory"])
    return info


class DeviceLedger:
    """The full device name read at the first model load is recorded; every later run compares with it (ST9)."""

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
    """Cumulative GPU time from the first model load to the end of the TEST evaluation, in a JSON file {"segments":
    [[start, end], ...], "open": start or null}. A segment of a process that died is counted up to now by the next
    process (over-counts, never under-counts)."""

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


# ------------------------------------------------------------------------------------ preflight and ST11 (13)

def step_seconds(log):
    """Per-step seconds of a preflight run (train.StageResult.log carries cumulative seconds) and t_X = the mean of
    steps 2..n (the first step is warm-up; v1b 12, kept)."""
    t = [e["seconds"] for e in log]
    per_step = [t[0]] + [b - a for a, b in zip(t, t[1:])]
    if len(per_step) < 2:
        raise ValueError("a preflight run needs at least 2 steps")
    return per_step, sum(per_step[1:]) / len(per_step[1:])


def st11_estimate(fz, contract, measured):
    """Protocol 13: E (hours) = [G + n_load t_load + n_reload t_reload + n_save t_save + n_F t_F + n_A t_A + n_coarse
    t_coarse + n_fine t_fine + n_ev t_ev + n_rag_dev kappa t_ev + n_test 1.26 t_ev + n_rag_test 1.5 kappa t_ev] / 3600
    with the upper counts of ARM_SPACE.json compute.upper_counts and the measured constants `measured` ({G, t_load,
    t_reload, t_save, t_F, t_A, t_coarse, t_fine, t_ev}, seconds; protocol 12 step 2). Returns (E, {"terms", "estimate_hours", "bound_hours", "exceeds",
    "measured", "counts", "factors"})."""
    c = contract.compute
    if fz.arm_space["compute"]["formula_hours"] != FORMULA:
        raise ImplementationFail("ARM_SPACE.json compute.formula_hours is not the formula of compute.FORMULA")
    missing = sorted(set(MEASURED) - set(measured))
    if missing:
        raise ValueError("ST11 estimate needs %s" % missing)
    factors = {None: 1.0, "kappa": c.kappa, "test_ratio": c.test_ratio, "rag_test": c.rag_test_factor * c.kappa}
    counts = dict(c.upper_counts)
    if sorted(counts) != sorted(k for k, _, _ in TERMS):
        raise ImplementationFail("upper_counts %s do not match the formula's terms" % sorted(counts))
    terms = [[k, counts[k], q, f, counts[k] * factors[f] * float(measured[q])] for k, q, f in TERMS]
    e = sum(x[-1] for x in terms) / 3600.0
    bound = c.st11_fraction * c.h_hours
    return e, {"terms": terms, "estimate_hours": e, "bound_hours": bound, "exceeds": e > bound,
               "measured": dict(measured), "counts": counts,
               "factors": {k: v for k, v in factors.items() if k is not None}}


def peak_memory_bytes(device):
    if torch.device(device).type == "cuda":
        return torch.cuda.max_memory_allocated(device)
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024


def memory_peaks(device, reserved_at_start=None):
    """{"max_memory_allocated", "max_memory_reserved"} (bytes) of a CUDA device since the last reset of its peak
    counters; None on the CPU (not measured). `reserved_at_start` (memory_reserved at that reset; trial memory patch,
    part B item 3): added as "memory_reserved_at_start" -- a record field only; the memory checks
    (preflight_memory_check, trial_memory_check) read max_memory_reserved alone."""
    if torch.device(device).type != "cuda":
        return None
    out = {"max_memory_allocated": torch.cuda.max_memory_allocated(device),
           "max_memory_reserved": torch.cuda.max_memory_reserved(device)}
    if reserved_at_start is not None:
        out["memory_reserved_at_start"] = reserved_at_start
    return out


def memory_reserved(device):
    """torch.cuda.memory_reserved of a CUDA device now (bytes); None on the CPU (trial memory patch, part B item 3)."""
    if torch.device(device).type != "cuda":
        return None
    return torch.cuda.memory_reserved(device)


def reset_memory_peaks(device):
    if torch.device(device).type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)


def total_memory(device):
    if torch.device(device).type != "cuda":
        return None
    return torch.cuda.get_device_properties(device).total_memory


def preflight_memory_check(windows, total, fraction):
    """V1-I34 as protocol 12 step 2 states it (> 0.80 x total -> BLOCKED). `windows`: {method: {window: peaks}} -- the
    peaks of a preflight run's model load and 20 steps ("steps"), its coarse and per-step checks after step 20
    ("coarse check", "fine check") and its in-training full DEV evaluation ("evaluation"); None on the CPU. A method's max_memory_reserved is the largest of its windows;
    over when it exceeds fraction x total (exact). Not measured (CPU): nothing is over."""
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
    """Segment T / ST20: the parts whose max_memory_reserved exceeds fraction x total (exact); on the CPU nothing."""
    if total is None:
        return []
    return [p["part"] for p in parts if p.get("memory") is not None and
            p["memory"]["max_memory_reserved"] > fraction * total]


# ------------------------------------------------------------------------------------------------ disk (ST18)

def check_disk(fz, contract, path):
    """ST18 before a checkpoint save: the free disk of the file system holding `path` must be at least 2 x 6.88 GB
    (v1b, V1-I16). Returns the free bytes."""
    p = Path(path)
    while not p.exists():
        p = p.parent
    free = shutil.disk_usage(p).free
    STP.st18(fz, contract, free)
    return free
