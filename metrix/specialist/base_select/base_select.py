"""SANDBOX：不是证据

base_select: what four untrained open base models answer on exam_v1 DEV (metrix/specialist/base_select/OWNER_MESSAGE.md;
README.md). Letter scoring as D2' (metrix/e2b/src/metrix_e2b/evaluate.py score_d2, damage_data.check_letter_tokens):
no text is generated; the logits of the next token on the option letters are compared.

This file is written and tested on CPU with a fake model and a fake tokenizer (test_base_select.py). The commands
`prepare`, `preflight` and `run` are for the rented A100 only (RUN_ON_A100.md); nothing here downloads or loads a
model when the file is imported or tested. torch, transformers and huggingface_hub are imported inside the functions
that need them.

  python metrix/specialist/base_select/base_select.py prepare   --inputs DIR      revisions, config.json, memory table
  python metrix/specialist/base_select/base_select.py preflight --inputs DIR      the checks of OWNER_MESSAGE.md D3
  python metrix/specialist/base_select/base_select.py run       --inputs DIR --work DIR   the four models, in order

Definitions (OWNER_MESSAGE.md B; the choices where the message leaves room are listed in README.md section 6):
  input     tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True,
            **kwargs) encoded with add_special_tokens=False; kwargs = {"enable_thinking": False} for the Qwen3
            candidates, {} for Phi. prompt = the question's prompt_a or prompt_b, unchanged: the rendered text must
            contain it exactly once.
  letters   LAYER: A-G; CONFLICT, MATCH: A-D. Each letter X must be one token (encode("X") has length 1, the ids all
            different) and appending "X" to a rendered text must add exactly that token; otherwise the model is not
            run (Stop).
  score     the logit of each of the question's letters at the last position (the next token), read from the bf16
            model's output and stored as the float it is; choice = the letter with the single largest logit; a tie
            for the largest is recorded as "tie" and counts as wrong (D2' rule: evaluate.judge).
  batches   per prompt kind the 360 questions in file order, BATCH_SIZE at a time, right padding. The recheck
            recomputes the whole batches that hold RECHECK_N sampled questions and compares the stored logits
            exactly.
"""
import argparse
import collections
import hashlib
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
from fractions import Fraction
from pathlib import Path

LABEL = "SANDBOX：不是证据"
HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]
EXAM_DIR = HERE.parent / "exam_v1"
EXAM_README = EXAM_DIR / "README.md"
DEV_FILE = EXAM_DIR / "data" / "dev_questions.jsonl"
CANDIDATES_FILE = HERE / "candidates.json"
RESULTS_DIR = HERE / "results"
BRANCH = "metrix-e2"

# OWNER_MESSAGE.md A: the four candidates and no other (key, HF name, family); file order = the message's order.
EXPECTED = (("qwen3-1.7b", "Qwen/Qwen3-1.7B", "qwen3"), ("qwen3-4b", "Qwen/Qwen3-4B", "qwen3"),
            ("qwen3-8b", "Qwen/Qwen3-8B", "qwen3"), ("phi-4-mini-instruct", "microsoft/Phi-4-mini-instruct", "phi"))
REFERENCE_REVISION = {"qwen3-1.7b": "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"}     # E2B's pinned revision
RUN_ORDER = ("qwen3-1.7b", "qwen3-4b", "phi-4-mini-instruct", "qwen3-8b")            # D2
CHAT_KWARGS = {"qwen3": {"enable_thinking": False}, "phi": {}}                       # B1

KINDS = ("a", "b")                                                                   # B3: (c) is not used
LETTERS = {"LAYER": "ABCDEFG", "CONFLICT": "ABCD", "MATCH": "ABCD"}                   # B2
TYPES = ("LAYER", "CONFLICT", "MATCH")
STEPS = (1, 2, 3)
CATEGORIES = ("generic", "proprietary")
N_QUESTIONS, N_PER_TYPE = 360, 120
BATCH_SIZE = 8                                                                       # B5 (recorded in every output)
RECHECK_N, RECHECK_SEED = 20, 20261221                                               # B5

GB = 10 ** 9
BF16_BYTES_PER_PARAM, TRAIN_BYTES_PER_PARAM, LIMIT_GB = 2, 16, 80                    # A; C4
GUESS = {"LAYER": Fraction(1, 7), "CONFLICT": Fraction(1, 4), "MATCH": Fraction(1, 4)}   # C1
RESOLUTION = {"type": Fraction(7, 100), "all": Fraction(4, 100)}                     # C2
NOT_TRAINABLE = "单张 A100 不能全参数训练"                                             # C4
SB16_SCALE = 1.33   # Review Gate 裁决 2: SB16 measured 1.7B train-step peak 36.7 GB / formula 27.5 GB; SUMMARY.md reference column only

LIMIT_NO_NEW_MODEL_S, LIMIT_HARD_S = 55 * 60, 60 * 60                                # D1
DOWNLOAD_PATTERNS = ["*.json", "*.safetensors", "*.txt", "*.jinja", "*.model"]


class Stop(Exception):
    """Something is not as OWNER_MESSAGE.md defines it: stop and report; nothing is repaired on the machine (D5)."""


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=1) + "\n"


# ------------------------------------------------------------------------------------------------- candidates (A)

def load_candidates(path=CANDIDATES_FILE):
    """The candidate rows of candidates.json; exactly the four of OWNER_MESSAGE.md A, in its order."""
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("label") != LABEL:
        raise Stop("candidates.json does not start with the SANDBOX label")
    rows = doc["candidates"]
    if [(r["key"], r["hf_name"], r["family"]) for r in rows] != list(EXPECTED):
        raise Stop("candidates.json does not hold exactly the four candidates of OWNER_MESSAGE.md A")
    for r in rows:
        rev = r["revision"]
        if rev != "" and not re.fullmatch(r"[0-9a-f]{40}", rev):
            raise Stop("candidates.json: revision of %s is neither empty nor a 40-hex commit" % r["key"])
        if r["key"] in REFERENCE_REVISION and rev != REFERENCE_REVISION[r["key"]]:
            raise Stop("candidates.json: %s must stay at E2B's revision %s" % (r["key"], REFERENCE_REVISION[r["key"]]))
    return rows


def param_count(config):
    """Number of parameters from the fields of a HF config.json (dict). model_type 'qwen3' (Qwen3ForCausalLM) and
    'phi3' (Phi3ForCausalLM; Phi-4-mini); the formulas are checked against randomly initialized small models of the
    same classes in test_base_select.py. A tied output layer (tie_word_embeddings) is counted once."""
    mt = config.get("model_type")
    v, h, n, inter = (config[k] for k in ("vocab_size", "hidden_size", "num_hidden_layers", "intermediate_size"))
    heads = config["num_attention_heads"]
    kv = config.get("num_key_value_heads") or heads
    if mt == "qwen3":
        hd = config.get("head_dim") or h // heads
        attn = h * heads * hd + 2 * h * kv * hd + heads * hd * h + 2 * hd       # q, k, v, o, q_norm, k_norm
        if config.get("attention_bias", False):
            attn += heads * hd + 2 * kv * hd + h
    elif mt == "phi3":
        hd = h // heads
        attn = h * (heads * hd + 2 * kv * hd) + heads * hd * h                  # qkv_proj, o_proj
    else:
        raise Stop("no parameter formula for model_type %r" % (mt,))
    layer = attn + 3 * h * inter + 2 * h                                        # MLP (no bias), two norms
    total = v * h + n * layer + h                                               # embedding, layers, final norm
    if not config.get("tie_word_embeddings", False):
        total += v * h                                                          # separate lm_head
    return total


def memory_numbers(n_params):
    """OWNER_MESSAGE.md A: bf16 weights (2 bytes / parameter), full-parameter AdamW estimate (16 bytes / parameter),
    its difference to 80 GB (GB = 10^9 bytes), and the line of C4."""
    bf16, train = n_params * BF16_BYTES_PER_PARAM, n_params * TRAIN_BYTES_PER_PARAM
    over = train > LIMIT_GB * GB
    return {"parameters": n_params, "bf16_weights_gb": round(bf16 / GB, 3), "adamw_full_train_gb": round(train / GB, 3),
            "adamw_minus_80_gb": round(train / GB - LIMIT_GB, 3), "over_80_gb": over,
            "trainable_line": NOT_TRAINABLE if over else "估算不超过 80 GB"}


def memory_table(rows, config_of):
    """`config_of(key)` -> the candidate's config.json as a dict."""
    out = []
    for r in rows:
        cfg = config_of(r["key"])
        out.append(dict({"key": r["key"], "hf_name": r["hf_name"], "model_type": cfg.get("model_type")},
                        **memory_numbers(param_count(cfg))))
    return out


# ---------------------------------------------------------------------------------------------------- questions

def load_questions(path=DEV_FILE):
    """The 360 DEV questions; the fields this task reads are checked. Only prompt_a and prompt_b are returned as
    prompts (prompt_c is never read into a model input)."""
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            q = json.loads(line)
            letters = LETTERS.get(q["type"])
            if letters is None or len(q["options"]) != len(letters):
                raise Stop("question %s: type / number of options not as exam_v1 defines" % q.get("id"))
            if q["answer"] != letters[q["answer_index"]] or q["steps"] not in STEPS or q["category"] not in CATEGORIES:
                raise Stop("question %s: answer, steps or category not as exam_v1 defines" % q["id"])
            for kind in KINDS:
                p = q["prompt_" + kind]
                if any("\n%s. %s\n" % (x, o) not in p for x, o in zip(letters, q["options"])):
                    raise Stop("question %s prompt_%s: an option line 'X. option' is missing" % (q["id"], kind))
            out.append({"id": q["id"], "type": q["type"], "steps": q["steps"], "category": q["category"],
                        "answer": q["answer"], "prompt_a": q["prompt_a"], "prompt_b": q["prompt_b"]})
    counts = collections.Counter(q["type"] for q in out)
    if len(out) != N_QUESTIONS or len({q["id"] for q in out}) != N_QUESTIONS or \
            any(counts[t] != N_PER_TYPE for t in TYPES):
        raise Stop("dev_questions.jsonl: %d questions %s, expected 360 = 3 x 120" % (len(out), dict(counts)))
    return out


def exam_data_hashes():
    """{data file: (sha256 stated in exam_v1/README.md, sha256 of the file)} for every data/ row of the README table."""
    table = dict(re.findall(r"^\| `(data/[^`]+)` \| `([0-9a-f]{64})` \|$", EXAM_README.read_text(encoding="utf-8"),
                            flags=re.M))
    if "data/dev_questions.jsonl" not in table:
        raise Stop("exam_v1/README.md states no sha256 for data/dev_questions.jsonl")
    return {name: (sha, sha256_file(EXAM_DIR / name)) for name, sha in sorted(table.items())}


def check_exam_data():
    bad = {k: v for k, v in exam_data_hashes().items() if v[0] != v[1]}
    if bad:
        raise Stop("exam_v1 data files differ from the sha256 of its README: %s" % sorted(bad))


# ------------------------------------------------------------------------------------- prompt, letters, judging

def encode(tok, text):
    return list(tok.encode(text, add_special_tokens=False))


def chat_text(tok, family, prompt):
    """B1: the model's own chat template, one user turn, add_generation_prompt=True. The prompt must appear in the
    rendered text unchanged, exactly once."""
    text = tok.apply_chat_template([{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True,
                                   **CHAT_KWARGS[family])
    if not isinstance(text, str) or text.count(prompt) != 1:
        raise Stop("the chat template does not render the prompt unchanged exactly once")
    return text


def template_parts(tok, family):
    """(head, tail) of the template around the user content, read from a probe prompt. For Qwen3 the template must
    react to enable_thinking (otherwise enable_thinking=false would be silently ignored)."""
    probe = "PROBE-7f3a"
    text = chat_text(tok, family, probe)
    head, tail = text.split(probe)
    if "enable_thinking" in CHAT_KWARGS[family]:
        other = tok.apply_chat_template([{"role": "user", "content": probe}], tokenize=False,
                                        add_generation_prompt=True, enable_thinking=True)
        if other == text:
            raise Stop("the chat template renders the same text with enable_thinking true and false")
    return head, tail


def check_letter_tokens(tok, letters=LETTERS["LAYER"]):
    """As damage_data.check_letter_tokens, for each model's own tokenizer: every option letter is one token and the
    tokens are all different; otherwise Stop. Returns {letter: id}. (D2' checks ' A' after 'The answer is'; here the
    next token after the generation prompt is scored, so the letter is encoded without a leading space.)"""
    got = {x: encode(tok, x) for x in letters}
    if any(len(v) != 1 for v in got.values()) or len({v[0] for v in got.values()}) != len(letters):
        raise Stop("the option letters are not different single tokens: %r" % (got,))
    return {x: got[x][0] for x in letters}


def context_ids(tok, family, prompt, letter_ids, letters):
    """The ids of the rendered chat text. Appending a letter must add exactly the letter's one token (as
    evaluate.d2_context); otherwise Stop."""
    text = chat_text(tok, family, prompt)
    ids = encode(tok, text)
    for x in letters:
        if encode(tok, text + x) != ids + [letter_ids[x]]:
            raise Stop("letter %s does not add its single token after the context of %r" % (x, prompt[:60]))
    return ids


def judge(logits, letters, answer):
    """choice = the letter with the single largest logit; a tie for the largest -> 'tie', wrong (D2' rule)."""
    top = max(logits[x] for x in letters)
    winners = [x for x in letters if logits[x] == top]
    choice = winners[0] if len(winners) == 1 else "tie"
    return choice, choice == answer


def batch_ranges(n, batch_size=BATCH_SIZE):
    return [(i, min(i + batch_size, n)) for i in range(0, n, batch_size)]


def recheck_indices(n=N_QUESTIONS, k=RECHECK_N, seed=RECHECK_SEED):
    return sorted(random.Random(seed).sample(range(n), k))


# ------------------------------------------------------------------------------------------------ forward pass

def letter_logits(model, contexts, token_ids, pad_id, device):
    """One batch: for each context (id list) the logits of the next token on `token_ids`, as Python floats of the
    model's output values (bf16 on the A100). Right padding with an attention mask; the last real position is read."""
    import torch
    width = max(len(c) for c in contexts)
    x = torch.full((len(contexts), width), pad_id, dtype=torch.long)
    m = torch.zeros((len(contexts), width), dtype=torch.long)
    for i, c in enumerate(contexts):
        x[i, :len(c)] = torch.tensor(c, dtype=torch.long)
        m[i, :len(c)] = 1
    with torch.no_grad():
        logits = model(input_ids=x.to(device), attention_mask=m.to(device)).logits
        rows = torch.arange(len(contexts), device=logits.device)
        last = torch.tensor([len(c) - 1 for c in contexts], device=logits.device)
        z = logits[rows, last][:, torch.tensor(list(token_ids), device=logits.device)]
        out = z.to(torch.float64).cpu().tolist()
    del logits, z
    return out


def score_model(model, tok, key, family, questions, device, batch_size=BATCH_SIZE):
    """B: every question x prompt kind (a), (b). Returns (rows, info); rows in the order kind a (file order), kind b.
    info: letter ids, pad id, template head / tail, the recheck result, seconds."""
    import torch
    model.eval()
    all_letters = LETTERS["LAYER"]
    letter_ids = check_letter_tokens(tok, all_letters)
    head, tail = template_parts(tok, family)
    pad_id = tok.pad_token_id if getattr(tok, "pad_token_id", None) is not None else getattr(tok, "eos_token_id", None)
    if pad_id is None:
        pad_id = 0
    ids7 = [letter_ids[x] for x in all_letters]
    t0 = time.time()
    contexts = {kind: [context_ids(tok, family, q["prompt_" + kind], letter_ids, LETTERS[q["type"]])
                       for q in questions] for kind in KINDS}
    t1 = time.time()
    ranges = batch_ranges(len(questions), batch_size)

    def forward(kind, lo, hi):
        vals = letter_logits(model, contexts[kind][lo:hi], ids7, pad_id, device)
        if any(v != v or v in (float("inf"), float("-inf")) for row in vals for v in row):
            raise Stop("non-finite logits (model %s, prompt %s, questions %d-%d)" % (key, kind, lo, hi - 1))
        return vals

    rows = []
    for kind in KINDS:
        vals = [v for lo, hi in ranges for v in forward(kind, lo, hi)]
        for q, v, ctx in zip(questions, vals, contexts[kind]):
            letters = LETTERS[q["type"]]
            logits = {x: v[all_letters.index(x)] for x in letters}
            choice, correct = judge(logits, letters, q["answer"])
            rows.append({"model": key, "prompt": kind, "id": q["id"], "type": q["type"], "steps": q["steps"],
                         "category": q["category"], "letters": letters, "logits": logits, "choice": choice,
                         "answer": q["answer"], "correct": correct, "n_tokens": len(ctx)})
    t2 = time.time()
    # B5: recompute the batches that hold the sampled questions; the stored logits must be equal
    sample = recheck_indices(len(questions), min(RECHECK_N, len(questions)))
    differing = []
    for kind_no, kind in enumerate(KINDS):
        for lo, hi in ranges:
            hit = [i for i in sample if lo <= i < hi]
            if not hit:
                continue
            vals = forward(kind, lo, hi)
            for i in hit:
                r = rows[kind_no * len(questions) + i]
                again = {x: vals[i - lo][all_letters.index(x)] for x in r["letters"]}
                if again != r["logits"]:
                    differing.append({"prompt": kind, "id": r["id"]})
    t3 = time.time()
    if device != "cpu":
        torch.cuda.synchronize()
    info = {"letter_token_ids": letter_ids, "pad_id": pad_id, "template_head": head, "template_tail": tail,
            "batch_size": batch_size, "forward_passes": len(rows),
            "recheck": {"questions": [questions[i]["id"] for i in sample], "prompt_kinds": list(KINDS),
                        "compared": len(sample) * len(KINDS), "differing": differing, "identical": not differing,
                        "rule": "random.Random(%d).sample(range(%d), %d); the whole batch of each sampled question "
                                "is recomputed" % (RECHECK_SEED, len(questions), min(RECHECK_N, len(questions)))},
            "seconds": {"encode_and_letter_checks": round(t1 - t0, 3), "score": round(t2 - t1, 3),
                        "recheck": round(t3 - t2, 3)}}
    return rows, info


# ------------------------------------------------------------------------------------------------------ summary

def _cell(rows):
    n, c = len(rows), sum(r["correct"] for r in rows)
    return {"n": n, "correct": c, "accuracy": round(c / n, 4) if n else None,
            "ties": sum(r["choice"] == "tie" for r in rows)}


def summarize(key, hf_name, revision, rows, batch_size=BATCH_SIZE):
    """B4: model x prompt x type x steps x category; with the margins (type x steps, type x category, type, all) and
    (b) - (a) (C3). Every n is the number of rows in the cell; the cells of one prompt kind partition its rows."""
    cells, by_type_steps, by_type_category, by_type, overall = [], [], [], [], []
    for kind in KINDS:
        rk = [r for r in rows if r["prompt"] == kind]
        overall.append(dict({"prompt": kind}, **_cell(rk)))
        for t in TYPES:
            rt = [r for r in rk if r["type"] == t]
            by_type.append(dict({"prompt": kind, "type": t}, **_cell(rt)))
            for s in STEPS:
                rs = [r for r in rt if r["steps"] == s]
                by_type_steps.append(dict({"prompt": kind, "type": t, "steps": s}, **_cell(rs)))
                for c in CATEGORIES:
                    cells.append(dict({"prompt": kind, "type": t, "steps": s, "category": c},
                                      **_cell([r for r in rs if r["category"] == c])))
            for c in CATEGORIES:
                by_type_category.append(dict({"prompt": kind, "type": t, "category": c},
                                             **_cell([r for r in rt if r["category"] == c])))
    if sum(c["n"] for c in cells) != len(rows):
        raise Stop("summary cells do not partition the rows")

    def acc(kind, t=None):
        src = overall if t is None else [x for x in by_type if x["type"] == t]
        x = [y for y in src if y["prompt"] == kind][0]
        return Fraction(x["correct"], x["n"])

    b_minus_a = {t: round(float(acc("b", t) - acc("a", t)), 4) for t in TYPES}
    b_minus_a["ALL"] = round(float(acc("b") - acc("a")), 4)
    return {"label": LABEL, "model": key, "hf_name": hf_name, "revision": revision, "batch_size": batch_size,
            "rows": len(rows), "ties": sum(r["choice"] == "tie" for r in rows), "overall": overall,
            "by_type": by_type, "by_type_steps": by_type_steps, "by_type_category": by_type_category,
            "cells": cells, "b_minus_a": b_minus_a}


def per_question_bytes(key, hf_name, revision, rows, batch_size=BATCH_SIZE):
    """per_question.jsonl: the first line is a header row with the SANDBOX label, then one row per forward pass."""
    head = {"label": LABEL, "header": True, "model": key, "hf_name": hf_name, "revision": revision,
            "batch_size": batch_size, "rows": len(rows)}
    lines = [json.dumps(head, ensure_ascii=False)] + [json.dumps(r, ensure_ascii=False) for r in rows]
    return ("\n".join(lines) + "\n").encode("utf-8")


def write_model_results(out_dir, key, hf_name, revision, rows, batch_size=BATCH_SIZE):
    """results/<key>/per_question.jsonl and summary.json; never overwritten."""
    out_dir = Path(out_dir)
    if out_dir.exists():
        raise Stop("%s exists; results are never overwritten" % out_dir)
    out_dir.mkdir(parents=True)
    (out_dir / "per_question.jsonl").write_bytes(per_question_bytes(key, hf_name, revision, rows, batch_size))
    summary = summarize(key, hf_name, revision, rows, batch_size)
    (out_dir / "summary.json").write_text(dump(summary), encoding="utf-8")
    return summary


def _f(x):
    return "—" if x is None else "%.4f" % x


def summary_md(summaries, memory, manifest):
    """results/SUMMARY.md from the per-model summaries (run order), the memory table and the manifest. States the
    reading lines of README.md section 3; no recommendation (C5)."""
    L = [LABEL, "", "# base_select · 汇总（exam_v1 DEV，不经训练，字母打分）", "",
         "判读线见 `metrix/specialist/base_select/README.md` 第 3 节（运行前写定）。本表不含推荐；选择由 Owner 做。",
         "正确率 = 正确数 / 题数；「tie」（最大 logit 并列）计为错。batch 大小 %d。" % BATCH_SIZE, "",
         "## 1. 候选与可训练线（由 config.json 的字段算；GB = 10^9 字节）", "",
         "| 候选 | 参数量 | bf16 权重 GB | 全参数 AdamW 估算 GB（16 字节/参数） | 与 80 GB 的差 | 可训练线 "
         "| 按 SB16 实测比例放大 GB（估算 × %.2f，只作参照） |" % SB16_SCALE, "|---|---|---|---|---|---|---|"]
    for m in memory:
        L.append("| %s | %d | %.3f | %.3f | %+.3f | %s | %.3f |" % (m["hf_name"], m["parameters"], m["bf16_weights_gb"],
                 m["adamw_full_train_gb"], m["adamw_minus_80_gb"], m["trainable_line"],
                 m["adamw_full_train_gb"] * SB16_SCALE))
    L += ["", "最后一列（Review Gate 裁决 2）：1.7B 在 SB16 的训练步峰值 36.7 GB ÷ 公式值 27.5 GB = %.2f，各候选的"
          "公式值乘 %.2f，只作参照；不改变可训练线与「进不进选择范围」的判定。某个候选能否全参数训练，"
          "要另做实测，不凭此列。" % (SB16_SCALE, SB16_SCALE)]
    L += ["", "## 2. 正确率：模型 × 提示 × 类", "",
          "猜测线：LAYER 0.143，CONFLICT 0.25，MATCH 0.25。", "",
          "| 模型 | 提示 | LAYER (120) | CONFLICT (120) | MATCH (120) | 全部 (360) | tie 数 |", "|---|---|---|---|---|---|---|"]
    for s in summaries:
        for kind in KINDS:
            t = {x["type"]: x for x in s["by_type"] if x["prompt"] == kind}
            o = [x for x in s["overall"] if x["prompt"] == kind][0]
            L.append("| %s | (%s) | %s | %s | %s | %s (%d/%d) | %s |" % (
                s["model"], kind, _f(t["LAYER"]["accuracy"]), _f(t["CONFLICT"]["accuracy"]), _f(t["MATCH"]["accuracy"]),
                _f(o["accuracy"]), o["correct"], o["n"], o["ties"]))
    L += ["", "## 3. 读规则能力：(b) − (a)（(b) 是上限参照）", "", "| 模型 | LAYER | CONFLICT | MATCH | 全部 |", "|---|---|---|---|---|"]
    for s in summaries:
        d = s["b_minus_a"]
        L.append("| %s | %+.4f | %+.4f | %+.4f | %+.4f |" % (s["model"], d["LAYER"], d["CONFLICT"], d["MATCH"], d["ALL"]))
    L += ["", "## 4. 两两之差与分辨线（单类差 < 0.07、全部差 < 0.04 视为分不出）", "",
          "| 提示 | 模型对 | 范围 | 正确率之差 | 判读 |", "|---|---|---|---|---|"]
    for kind in KINDS:
        for i in range(len(summaries)):
            for j in range(i + 1, len(summaries)):
                a, b = summaries[i], summaries[j]
                for scope in TYPES + ("ALL",):
                    def frac(s):
                        src = s["overall"] if scope == "ALL" else [x for x in s["by_type"] if x["type"] == scope]
                        x = [y for y in src if y["prompt"] == kind][0]
                        return Fraction(x["correct"], x["n"])
                    d = frac(b) - frac(a)
                    line = RESOLUTION["all" if scope == "ALL" else "type"]
                    L.append("| (%s) | %s − %s | %s | %+.4f | %s |" % (
                        kind, b["model"], a["model"], "全部" if scope == "ALL" else scope, float(d),
                        "分不出" if abs(d) < line else "差不小于分辨线"))
    L += ["", "## 5. 模型 × 提示 × 类 × 步数 × 通用/专有（正确率，正确数/题数）", "",
          "| 模型 | 提示 | 类 | 步数 | 通用 | 专有 |", "|---|---|---|---|---|---|"]
    for s in summaries:
        cells = {(c["prompt"], c["type"], c["steps"], c["category"]): c for c in s["cells"]}
        for kind in KINDS:
            for t in TYPES:
                for st in STEPS:
                    g, p = cells[(kind, t, st, "generic")], cells[(kind, t, st, "proprietary")]
                    L.append("| %s | (%s) | %s | %d | %s (%d/%d) | %s (%d/%d) |" % (
                        s["model"], kind, t, st, _f(g["accuracy"]), g["correct"], g["n"], _f(p["accuracy"]),
                        p["correct"], p["n"]))
    L += ["", "## 6. 运行记录（详见 `manifest.json`）", "",
          "| 模型 | 状态 | revision | 复算 %d 题 × 2 种提示 | 参数量与 config 公式相同 | 耗时（秒） |" % RECHECK_N, "|---|---|---|---|---|---|"]
    for key in RUN_ORDER:
        m = manifest.get("models", {}).get(key)
        if m is None:
            L.append("| %s | %s | — | — | — | — |" % (key, manifest.get("not_run", {}).get(key, "尚未运行")))
            continue
        rc = m["recheck"]
        L.append("| %s | %s | `%s` | %s | %s | %.1f |" % (
            key, m["end"], m["revision"], "相同" if rc["identical"] else "不同：%d 处" % len(rc["differing"]),
            "是" if m["param_count_matches_config"] else "否（实际 %d）" % m["actual_parameters"],
            m["seconds"]["total"]))
    gpu = manifest.get("gpu", {})
    L += ["", "GPU：%s；驱动 %s；torch %s；transformers %s；运行提交 %s；GPU 时钟 %.1f 秒（上限 %d）。" % (
        gpu.get("name"), gpu.get("driver"), manifest.get("torch"), manifest.get("transformers"),
        manifest.get("run_commit"), manifest.get("clock", {}).get("elapsed_seconds", float("nan")), LIMIT_HARD_S)]
    not_trainable = [m["hf_name"] for m in memory if m["over_80_gb"]]
    if not_trainable:
        L += ["", "可训练线（C4）：%s 标「%s」，只作参照，不进 Owner 的选择范围。" % ("、".join(not_trainable), NOT_TRAINABLE)]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------------------------- clock (D1)

class Clock:
    """The GPU clock of D1: started once (the first `run`, before the first download), kept in <work>/clock.json so a
    restarted command continues the same clock. Wall time since the start, interruptions included."""

    def __init__(self, path, now=time.time):
        self.path, self.now = Path(path), now
        if self.path.exists():
            self.start = json.loads(self.path.read_text())["start_unix"]
        else:
            self.start = self.now()
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(dump({"label": LABEL, "start_unix": self.start,
                                       "start_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.start))}))

    def elapsed(self):
        return self.now() - self.start

    def may_start_model(self):
        return self.elapsed() < LIMIT_NO_NEW_MODEL_S


def start_watchdog(clock, exit_fn=os._exit):
    """Hard stop at 60 minutes: the process ends with exit code 3; the model in progress leaves no result file."""
    def fire():
        sys.stderr.write("\nbase_select: GPU clock reached %d s: hard stop (exit 3)\n" % LIMIT_HARD_S)
        sys.stderr.flush()
        exit_fn(3)
    t = threading.Timer(max(0.0, LIMIT_HARD_S - clock.elapsed()), fire)
    t.daemon = True
    t.start()
    return t


# ---------------------------------------------------------------------------------------------- run (A100 only)

def git(*args, check=True):
    r = subprocess.run(["git", "-C", str(REPO_ROOT)] + list(args), capture_output=True, text=True)
    if check and r.returncode != 0:
        raise Stop("git %s failed: %s" % (" ".join(args), (r.stdout + r.stderr).strip()))
    return r.stdout.strip()


def commit_and_push(paths, message):
    """D2: git add the named paths only, commit, plain push to metrix-e2 (never forced, no tags)."""
    git("add", "--", *[str(p) for p in paths])
    git("commit", "-m", message)
    git("push", "origin", BRANCH)


def model_dir(inputs, key):
    return Path(inputs) / "base_select" / key


def config_of(inputs, key):
    return json.loads((model_dir(inputs, key) / "config.json").read_text(encoding="utf-8"))


def gpu_record():
    import torch
    if not torch.cuda.is_available():
        raise Stop("no CUDA device")
    name = torch.cuda.get_device_name(0)
    if "A100" not in name or "80GB" not in name:
        raise Stop("GPU name %r does not contain 'A100' and '80GB'" % name)
    drv = subprocess.run(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"], capture_output=True,
                         text=True).stdout.strip()
    return {"name": name, "total_memory": torch.cuda.get_device_properties(0).total_memory, "driver": drv}


def check_repo_state():
    """D3: on metrix-e2, HEAD pushed, no local change to this directory's code or to exam_v1."""
    if git("branch", "--show-current") != BRANCH:
        raise Stop("not on branch %s" % BRANCH)
    git("fetch", "origin", BRANCH)
    head = git("rev-parse", "HEAD")
    if head != git("rev-parse", "origin/" + BRANCH):
        raise Stop("HEAD differs from origin/%s" % BRANCH)
    dirty = git("status", "--porcelain", "--", "metrix/specialist")
    if dirty:
        raise Stop("uncommitted changes under metrix/specialist:\n%s" % dirty)
    return head


def cmd_prepare(args):
    """Before the GPU clock: fill the empty revisions with the commit of each repository's main branch, refuse gated
    repositories, download each config.json, write results/candidates_memory.json. Downloads no weights."""
    from huggingface_hub import HfApi, hf_hub_download
    rows = load_candidates()
    api = HfApi()
    doc = json.loads(CANDIDATES_FILE.read_text(encoding="utf-8"))
    for r, d in zip(rows, doc["candidates"]):
        info = api.model_info(r["hf_name"], revision=r["revision"] or None)
        if info.gated not in (False, None):
            raise Stop("%s is gated (%r); gated models are not used (OWNER_MESSAGE.md A)" % (r["hf_name"], info.gated))
        if not re.fullmatch(r"[0-9a-f]{40}", info.sha or ""):
            raise Stop("%s: no commit hash from the hub" % r["hf_name"])
        if r["revision"] and info.sha != r["revision"]:
            raise Stop("%s: the hub returns %s for revision %s" % (r["hf_name"], info.sha, r["revision"]))
        d["revision"] = info.sha
        hf_hub_download(r["hf_name"], "config.json", revision=info.sha, local_dir=str(model_dir(args.inputs, r["key"])))
        print("%s revision %s gated=%r" % (r["hf_name"], info.sha, info.gated))
    CANDIDATES_FILE.write_text(dump(doc), encoding="utf-8")
    rows = load_candidates()
    table = memory_table(rows, lambda key: config_of(args.inputs, key))
    RESULTS_DIR.mkdir(exist_ok=True)
    (RESULTS_DIR / "candidates_memory.json").write_text(dump({
        "label": LABEL, "unit": "GB = 10^9 bytes", "bf16_bytes_per_parameter": BF16_BYTES_PER_PARAM,
        "adamw_bytes_per_parameter": TRAIN_BYTES_PER_PARAM, "limit_gb": LIMIT_GB,
        "config_sha256": {r["key"]: sha256_file(model_dir(args.inputs, r["key"]) / "config.json") for r in rows},
        "revisions": {r["key"]: r["revision"] for r in rows}, "candidates": table}), encoding="utf-8")
    for m in table:
        print("%-32s parameters %d  bf16 %.3f GB  AdamW %.3f GB  minus 80: %+.3f GB  %s" % (
            m["hf_name"], m["parameters"], m["bf16_weights_gb"], m["adamw_full_train_gb"], m["adamw_minus_80_gb"],
            m["trainable_line"]))
    print("RESULT: PASS")
    return 0


def cmd_preflight(args):
    """D3, before the GPU clock: branch head, exam_v1 data sha256 against its README, GPU name, the revisions filled,
    the questions readable. Prints every checked value."""
    head = check_repo_state()
    print("branch %s head %s (= origin/%s)" % (BRANCH, head, BRANCH))
    for name, (want, got) in exam_data_hashes().items():
        print("%s %s %s" % ("same " if want == got else "DIFFERENT", got, name))
    check_exam_data()
    rows = load_candidates()
    if any(not r["revision"] for r in rows):
        raise Stop("candidates.json has an empty revision: run `prepare` and commit it first")
    for r in rows:
        print("%s @ %s" % (r["hf_name"], r["revision"]))
    if not (RESULTS_DIR / "candidates_memory.json").exists():
        raise Stop("results/candidates_memory.json is missing: run `prepare` first")
    print("questions: %d" % len(load_questions()))
    gpu = gpu_record()
    print("GPU %(name)s, %(total_memory)d bytes, driver %(driver)s" % gpu)
    done = [k for k in RUN_ORDER if (RESULTS_DIR / k).exists()]
    print("models with results already: %s" % (done or "none"))
    print("RESULT: PASS")
    return 0


def load_real(inputs, row):
    """Download (the candidate's revision; json, safetensors and tokenizer files), hash, load in bf16 on the GPU.
    Returns (model, tok, record)."""
    import torch
    from huggingface_hub import snapshot_download
    from transformers import AutoModelForCausalLM, AutoTokenizer
    d = model_dir(inputs, row["key"])
    t0 = time.time()
    snapshot_download(row["hf_name"], revision=row["revision"], local_dir=str(d), allow_patterns=DOWNLOAD_PATTERNS)
    t1 = time.time()
    files = sorted(p for p in d.rglob("*") if p.is_file() and ".cache" not in p.parts)
    weights = [p for p in files if p.suffix == ".safetensors"]
    if not weights:
        raise Stop("%s: no safetensors file at revision %s" % (row["hf_name"], row["revision"]))
    listed = [{"path": str(p.relative_to(d)), "bytes": p.stat().st_size, "sha256": sha256_file(p)} for p in files]
    t2 = time.time()
    tok = AutoTokenizer.from_pretrained(str(d), local_files_only=True, trust_remote_code=False)
    model = AutoModelForCausalLM.from_pretrained(str(d), dtype=torch.bfloat16, local_files_only=True,
                                                 trust_remote_code=False)
    model.to("cuda").eval()
    torch.cuda.synchronize()
    t3 = time.time()
    dtypes = sorted({str(p.dtype) for p in model.parameters()})
    if dtypes != ["torch.bfloat16"]:
        raise Stop("%s: parameter dtypes %s, expected bfloat16 only" % (row["key"], dtypes))
    actual = sum(p.numel() for p in model.parameters())
    cfg = json.loads((d / "config.json").read_text(encoding="utf-8"))
    by_config = param_count(cfg)
    rec = {"files": listed, "config_parameters": by_config, "actual_parameters": actual,
           "param_count_matches_config": actual == by_config, "dtype": "bfloat16",
           "seconds": {"download": round(t1 - t0, 3), "sha256": round(t2 - t1, 3), "load": round(t3 - t2, 3)}}
    return model, tok, rec


def release(model):
    import gc
    import torch
    del model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()


def run_all(inputs, work, results_dir=RESULTS_DIR, loader=load_real, device="cuda", clock=None, env=None,
            commit=commit_and_push, questions=None, release_fn=release):
    """D1, D2: the candidates in RUN_ORDER. Per model: clock check (no new model from 55 min), download and load,
    score, recheck, write results/<key>/, rewrite manifest.json and SUMMARY.md, commit and push the named paths, then
    the next model. A model whose results exist is skipped. A Stop inside a model is recorded and ends the run."""
    results_dir = Path(results_dir)
    rows = {r["key"]: r for r in load_candidates()}
    if any(not r["revision"] for r in rows.values()):
        raise Stop("candidates.json has an empty revision")
    questions = load_questions() if questions is None else questions
    memory = json.loads((results_dir / "candidates_memory.json").read_text(encoding="utf-8"))["candidates"]
    clock = clock or Clock(Path(work) / "clock.json")
    mpath = results_dir / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.exists() else dict(
        {"label": LABEL, "models": {}, "not_run": {}}, **(env or {}))
    manifest["clock"] = {"start_unix": clock.start, "no_new_model_after_seconds": LIMIT_NO_NEW_MODEL_S,
                         "hard_stop_seconds": LIMIT_HARD_S}
    status = 0

    def publish(paths, message):
        manifest["clock"]["elapsed_seconds"] = round(clock.elapsed(), 1)
        summaries = [json.loads((results_dir / k / "summary.json").read_text(encoding="utf-8"))
                     for k in RUN_ORDER if k in manifest["models"]]
        mpath.write_text(dump(manifest), encoding="utf-8")
        (results_dir / "SUMMARY.md").write_text(summary_md(summaries, memory, manifest), encoding="utf-8")
        commit([mpath, results_dir / "SUMMARY.md"] + paths, message)

    for key in RUN_ORDER:
        if key in manifest["models"]:
            continue
        out = results_dir / key
        if out.exists():
            raise Stop("%s exists but the manifest does not list the model" % out)
        if not clock.may_start_model():
            manifest["not_run"][key] = "未开始：GPU 时钟已过 %d 秒（55 分钟后不开新模型）" % LIMIT_NO_NEW_MODEL_S
            continue
        row = rows[key]
        t0 = time.time()
        model = None
        try:
            model, tok, rec = loader(inputs, row)
            scored, info = score_model(model, tok, key, row["family"], questions, device)
            if not info["recheck"]["identical"]:
                raise Stop("recheck: %d of %d recomputed rows differ" % (len(info["recheck"]["differing"]),
                                                                        info["recheck"]["compared"]))
        except Stop as e:
            manifest["not_run"][key] = "停止：%s" % e
            status = 1
            print("STOP %s: %s" % (key, e))
            break
        finally:
            if model is not None:
                release_fn(model)
        write_model_results(out, key, row["hf_name"], row["revision"], scored)
        seconds = dict(rec.pop("seconds", {}), **info.pop("seconds"))
        seconds["total"] = round(time.time() - t0, 3)
        manifest["models"][key] = dict({"hf_name": row["hf_name"], "revision": row["revision"], "end": "DONE",
                                        "seconds": seconds}, **rec, **info)
        manifest["not_run"].pop(key, None)
        publish([out / "per_question.jsonl", out / "summary.json"],
                "metrix specialist base_select: %s on the A100 (SANDBOX: not evidence)" % key)
        print("DONE %s  %.1f s  clock %.1f s" % (key, seconds["total"], clock.elapsed()))
    if manifest["not_run"]:
        publish([], "metrix specialist base_select: models not run (SANDBOX: not evidence)")
    print("RESULT: %s" % ("STOPPED" if status else "DONE"))
    return status


def cmd_run(args):
    os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
    import torch
    import transformers
    import socket
    head = check_repo_state()
    check_exam_data()
    gpu = gpu_record()
    torch.use_deterministic_algorithms(True, warn_only=True)
    clock = Clock(Path(args.work) / "clock.json")
    if clock.may_start_model():         # past 55 minutes the command only records the models not run
        start_watchdog(clock)
    env = {"run_commit": head, "branch": BRANCH, "hostname": socket.gethostname(), "gpu": gpu,
           "torch": torch.__version__, "transformers": transformers.__version__, "python": sys.version.split()[0],
           "exam_data_sha256": {k: v[1] for k, v in exam_data_hashes().items()}, "batch_size": BATCH_SIZE,
           "code_sha256": {p.name: sha256_file(p) for p in (Path(__file__).resolve(), CANDIDATES_FILE)}}
    return run_all(args.inputs, args.work, clock=clock, env=env)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, need_work in (("prepare", cmd_prepare, False), ("preflight", cmd_preflight, False),
                                ("run", cmd_run, True)):
        p = sub.add_parser(name)
        p.add_argument("--inputs", required=True)
        if need_work:
            p.add_argument("--work", required=True)
        p.set_defaults(fn=fn)
    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except Stop as e:
        print("STOP: %s" % e)
        print("RESULT: STOPPED")
        return 2


if __name__ == "__main__":
    sys.exit(main())
