"""SANDBOX：不是证据

base4b (metrix/base4b/OWNER_MESSAGE.md and OWNER_MESSAGE_2.md): the fixed numbers, the three recipes, the verdict of
each recipe, the bit-for-bit comparison of two weight sets, the GPU clock and the difference of the N baselines. Nothing here
loads a model, a tokenizer or a data file; torch is imported only inside compare_states / snapshot (so the verdict
logic can be read and tested without it).

The lines (OWNER_MESSAGE.md B4; README.md section 3; not to be changed on the day of the run):
  a recipe PASSES when   both stages ran all STEPS steps (no OOM, no error),
                         max_memory_reserved of both stages <= RESERVED_LIMIT_BYTES (76 GB, GB = 10^9 bytes),
                         every step of stage 2 took <= STAGE2_STEP_LIMIT_S (20 s);
  recipes A, B, C        are all run (OWNER_MESSAGE_2.md: B and C no longer wait for a failure of A; trigger_b, the
                         condition of the first message, is still computed and recorded, it decides nothing);
  TRAINABLE_A / _B / _C  the recipe passes and its second run of stage 1 gave bit-for-bit the same weights;
  NOT_TRAINABLE          everything else, per recipe. The run's word: the TRAINABLE words of the recipes that
                         have one, joined by "+", or NOT_TRAINABLE when none has. `incomplete` beside the word says that something was not measured (a
                         segment cut by the clock, an error): the word is then "not shown trainable", not a
                         measured failure.
"""
import contextlib
import json
import os
import sys
import threading
import time
from pathlib import Path

LABEL = "SANDBOX：不是证据"
GB = 10 ** 9

# OWNER_MESSAGE.md (Owner 2026-12-21 16:24 JST) and metrix/CLAUDE.md section 2: the base of the next stage
MODEL_REPO = "Qwen/Qwen3-4B"
MODEL_REVISION = "1cfa9a7208912126459214e8b04321603b3df60c"
MODEL_KEY = "qwen3-4b"                       # its key in metrix/specialist/base_select/results/manifest.json
RULES_LINE = "%s @ %s" % (MODEL_REPO, MODEL_REVISION)        # must stand in metrix/CLAUDE.md (part A)
DOWNLOAD_PATTERNS = ["*.json", "*.safetensors", "*.txt", "*.jinja", "*.model"]     # base_select's

SEED = 101                                   # the TRAIN seed of E2B's streams (E2B / SB16 / SKEL-2's first seed)
STEPS = 10                                   # B1: 10 steps per stage
RESERVED_LIMIT_BYTES = 76 * GB               # B2, B4
STAGE2_STEP_LIMIT_S = 20.0                   # B4
SOFT_SECONDS, HARD_SECONDS = 55 * 60, 60 * 60   # D1
HARD_EXIT = 3

RECIPE_KEYS = ("A", "B", "C")
SEG = {k: "recipe_%s" % k for k in RECIPE_KEYS}
REPLAY_SEG = {k: "replay_%s" % k for k in RECIPE_KEYS}
SEG_A, SEG_B, SEG_C, SEG_BASELINE = SEG["A"], SEG["B"], SEG["C"], "n_baseline"
SEGMENTS = tuple(s for k in RECIPE_KEYS for s in (SEG[k], REPLAY_SEG[k])) + (SEG_BASELINE,)   # D1: one segment each
DONE, OOM, ERROR, RUNNING, NOT_RUN = "DONE", "OOM", "ERROR", "RUNNING", "NOT_RUN"
REPLAY_SAME, REPLAY_DIFF = "REPLAY_SAME", "REPLAY_DIFF"
TRAINABLE = {k: "TRAINABLE_%s" % k for k in RECIPE_KEYS}
NOT_TRAINABLE = "NOT_TRAINABLE"

# The three recipes, as recorded in results/trainability.json. The numbers of "from E2B's frozen contract" are read
# from the contract at run time (run_base4b.recipe_record) and compared with these (a difference refuses the run).
RECIPE_COMMON = {
    "source": "E2B F-rep4 as SB16 / SKEL-2 run it: sb16_train.train_f (the step body of metrix_e2b.train.train_stage)",
    "trainable": "all parameters (float32 master weights; the tied embedding / lm_head once)",
    "model_load": "metrix_e2b.train.load_model: float32, attn_implementation='eager'",
    "autocast": "torch.autocast(bfloat16) around the forward pass; loss in float32",
    "loss": "token-weighted cross entropy over the step's 8 sentences (train.token_ce)",
    "sentences_per_step": 8,
    "stage1": {"e2b_stage": "F-stage1", "parts": [["stage1", 8]], "start": "N",
               "what": "8 batch-1 training sentences per step"},
    "stage2": {"e2b_stage": "F-rep4.stage2", "parts": [["stage2", 4], ["replay", 4]], "start": "the stage-1 model",
               "what": "4 batch-2 training sentences + 4 replayed batch-1 sentences per step"},
    "steps_per_stage": STEPS,
    "seed": SEED,
    "learning_rate_peak": 3e-05,
    "warmup_steps": 30,
    "learning_rate_rule": "lr(s) = peak * s / 30 for s <= 30 (so steps 1..10 run at 1e-06 .. 1e-05); a new optimizer "
                          "and its own warmup at the start of each stage",
    "weight_decay": 0.0,
    "weight_decay_groups": "2-D parameters: weight_decay; other parameters: 0.0 (train.make_optimizer)",
    "betas": [0.9, 0.999],
    "eps": 1e-08,
    "grad_clip_norm": 1.0,
    "grad_accumulation": "none",
    "checks_and_stop_rule": "none (no Acq scoring, no stop rule: all 10 steps of each stage)",
    "padding": "right, with <|endoftext|> (id 151643); every sentence ends with <|endoftext|>",
}
RECIPES = {
    "A": dict(RECIPE_COMMON, name="A", optimizer="torch.optim.AdamW (defaults: amsgrad False; foreach / fused not "
                                                 "set, so torch chooses foreach on CUDA)",
              optimizer_kind="adamw", gradient_checkpointing=False,
              optimizer_state="float32 (two states per parameter)"),
    "B": dict(RECIPE_COMMON, name="B", optimizer="bitsandbytes.optim.AdamW8bit (the same two parameter groups, lr, "
                                                 "betas, eps and weight decay; min_8bit_size 4096 and the "
                                                 "blockwise 8-bit state are bitsandbytes' defaults)",
              optimizer_kind="adamw8bit", gradient_checkpointing=True, gradient_checkpointing_how="model.gradient_checkpointing_enable()",
              optimizer_state="uint8 for tensors of >= 4096 elements (float32 below that), two states per "
                              "parameter", differs_from_A=["gradient checkpointing", "8-bit optimizer state"]),
    "C": dict(RECIPE_COMMON, name="C", optimizer="torch.optim.AdamW(foreach=False): the same class, parameter groups, "
                                                 "lr, betas, eps and weight decay as recipe A; the update runs "
                                                 "tensor by tensor (torch's single-tensor path) instead of over "
                                                 "all tensors at once",
              optimizer_kind="adamw_foreach_false", gradient_checkpointing=False,
              optimizer_state="float32 (two states per parameter)", differs_from_A=["foreach=False"]),
}
BITSANDBYTES_VERSION = "0.51.0"              # requirements_base4b.lock

# C1: the 1.7B N baseline as the Owner message gives it, and C2: E2B's noise lines, carried over (not recomputed)
N_17B_MESSAGE = {"d2prime": "0.5757", "gsm8k": "0.845", "ifeval_loose": "0.660"}
NOISE_LINES = {"D1-diff": 0.0555, "d2prime": 0.03, "gsm8k": 0.05, "ifeval_loose": 0.06}
NOISE_NOTE = "沿用 E2B 在 Qwen3-1.7B 上的噪声线（SB17），没有在 4B 上重算"


class Stop(Exception):
    """A check does not hold or something is not as the Owner message defines it: stop and report (D3)."""


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


def gb(n_bytes):
    return None if n_bytes is None else round(n_bytes / GB, 3)


# ------------------------------------------------------------------------------------------------ records

def new_stage(number):
    return {"stage": number, "steps_planned": STEPS, "steps_run": 0, "oom": False, "error": None,
            "step_seconds": [], "loss": [], "max_memory_allocated_bytes": None, "max_memory_reserved_bytes": None,
            "max_memory_allocated_gb": None, "max_memory_reserved_gb": None}


def new_recipe(key, status=NOT_RUN, why="not reached"):
    return {"recipe": key, "status": status, "why": why, "stages": []}


def stage_complete(st):
    return st["steps_run"] == st["steps_planned"] == STEPS and not st["oom"] and st["error"] is None


# ------------------------------------------------------------------------------------------------ B2: the trigger

def trigger_b(rec_a):
    """(the first message's condition for recipe B, reasons). True only when a stage of recipe A ended in OOM or its
    max_memory_reserved is above 76 GB (exactly 76 GB is not above). Since OWNER_MESSAGE_2.md recipes B and C run
    whatever this says; it is recorded."""
    reasons = []
    for st in rec_a.get("stages", []):
        if st["oom"]:
            reasons.append("stage %d: OOM at step %d" % (st["stage"], st["steps_run"] + 1))
        r = st["max_memory_reserved_bytes"]
        if r is not None and r > RESERVED_LIMIT_BYTES:
            reasons.append("stage %d: max_memory_reserved %.3f GB > 76 GB" % (st["stage"], r / GB))
    return bool(reasons), reasons


# ------------------------------------------------------------------------------------------------ B4: the verdict

def recipe_passes(rec):
    """(passes?, the items that do not hold). The lines of the module docstring, without the bit-for-bit item."""
    fails = []
    stages = {st["stage"]: st for st in rec.get("stages", [])}
    for n in (1, 2):
        st = stages.get(n)
        if st is None:
            fails.append("stage %d was not run" % n)
            continue
        if not stage_complete(st):
            fails.append("stage %d did not complete (%d of %d steps%s)" % (
                n, st["steps_run"], STEPS, "; OOM" if st["oom"] else "; %s" % st["error"] if st["error"] else ""))
        r = st["max_memory_reserved_bytes"]
        if r is None:
            fails.append("stage %d has no max_memory_reserved" % n)
        elif r > RESERVED_LIMIT_BYTES:
            fails.append("stage %d: max_memory_reserved %.3f GB > 76 GB" % (n, r / GB))
    st2 = stages.get(2)
    if st2 is not None and st2["step_seconds"] and max(st2["step_seconds"]) > STAGE2_STEP_LIMIT_S:
        fails.append("stage 2: slowest step %.2f s > 20 s" % max(st2["step_seconds"]))
    return not fails, fails


def recipe_verdict(key, rec, replay):
    """{"word", "recipe", "passes", "reasons", "incomplete"} of one recipe from its record and the record of its
    replay check ({"status", "recipe", "identical", ...} or None). `incomplete` lists what was not measured."""
    reasons, incomplete = [], []
    status = rec["status"]
    if status in (NOT_RUN, RUNNING, ERROR):
        incomplete.append("recipe %s: %s (%s)" % (key, status, rec.get("why")))
    ok, fails = (False, []) if status == NOT_RUN else recipe_passes(rec)
    reasons += ["recipe %s: %s" % (key, f) for f in fails]
    passes = status == DONE and ok
    out = {"word": NOT_TRAINABLE, "recipe": key, "passes": passes, "reasons": reasons, "incomplete": incomplete}
    if not passes:
        if not reasons:
            reasons.append("recipe %s: %s" % (key, "not run" if status == NOT_RUN else status))
        return out
    if replay is None or replay.get("status") != DONE or replay.get("recipe") != key:
        incomplete.append("replay check of recipe %s: %s" % (key, (replay or {}).get("status", NOT_RUN)))
        reasons.append("recipe %s passes, but its replay check has no result" % key)
        return out
    if replay.get("identical") is not True:
        reasons.append("recipe %s: %s (%s of %s tensors differ, largest difference %s)" % (
            key, REPLAY_DIFF, replay.get("differing_tensors"), replay.get("tensors"),
            replay.get("max_abs_difference")))
        return out
    out["word"] = TRAINABLE[key]
    return out


def verdict(recipes, replays):
    """The run's verdict from the recipe records {"A", "B", "C"} and the replay records by the same keys:
    {"word" (module docstring), "trainable" (keys), "recipe" (the first trainable key or None), "by_recipe",
    "reasons", "incomplete"}."""
    by = {k: recipe_verdict(k, recipes[k], (replays or {}).get(k)) for k in RECIPE_KEYS if k in recipes}
    trainable = [k for k in by if by[k]["word"] == TRAINABLE[k]]
    return {"word": "+".join(TRAINABLE[k] for k in trainable) or NOT_TRAINABLE, "trainable": trainable,
            "recipe": trainable[0] if trainable else None, "by_recipe": by,
            "reasons": [r for k in by for r in by[k]["reasons"]],
            "incomplete": [r for k in by for r in by[k]["incomplete"]]}


# ------------------------------------------------------------------------------------------------ B3: bit for bit

def snapshot(model):
    """A CPU copy of every parameter (named_parameters: a tied tensor once)."""
    return {name: p.detach().to("cpu", copy=True) for name, p in model.named_parameters()}


def compare_states(first, second, keep_names=20):
    """Two weight sets {name: tensor} bit for bit (the bytes of each tensor, so -0.0 and +0.0 differ and equal NaN
    payloads are equal). Returns {"tensors", "values", "differing_tensors", "differing_values", "differing_names"
    (the first `keep_names`), "max_abs_difference" (the largest |a - b| over the differing values that are finite on
    both sides; None when nothing differs or none is finite), "identical", "mark"}. A tensor of `first` is moved to
    the device of its partner, one at a time."""
    import torch
    if list(first) != list(second):
        raise Stop("the two weight sets have different tensor names or order")
    out = {"tensors": len(first), "values": 0, "differing_tensors": 0, "differing_values": 0, "differing_names": [],
           "max_abs_difference": None}
    for name in first:
        b = second[name].detach()
        a = first[name].detach().to(b.device)
        if a.shape != b.shape or a.dtype != b.dtype:
            raise Stop("%s: shape or dtype differs (%s %s, %s %s)" % (name, tuple(a.shape), a.dtype, tuple(b.shape),
                                                                     b.dtype))
        out["values"] += a.numel()
        if a.numel() == 0:
            continue
        ints = {1: torch.uint8, 2: torch.int16, 4: torch.int32, 8: torch.int64}[a.element_size()]
        ne = a.contiguous().view(ints) != b.contiguous().view(ints)
        n = int(ne.sum())
        if n == 0:
            continue
        out["differing_tensors"] += 1
        out["differing_values"] += n
        if len(out["differing_names"]) < keep_names:
            out["differing_names"].append(name)
        if a.is_floating_point():
            d = (a[ne].double() - b[ne].double()).abs()
            d = d[torch.isfinite(d)]
        else:
            d = (a[ne].double() - b[ne].double()).abs()
        if d.numel():
            m = float(d.max())
            out["max_abs_difference"] = m if out["max_abs_difference"] is None else max(out["max_abs_difference"], m)
    out["identical"] = out["differing_tensors"] == 0
    out["mark"] = REPLAY_SAME if out["identical"] else REPLAY_DIFF
    return out


# ------------------------------------------------------------------------------------------------ C1: baselines

def baseline_differences(n4b, n17b_exact=None):
    """4B minus 1.7B on the three rulers that have a 1.7B N baseline in the Owner message. `n4b`: {"d2prime",
    "gsm8k", "ifeval_loose"} as floats; `n17b_exact`: the same from SB4's record (floats) or None. A positive
    difference: 4B is higher."""
    out = {}
    for k, msg in N_17B_MESSAGE.items():
        row = {"qwen3_4b": n4b[k], "qwen3_1.7b_message": float(msg), "difference_vs_message": n4b[k] - float(msg),
               "noise_line": NOISE_LINES[k], "noise_line_note": NOISE_NOTE}
        if n17b_exact is not None:
            row["qwen3_1.7b_sb4_record"] = n17b_exact[k]
            row["difference_vs_sb4_record"] = n4b[k] - n17b_exact[k]
        out[k] = row
    return out


# ------------------------------------------------------------------------------------------------ D1: the clock

class Clock:
    """The GPU clock: started once when `run` starts (before the setup and the download), kept in <work>/clock.json
    so that a command sent again continues the same clock."""

    def __init__(self, path, now=time.time):
        self.path, self.now = Path(path), now
        if self.path.exists():
            self.start = json.loads(self.path.read_text(encoding="utf-8"))["start_unix"]
        else:
            self.start = self.now()
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(dump({"label": LABEL, "start_unix": self.start, "start_utc": time.strftime(
                "%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.start))}), encoding="utf-8")

    def elapsed(self):
        return self.now() - self.start

    seconds = elapsed                        # the name run_sb4's logging reads (ctx.guard.seconds())

    def may_start_segment(self):
        return self.elapsed() < SOFT_SECONDS


def start_watchdog(clock, exit_fn=os._exit):
    """The hard stop at 60 minutes: the process ends with exit code 3; what was written before stays."""
    def fire():
        sys.stderr.write("\nbase4b: GPU clock reached %d s: hard stop (exit %d)\n" % (HARD_SECONDS, HARD_EXIT))
        sys.stderr.flush()
        exit_fn(HARD_EXIT)
    t = threading.Timer(max(0.0, HARD_SECONDS - clock.elapsed()), fire)
    t.daemon = True
    t.start()
    return t


def operation(clock, device, seconds, peaks):
    """op(kind, what): a context manager around one operation. It yields a dict that receives "seconds" and, on
    CUDA, "memory" (the peak counters are reset before the operation and read after it, also when it raises).
    `seconds[kind]` adds up, `peaks[kind]` keeps the largest values. There is no 0.80 memory rule here (the
    measurement is the point); the 60-minute stop is the watchdog's."""
    import torch
    cuda = torch.device(device).type == "cuda"

    @contextlib.contextmanager
    def op(kind, what):
        if clock.elapsed() >= HARD_SECONDS:
            raise Stop("%s not started: GPU clock %.0f s >= %d s" % (what, clock.elapsed(), HARD_SECONDS))
        if cuda:
            torch.cuda.synchronize(device)
            torch.cuda.reset_peak_memory_stats(device)
        rec = {}
        t0 = time.perf_counter()
        try:
            yield rec
        finally:
            if cuda:
                try:
                    torch.cuda.synchronize(device)
                except RuntimeError:
                    pass
                got = {"max_memory_allocated": int(torch.cuda.max_memory_allocated(device)),
                       "max_memory_reserved": int(torch.cuda.max_memory_reserved(device))}
                rec["memory"] = got
                cur = peaks.setdefault(kind, {"max_memory_allocated": 0, "max_memory_reserved": 0})
                for k, v in got.items():
                    cur[k] = max(cur[k], v)
            rec["seconds"] = time.perf_counter() - t0
            seconds[kind] = seconds.get(kind, 0.0) + rec["seconds"]
    return op
