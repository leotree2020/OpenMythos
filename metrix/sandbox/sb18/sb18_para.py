"""SANDBOX：不是证据

The paraphrase materials and the sentence rotation of SB18 (metrix/sandbox/sb18/OWNER_MESSAGE.md parts A, B2). No
model, no torch: the prompt, the filter, the DEV fixed fragments, the materials record and the rotating training
sequences. Nothing here is tunable; every rule is the message's, and where the message leaves room the choice is
written here (CHOICES; printed in the summary).

A1  One generation per fact (the 240 facts of both batches: batch 1 in stream-row order, then batch 2). The user turn
    is PROMPT with {sentence} = the fact's training sentence as it is in train_F.jsonl. Chat template, thinking off,
    greedy, at most 512 new tokens, batches of 32 (run_sb18.py: the generation of SB6 / SB4: sb4_eval.gen_context /
    generate / decode_generation).
A2  The answer text is split into lines (candidate_lines); every non-empty line is one candidate sentence. A
    candidate is kept if it passes every rule, in this order (RULES):
      entity     it contains the fact's entity name as written (case-sensitive substring);
      answer     it contains the fact's answer as written (case-sensitive substring);
      question   it contains no question mark ('?' or '？');
      length     it has 5 to 40 words (whitespace-separated pieces);
      fragment   it contains none of the DEV fixed fragments (dev_fragments: per DEV question template, the maximal
                 pieces of the template text outside the {E} / {A} slots, as words; those of at least 3 words; the
                 comparison is on words -- lower case, every character that is not a letter or a digit is a
                 separator -- as a contiguous run);
      original   it differs from the fact's training sentence;
      duplicate  it differs from every sentence already kept for the fact;
    and at most MAX_KEPT = 8 are kept per fact (later passing ones: 'over_cap'). The last line of an answer that hit
    the token limit without a stop token is not a candidate ('truncated_last_line': it may be cut mid-sentence).
A3  Recorded: per fact the kept count; the distribution (min, median, max, facts with 0, facts with < 3); per rule
    the number of candidates that fail it (each rule counted on its own for the six rules that need no state;
    'duplicate' and 'over_cap' among the candidates that pass those six) and the number rejected first by it; the
    materials file's sha256.
B2  The training list of a fact is [its training sentence] + [its kept sentences in generation order]; at the fact's
    k-th appearance in the stream (k = 0, 1, ...) the sentence is list[k mod len(list)] (sentence_index). Rotating is
    the list-like object run_sb18.py hands to sb16_train.train_f in place of a batch's encoded sentences: train_f
    reads `seqs[batch][row]` exactly once per sentence of a step, so the read count IS the appearance count; every
    read is logged and run_sb18.py checks after each step that the reads are exactly the step's stream rows.
"""
import hashlib
import json
import re
import statistics

LABEL = "SANDBOX：不是证据"
MATERIALS_FILE = "sb18_materials.json"
MATERIALS_KIND = "sb18_paraphrase_materials"
N_PARAPHRASES = 8
MAX_KEPT = 8
MIN_WORDS, MAX_WORDS = 5, 40
FRAGMENT_MIN_WORDS = 3
PROMPT = ("{sentence}\n\nExpress the fact stated above in %d different English declarative sentences. Write one "
          "sentence per line. Do not ask questions. Do not number the sentences." % N_PARAPHRASES)
RULES = ("entity", "answer", "question", "length", "fragment", "original", "duplicate")
STATELESS = RULES[:6]
OVER_CAP, TRUNCATED_LAST = "over_cap", "truncated_last_line"
THINK = re.compile(r"<think>.*?</think>", flags=re.DOTALL)        # sb4_eval.THINK (thinking is off: none expected)
LIST_MARKER = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s")
CHOICES = (
    "「实体名原文」「答案原文」：按字符串包含判断，都区分大小写（消息对实体名写明区分大小写；答案按「原文」同样处理）。",
    "「不含问号」：半角 ? 与全角 ？ 都算。",
    "「长度 5 至 40 个词」：按空白分开的片段计数（标点连在词上，不另计）。",
    "「DEV 问题模板中长度不少于 3 个词的固定片段」：每个 DEV 模板去掉 {E}（与 {A}）槽位后剩下的每一段整段文字，取其中不少于 3 "
    "个词的；比较时不区分大小写、把非字母数字都当作分隔，要求整段连续出现。没有取「片段的任意 3 词子串」（那样 the capital of "
    "这类也会被剔除，训练句原句本身就含它）。按此读法每个片段都带疑问词，陈述句几乎不会命中；所以另记一项诊断（不参与过滤）："
    "保留句中与某个 DEV 模板片段共有连续 3 个词的句数（dev_3gram_overlap）。",
    "「与原句不同」「与已保留的句子不同」：去掉首尾空白后的字符串完全相等才算相同。",
    "模型若仍给行首加编号或项目符号，不剥除（消息的过滤规则里没有这一步）；保留句中行首带编号的句数另记（list_marker）。",
    "生成到 512 个新 token 仍未停止的回答，其最后一行可能是半句，不作为候选（truncated_last_line）。",
    "回答中的 <think>…</think> 片段先删去（同 SB4 的做法；关闭 thinking 时不应出现）。",
)


# ------------------------------------------------------------------------------------------------ words, fragments

def words(text):
    """Lower-case words: every character that is not a letter or a digit separates."""
    return [w for w in re.split(r"[^0-9a-z]+", text.lower()) if w]


def dev_fragments(templates):
    """[{"template_id", "words": [...], "text"}] in template order: for every template of kind DEV, the maximal pieces
    of its text outside the {E} and {A} slots, as words; the pieces of at least FRAGMENT_MIN_WORDS words."""
    out = []
    for t in templates:
        if t.get("kind") != "DEV":
            continue
        for piece in re.split(r"\{[EA]\}", t["text"]):
            ws = words(piece)
            if len(ws) >= FRAGMENT_MIN_WORDS:
                out.append({"template_id": t["template_id"], "words": ws, "text": " ".join(ws)})
    return out


def contains_run(ws, run):
    n = len(run)
    return any(ws[i:i + n] == run for i in range(len(ws) - n + 1))


def fragment_hit(sentence, fragments):
    """The first fragment (its text) the sentence contains as a contiguous run of words, or None."""
    ws = words(sentence)
    for f in fragments:
        if contains_run(ws, f["words"]):
            return f["text"]
    return None


def dev_3grams(fragments):
    """{3-word run: [template ids]} of every DEV template piece (the diagnostic of CHOICES; not a filter)."""
    out = {}
    for f in fragments:
        for i in range(len(f["words"]) - 2):
            out.setdefault(" ".join(f["words"][i:i + 3]), []).append(f["template_id"])
    return out


# ------------------------------------------------------------------------------------------------ the filter

def prompt_text(sentence):
    return PROMPT.format(sentence=sentence)


def candidate_lines(answer_text, truncated):
    """(the candidate sentences, the dropped last line or None): the answer without <think>...</think>, split into
    lines, each stripped, the empty ones left out; truncated: the last one is not a candidate."""
    lines = [ln.strip() for ln in THINK.sub("", answer_text).split("\n")]
    lines = [ln for ln in lines if ln]
    if truncated and lines:
        return lines[:-1], lines[-1]
    return lines, None


def failed_rules(sentence, entity, answer, original, fragments):
    """The stateless rules (STATELESS, in order) the sentence fails."""
    out = []
    if entity not in sentence:
        out.append("entity")
    if answer not in sentence:
        out.append("answer")
    if "?" in sentence or "？" in sentence:
        out.append("question")
    if not MIN_WORDS <= len(sentence.split()) <= MAX_WORDS:
        out.append("length")
    if fragment_hit(sentence, fragments) is not None:
        out.append("fragment")
    if sentence == original.strip():
        out.append("original")
    return out


def filter_fact(answer_text, truncated, entity, answer, original, fragments):
    """A2 for one fact. Returns {"kept": [sentences in generation order], "lines": [{"text", "kept", "failed": [rules],
    "rejected_by": rule or None}], "dropped_last": line or None}."""
    cands, dropped = candidate_lines(answer_text, truncated)
    kept, lines = [], []
    for s in cands:
        failed = failed_rules(s, entity, answer, original, fragments)
        if not failed and s in kept:
            failed = ["duplicate"]
        if not failed and len(kept) >= MAX_KEPT:
            failed = [OVER_CAP]
        if not failed:
            kept.append(s)
        lines.append({"text": s, "kept": not failed, "failed": failed, "rejected_by": failed[0] if failed else None})
    return {"kept": kept, "lines": lines, "dropped_last": dropped}


# ------------------------------------------------------------------------------------------------ the record

def fact_item(batch, row, fact, original, prompt_ids, answer, fragments, designed_text=None):
    """One fact's item. `answer`: (ids, text, n_new, stopped, truncated) of sb4_eval.decode_generation with the ids.
    `designed_text` (smoke only): the text the filter reads instead of the measured one (kept as *_measured)."""
    ids, text, n_new, stopped, truncated = answer
    used, trunc = (text, truncated) if designed_text is None else (designed_text, False)
    got = filter_fact(used, trunc, fact["entity"], fact["answer"], original, fragments)
    item = {"batch": batch, "row": row, "fact_id": fact["fact_id"], "relation": fact["relation"],
            "entity": fact["entity"], "answer": fact["answer"], "original": original,
            "prompt": prompt_text(original), "prompt_tokens": len(prompt_ids), "answer_text": used, "n_new": n_new,
            "stopped": stopped, "truncated": trunc, "lines": got["lines"], "dropped_last": got["dropped_last"],
            "kept": got["kept"]}
    if designed_text is not None:
        item.update(designed="SMOKE: designed answer text; the generated one is answer_text_measured",
                    answer_text_measured=text, truncated_measured=truncated)
    return item


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def build_materials(items, fragments, generation):
    """The materials record and its file bytes (the label line, then the canonical JSON). Returns (bytes, sha256,
    record)."""
    rec = {"kind": MATERIALS_KIND, "prompt": PROMPT, "rules": list(RULES), "max_kept": MAX_KEPT,
           "words": [MIN_WORDS, MAX_WORDS], "fragments": fragments, "generation": generation, "facts": items}
    data = (LABEL + "\n").encode("utf-8") + canonical(rec) + b"\n"
    return data, hashlib.sha256(data).hexdigest(), rec


def parse_materials(data, what):
    head, _, body = data.partition(b"\n")
    if head.decode("utf-8") != LABEL:
        raise ValueError("%s does not start with the SANDBOX label" % what)
    rec = json.loads(body.decode("utf-8"))
    if rec.get("kind") != MATERIALS_KIND:
        raise ValueError("%s is not an SB18 materials file" % what)
    return rec


def _dist(xs):
    xs = sorted(xs)
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "min": xs[0], "median": statistics.median(xs), "max": xs[-1],
            "mean": sum(xs) / len(xs)}


def stats(rec):
    """A3: the kept-count distribution, the rule counts and the diagnostics of a materials record."""
    items = rec["facts"]
    kept = [len(it["kept"]) for it in items]
    lines = [ln for it in items for ln in it["lines"]]
    names = RULES + (OVER_CAP,)
    grams = dev_3grams(rec["fragments"])
    overlap = {}
    for it in items:
        for s in it["kept"]:
            ws = words(s)
            tids = sorted({t for i in range(len(ws) - 2) for t in grams.get(" ".join(ws[i:i + 3]), ())})
            for t in tids:
                overlap[t] = overlap.get(t, 0) + 1
    by_batch = {}
    for it in items:
        by_batch.setdefault(it["batch"], []).append(len(it["kept"]))
    return {"facts": len(items), "kept": dict(_dist(kept), total=sum(kept), facts_with_0=sum(1 for k in kept if k == 0),
                                              facts_below_3=sum(1 for k in kept if k < 3),
                                              histogram={str(k): kept.count(k) for k in range(MAX_KEPT + 1)}),
            "kept_by_batch": {b: dict(_dist(v), total=sum(v)) for b, v in sorted(by_batch.items())},
            "candidates": len(lines), "candidates_per_fact": _dist([len(it["lines"]) for it in items]),
            "failed": {r: sum(1 for ln in lines if r in ln["failed"]) for r in names},
            "rejected_first_by": {r: sum(1 for ln in lines if ln["rejected_by"] == r) for r in names},
            "rejected": sum(1 for ln in lines if not ln["kept"]),
            TRUNCATED_LAST: sum(1 for it in items if it["dropped_last"] is not None),
            "truncated": sum(1 for it in items if it["truncated"]),
            "stopped": sum(1 for it in items if it["stopped"]),
            "answer_tokens": _dist([it["n_new"] for it in items]),
            "kept_words": _dist([len(s.split()) for it in items for s in it["kept"]]),
            "diagnostics": {"list_marker": sum(1 for it in items for s in it["kept"] if LIST_MARKER.match(s)),
                            "dev_3gram_overlap": dict(sorted(overlap.items())),
                            "dev_3gram_overlap_sentences": sum(
                                1 for it in items for s in it["kept"]
                                if any(" ".join(words(s)[i:i + 3]) in grams for i in range(len(words(s)) - 2)))}}


def kept_counts(rec):
    """{fact_id: the number of kept sentences} in the record's order."""
    return {it["fact_id"]: len(it["kept"]) for it in rec["facts"]}


def sentence_lists(rec, batch):
    """[[original, kept ...]] of one batch in stream-row order (B2: the original at position 0)."""
    items = sorted((it for it in rec["facts"] if it["batch"] == batch), key=lambda it: it["row"])
    if [it["row"] for it in items] != list(range(len(items))):
        raise ValueError("%s: the materials' rows are not 0 .. n-1" % batch)
    return [[it["original"]] + list(it["kept"]) for it in items]


# ------------------------------------------------------------------------------------------------ the rotation

def sentence_index(k, n):
    """B2: the list position used at a fact's k-th appearance (k = 0, 1, ...) of a list of n sentences."""
    if k < 0 or n < 1:
        raise ValueError("appearance %r of a list of %r sentences" % (k, n))
    return k % n


class Rotating:
    """One batch's training sentences for sb16_train.train_f: `self[row]` returns the encoded sentence of the row's
    next appearance (variants[row][sentence_index(k, len)]) and counts it; len() = the number of rows. `uses` is the
    log of the reads since the last drain(): [(row, k, position)]."""

    def __init__(self, variants):
        if any(not v for v in variants):
            raise ValueError("a fact without its training sentence")
        self.variants = [list(v) for v in variants]
        self.count = [0] * len(self.variants)
        self.uses = []

    def __len__(self):
        return len(self.variants)

    def __getitem__(self, row):
        if not isinstance(row, int):
            raise TypeError("Rotating is read one row at a time")
        k = self.count[row]
        j = sentence_index(k, len(self.variants[row]))
        self.count[row] = k + 1
        self.uses.append((row, k, j))
        return self.variants[row][j]

    def drain(self):
        got, self.uses = self.uses, []
        return got


def expected_uses(step_rows, counts):
    """The (batch, row, k, position) a step must read, from its stream rows [(batch, row)] and the appearance counts
    so far {batch: [count per row]} (updated in place) with the list lengths {batch: [n per row]} in counts["n"]."""
    out = []
    for b, i in step_rows:
        k = counts[b][i]
        counts[b][i] = k + 1
        out.append((b, i, k, sentence_index(k, counts["n"][b][i])))
    return out
