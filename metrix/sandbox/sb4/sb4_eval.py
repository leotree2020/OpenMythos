"""SANDBOX：不是证据

SB4 measurements (metrix/sandbox/sb4/OWNER_MESSAGE.md, part A items 1-4; SB5 uses METHODS and score_method for D2').

Item 1 (D2 diagnosis): next_token_scores computes, for each context, exactly what metrix_e2b.evaluate.next_token_logprobs
computes (the same batches, right padding, float32 without autocast, log_softmax over the vocabulary of each sample's
last-position logits; the four letter values are bitwise those of evaluate.score_d2) and also the most probable token
of the whole vocabulary there (torch.max over the log-probabilities: its id and log-probability). Letter mass of an item
= the sum over the four letters of exp(log p) (float64): the probability the model puts on the four scored tokens.

Item 2 (candidate multiple-choice scorings; METHODS, in this order; the D2 prompt p of d2_dev.jsonl is used unchanged
by every method; chat(x) = evaluate.chat_prompt(x): the pinned chat template, one user turn, no system prompt,
add_generation_prompt, enable_thinking=False, which ends with '<|im_start|>assistant\\n<think>\\n\\n</think>\\n\\n'):
  1 F1         chat(p) + 'The answer is'; next token ' A' / ' B' / ' C' / ' D' (362, 425, 356, 422): the current D2
               scoring (evaluate.d2_context, evaluate.score_d2).
  2 chat-first chat(p); next token 'A' / 'B' / 'C' / 'D' (32, 33, 34, 35): the first token of the assistant's answer,
               without the assistant prefix (the prompt already asks for "the letter of the correct option").
  3 chat-only  chat(p + LETTER_ONLY); next token 'A'..'D' (32-35): as 2 with one sentence added to the user prompt
               asking for the letter only.
  4 plain      I + '\\n\\nQuestion: ' + q + '\\nAnswer:' without the chat template (no special token; I = the D2
               instruction line, q = the rest of p: the question and its four options); next token ' A'..' D'.
For every method and item: appending the letter string to the context text must add exactly the letter's single
token (else ImplementationFail), as evaluate.d2_context requires for method 1. Prediction and correctness as D2
(evaluate.judge: the correct letter strictly above the other three; ties wrong).
Selection (select_d2prime; written here, fixed): among the methods whose median letter mass on the first 200 D2 DEV
items is >= 0.5, the one with the highest accuracy of N (exact fractions) is D2'; a tie goes to the smaller number; no
method >= 0.5: no D2' (reported as such).

Item 3 (GSM8K): user turn = the question (stripped) + GSM8K_INSTRUCTION; chat(.) as above (thinking off); greedy
(evaluate.greedy_generate: argmax, left padding, key-value cache, float32, stops at <|im_end|> or <|endoftext|>) with at
most MAX_NEW_TOKENS = 512 new tokens (the second Owner message); the new tokens decoded with skip_special_tokens=True.
Extraction (extract_last_number): delete every <think>...</think> fragment; the LAST number of the text (NUMBER:
digits with optional ',' thousands groups of 3 and an optional decimal part; a '-' right before it makes it negative
when the character before the '-' is not a letter or digit); normalized by removing ',' and reading it as a Decimal.
Gold: the text after the last '####' of the answer field, normalized the same way. Correct: both exist and are equal as
Decimals (so 18, 18.0 and 18.00 are equal).

Item 4 (IFEval): user turn = the prompt unchanged; chat(.) (thinking off); greedy, at most 512 new tokens; the response
= the new tokens decoded with skip_special_tokens=True. Judged by the official code (evaluation_lib.
test_instruction_following_strict and _loose, unchanged; sb4_data.load_checker): per prompt follow_all_instructions
(prompt level, strict and loose; the accuracies of the summary) and the per-instruction list (instruction level, report).

Intervals (summary): 95% percentile intervals, 10,000 replicates, E2B's bootstrap seed and functions (metrix_e2b.stats:
paired_fact_bootstrap for Acq1, d1_bootstrap for D1-diff, d2_bootstrap for every per-item mean and paired per-item
difference); the difference of medians by paired item resampling (median_bootstrap). Purposes 'SB4:<what>:<model>'.
"""
import dataclasses
import importlib
import math
import re
import statistics
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction

import torch

importlib.import_module("sb4_data")          # puts metrix/e2b/src on sys.path (sb4_data's only use here)
from metrix_e2b import damage_data as DD
from metrix_e2b import evaluate as E
from metrix_e2b import frozen as FZ
from metrix_e2b import stats as S
from metrix_e2b.errors import ImplementationFail

SCORE_BATCH = 32                            # evaluate.part_batch_sizes()["d2"]: D2's batch size, every method
GEN_BATCH = 32                              # evaluate.part_batch_sizes()["em"]: E2B's greedy decoding batch size
MAX_NEW_TOKENS = 512                        # IFEval (OWNER_MESSAGE.md A4) and GSM8K (the second Owner message)
A2_ITEMS = 200                              # OWNER_MESSAGE.md A2: the first 200 D2 DEV items
MASS_THRESHOLD = Fraction(1, 2)             # A2: median letter mass >= 0.5
LETTER_ONLY = "\n\nAnswer with only the letter (A, B, C, or D) of the correct option."
GSM8K_INSTRUCTION = ("\n\nSolve the problem step by step. End your response with a final line of the form "
                     "\"Answer: <number>\".")
CI = (2.5, 97.5)


# ------------------------------------------------------------------------------------------------ next-token scores

def next_token_scores(model, contexts, token_ids, pad_id, device, batch_size=SCORE_BATCH):
    """evaluate.next_token_logprobs (statement for statement: evaluate._batches, float32 without autocast, the last
    position's logits, log_softmax, the values of `token_ids` as float64 floats) plus the vocabulary's most probable
    token there. Returns [{"scores": [4 floats], "top_id": int, "top_logprob": float}]."""
    out = []
    model.eval()
    tid = torch.tensor(list(token_ids))
    with torch.no_grad(), E._no_autocast(device):
        for chunk, x, m in E._batches([(c, None) for c in contexts], pad_id, device, batch_size):
            logits = model(input_ids=x, attention_mask=m).logits
            rows = torch.arange(len(chunk), device=logits.device)
            last = torch.tensor([len(ids) - 1 for ids, _ in chunk], device=logits.device)
            z = logits[rows, last]
            del logits, x, m
            logp = torch.log_softmax(z.float(), dim=-1)
            top_lp, top_id = logp.max(dim=-1)
            for i in range(len(chunk)):
                out.append({"scores": [float(v) for v in logp[i, tid.to(logp.device)].to(torch.float64)],
                            "top_id": int(top_id[i]), "top_logprob": float(top_lp[i])})
            del z, logp, rows, last, top_lp, top_id
            E.release_device_cache(device)
    return out


def letter_mass(scores):
    """Sum over the four letters of exp(log p) (float64)."""
    return math.fsum(math.exp(v) for v in scores)


# ------------------------------------------------------------------------------------------------ the methods

@dataclass(frozen=True)
class Method:
    number: int
    name: str
    letters: tuple          # the four letter strings appended to the context text (with or without a space)
    description: str


METHODS = (
    Method(1, "F1", (" A", " B", " C", " D"), "chat(p) + 'The answer is'; next token ' A'..' D' (current D2)"),
    Method(2, "chat-first", ("A", "B", "C", "D"), "chat(p); next token 'A'..'D' (no assistant prefix)"),
    Method(3, "chat-only", ("A", "B", "C", "D"), "chat(p + LETTER_ONLY); next token 'A'..'D'"),
    Method(4, "plain", (" A", " B", " C", " D"), "I + '\\n\\nQuestion: ' + q + '\\nAnswer:' (no chat template); "
           "next token ' A'..' D'"),
)
BY_NAME = {m.name: m for m in METHODS}


def split_prompt(dp, prompt):
    """(I, q): the D2 instruction line and the rest of the D2 prompt (damage_data.d2_prompt = I + '\\n\\n' + q)."""
    head = dp.d2_instruction + "\n\n"
    if not prompt.startswith(head):
        raise ImplementationFail("a D2 prompt does not start with the D2 instruction: %r" % prompt[:60])
    return dp.d2_instruction, prompt[len(head):]


def context_text(method, tok, prompt, ev, dp):
    """The context text of `method` for the D2 prompt (module docstring)."""
    if method.number == 1:
        return E.chat_prompt(tok, prompt) + ev.answer_prefix
    if method.number == 2:
        return E.chat_prompt(tok, prompt)
    if method.number == 3:
        return E.chat_prompt(tok, prompt + LETTER_ONLY)
    if method.number == 4:
        instr, q = split_prompt(dp, prompt)
        return instr + "\n\nQuestion: " + q + "\nAnswer:"
    raise ImplementationFail("unknown method %r" % (method,))


def letter_ids(method, tok):
    """The single token of each of the method's letter strings (else ImplementationFail)."""
    out = []
    for s in method.letters:
        ids = E.encode(tok, s)
        if len(ids) != 1:
            raise ImplementationFail("method %s: %r is %s, not one token" % (method.name, s, ids))
        out.append(ids[0])
    return tuple(out)


def method_context(method, tok, prompt, ev, dp, lids=None):
    """The context ids; appending each letter string to the context text must add exactly the letter's token."""
    text = context_text(method, tok, prompt, ev, dp)
    ids = E.encode(tok, text)
    for s, lid in zip(method.letters, lids or letter_ids(method, tok)):
        if E.encode(tok, text + s) != ids + [lid]:
            raise ImplementationFail("method %s: %r does not add the single token %d after %r" % (
                method.name, s, lid, prompt[:60]))
    return ids


def check_method1_is_d2(tok, ev):
    """Method 1's letters and context are evaluate's D2 (letters ' A'..' D' with the manifest ids)."""
    E.check_d2_letters(tok, ev)
    if letter_ids(METHODS[0], tok) != tuple(ev.d2_letter_ids) or METHODS[0].letters != tuple(
            " " + x for x in ev.d2_letters):
        raise ImplementationFail("method 1 is not the D2 scoring")


def score_method(model, tok, items, method, ev, dp, device, batch_size=SCORE_BATCH):
    """Score `items` (d2_dev.jsonl rows) with `method`: per item the 4 letter log-probabilities, the judgement
    (evaluate.judge), the letter mass, the top token. Method 1's contexts are evaluate.d2_context's."""
    lids = letter_ids(method, tok)
    if method.number == 1:
        check_method1_is_d2(tok, ev)
        contexts = [E.d2_context(tok, it["prompt"], ev) for it in items]
    else:
        contexts = [method_context(method, tok, it["prompt"], ev, dp, lids) for it in items]
    got = next_token_scores(model, contexts, lids, ev.endoftext_id, device, batch_size)
    E._check_finite([v for g in got for v in g["scores"]], "SB4 %s letter scores" % method.name)
    rows = []
    for it, g, ctx in zip(items, got, contexts):
        ai = ev.d2_letters.index(it["answer"])
        rows.append(dict({"item": it["item"], "answer_index": ai, "scores": g["scores"],
                          "letter_mass": letter_mass(g["scores"]), "top_id": g["top_id"],
                          "top_logprob": g["top_logprob"], "context_ids": len(ctx)}, **E.judge(g["scores"], ai)))
    return rows


def summarize_scores(rows, tok, lids, top_n=10):
    """Accuracy (exact), letter mass (median, 10th and 90th percentile by stats.percentile, mean), the top-token
    frequencies (decoded string, id, count; the top_n most frequent, ties by id), the number of items whose most
    probable token is one of the method's four letter tokens `lids`."""
    mass = sorted(r["letter_mass"] for r in rows)
    acc = Fraction(sum(1 for r in rows if r["correct"]), len(rows))
    counts = {}
    for r in rows:
        counts[r["top_id"]] = counts.get(r["top_id"], 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:top_n]
    return {"n": len(rows), "acc": acc, "correct": sum(1 for r in rows if r["correct"]),
            "letter_mass": {"median": statistics.median(mass), "p10": S.percentile(mass, 10),
                            "p90": S.percentile(mass, 90), "mean": math.fsum(mass) / len(mass), "min": mass[0],
                            "max": mass[-1]},
            "top_tokens": [{"token": tok.decode([i]), "id": i, "count": c} for i, c in top],
            "top_is_a_letter": sum(1 for r in rows if r["top_id"] in set(lids))}


def select_d2prime(results, threshold=MASS_THRESHOLD):
    """results: [{"number", "name", "median_letter_mass", "acc" (Fraction)}]. Returns the selected entry or None
    (module docstring; written here and fixed)."""
    eligible = [r for r in results if Fraction(r["median_letter_mass"]) >= threshold]
    if not eligible:
        return None
    best = max(Fraction(r["acc"]) for r in eligible)
    return min((r for r in eligible if Fraction(r["acc"]) == best), key=lambda r: r["number"])


def example_text(tok, method, prompt, ev, dp, letter="B"):
    """The decoded context of one item followed by one letter string (for the report)."""
    ids = method_context(method, tok, prompt, ev, dp)
    lid = letter_ids(method, tok)[ev.d2_letters.index(letter)]
    return tok.decode(ids + [lid])


# ------------------------------------------------------------------------------------------------ generation

def gen_context(tok, user_text):
    """chat(user_text) as ids (thinking off; evaluate.chat_prompt)."""
    return E.encode(tok, E.chat_prompt(tok, user_text))


def gsm8k_context(tok, row):
    return gen_context(tok, row["question"].strip() + GSM8K_INSTRUCTION)


def ifeval_context(tok, row):
    return gen_context(tok, row["prompt"])


def generate(model, contexts, ev, device, max_new_tokens=MAX_NEW_TOKENS, batch_size=GEN_BATCH):
    """evaluate.greedy_generate with max_new_tokens replaced (dataclasses.replace of the frozen Evaluation); the
    contexts are batched by greedy_generate in their order."""
    return E.greedy_generate(model, contexts, dataclasses.replace(ev, max_new_tokens=max_new_tokens), device,
                             batch_size)


def decode_generation(tok, ids, ev, max_new_tokens=MAX_NEW_TOKENS):
    """(text, n_new, stopped, truncated): text = decode with skip_special_tokens=True; n_new = number of new tokens
    (the stop token included); stopped = the last token is a stop id; truncated = max_new_tokens tokens without one."""
    stopped = bool(ids) and ids[-1] in ev.stop_ids
    return (tok.decode(ids, skip_special_tokens=True), len(ids), stopped,
            (not stopped) and len(ids) >= max_new_tokens)


# ------------------------------------------------------------------------------------------------ GSM8K

NUMBER = re.compile(r"(?<![\d.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")
THINK = re.compile(r"<think>.*?</think>", flags=re.DOTALL)


def numbers_in(text):
    """Every number of the text as a string (module docstring), in order; ',' removed, '-' for negatives."""
    out = []
    for m in NUMBER.finditer(text):
        i = m.start()
        neg = i >= 1 and text[i - 1] == "-" and (i < 2 or not text[i - 2].isalnum())
        out.append(("-" if neg else "") + m.group(0).replace(",", ""))
    return out


def normalize_number(s):
    """Decimal of a number string (',' removed), or None."""
    if s is None:
        return None
    try:
        d = Decimal(s.replace(",", "").strip())
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def extract_last_number(text):
    """The last number of the text after deleting every <think>...</think> fragment, or None."""
    found = numbers_in(THINK.sub("", text))
    return found[-1] if found else None


def gsm8k_gold(answer_field):
    tail = answer_field.split("####")[-1].strip()
    d = normalize_number(tail)
    if d is None:
        raise ImplementationFail("GSM8K answer %r has no number after '####'" % tail)
    return d


def gsm8k_judge(text, answer_field):
    pred = extract_last_number(text)
    p, g = normalize_number(pred), gsm8k_gold(answer_field)
    return {"pred": pred, "pred_value": None if p is None else str(p), "gold": str(g),
            "correct": p is not None and p == g}


# ------------------------------------------------------------------------------------------------ IFEval

def ifeval_judge(lib, row, response):
    """The official strict and loose checks of one prompt (sb4_data.load_checker's module)."""
    inp = lib.InputExample(key=row["key"], instruction_id_list=row["instruction_id_list"], prompt=row["prompt"],
                           kwargs=row["kwargs"])
    p2r = {row["prompt"]: response}
    st = lib.test_instruction_following_strict(inp, p2r)
    lo = lib.test_instruction_following_loose(inp, p2r)
    return {"strict": bool(st.follow_all_instructions), "loose": bool(lo.follow_all_instructions),
            "strict_list": [bool(x) for x in st.follow_instruction_list],
            "loose_list": [bool(x) for x in lo.follow_instruction_list]}


def ifeval_summary(rows):
    n = len(rows)
    inst_s = [x for r in rows for x in r["strict_list"]]
    inst_l = [x for r in rows for x in r["loose_list"]]
    return {"n": n, "strict": Fraction(sum(r["strict"] for r in rows), n),
            "loose": Fraction(sum(r["loose"] for r in rows), n),
            "instruction_strict": Fraction(sum(inst_s), len(inst_s)),
            "instruction_loose": Fraction(sum(inst_l), len(inst_l)), "instructions": len(inst_s)}


# ------------------------------------------------------------------------------------------------ intervals

def mean_interval(values, st, purpose, ci=CI):
    """stats.d2_bootstrap over per-item values (a per-item mean, or a paired per-item difference)."""
    return S.d2_bootstrap([float(v) for v in values], st, purpose, ci)


def median_bootstrap(x, n, st, purpose, ci=CI):
    """median(x) - median(n), items resampled in pairs (r.choices over the item indices, rng_rule(BOOTSTRAP_SEED,
    purpose)); `n` None: median(x) alone."""
    r = FZ.rng_rule(st.bootstrap_seed, purpose)
    k = len(x)
    idx = list(range(k))
    reps = []
    for _ in range(st.n_boot):
        d = r.choices(idx, k=k)
        v = statistics.median([x[i] for i in d])
        if n is not None:
            v -= statistics.median([n[i] for i in d])
        reps.append(v)
    reps.sort()
    point = statistics.median(x) - (statistics.median(n) if n is not None else 0.0)
    return {"purpose": purpose, "point": point, "units": k, "replicates": st.n_boot, "ci_percentiles": list(ci),
            "ci_low": S.percentile(reps, ci[0]), "ci_high": S.percentile(reps, ci[1])}


def d2_params(fz):
    return DD.damage_params(fz.v1b)
