"""SANDBOX：不是证据

SB18 (metrix/sandbox/sb18/OWNER_MESSAGE.md parts A, B, C3; the verdict of part D: sb18_analysis.py; Owner approval
2026-12-13): PARA, on the same machine after SB16 and SB17. One run, GPU time <= 60 minutes, three units in this
order (UNITS = sb18_estimate.ORDER; the estimate's decision B4: the generation fits into the run, no SB18G):
  1. generation  N (loaded fresh; its state_sha256 checked against E2B's N record) writes the paraphrases (A): for
                 each of the 240 facts of both batches one generation -- user turn sb18_para.PROMPT with the fact's
                 training sentence; chat template, thinking off, greedy, at most 512 new tokens, batches of 32 (SB6's
                 generation: sb4_eval.gen_context / generate / decode_generation) -- then the program filter
                 (sb18_para.filter_fact; at most 8 kept per fact). The materials file goes to
                 <work>/sb18_materials.json (outside the repository); its sha256, the kept count of every fact, the
                 distribution and the rule counts go into sb18_result.json. Nothing stops for a low kept count; a
                 fact with no kept sentence trains on its original sentence only;
  2. PARA-101    N (loaded fresh) is trained once exactly as SB17's CONS (sb16_train.cons_spec / cons_schedule /
                 train_f: configuration F, 12 sentences per step = 6 batch-1 + 6 batch-2 from E2B's streams of the
                 seed, a both-batch check every 6 steps, every 3 steps after min(Acq1, Acq2) >= 0.40, the first check
                 with both >= 0.80 stops, cap 300) with ONE difference (B2): at a fact's k-th appearance in the
                 stream (k = 0, 1, ...) the sentence is position k mod n of the fact's list [original sentence, kept
                 paraphrases in generation order] (sb18_para.Rotating handed to train_f in place of the encoded
                 batch; every step's reads are checked against its stream rows and logged). At the end point the
                 four rulers (run_sb6.measure): E2B's full DEV evaluation, D2' (method 4), GSM8K 200, IFEval 150;
  3. PARA-202    the same, seed 202.
Without the materials (the generation unit cut or failed) the PARA units are NOT_RUN.

Before the clock starts SB16's and SB17's results are read (C3; read_record). Unlike SB17, SB18 does not refuse when
one is absent or fails a check: it is recorded as not usable with the reason, SB18 runs and reports its own values,
and the comparisons of part D that need it are missing. The checks (each as SB17's of SB16's record): the file
exists and is that run's result of the same kind (A100 / smoke); A100: inside the repository, committed as it is in
HEAD and in origin/metrix-e2, its device full name = this machine's; the code it ran has the sha256 of this run's
files; SB16: for_sb17 = the one recomputed from its units; its rulers' identity (run_sb16.ruler_identity: the
evaluated facts, the D2 items and D2' method, the GSM8K rows, the IFEval keys, the generation settings, the inputs'
sha256, N's reference values) = this run's; its N state_sha256 = E2B's N record.

Limits as SB16 / SB17 (sb4_limits.Guard with sb18_estimate.FIRST_ESTIMATE; no unit starts at 55 minutes or later; no
operation starts that would end after 60 minutes; watchdog at 62 minutes; memory 0.80). The results and both verdicts
are written after every unit; the first two lines of sb18_result.json and of sb18_summary.md give the verdict word
and the VS_DIRECT_ word. DEV and TRAIN-side sources only; no TEST file is generated or read (sb4_data's TEST guard,
installed first).

  python metrix/sandbox/sb18/run_sb18.py --inputs DIR --work DIR                            the A100 run (CUDA only)
  python metrix/sandbox/sb18/run_sb18.py --inputs DIR --work DIR --smoke                    CPU smoke
  python metrix/sandbox/sb18/run_sb18.py --inputs DIR --work DIR --smoke --sim-clock hard   CPU smoke, simulated clock
  python metrix/sandbox/sb18/run_sb18.py --inputs DIR --work DIR --smoke --sim-clock soft   (60-min / 55-min rule)

--inputs: as run_sb16.py; --work: a directory of SB18's own outside the repository (refused if it already holds a
materials file). --sb16-result / --sb17-result: the two records (default: A100 metrix/sandbox/sb1x/results/, smoke
metrix/sandbox/sb1x/smoke/). Smoke: the random smoke model writes nothing usable, so the filter reads designed
answers (smoke_answer; the generated text is kept as answer_text_measured); designed check values (SB17's design).
Outputs: smoke/, smoke_timelimit/<hard|soft>/ (A100: results/, refused if it exists).
Exit: 0 complete or ended by the time rules; 3 memory rule; 4 watchdog; 1 any other stop.
"""
import argparse
import gc
import hashlib
import json
import socket
import sys
import traceback
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB17_DIR = HERE.parent / "sb17"
SB16_DIR = HERE.parent / "sb16"
SB6_DIR = HERE.parent / "sb6"
for _p in (HERE, SB17_DIR, SB16_DIR, SB6_DIR):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import run_sb6 as R6                                    # noqa: E402
import run_sb16 as R16                                  # noqa: E402
import run_sb17 as R17                                  # noqa: E402  (CONS's unit pieces and the record checks)
import sb3_train as TR                                  # noqa: E402
import sb4_eval as EV                                   # noqa: E402
import sb4_limits as LM                                 # noqa: E402
import sb6_analysis as AN6                              # noqa: E402
import sb16_train as CT                                 # noqa: E402
import sb17_analysis as AN17                            # noqa: E402
import sb18_analysis as AN                              # noqa: E402
import sb18_estimate as EST                             # noqa: E402
import sb18_para as PA                                  # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import data as D                        # noqa: E402
from metrix_e2b import train as T                       # noqa: E402
from metrix_e2b.errors import ImplementationFail        # noqa: E402

R4 = R6.R4
REPO = SD.REPO_ROOT
OWNER_REL = "metrix/sandbox/sb18/OWNER_MESSAGE.md"
RESULTS_DIR, SMOKE_DIR, SIM_DIR = HERE / "results", HERE / "smoke", HERE / "smoke_timelimit"
RESULT_JSON, SUMMARY_MD = AN.RESULT_JSON, AN.SUMMARY_MD
SEEDS = CT.SEEDS
UNITS = ("generation",) + tuple("PARA-%d" % s for s in SEEDS)
BATCHES = ("batch1", "batch2")
CODE_DIRS = (HERE,) + R17.CODE_DIRS                     # run_record's code_sha256: sb18, sb17, sb16, sb6, sb4
RECORDS_READ = R6.RECORDS_READ                          # read only (E2B's N DEV record, SB4's result)
RECORD_DEFAULT = {"sb16": {False: R17.SB16_RESULT, True: R17.SB16_SMOKE},
                  "sb17": {False: R17.RESULTS_DIR / R17.RESULT_JSON, True: R17.SMOKE_DIR / R17.RESULT_JSON}}
GEN_KIND = "gen_para"
EXAMPLES = 3                                            # per batch, in the result's materials.examples
DONE, CUT, NOT_RUN, ERROR, MEMORY_STOP = R6.DONE, R6.CUT, R6.NOT_RUN, R6.ERROR, R6.MEMORY_STOP
SIM_NOTE = ("SMOKE — CPU smoke run with a simulated GPU clock (every operation advances it by "
            "sb18_estimate.SIM_COSTS['%s']); designed check values and paraphrases; not a result")
F = Fraction


def check_plan(contract):
    R17.check_plan(contract)
    if UNITS != EST.ORDER:
        raise ImplementationFail("the unit order differs from sb18_estimate.ORDER")
    if contract.streams.rows * len(BATCHES) != EST.FACTS:
        raise ImplementationFail("the estimate counts %d facts, the contract has %d" % (
            EST.FACTS, contract.streams.rows * len(BATCHES)))
    if (PA.N_PARAPHRASES, PA.MAX_KEPT, PA.MIN_WORDS, PA.MAX_WORDS, PA.FRAGMENT_MIN_WORDS) != (8, 8, 5, 40, 3):
        raise ImplementationFail("the filter's numbers are not the message's (8, 8, 5, 40, 3)")
    return True


# ------------------------------------------------------------------------------------------------ SB16's, SB17's records

def code_now17():
    """The sha256 of the code SB17 ran, as this run's files have it (SB17's CODE_DIRS and the sb3 / metrix_e2b
    sources; test files are not code a run uses)."""
    now = {"%s/%s" % (q.parent.name, q.name): hashlib.sha256(q.read_bytes()).hexdigest()
           for d in R17.CODE_DIRS for q in sorted(d.glob("*.py")) if not q.name.startswith("test_")}
    now.update(R16.code_sha256_extra())
    return now


def read_sb17(path, smoke, device_name, committed=R17.committed_as_is):
    """SB17's result (read only) with the checks of the module docstring that need no data. Returns {"path",
    "sha256", "record"}; raises SystemExit("REFUSED: ...") (read_record turns it into 'not usable')."""
    path = Path(path).resolve()
    if not path.exists():
        raise SystemExit("REFUSED: SB17's result %s does not exist" % R4.shown(path))
    raw = path.read_bytes()
    rec = json.loads(raw.decode("utf-8"))
    if rec.get("label") != SD.SANDBOX_LABEL or "sb16" not in rec or "rulers" not in rec or \
            rec.get("verdict") not in AN17.WORDS:
        raise SystemExit("REFUSED: %s is not an SB17 result" % R4.shown(path))
    if bool(rec.get("smoke")) != bool(smoke):
        raise SystemExit("REFUSED: %s is %s, this run is %s" % (
            R4.shown(path), "a smoke output" if rec.get("smoke") else "an A100 result", "a smoke" if smoke else
            "the A100 run"))
    if not smoke:
        try:
            rel = str(path.relative_to(REPO))
        except ValueError:
            raise SystemExit("REFUSED: %s is outside the repository" % path)
        ok, ref = committed(rel)
        if not ok:
            raise SystemExit("REFUSED: %s is not committed as it is in %s" % (rel, ref))
        if (rec.get("device") or {}).get("name") != device_name:
            raise SystemExit("REFUSED: SB17 ran on %r, this machine has %r (the same device full name: "
                             "OWNER_MESSAGE.md C3)" % ((rec.get("device") or {}).get("name"), device_name))
    now = code_now17()
    differ = sorted(k for k, v in now.items() if (rec.get("code_sha256") or {}).get(k) != v)
    if differ:
        raise SystemExit("REFUSED: SB17 ran other code than this run's in %s" % ", ".join(differ))
    return {"path": path, "sha256": hashlib.sha256(raw).hexdigest(), "record": rec}


READERS = {"sb16": lambda *a, **k: R17.read_sb16(*a, **k), "sb17": lambda *a, **k: read_sb17(*a, **k)}


def _shown(path):
    try:
        return str(Path(path).resolve().relative_to(REPO))
    except ValueError:
        return str(path)


def read_record(key, path, smoke, device_name, **kw):
    """C3: SB16's ('sb16') or SB17's ('sb17') result with its checks. Never refuses: returns {"path", "usable",
    "why", "sha256", "record" (None if not usable)}."""
    try:
        got = READERS[key](path, smoke, device_name, **kw)
    except SystemExit as e:
        return {"path": _shown(path), "usable": False, "why": str(e).replace("REFUSED: ", "", 1), "sha256": None,
                "record": None}
    except (OSError, ValueError, KeyError, TypeError) as e:
        return {"path": _shown(path), "usable": False, "why": "%s: %s" % (type(e).__name__, e), "sha256": None,
                "record": None}
    return {"path": _shown(got["path"]), "usable": True, "why": None, "sha256": got["sha256"],
            "record": got["record"]}


def check_rulers(key, got, rulers, n_sha, smoke):
    """C3: the record's rulers are this run's (every key of run_sb16.ruler_identity) and its N is E2B's N; a record
    that fails becomes not usable (in place)."""
    if not got["usable"]:
        return got
    try:
        R17.check_sb16_rulers(got["record"], rulers, n_sha, smoke)
    except SystemExit as e:
        got.update(usable=False, why=str(e).replace("REFUSED: ", "", 1).replace("SB16", key.upper()), record=None)
    return got


def record_summary(got):
    """What the result file keeps of a record (not the record itself)."""
    rec = got["record"] or {}
    out = {"path": got["path"], "usable": got["usable"], "why": got["why"], "sha256": got["sha256"]}
    if got["usable"]:
        out.update({"code_commit": rec.get("code_commit"), "host": rec.get("host"), "device": rec.get("device"),
                    "same_host": rec.get("host") == socket.gethostname(), "end_reason": rec.get("end_reason"),
                    "exit_code": rec.get("exit_code"), "gpu_seconds": rec.get("gpu_seconds"),
                    "verdict": rec.get("verdict"),
                    "units": {u.get("name"): u.get("status") for u in rec.get("units", [])}})
    return out


# ------------------------------------------------------------------------------------------------ the facts

def fact_list(st):
    """[{"batch", "row", "fact", "original", "ids"}]: the facts of both batches in stream-row order (batch 1 first):
    the fact, its training sentence (train_F.jsonl) and the encoded training sequence (which must be the one the
    streams index: st["seqs"])."""
    facts = {f["fact_id"]: f for f in st["rows"]["facts.jsonl"]}
    eot = st["contract"].v1b.training.endoftext_id
    out = []
    for b in BATCHES:
        rows = D.batch_rows(st["rows"]["train_F.jsonl"], st["batches"][b])
        if len(rows) != len(st["seqs"][b]):
            raise ImplementationFail("%s: %d training sentences, %d encoded" % (b, len(rows), len(st["seqs"][b])))
        for i, r in enumerate(rows):
            f = facts[r["fact_id"]]
            ids = st["seqs"][b][i]
            if st["tok"].encode(r["text"], add_special_tokens=False) + [eot] != ids:
                raise ImplementationFail("%s row %d: the training sentence is not the encoded stream row" % (b, i))
            if f["entity"] not in r["text"] or f["answer"] not in r["text"]:
                raise ImplementationFail("%s: the training sentence lacks the entity or the answer" % r["fact_id"])
            out.append({"batch": b, "row": i, "fact": f, "original": r["text"], "ids": ids})
    return out


def encode_lists(tok, rec, seqs, eot):
    """{batch: [[ids of the original, ids of each kept sentence ...]]}: B2's lists as training sequences (statement
    ids without special tokens + <|endoftext|>, as metrix_e2b.train.encode_corpus); position 0 is the stream's own
    encoded sentence."""
    out = {}
    for b in BATCHES:
        lists = PA.sentence_lists(rec, b)
        if len(lists) != len(seqs[b]):
            raise ImplementationFail("%s: the materials have %d facts, the stream %d rows" % (b, len(lists),
                                                                                         len(seqs[b])))
        enc = []
        for i, lst in enumerate(lists):
            if tok.encode(lst[0], add_special_tokens=False) + [eot] != seqs[b][i]:
                raise ImplementationFail("%s row %d: the materials' original is not the stream's sentence" % (b, i))
            enc.append([seqs[b][i]] + [tok.encode(s, add_special_tokens=False) + [eot] for s in lst[1:]])
        out[b] = enc
    return out


# ------------------------------------------------------------------------------------------------ generation

def smoke_answer(j, fact, original):
    """Smoke only: the designed answer of fact number j (the smoke model writes nothing a filter keeps): j mod 4
    sentences that pass, and one line for each rule that rejects (the duplicate only when a sentence was kept)."""
    e, a = fact["entity"], fact["answer"]
    good = ["It is recorded that %s is linked with %s." % (e, a), "Records show %s together with %s in this fact." %
            (a, e), "People say that %s goes with %s here." % (e, a)][:j % 4]
    lines = [original] + good[:1] + ["Is %s linked with %s here?" % (e, a)] + good[:1] + \
        ["It is recorded that this place is linked with %s." % a] + good[1:2] + \
        ["It is recorded that %s is linked with it." % e, "%s %s." % (e, a)] + good[2:3] + \
        ["%s stands on the banks of which river and %s is its name." % (e, a)]
    return "\n".join(lines)


def make_materials(ctx, model, out, op):
    """A: one generation per fact, batch by batch (each a timed operation), then the filter. Returns (file bytes,
    sha256, record)."""
    sh = ctx.shared
    facts, B, new = sh["facts"], sh["gen"]["batch"], sh["gen"]["max_new"]
    contexts = [EV.gen_context(ctx.tok, PA.prompt_text(x["original"])) for x in facts]
    gen = out["generation"] = {"items": len(facts), "batches": 0, "seconds": 0.0, "batch_seconds": [], "done": False}
    items = []
    for b in range(0, len(facts), B):
        with op(GEN_KIND, "%s: batch %d" % (out["name"], b // B + 1)) as t:
            got = EV.generate(model, contexts[b:b + B], ctx.ev, ctx.device, new, B)
        gen["seconds"] += t["seconds"]
        gen["batches"] += 1
        gen["batch_seconds"].append(t["seconds"])
        for j, (x, c, ids) in enumerate(zip(facts[b:b + B], contexts[b:b + B], got), b):
            answer = (ids,) + EV.decode_generation(ctx.tok, ids, ctx.ev, new)
            designed = smoke_answer(j, x["fact"], x["original"]) if ctx.mode.smoke else None
            items.append(PA.fact_item(x["batch"], x["row"], x["fact"], x["original"], c, answer, sh["fragments"],
                                      designed))
    gen["done"] = True
    out["parts_done"].append("generation")
    return PA.build_materials(items, sh["fragments"], sh["gen"]["record"])


def materials_summary(data, sha, rec, path, gen):
    by = {}
    for it in rec["facts"]:
        if len(by.setdefault(it["batch"], [])) < EXAMPLES:
            by[it["batch"]].append({k: it[k] for k in ("fact_id", "batch", "original", "answer_text", "kept")})
    return {"file": str(path), "sha256": sha, "bytes": len(data), "prompt": rec["prompt"],
            "fragments": rec["fragments"], "rules": rec["rules"], "max_kept": rec["max_kept"],
            "choices": list(PA.CHOICES), "kept_per_fact": PA.kept_counts(rec), "stats": PA.stats(rec),
            "batches": gen["batches"], "seconds": gen["seconds"], "batch_seconds": gen["batch_seconds"],
            "max_new_tokens": rec["generation"]["max_new_tokens"], "gen_batch": rec["generation"]["batch"],
            "examples": [x for b in BATCHES for x in by.get(b, [])]}


def unit_generation(ctx, out):
    """Unit 1 (module docstring)."""
    g = ctx.guard
    R6.new_entry(out, "generation", g)
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder = {}
    try:
        torch.manual_seed(SDD.SEED)                     # greedy decoding draws nothing
        holder["model"] = R6.load_n(ctx, op, out)
        data, sha, rec = make_materials(ctx, holder["model"], out, op)
        path = ctx.shared["materials_path"]
        R6.write_materials(path, data)
        out["materials"] = materials_summary(data, sha, rec, path, out["generation"])
        eot = ctx.contract.v1b.training.endoftext_id
        ctx.shared["para"] = {"sha256": sha, "variants": encode_lists(ctx.tok, rec, ctx.seqs, eot)}
        k = out["materials"]["stats"]["kept"]
        out["status"], out["end"] = DONE, "materials written: %s (sha256 %s)" % (path, sha)
        R4.log("materials: %s, sha256 %s, %d bytes; kept per fact min %s / median %s / max %s, total %d; facts with "
               "0: %d, with < 3: %d" % (path, sha, len(data), k.get("min"), k.get("median"), k.get("max"), k["total"],
                                        k["facts_with_0"], k["facts_below_3"]))
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, holder)
        gc.collect()


# ------------------------------------------------------------------------------------------------ the unit

def step_logger(rot, out):
    """train_f's log_fn for PARA: the reads of the step just trained must be exactly its stream rows, each once and
    in order; the list position and the appearance number of every sentence go into the step's log entry."""
    def log(entry):
        uses = {b: rot[b].drain() for b in BATCHES}
        at = {b: 0 for b in BATCHES}
        pos, app = [], []
        for b, i in entry["rows"]:
            if at[b] >= len(uses[b]) or uses[b][at[b]][0] != i:
                raise ImplementationFail("%s step %d: the sentences read are not the step's stream rows" % (
                    out["name"], entry["step"]))
            _, k, j = uses[b][at[b]]
            at[b] += 1
            app.append(k)
            pos.append(j)
        if any(at[b] != len(uses[b]) for b in BATCHES):
            raise ImplementationFail("%s step %d: more sentences were read than the step trains" % (
                out["name"], entry["step"]))
        entry["appearance"], entry["variants"] = app, pos
        out["log"].append(entry)
    return log


def unit_seed(ctx, out, seed):
    """Units 2 and 3 (module docstring): run_sb17.unit_seed with the rotating sentences."""
    c, g = ctx.contract, ctx.guard
    name = "PARA-%d" % seed
    R6.new_entry(out, name, g)
    para = ctx.shared.get("para")
    if para is None:
        out["status"], out["end"] = NOT_RUN, "no paraphrase materials (the generation unit did not finish)"
        return
    spec = CT.cons_spec(c, seed, run=name)
    rule = CT.cons_rule(c)
    start = ctx.shared["start"]
    rot = {b: PA.Rotating(para["variants"][b]) for b in BATCHES}
    out.update({"seed": seed, "arm": "PARA", "stage": spec.stage, "parts": [list(p) for p in spec.parts],
                "learning_rate": spec.learning_rate, "weight_decay": spec.weight_decay, "warmup_steps": c.warmup,
                "s_max": spec.steps, "rule": dict(R6.rule_record(rule), reads="min(Acq1, Acq2)",
                                                 threshold=rule.threshold[CT.CONS_NUMBER]),
                "start": dict(start, **{"from": "N"}), "checks": [], "log": [], "outcome": None, "steps_run": 0,
                "s_star": None, "stop_step": None, "switch_step": None, "sentences": CT.sentences(spec.parts, 0),
                "paraphrase": {"materials_sha256": para["sha256"], "rule": "list[k mod len(list)], k = the fact's "
                               "appearance number from 0; list = [original, kept paraphrases in generation order]",
                               "list_lengths": {b: [len(v) for v in para["variants"][b]] for b in BATCHES}},
                "end_check": None, "evaluation": None, "d2prime": None})
    op = LM.operation(g, ctx.memory, out["seconds"], out["memory"])
    holder, progress = {}, {}
    try:
        torch.manual_seed(seed)                         # nothing in the training draws from it (E2B's streams)
        holder["model"] = model = R6.load_n(ctx, op, out)
        sched = CT.cons_schedule(c, start["a0"])
        res = CT.train_f(model, rot, spec, c, ctx.mode, ctx.device, sched=sched,
                         on_check=R17.check_handler(ctx, spec, op, out), op=op, step_kind=CT.STEP_KIND["CONS"],
                         log_fn=step_logger(rot, out), streams_n=len(ctx.seqs["batch1"]), progress=progress)
        out.update({k: res[k] for k in ("outcome", "s_star", "stop_step", "switch_step", "fact_tokens",
                                        "wall_seconds", "trainable", "steps_run")})
        out["step_seconds"] = TR.step_stats(res["log"])
        out["sentences"] = CT.sentences(spec.parts, res["steps_run"])
        last = res["checks"][-1]                        # train_f: the stop step's both-batch check
        out["end_check"] = R6.end_record(last, res["stop_step"], "the stop step's check (both batches; %s)" %
                                         last["schedule_kind"], [T.COARSE])
        out["stop_value"] = CT.cons_value(last)
        out["end_detail"] = R17.outcome_text(res)
        out["parts_done"].append("train")
        use = AN.variant_use(out)
        ctx.log("%s: %s; end point step %d: Acq1 %s, Acq2 %s; %d sentences, %d of them paraphrases" % (
            name, out["end_detail"], out["stop_step"], out["end_check"]["acq1"], out["end_check"]["acq2"],
            out["sentences"]["sentences"], use["paraphrase_reads"]))
        R6.measure(ctx, model, out, op)
        out["status"], out["end"] = DONE, "%s; measured at step %d" % (out["end_detail"], out["stop_step"])
    except LM.TimeLimit as e:
        out["status"], out["end"] = CUT, "time limit: %s" % e
        if "train" not in out["parts_done"]:
            TR.keep_progress(out, progress)
            out["sentences"] = CT.sentences(spec.parts, out["steps_run"])
        raise
    except LM.MemoryLimit as e:
        out["status"], out["end"] = MEMORY_STOP, "memory limit: %s" % e
        raise
    except Exception as e:
        out["status"], out["end"] = ERROR, "%s: %s" % (type(e).__name__, e)
        raise
    finally:
        R6.close_entry(ctx, out, holder)


# ------------------------------------------------------------------------------------------------ smoke designs

SMOKE_DESIGN = {"PARA-%d" % s: R17.SMOKE_DESIGN["CONS-%d" % s] for s in SEEDS}       # SB17's designed check values
SMOKE_PATHS = {"PARA-%d" % s: R17.SMOKE_PATHS["CONS-%d" % s] for s in SEEDS}
SMOKE_EXPECT = {"PARA-%d" % s: R17.SMOKE_EXPECT["CONS-%d" % s] for s in SEEDS}
SMOKE_PARAPHRASES = "designed answers (run_sb18.smoke_answer): fact number j keeps j mod 4 sentences; every answer " \
                    "holds one line for each rejecting rule"


def check_smoke_design():
    rows = {u: (sw, st) for u, (_, sw, st, _) in SMOKE_EXPECT.items()}
    if rows != EST.SIM_ROWS:
        raise ImplementationFail("the smoke design differs from sb18_estimate.SIM_ROWS")


# ------------------------------------------------------------------------------------------------ main

def main(argv=None):
    ap = argparse.ArgumentParser(prog="run_sb18.py")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--sb16-result", help="SB16's result (default: see the module docstring)")
    ap.add_argument("--sb17-result", help="SB17's result (default: see the module docstring)")
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--sim-clock", choices=tuple(EST.SIM_COSTS), help="smoke only: the simulated GPU clock")
    a = ap.parse_args(argv)
    st = R6.common_setup(a, OWNER_REL, "SB18", RESULTS_DIR, SMOKE_DIR, SIM_DIR, (RESULT_JSON, SUMMARY_MD), SIM_NOTE)
    check_plan(st["contract"])
    check_smoke_design()
    smoke, sim, note, out_dir = st["smoke"], st["sim"], st["note"], st["out_dir"]
    mpath = st["work"] / PA.MATERIALS_FILE
    if mpath.exists():
        raise SystemExit("REFUSED: %s already exists (the materials are never overwritten; use a new --work)" % mpath)
    got = {k: read_record(k, getattr(a, "%s_result" % k) or RECORD_DEFAULT[k][smoke], smoke, st["device_rec"]["name"])
           for k in ("sb16", "sb17")}
    res = R16.start_record(st, "SB18 (OWNER_MESSAGE.md A, B, C3, D): PARA = SB17's CONS with each fact's sentence "
                               "rotating through [original, N's kept paraphrases], seeds 101 and 202; its four "
                               "rulers; the verdicts against SB17's CONS and SB16's DIRECT", "SB18", CODE_DIRS,
                           EST.FIRST_ESTIMATE)
    res["plan"]["para"] = {"prompt": PA.PROMPT, "rules": list(PA.RULES), "max_kept": PA.MAX_KEPT,
                           "words": [PA.MIN_WORDS, PA.MAX_WORDS], "fragment_min_words": PA.FRAGMENT_MIN_WORDS,
                           "rotation": "list[k mod len(list)]; list = [original, kept paraphrases]"}
    res["notes"] = ["values on DEV, GSM8K train and IFEval only; no TEST file is generated or read (sb4_data TEST "
                    "guard)", "N's reference values (D2', GSM8K, IFEval) are SB4's N (n_reference; the same as "
                    "SB16's and SB17's); D1 damage against E2B's N DEV units",
                    "PARA is SB17's CONS (the same spec, streams, checks, stop rule and step code) with the "
                    "sentence of a fact's k-th appearance taken from its list (sb18_para.Rotating)",
                    "the paraphrase materials are written outside the repository (units[0].materials.file); this "
                    "file keeps their sha256, the kept count of every fact and a few examples",
                    "the verdicts (OWNER_MESSAGE.md D) are computed by sb18_analysis.verdict from SB17's units "
                    "(CONS; the word) and SB16's units (DIRECT; the VS_DIRECT_ word); a record that is absent or "
                    "fails a check gives missing comparisons, it does not stop the run (C3)"]
    res["verdict_notes"] = list(AN.NOTES)
    load_base, n_sha, n_acq1, n_units, n_src, model_rec = R6.base_loader(st)
    res["model"] = model_rec
    res["records_read"] = R6.records_sha256(RECORDS_READ)
    start = R17.n_start(smoke)
    if sim:
        clock = LM.SimClock(EST.SIM_COSTS[sim])
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB18", now=clock.now, sim=clock, watchdog=False)
        res["sim_costs"], res["sim_expected"] = EST.SIM_COSTS[sim], EST.SIM_EXPECT[sim]
    else:
        guard = LM.Guard(EST.FIRST_ESTIMATE, "SB18")
    memory = LM.Memory(st["device"])
    clock_state = {"stopped": False}

    def write(intervals=None, stopped=False):
        if not (stopped or clock_state["stopped"]):
            res["gpu_seconds"] = guard.seconds()
        clock_state["stopped"] = clock_state["stopped"] or stopped
        res["written_utc"] = R4.utc()
        res["memory_peaks"] = memory.peaks
        res["test_guard_refused"] = list(SD._GUARD["refused"])
        return AN.write_outputs(res, got["sb16"]["record"], got["sb17"]["record"], out_dir, note, intervals)

    ctx = R6.make_context(st, guard, memory, load_base, n_units, n_acq1, n_sha, write)
    if smoke:
        src = next((got[k] for k in ("sb16", "sb17") if got[k]["usable"]), None)
        if src is not None:                             # as SB17's smoke: the smoke model's N reference of the record
            rec = src["record"]
            ctx.n_sha = n_sha = rec["n"]["state_sha256"]
            ctx.n_units = AN6.n_units_full(rec["n_reference"])
            res["n_reference"] = rec["n_reference"]
            n_src = "the smoke model (%s)" % src["path"]
        else:                                           # no usable record: N is measured here (as SB16's smoke)
            ctx.n_sha = n_sha = T.state_sha256(load_base())
            res["n_reference"] = R6.n_reference_smoke(ctx)
        ctx.designer = R6.designer_of(SMOKE_DESIGN)
        res["smoke_design"] = dict(SMOKE_PATHS, scenario=sim, paraphrases=SMOKE_PARAPHRASES)
    else:
        res["n_reference"] = R6.n_reference_sb4(R6.SB4_RESULT, ctx.d2_items, st["g_rows"], st["i_rows"])
    res["n"] = {"state_sha256": n_sha, "source": n_src, "acq1": start.get("n_acq1"), "acq2": start.get("n_acq2")}
    res["rulers"] = R16.ruler_identity(st, ctx, res["n_reference"])
    for k in ("sb16", "sb17"):
        check_rulers(k, got[k], res["rulers"], n_sha, smoke)
        res[k] = record_summary(got[k])
        R4.log("%s's result %s: %s" % (k.upper(), got[k]["path"], "usable (sha256 %s…; code, rulers, N and device "
                                       "equal to this run's)" % got[k]["sha256"][:16] if got[k]["usable"] else
                                       "NOT USABLE: %s -- its comparisons are missing" % got[k]["why"]))
    sizes = {"batch": EST.SMOKE_GEN_BATCH, "max_new": EST.SMOKE_GEN_MAX_NEW} if smoke else \
        {"batch": EV.GEN_BATCH, "max_new": EV.MAX_NEW_TOKENS}
    fragments = PA.dev_fragments(st["fz"].v1b.templates)
    ctx.shared.update(start=start, facts=fact_list(st), fragments=fragments, materials_path=mpath, para=None,
                      gen=dict(sizes, record={"decoding": st["materials"]["generation"]["decoding"],
                                              "chat_template": st["materials"]["generation"]["chat_template"],
                                              "max_new_tokens": sizes["max_new"], "batch": sizes["batch"],
                                              "model_revision": st["materials"]["generation"]["model_revision"],
                                              "user_turn": "sb18_para.PROMPT with {sentence} = the training sentence",
                                              "designed": SMOKE_PARAPHRASES if smoke else None}))
    R4.log("PARA: %d facts (batch 1 %d, batch 2 %d); a_0 = %s (%s); DEV fixed fragments: %s" % (
        len(ctx.shared["facts"]), len(st["seqs"]["batch1"]), len(st["seqs"]["batch2"]), start["a0"],
        start["a0_from"], "; ".join("%s [%s]" % (f["text"], f["template_id"]) for f in fragments)))
    units = [("generation", unit_generation)] + [("PARA-%d" % s, (lambda s_: lambda c, o: unit_seed(c, o, s_))(s))
                                                 for s in SEEDS]
    code = 1
    try:
        guard.start()
        res["gpu_clock_started_utc"] = R4.utc()
        R4.log("GPU clock started")
        res["end_reason"] = R6.run_units(ctx, res["units"], units)
        code = 0
    except LM.MemoryLimit as e:
        res["end_reason"], code = "memory limit: %s" % e, 3
    except Exception as e:                       # noqa: BLE001 -- recorded, then shown below
        res["end_reason"], code = "error: %s: %s" % (type(e).__name__, e), 1
        res["traceback"] = traceback.format_exc()
    finally:
        R6.finish(res, guard, write, AN.intervals, code, "SB18")
        an = AN.analyze(res, got["sb16"]["record"], got["sb17"]["record"])
        for v in (an["verdict"], an["verdict_vs_direct"]):
            R4.log("verdict against %s: %s%s" % (v["control"], v["word"], "" if not v["listed"] else " (%s)" %
                                                 "; ".join(v["listed"])))
        R4.log("written %s and %s (GPU clock stopped at %.0f s)" % (R4.shown(out_dir / RESULT_JSON),
                                                                    R4.shown(out_dir / SUMMARY_MD),
                                                                    res["gpu_seconds"]))
    R4.log("end: %s; GPU clock %.0f s; exit %d" % (res["end_reason"], res["gpu_seconds"], code))
    if "traceback" in res:
        print(res["traceback"], file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
