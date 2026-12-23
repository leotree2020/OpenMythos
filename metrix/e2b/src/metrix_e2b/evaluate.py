"""Evaluation of one model for METRIX E1-V1: fact QA, TRAIN closed book, EM, D1 window NLL, D2 letter scores.

Protocol v1 section 0 (input conventions: chat template with enable_thinking=False fixed, the assistant prefix
'The answer is'; D2 scoring input chat(p) + 'The answer is' + ' ' + letter, ' A'..' D' single tokens), section 5
(s_QA, correct with ties wrong, s_ST / CB, EM with greedy decoding and its normalization (B8), the DEV and TEST
evaluation contents), section 7.1 (D1: NLL_theta(w) = -(1/(n_w - 1)) sum_{t=2..n_w} log p(x_t | x_<t) on the stored ids,
no special token; D2: s_D2(theta, i, l) = log p(' ' + l | chat(p_i) + 'The answer is'), only that one token,
c_theta(i) = 1[s(correct) > max over the other letters], ties wrong), evaluation in float32 without autocast.
Interpretations B8, B9, B15 (prediction 'tie'), B20 (S's own mapping). Every number comes from metrix_e1v1b.contract.

Every per-unit value is returned (protocol 14: they are written into the committed result files): per question the 4
candidate scores, per window n_w and NLL, per D2 item the 4 letter scores, the prediction and the top-2 gap.

The D2 letters: ' A', ' B', ' C', ' D' must each be one token with the ids of the manifest, and appending ' ' + letter
to the context must add exactly that one token; otherwise HALTED (Implementation Task Order section 12;
check_d2_letters, d2_context).

TEST (split "test", formal mode only; protocol 9.5): evaluate_model first verifies the authorization against the
records at the session's marker commit, without fetching (leakage.verify_authorization with the session; Review Gate
ruling on stage B item 3, IB-24), then the TEST session of this process (testgate.require_test_session: the marker
commit, the TEST rows of the marker, ST10 from the committed records, the model and its parts in the marker, its
state_sha256), then the GPU, and claims the model once (testgate.claim_checkpoint) right before it is evaluated.

Device memory (Review Gate ruling 2026-12-02, items 3 and 5; stage D, after the first formal run ran out of CUDA memory
in next_token_logprobs at a dose point): no batch's tensors are kept while the next batch is computed, the device cache
is released before an evaluation (release_device_cache), D2 applies log_softmax to each sample's last-position logits
only (bitwise the former values); the TEST pre-check test_load_check compares the largest batch of each TEST part with
DEV's before the marker.

E2 trial memory patch (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md, part B): the E2 GPU trial
was BLOCKED (ST20) by max_memory_reserved, not by max_memory_allocated (the same as v1b's): the CUDA caching allocator
kept the free blocks of earlier, smaller batches of a part when a later batch was larger than every free block (D2 DEV:
its largest batch is batch 18 of 22, after three smaller new maxima; RAG DEV: 11 new maxima), so reserved grew by the
sum of those blocks. Every batch loop (sequence_logprobs, next_token_logprobs, greedy_generate) now ends each batch by
deleting the batch's tensors and calling release_device_cache exactly once, so the next batch starts from the live
tensors only; the per-part releases after each part are therefore no longer needed (the release before an evaluation
stays). The batches, their order, content and padding, the dtype and every formula are unchanged; on the CPU
release_device_cache does nothing.

E2B (copied from metrix/e2/src/metrix_e2/evaluate.py at commit 45a0c52, trial memory patch included;
SUBMISSION_NOTE.md): acquisition_check scores each batch as its own group (E2B protocol 6.1, ruling item 1, P1); every
other function is E2's, unchanged.

Ported from metrix/e1-pilot/src/metrix_e1/evaluate.py (PROVENANCE.md); D2 and the E1-V1 evaluation contents are new.
"""
import math
import re
from fractions import Fraction

import torch

from .errors import Halted, ImplementationFail
from .train import NonFinite

ENABLE_THINKING = False     # protocol section 0: enable_thinking=false is fixed, never an argument


def encode(tok, text):
    return tok.encode(text, add_special_tokens=False)


def chat_prompt(tok, question):
    """chat(q): the pinned chat template, one user turn, no system prompt, add_generation_prompt=True,
    enable_thinking=ENABLE_THINKING."""
    return tok.apply_chat_template([{"role": "user", "content": question}], tokenize=False,
                                   add_generation_prompt=True, enable_thinking=ENABLE_THINKING)


def _sliced(tok, context, candidate):
    """(ids, start) of context + ' ' + candidate in one call; the scored slice ids[start:] must be encode(' ' + c)."""
    ids = encode(tok, context + " " + candidate)
    ctx = encode(tok, context)
    if ids[:len(ctx)] != ctx:
        raise ImplementationFail("candidate %r merges with the context at the boundary" % candidate)
    if ids[len(ctx):] != encode(tok, " " + candidate):
        raise ImplementationFail("candidate %r: scored ids %s are not encode(' ' + c)" % (candidate, ids[len(ctx):]))
    return ids, len(ctx)


def qa_input(tok, question, candidate, answer_prefix):
    return _sliced(tok, chat_prompt(tok, question) + answer_prefix, candidate)


def statement_prefix(template_text, entity):
    """prefix(f) of Pilot section 5: the TRAIN statement before the answer, without the space before the answer."""
    i = template_text.index("{A}")
    if template_text.count("{A}") != 1 or i == 0 or template_text[i - 1] != " ":
        raise ImplementationFail("TRAIN template %r: the answer is not preceded by a single space" % template_text)
    return template_text[:i - 1].replace("{E}", entity)


# -------------------------------------------------------------------------------------------- forward passes

def _no_autocast(device):
    return torch.autocast(device_type=torch.device(device).type, enabled=False)


def require_gpu(mode, device):
    """Protocol 0: no model evaluation on CPU in formal and preflight mode (smoke mode may use the CPU)."""
    if not mode.smoke and torch.device(device).type != "cuda":
        raise ImplementationFail("%s mode evaluates only on the GPU (protocol section 0)" % mode.name)


def release_device_cache(device):
    """torch.cuda.empty_cache() on a CUDA device (cached blocks returned to the device); nothing on the CPU. Changes no
    tensor, parameter, optimizer state or random stream (Review Gate ruling 2026-12-02, item 3b)."""
    if torch.device(device).type == "cuda":
        torch.cuda.empty_cache()


def _chunks(items, batch_size):
    """The batches of one evaluation part: consecutive slices of batch_size in the order of `items` (the last may be
    shorter). _batches and batch_token_load both use it, so the TEST pre-check counts the batches that are evaluated."""
    for b in range(0, len(items), batch_size):
        yield items[b:b + batch_size]


def _batches(items, pad_id, device, batch_size):
    for chunk in _chunks(items, batch_size):
        n = max(len(ids) for ids, _ in chunk)
        x = torch.full((len(chunk), n), pad_id, dtype=torch.long)
        m = torch.zeros((len(chunk), n), dtype=torch.long)
        for i, (ids, _) in enumerate(chunk):
            x[i, :len(ids)] = torch.tensor(ids)
            m[i, :len(ids)] = 1
        yield chunk, x.to(device), m.to(device)


def sequence_logprobs(model, items, pad_id, device, batch_size):
    """items: (ids, start). Returns [sum_{t >= start} log p(ids[t] | ids[<t])] (float32 log-probabilities, float64
    sums); right padding; float32, no autocast. D1, QA and CB: the computation is unchanged by the ruling of
    2026-12-02 (item 3e); only the batch's tensors are released before the next batch (item 3b), and the device cache
    after every batch (trial memory patch, part B)."""
    out = []
    model.eval()
    with torch.no_grad(), _no_autocast(device):
        for chunk, x, m in _batches(items, pad_id, device, batch_size):
            logp = torch.log_softmax(model(input_ids=x, attention_mask=m).logits.float(), dim=-1)
            for i, (ids, start) in enumerate(chunk):
                pos = torch.arange(start - 1, len(ids) - 1, device=logp.device)
                tgt = torch.tensor(ids[start:], device=logp.device)
                out.append(float(logp[i, pos, tgt].to(torch.float64).sum()))
            del logp, x, m, pos, tgt        # no batch's log-probabilities kept while the next batch is computed (3b)
            release_device_cache(device)    # once per batch: the next batch starts from the live tensors only (B1)
    return out


def next_token_logprobs(model, contexts, token_ids, pad_id, device, batch_size):
    """For each context (id list) the float32 log-probabilities of the next token for every id in `token_ids`
    (D2: the four letters). Right padding; float32, no autocast. Review Gate ruling 2026-12-02, item 3c: the logits of
    each sample's last position are taken first (one row of the vocabulary per sample), then float() and log_softmax
    over the vocabulary, instead of log_softmax over every position of the batch; the batch's full logits are
    released before log_softmax and nothing of a batch is kept into the next one (3b); the device cache is released
    after every batch (trial memory patch, part B). The values are bitwise those of the former computation
    (tests/test_evaluate.py keeps the former function and compares with torch.equal)."""
    out = []
    model.eval()
    tid = torch.tensor(list(token_ids))
    with torch.no_grad(), _no_autocast(device):
        for chunk, x, m in _batches([(c, None) for c in contexts], pad_id, device, batch_size):
            logits = model(input_ids=x, attention_mask=m).logits
            rows = torch.arange(len(chunk), device=logits.device)
            last = torch.tensor([len(ids) - 1 for ids, _ in chunk], device=logits.device)
            z = logits[rows, last]          # (batch, vocabulary): a copy of each sample's last-position logits
            del logits, x, m
            logp = torch.log_softmax(z.float(), dim=-1)
            for i in range(len(chunk)):
                out.append([float(v) for v in logp[i, tid.to(logp.device)].to(torch.float64)])
            del z, logp, rows, last
            release_device_cache(device)    # once per batch (trial memory patch, part B)
    return out


def _check_finite(values, what):
    bad = [v for v in values if not math.isfinite(v)]
    if bad:
        raise NonFinite("%s: %d non-finite values" % (what, len(bad)), bad[:8])


def judge(scores, answer_index):
    """correct = the true answer strictly above every other score (a tie is wrong); prediction = index of the unique
    maximum or 'tie' (B15); top-2 gap."""
    top = max(scores)
    winners = [i for i, s in enumerate(scores) if s == top]
    others = [s for i, s in enumerate(scores) if i != answer_index]
    srt = sorted(scores, reverse=True)
    return {"correct": scores[answer_index] > max(others), "prediction": winners[0] if len(winners) == 1 else "tie",
            "top2_gap": srt[0] - srt[1]}


def _scored_rows(model, units, pad_id, device, batch_size, what):
    flat = [x for u in units for x in u["inputs"]]
    vals = sequence_logprobs(model, flat, pad_id, device, batch_size)
    _check_finite(vals, what)
    k = 0
    for u in units:
        n = len(u["inputs"])
        u["scores"] = vals[k:k + n]
        k += n
        lens = {len(ids) - start for ids, start in u["inputs"]}
        if len(lens) != 1:
            raise ImplementationFail("%s %s: candidates have different scored-token counts %s" % (what, u["fact_id"], sorted(lens)))
        u["K"] = lens.pop()
        u.update(judge(u["scores"], u["answer_index"]))
        del u["inputs"]
    return units


def _qa_unit(tok, q, cs, answer, ev):
    return {"fact_id": q["fact_id"], "template_id": q["template_id"], "candidates": list(cs),
            "answer_index": cs.index(answer), "inputs": [qa_input(tok, q["question"], c, ev.answer_prefix) for c in cs]}


def train_templates(templates):
    out = {}
    for t in templates:
        if t["kind"] == "TRAIN":
            if t["relation"] in out:
                raise ImplementationFail("two TRAIN templates for %s" % t["relation"])
            out[t["relation"]] = t
    return out


def _cb_unit(tok, f, template, cs, answer):
    prefix = statement_prefix(template["text"], f["entity"])
    return {"fact_id": f["fact_id"], "template_id": template["template_id"], "candidates": list(cs),
            "answer_index": cs.index(answer), "inputs": [_sliced(tok, prefix, c) for c in cs]}


def score_qa(model, tok, questions, candidates, facts, ev, device, batch_size=64):
    """s_QA for every question row {fact_id, template_id, question} with the 4 candidates of its fact."""
    answer = {f["fact_id"]: f["answer"] for f in facts}
    units = [_qa_unit(tok, q, candidates[q["fact_id"]], answer[q["fact_id"]], ev) for q in questions]
    return _scored_rows(model, units, ev.endoftext_id, device, batch_size, "s_QA")


def score_cb(model, tok, facts, candidates, templates, ev, device, batch_size=64):
    """TRAIN closed book for every learned fact: s_ST(f, c) for c in C_f (B9)."""
    tt = train_templates(templates)
    units = [_cb_unit(tok, f, tt[f["relation"]], candidates[f["fact_id"]], f["answer"])
             for f in facts if f["exposure"] == "learned"]
    return _scored_rows(model, units, ev.endoftext_id, device, batch_size, "s_ST")


def score_s_mapping(model, tok, facts, candidates, templates, dev_qa, train_S, ev, device, batch_size=64):
    """Report only (protocol 5, Pilot section 8): S's accuracy on its own permuted mapping (B20)."""
    by_id = {f["fact_id"]: f for f in facts}
    s_answer = {r["fact_id"]: r["answer_fact_id"] for r in train_S if r["fact_id"] in by_id and r["answer_fact_id"] in by_id}
    tt = train_templates(templates)
    qa_units = [_qa_unit(tok, q, candidates[s_answer[q["fact_id"]]], by_id[s_answer[q["fact_id"]]]["answer"], ev)
                for q in dev_qa if q["fact_id"] in s_answer]
    cb_units = [_cb_unit(tok, by_id[fid], tt[by_id[fid]["relation"]], candidates[afid], by_id[afid]["answer"])
                for fid, afid in s_answer.items()]
    return (_scored_rows(model, qa_units, ev.endoftext_id, device, batch_size, "S-mapping s_QA"),
            _scored_rows(model, cb_units, ev.endoftext_id, device, batch_size, "S-mapping s_ST"))


# ----------------------------------------------------------------------------------------------------- D2 (7.1)

def check_d2_letters(tok, ev):
    """Protocol 0 / 7.1: ' A', ' B', ' C', ' D' are each one token with the manifest ids (362, 425, 356, 422);
    otherwise HALTED (Implementation Task Order section 12). Returns {letter: id}."""
    got = {x: encode(tok, " " + x) for x in ev.d2_letters}
    if [got[x] for x in ev.d2_letters] != [[i] for i in ev.d2_letter_ids]:
        raise Halted("D2 letters are not the single tokens %r of the protocol: %r" % (ev.d2_letter_ids, got))
    return {x: got[x][0] for x in ev.d2_letters}


def d2_context(tok, prompt, ev):
    """The ids of chat(p) + 'The answer is'. Appending ' ' + letter must add exactly the letter's one token (the
    scored token); otherwise HALTED."""
    ctx = chat_prompt(tok, prompt) + ev.answer_prefix
    ids = encode(tok, ctx)
    for x, lid in zip(ev.d2_letters, ev.d2_letter_ids):
        if encode(tok, ctx + " " + x) != ids + [lid]:
            raise Halted("D2: ' %s' does not add the single token %d after the context of %r" % (x, lid, prompt[:60]))
    return ids


def score_d2(model, tok, items, ev, device, batch_size=32):
    """D2 for every item row {item, source_row, subject, prompt, answer}: s_D2(theta, i, l) for l = A..D (only the
    letter's token after chat(p) + 'The answer is'), correct, prediction, top-2 gap."""
    check_d2_letters(tok, ev)
    contexts = [d2_context(tok, it["prompt"], ev) for it in items]
    scores = next_token_logprobs(model, contexts, ev.d2_letter_ids, ev.endoftext_id, device, batch_size)
    _check_finite([v for s in scores for v in s], "D2 letter scores")
    rows = []
    for it, s in zip(items, scores):
        ai = ev.d2_letters.index(it["answer"])
        rows.append(dict({"item": it["item"], "answer": it["answer"], "answer_index": ai, "scores": s,
                          "context_ids": len(contexts[len(rows)])}, **judge(s, ai)))
    return rows


# ----------------------------------------------------------------------------------------------------- EM (5)

def em_normalize(text):
    """B8: delete every <think>...</think>; remove leading whitespace; first line; strip; remove one leading 'the '
    (case-insensitive); remove trailing . , ; : ! ?; casefold."""
    s = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    s = s.lstrip()
    s = s.split("\n", 1)[0].strip()
    if s[:4].lower() == "the ":
        s = s[4:]
    return s.rstrip(".,;:!?").casefold()


def _finite_argmax(logits):
    bad = ~torch.isfinite(logits)
    if bool(bad.any()):
        raise NonFinite("EM generation: %d non-finite logits" % int(bad.sum()), logits[bad][:8].tolist())
    return logits.argmax(-1)


def greedy_generate(model, contexts, ev, device, batch_size=32):
    """Greedy decoding (argmax) of at most max_new_tokens tokens per context; stops at a stop id; left padding with
    explicit position ids and a key-value cache; float32, no autocast. The device cache is released after every batch
    (trial memory patch, part B)."""
    out = []
    stop = set(ev.stop_ids)
    model.eval()
    with torch.no_grad(), _no_autocast(device):
        for b in range(0, len(contexts), batch_size):
            chunk = contexts[b:b + batch_size]
            n = max(len(c) for c in chunk)
            x = torch.full((len(chunk), n), ev.endoftext_id, dtype=torch.long)
            m = torch.zeros((len(chunk), n), dtype=torch.long)
            pos = torch.zeros((len(chunk), n), dtype=torch.long)
            for i, c in enumerate(chunk):
                x[i, n - len(c):] = torch.tensor(c)
                m[i, n - len(c):] = 1
                pos[i, n - len(c):] = torch.arange(len(c))
            last = torch.tensor([len(c) - 1 for c in chunk], dtype=torch.long)
            x, m, pos = x.to(device), m.to(device), pos.to(device)
            o = model(input_ids=x, attention_mask=m, position_ids=pos, use_cache=True)
            past, nxt = o.past_key_values, _finite_argmax(o.logits[:, -1].float())
            gen = [[] for _ in chunk]
            done = [False] * len(chunk)
            for step in range(ev.max_new_tokens):
                for i, t in enumerate(nxt.tolist()):
                    if not done[i]:
                        gen[i].append(t)
                        if t in stop:
                            done[i] = True
                if all(done) or step == ev.max_new_tokens - 1:
                    break
                last = last + 1
                m = torch.cat([m, torch.ones((len(chunk), 1), dtype=torch.long, device=m.device)], dim=1)
                o = model(input_ids=nxt.unsqueeze(1), attention_mask=m, position_ids=last.unsqueeze(1).to(m.device),
                          past_key_values=past, use_cache=True)
                past, nxt = o.past_key_values, _finite_argmax(o.logits[:, -1].float())
            out += gen
            del o, past, nxt, x, m, pos     # nothing of a batch (logits, key-value cache) kept into the next one (3b)
            release_device_cache(device)    # once per batch (trial memory patch, part B)
    return out


def em(model, tok, questions, facts, ev, device, batch_size=32):
    """EM per question: context chat(q) + 'The answer is', greedy, decode with skip_special_tokens=True, normalize,
    compare with norm(answer)."""
    marks = tok.convert_ids_to_tokens([ev.think_open_id, ev.think_close_id])
    if marks != ["<think>", "</think>"]:
        raise ImplementationFail("ids %d, %d are %r, not <think>, </think>" % (ev.think_open_id, ev.think_close_id, marks))
    answer = {f["fact_id"]: f["answer"] for f in facts}
    contexts = [encode(tok, chat_prompt(tok, q["question"]) + ev.answer_prefix) for q in questions]
    rows = []
    for q, g in zip(questions, greedy_generate(model, contexts, ev, device, batch_size)):
        text = tok.decode(g, skip_special_tokens=True)
        rows.append({"fact_id": q["fact_id"], "template_id": q["template_id"], "generated_ids": g, "output": text,
                     "normalized": em_normalize(text), "em": em_normalize(text) == em_normalize(answer[q["fact_id"]])})
    return rows


# ------------------------------------------------------------------------------------------------------ D1 (7.1)

def general_nll(model, windows, ev, device, batch_size=16):
    """NLL_theta(w) for every window (its stored ids, no special token prepended). Rows {domain, doc_id, n_w, nll}."""
    sums = sequence_logprobs(model, [(w["ids"], 1) for w in windows], ev.endoftext_id, device, batch_size)
    _check_finite(sums, "D1 window NLL")
    return [{"domain": w["domain"], "doc_id": w["doc_id"], "n_w": len(w["ids"]), "nll": -s / (len(w["ids"]) - 1)}
            for w, s in zip(windows, sums)]


# ---------------------------------------------------------------------------------------------- smoke reduction

def smoke_subset(data, mode, ev):
    """Implementation Task Order section 7: in smoke mode with eval_units n, the evaluation sets are reduced to the
    first n facts of each exposure x stratum group (their DEV questions, candidates, TRAIN statements), the first n D1
    windows of each domain and the first n D2 items. Other modes: `data` unchanged."""
    if not mode.smoke or mode.eval_units is None:
        return data
    n = mode.eval_units
    keep, seen = set(), {}
    for f in data["facts.jsonl"]:
        g = (f["exposure"], f["stratum"])
        if seen.get(g, 0) < n:
            seen[g] = seen.get(g, 0) + 1
            keep.add(f["fact_id"])
    out = dict(data)
    out["facts.jsonl"] = [f for f in data["facts.jsonl"] if f["fact_id"] in keep]
    for name in ("dev_qa.jsonl", "train_S.jsonl"):
        if name in data:
            out[name] = [r for r in data[name] if r["fact_id"] in keep]
    dom = {}
    out["general_dev.jsonl"] = []
    for w in data["general_dev.jsonl"]:
        if dom.get(w["domain"], 0) < n:
            dom[w["domain"]] = dom.get(w["domain"], 0) + 1
            out["general_dev.jsonl"].append(w)
    out["d2_dev.jsonl"] = data["d2_dev.jsonl"][:n]
    return out


# ------------------------------------------------------------------------------------------------ one evaluation

DEV_PARTS = ("qa", "cb", "d1", "d2")
PART_FILES = {"dev": {"qa": "dev_qa.jsonl", "d1": "general_dev.jsonl", "d2": "d2_dev.jsonl"},
              "test": {"qa": "test_qa.jsonl", "d1": "general_test.jsonl", "d2": "d2_test.jsonl"}}
BATCH_SIZE = 64             # evaluate_model's batch size; every DEV and TEST evaluation of the pipeline uses it


def part_batch_sizes(batch_size=BATCH_SIZE):
    """The batch size of each evaluation part of evaluate_model: QA and CB batch_size, D1 batch_size // 4, D2 and EM
    batch_size // 2 (at least 1)."""
    return {"qa": batch_size, "cb": batch_size, "d1": max(1, batch_size // 4), "d2": max(1, batch_size // 2),
            "em": max(1, batch_size // 2)}


def part_sequences(tok, data, split, part, ev):
    """The id sequences one part of evaluate_model batches, in its order: "qa" the 4 candidate inputs of every
    question (score_qa), "d1" the stored ids of every window (general_nll), "d2" the context of every item (score_d2).
    For the TEST memory pre-check (Review Gate ruling 2026-12-02, item 5); reads the rows of `data` like the
    evaluation does."""
    files = PART_FILES[split]
    if part == "qa":
        answer = {f["fact_id"]: f["answer"] for f in data["facts.jsonl"]}
        units = [_qa_unit(tok, q, data["candidates.json"][q["fact_id"]], answer[q["fact_id"]], ev)
                 for q in data[files["qa"]]]
        return [ids for u in units for ids, _ in u["inputs"]]
    if part == "d1":
        return [w["ids"] for w in data[files["d1"]]]
    if part == "d2":
        check_d2_letters(tok, ev)
        return [d2_context(tok, it["prompt"], ev) for it in data[files["d2"]]]
    raise ValueError("part %r" % (part,))


def batch_token_load(seqs, batch_size):
    """The largest batch of an evaluation part as batch size x longest sequence: over the batches of _chunks (the
    batches the evaluation forms), the maximum of len(batch) x max(len(sequence)), i.e. the number of positions of the
    padded input and of the logits of that batch (Review Gate ruling 2026-12-02, item 5). 0 for no sequence."""
    return max((len(c) * max(len(s) for s in c) for c in _chunks(list(seqs), batch_size)), default=0)


# Review Gate ruling 2026-12-02, item 5 (V1-I35): the TEST parts whose largest batch is compared with DEV's, and the
# bound: a TEST value above 1.5 times the DEV value stops test-evaluate before the marker.
TEST_LOAD_PARTS = ("qa", "d1", "d2")
TEST_LOAD_RATIO = Fraction(3, 2)


def test_load_check(tok, data, ev, batch_size=BATCH_SIZE):
    """Review Gate ruling 2026-12-02, item 5 (V1-I35), on the CPU before the TEST marker: for QA, D1 and D2 the
    largest batch (batch_token_load: batch size x longest sequence, with the batches and batch sizes of evaluate_model)
    of TEST and of DEV, both computed here from `data` (the data directory's rows and the TEST rows) in the same way.
    Returns {part: {"batch_size", "dev", "test", "over"}}; "over" is TEST > 1.5 x DEV (exact). Only counts; nothing
    of a TEST row is returned."""
    bs = part_batch_sizes(batch_size)
    out = {}
    for part in TEST_LOAD_PARTS:
        dev = batch_token_load(part_sequences(tok, data, "dev", part, ev), bs[part])
        test = batch_token_load(part_sequences(tok, data, "test", part, ev), bs[part])
        out[part] = {"batch_size": bs[part], "dev": dev, "test": test, "over": test > TEST_LOAD_RATIO * dev}
    return out


def acquisition_check(model, tok, data, ev, mode, device, groups, batch_size=BATCH_SIZE):
    """E2B protocol 6.1, the learning-quantity check: only Acc over learned facts, each batch scored as its own group.
    `groups`: {name: [fact_id, ...]} in the order to score (a coarse check: batch1 then batch2; a per-step check or the
    other-batch scoring: one batch). A group's questions are the DEV-QA rows of its facts in dev_qa.jsonl order, scored
    as in section 5 (score_qa: float32, no autocast; the caller's eval mode and no_grad) with the same batch size and
    nothing else in its batches, so a group's scores depend only on its questions and the parameters (the same batch
    scored at equal parameters gives equal rows, whatever else the check scores). No DEV-QA unread, TRAIN closed book,
    D1, D2 or EM. Smoke mode: the smoke_subset facts (each group restricted to them). Returns {name: {"qa": the rows,
    "fact_scores": {fact_id: Fraction}, "a": Fraction}} (stats.fact_scores, stats.acc over the group's facts, exact)."""
    from . import stats as S
    require_gpu(mode, device)
    data = smoke_subset(data, mode, ev)
    facts = data["facts.jsonl"]
    learned = {f["fact_id"] for f in facts if f["exposure"] == "learned"}
    out = {}
    release_device_cache(device)            # before the check; score_qa releases after every batch (part B)
    for name, fact_ids in groups.items():
        ids = [f for f in fact_ids if f in learned]
        if not ids or len(set(ids)) != len(ids):
            raise ImplementationFail("check group %s: %d learned facts (%d given)" % (name, len(ids), len(fact_ids)))
        keep = set(ids)
        questions = [q for q in data["dev_qa.jsonl"] if q["fact_id"] in keep]
        rows = score_qa(model, tok, questions, data["candidates.json"], facts, ev, device,
                        part_batch_sizes(batch_size)["qa"])
        scores = S.fact_scores(rows)
        out[name] = {"qa": rows, "fact_scores": scores, "a": S.acc(scores, ids)}
    return out


def evaluate_model(model, tok, data, templates, ev, mode, device, split="dev", parts=DEV_PARTS, with_s_mapping=False,
                   batch_size=BATCH_SIZE, test=None):
    """One evaluation of protocol section 5 (DEV: DEV-QA, TRAIN closed book, D1 DEV, D2 DEV; no EM). `data`: the
    parsed files of the data directory (smoke mode: reduced by smoke_subset). Returns {"split", "parts", "qa",
    "cb", "d1", "d2"[, "em"][, "s_mapping_qa", "s_mapping_cb"]} with every per-unit row. Split "test": `test` =
    {"fz", "contract", "authorization", "session", "name", "repo_root"} (see the module docstring)."""
    if split not in PART_FILES:
        raise ValueError("split %r" % (split,))
    if with_s_mapping and split != "dev":
        raise ValueError("S's own-mapping accuracy is reported on DEV only")
    bad = [p for p in parts if p not in ("qa", "cb", "d1", "d2", "em")]
    if bad or ("em" in parts and split == "dev"):
        raise ValueError("evaluation parts %r (DEV has no EM, protocol 5)" % (parts,))
    if split == "test":
        if not mode.formal:
            raise ImplementationFail("TEST is evaluated in formal mode only (%s mode; protocol 9.5)" % mode.name)
        from . import leakage as LK
        from . import testgate as TG
        t = test or {}
        if not t.get("fz"):
            raise ImplementationFail("TEST path refused: the frozen files and the TEST session are needed")
        LK.verify_authorization(t.get("authorization"), t["fz"], session=t.get("session"))
        TG.require_test_session(t["fz"], t["contract"], t["authorization"], t.get("session"), t.get("name"), parts,
                                data, model, t["repo_root"])
        require_gpu(mode, device)
        TG.claim_checkpoint(t["session"], t["name"])
    else:
        require_gpu(mode, device)
    return _score_parts(model, tok, smoke_subset(data, mode, ev), templates, ev, device, split, PART_FILES[split],
                        parts, with_s_mapping, batch_size)


# v1b 10 step T: the TEST evaluation's parts (testgate.N_PARTS: scoring, EM, TRAIN closed book, D1, D2) with the DEV
# files in place of the TEST files.
TRIAL_TEST_PARTS = ("qa", "em", "cb", "d1", "d2")
TRIAL_TEST_FILES = {"qa": "dev_qa.jsonl", "d1": "general_dev.jsonl", "d2": "d2_dev.jsonl"}


def trial_test_code_path(model, tok, data, templates, ev, mode, device, parts=TRIAL_TEST_PARTS, batch_size=BATCH_SIZE):
    """v1b protocol 10 step T (E2 segment T: `parts` testgate.CHECKPOINT_PARTS): run the TEST evaluation code (the
    scoring, EM and summaries, D1, D2 and N's TRAIN closed-book item; _score_parts, the code evaluate_model runs for
    split "test" after its gate) on the DEV files (dev_qa.jsonl for test_qa.jsonl, general_dev.jsonl for
    general_test.jsonl, d2_dev.jsonl for d2_test.jsonl). No TEST file is read, no TEST marker is written, the TEST gate
    is not passed (it is not a TEST evaluation)."""
    require_gpu(mode, device)
    return _score_parts(model, tok, smoke_subset(data, mode, ev), templates, ev, device, "test", TRIAL_TEST_FILES,
                        parts, False, batch_size)


def _score_parts(model, tok, data, templates, ev, device, split, files, parts, with_s_mapping, batch_size):
    """The scoring of evaluate_model for the parts given, from the rows of `files` ({part: data file name})."""
    facts, cands = data["facts.jsonl"], data["candidates.json"]
    bs = part_batch_sizes(batch_size)
    out = {"split": split, "parts": list(parts), "files": dict(files)}
    # Before the first part the device cache is released; between the parts only Python values are kept (3b) and every
    # batch of every part ends with release_device_cache (trial memory patch, part B), so no release is added between
    # the parts.
    release_device_cache(device)
    if "qa" in parts:
        out["qa"] = score_qa(model, tok, data[files["qa"]], cands, facts, ev, device, bs["qa"])
    if "cb" in parts:
        out["cb"] = score_cb(model, tok, facts, cands, templates, ev, device, bs["cb"])
    if "d1" in parts:
        out["d1"] = general_nll(model, data[files["d1"]], ev, device, bs["d1"])
    if "d2" in parts:
        out["d2"] = score_d2(model, tok, data[files["d2"]], ev, device, bs["d2"])
    if "em" in parts:
        out["em"] = em(model, tok, data[files["qa"]], facts, ev, device, bs["em"])
    if with_s_mapping:
        out["s_mapping_qa"], out["s_mapping_cb"] = score_s_mapping(model, tok, facts, cands, templates,
                                                                   data[files["qa"]], data["train_S.jsonl"], ev,
                                                                   device, bs["qa"])
    return out
