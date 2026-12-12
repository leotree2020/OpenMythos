"""SANDBOX：不是证据

SB15 (metrix/sandbox/sb15/OWNER_MESSAGE.md): a CPU-only cause analysis of SB12's result. The one question: does
Acq1 stay below 0.74 because the DEV questions do not trigger the fact's dictionary keys (addressing), or because the
keys are triggered and the answer is still wrong (learning). Only the tokenizer is loaded: no model weight, no
training, no inference; no TEST file is generated or opened (sb4_data's TEST guard, installed by grow2_run).

  python metrix/sandbox/sb15/sb15_analysis.py --inputs DIR --work DIR [--out DIR]
  python metrix/sandbox/sb15/sb15_analysis.py --recompute metrix/sandbox/sb15/results/sb15_result.json

--inputs: SB3's non-TEST inputs (sb3_data.py fetch: the Qwen tokenizer files and the non-TEST sources of the E2B data
files); --work: a directory outside the repository (E2B's non-TEST data files are generated into <work>/data and
checked against E2B's frozen hashes: sb3_data.prepare_data_dir, as SB12's run did).
--recompute: the tables and the conclusion again from the per-question rows of the JSON, compared with the stored.

What it computes (items 1-5 of the message; the choices where the message leaves room are listed in CHOICES and
printed in the summary):
1 the stage-1 dictionary rebuilt with sb12's code (grow2.build with the arguments of grow2_run.add_dictionary); its
  sha256 must equal sb12_result.json's (otherwise the run stops). Per batch-1 DEV question, on the sequence the model
  sees: the distinct dictionary keys hit, those of the question's own fact, those of other facts only; the fact's own
  keys in total and the ratio.
2 joined with H1's and H3's per-question `correct` of the full evaluation at the end (sb12_result.json units[].
  evaluation.units.qa): buckets of the own-fact key count; by relation; by DEV template.
3 per DEV template: the entity's token sequence in the training sentence against the one in the question.
4 batch-2 questions: stage-1 keys hit; accuracy of H1, H3 and N for 0 hits / >= 1 hit.
5 the conclusion by the fixed rule (verdict, conclusion).
"""
import argparse
import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
SB12 = HERE.parent / "sb12"
if str(SB12) not in sys.path:
    sys.path.insert(0, str(SB12))

LABEL = "SANDBOX：不是证据"
RESULT_JSON, SUMMARY_MD = "sb15_result.json", "sb15_summary.md"
SB12_RESULT = SB12 / "results" / "sb12_result.json"
N_RECORD_REL = "metrix/e2b/results/n_dev_record.json"
CONFIGS = ("H1", "H3")
BUCKETS = (("0", 0, 0), ("1–2", 1, 2), ("3–5", 3, 5), ("6–10", 6, 10), ("> 10", 11, None))
P0_ADDR, A_ADDR = Fraction(15, 100), Fraction(85, 100)      # item 5: p0 >= 0.15 or a_hit >= 0.85
P0_LEARN, A_LEARN = Fraction(5, 100), Fraction(80, 100)     # item 5: p0 < 0.05 and a_hit < 0.80
HIT_MIN = 3                                                 # item 5: a_hit over the questions with >= 3 own keys
ADDR, LEARN, BOTH, UNDEFINED = "寻址问题为主", "学习问题为主", "两者都有", "无法按定义判读"
SAME, FIRST, OTHER = "相同", "仅首 token 不同", "其他"
CATEGORIES = (SAME, FIRST, OTHER)
EXAMPLES = 3
PRIMARY, SECONDARY = "context", "full"
CHOICES = (
    "「模型实际看到的输入序列」：每题模型看到 4 条序列（4 个候选各一条）= chat(q) + \"The answer is\" + \" \" + 候选。"
    "主口径（分桶、p0、a_hit、结论句都用它）取 4 条共有的部分 chat(q) + \"The answer is\"（消息原文列举的三项：聊天模板、"
    "关闭 thinking、助手段以 \"The answer is\" 开头；这部分的注入决定第一个答案 token 的打分）。副口径并列给出：正确候选的"
    "整条序列（多出以答案 token 结尾的 n-gram；它们的注入只影响答案第 2 个及以后的 token 的打分）。",
    "「命中的字典键个数」按不同的键计（同一个键在一条序列里出现多次只计 1 次），以便与「该事实训练句中的本事实键总数」"
    "（也是不同的键）相除；命中位置数另记在 JSON 里。",
    "「本事实键」= 命中的键中，出现在该题对应事实的训练序列（句子 + <|endoftext|>）里的；「他事实键」= 命中的键中，"
    "只出现在其他事实的训练序列里的。同时出现在本事实与其他事实句子里的键（规则 (b) 允许至多 3 条事实共有）算本事实键，"
    "个数另列（「共有」）。",
    "「本事实键总数」含以句末 <|endoftext|> 结尾的键（这种键训练中得不到梯度，行恒为零；问题里也不可能命中）；"
    "去掉它们的总数并列给出。比例 = 命中的本事实键数 / 本事实键总数。",
    "得分：sb12_result.json 有逐题记录（units[].evaluation.units.qa 的 correct），按题做（批 1：240 题 = 120 条事实 × "
    "2 个 DEV 模板）。准确率 = correct 的题数 / 题数；全体 240 题上它等于 Acq1（每条事实 2 题，已核对）。",
    "第 4 项 N 的得分：n_dev_record.json 的 units.qa 有逐题 correct，按题的表用它（与 H1、H3 同一粒度）；消息写的是"
    "「逐事实得分」，所以另给一张按事实的表（事实的两题中任一题命中 ≥ 1 个键即归入「≥ 1 个」；得分取各记录的 "
    "units.scores，即该事实两题的平均）。",
    "第 3 项实体名的 token 序列 = 与实体名的字符范围有重叠的 token（分词器的 offset 映射）；训练句取句子本身的分词，"
    "问题取 chat(q) + \"The answer is\" 的分词。「仅首 token 不同」= 两边 token 数相同、第 1 个不同、其余逐个相同；"
    "「相同」= 逐个相同；其余为「其他」。",
    "判读规则中 a_hit 的题集为空时（没有本事实键 ≥ 3 的题）：p0 ≥ 0.15 仍判「寻址问题为主」（规则是「或」）；否则记为"
    "「无法按定义判读」并停下报告，不自行补定义。",
    "H1 与 H3 的 p0 相同（p0 只由分词器与字典决定，与配置无关）；两个配置各有一个 a_hit、各判读一次。",
)


# ------------------------------------------------------------------------------------------------ the rules (pure)

def bucket_of(n):
    """The bucket (its name) of an own-fact key count."""
    if not isinstance(n, int) or isinstance(n, bool) or n < 0:
        raise ValueError("own-fact key count %r" % (n,))
    for name, lo, hi in BUCKETS:
        if n >= lo and (hi is None or n <= hi):
            return name
    raise AssertionError(n)


def frac(a, b):
    return None if not b else Fraction(a, b)


def acc_of(rows, key):
    return frac(sum(1 for r in rows if r[key]), len(rows))


def bucket_table(rows, count_key, score_keys):
    """[{bucket, n, <score>: {correct, acc}}] over all buckets, empty ones listed (n 0, acc None)."""
    out = []
    for name, _, _ in BUCKETS:
        sel = [r for r in rows if bucket_of(r[count_key]) == name]
        row = {"bucket": name, "n": len(sel)}
        for k in score_keys:
            row[k] = {"correct": sum(1 for r in sel if r[k]), "acc": acc_of(sel, k)}
        out.append(row)
    return out


def group_table(rows, group_key, count_key, score_keys, order=None):
    """Accuracy and the mean own-fact key count per value of rows[group_key]."""
    names = order or sorted({r[group_key] for r in rows})
    out = []
    for name in names:
        sel = [r for r in rows if r[group_key] == name]
        row = {"group": name, "n": len(sel), "mean_keys": frac(sum(r[count_key] for r in sel), len(sel))}
        for k in score_keys:
            row[k] = {"correct": sum(1 for r in sel if r[k]), "acc": acc_of(sel, k)}
        out.append(row)
    return out


def p0_of(rows, count_key):
    return frac(sum(1 for r in rows if r[count_key] == 0), len(rows))


def a_hit_of(rows, count_key, score_key):
    return acc_of([r for r in rows if r[count_key] >= HIT_MIN], score_key)


def verdict(p0, a_hit):
    """Item 5 for one configuration. p0, a_hit: Fractions (a_hit None: no question with >= 3 own keys)."""
    if p0 is None:
        return UNDEFINED
    if p0 >= P0_ADDR or (a_hit is not None and a_hit >= A_ADDR):
        return ADDR
    if a_hit is None:
        return UNDEFINED
    if p0 < P0_LEARN and a_hit < A_LEARN:
        return LEARN
    return BOTH


def conclusion(verdicts):
    """Item 5 over {configuration: verdict}: equal -> that verdict; different -> 两者都有; any UNDEFINED -> it."""
    vs = list(verdicts.values())
    if UNDEFINED in vs:
        return UNDEFINED
    return vs[0] if len(set(vs)) == 1 else BOTH


def item5(rows, count_key):
    p0 = p0_of(rows, count_key)
    a = {c: a_hit_of(rows, count_key, c) for c in CONFIGS}
    vs = {c: verdict(p0, a[c]) for c in CONFIGS}
    return {"p0": p0, "p0_questions": [sum(1 for r in rows if r[count_key] == 0), len(rows)],
            "a_hit": a, "a_hit_questions": sum(1 for r in rows if r[count_key] >= HIT_MIN),
            "verdicts": vs, "consistent": len(set(vs.values())) == 1, "conclusion": conclusion(vs)}


def compare_tokens(a, b):
    """Item 3: the category of two token-id sequences."""
    a, b = list(a), list(b)
    if a == b:
        return SAME
    if len(a) == len(b) and a and a[0] != b[0] and a[1:] == b[1:]:
        return FIRST
    return OTHER


def hits(ids, row):
    """[(position, key)] of the n-grams of `ids` that are dictionary keys (row: {key: row number}); the position is
    the n-gram's last token (grow2 A1: the injection position)."""
    ids = [int(x) for x in ids]
    out = []
    for n in (2, 3):
        for i in range(len(ids) - n + 1):
            k = tuple(ids[i:i + n])
            if k in row:
                out.append((i + n - 1, k))
    return out


def key_counts(ids, row, owners, fact):
    """The counts of one sequence for the question of `fact` (owners: {key: set of facts whose training sequence has
    the key})."""
    h = hits(ids, row)
    keys = sorted({k for _, k in h})
    own = [k for k in keys if fact in owners[k]]
    return {"tokens": len(ids), "hit_positions": len({p for p, _ in h}), "hit_occurrences": len(h),
            "keys": len(keys), "own": len(own), "other": len(keys) - len(own),
            "shared": sum(1 for k in own if len(owners[k]) > 1), "own_keys": [list(k) for k in own]}


def analyze(q1, q2, f2):
    """Items 2, 4, 5 from the per-question rows (q1: batch 1; q2: batch 2; f2: batch-2 facts)."""
    sc = list(CONFIGS) + ["N"]
    out = {}
    for name in (PRIMARY, SECONDARY):
        ck = "%s_own" % name
        out[name] = {"item5": item5(q1, ck), "buckets": bucket_table(q1, ck, sc),
                     "by_relation": group_table(q1, "relation", ck, sc),
                     "by_template": group_table(q1, "template_id", ck, sc),
                     "by_stratum": group_table(q1, "stratum", ck, sc),
                     "own_distribution": dist([r[ck] for r in q1]),
                     "ratio_distribution": dist([r["%s_ratio" % name] for r in q1]),
                     "other_distribution": dist([r["%s_other" % name] for r in q1]),
                     "keys_distribution": dist([r["%s_keys" % name] for r in q1])}
        for r in q2:
            r["_g"] = "0" if r["%s_keys" % name] == 0 else "≥ 1"
        for f in f2:
            f["_g"] = "0" if f["%s_keys_max" % name] == 0 else "≥ 1"
        out[name]["batch2"] = {"questions": group_table(q2, "_g", "%s_keys" % name, sc, order=["0", "≥ 1"]),
                               "facts": [{"group": g, "n": sum(1 for f in f2 if f["_g"] == g),
                                          **{k: frac(sum((Fraction(f[k]) for f in f2 if f["_g"] == g), Fraction(0)),
                                                     sum(1 for f in f2 if f["_g"] == g)) for k in sc}}
                                         for g in ("0", "≥ 1")],
                               "all_questions": {k: acc_of(q2, k) for k in sc},
                               "keys_distribution": dist([r["%s_keys" % name] for r in q2])}
        for r in q2 + f2:
            del r["_g"]
    out["batch1_all"] = {k: acc_of(q1, k) for k in sc}
    return out


def dist(v):
    v = list(v)
    if not v:
        return {"n": 0}
    return {"n": len(v), "min": min(v), "median": statistics.median(v), "mean": frac(sum(Fraction(x) for x in v),
                                                                                     len(v)), "max": max(v)}


# ------------------------------------------------------------------------------------------------ the data (CPU)

def state(inputs, work):
    """The data steps of SB12's run (grow_run.setup / sb12_dictionary.state) without a device, the GSM8K / IFEval
    prompts and the model configuration: the tokenizer (its four files checked against the frozen hashes), E2B's
    non-TEST data files generated into <work>/data and checked, the batches, the training sequences."""
    import grow2_run as GR2                               # installs the TEST guard first
    GR = GR2.GR
    fz = GR.FE.load(GR.REPO)
    contract = GR.CE.load(fz)
    tr, ev = contract.v1b.training, contract.v1b.evaluation
    tok = GR.SD3.load_tokenizer(fz, inputs)
    prep = GR.SD3.prepare_data_dir(fz, inputs, work / "data", GR.R4.log)
    rows = GR.SD3.load_rows(work / "data")
    batches = GR.D.batches(fz, rows["facts.jsonl"])
    b_rows = {k: GR.D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = GR.T.encode_batches(tok, b_rows, tr.endoftext_id)
    return dict(GR2=GR2, fz=fz, contract=contract, tok=tok, rows=rows, batches=batches, b_rows=b_rows, seqs=seqs,
                tr=tr, ev=ev, prep=prep)


def build_dictionary(st):
    """grow2.build with the arguments grow2_run.add_dictionary gives it on the A100 run (the real files:
    common_facts = grow2.COMMON_FACTS)."""
    GR2 = st["GR2"]
    fact_ids = {k: [r["fact_id"] for r in v] for k, v in st["b_rows"].items()}
    anchor_seqs = GR2.T.encode_corpus(st["tok"], st["rows"]["anchor_text.jsonl"], st["tr"].endoftext_id)
    built = GR2.G2.build(st["seqs"], fact_ids, anchor_seqs, common_facts=GR2.G2.COMMON_FACTS)
    return built, fact_ids


def lookup_count(G2, d, seqs, pad_id):
    """The number of (position, n) hits of grow2.lookup (the addressing the model runs) over `seqs`."""
    T = G2.T
    tensors = d.tensors("cpu")
    n = 0
    for a in range(0, len(seqs), 64):
        ids, mask = T.pad_right(seqs[a:a + 64], pad_id, "cpu")
        n += sum(int(valid.sum()) for _, _, valid in G2.lookup(ids, mask, tensors, 0))
    return n


def span_tokens(tok, text, start, end):
    """The ids of the tokens of `text` that overlap the characters [start, end)."""
    enc = tok(text, add_special_tokens=False, return_offsets_mapping=True)
    ids = list(enc["input_ids"])
    if ids != tok.encode(text, add_special_tokens=False):
        raise SystemExit("STOP: the offset encoding of %r differs from encode()" % text)
    idx = [i for i, (a, b) in enumerate(enc["offset_mapping"]) if b > a and a < end and b > start]
    if not idx or idx != list(range(idx[0], idx[-1] + 1)):
        raise SystemExit("STOP: no contiguous token span for characters %d..%d of %r" % (start, end, text))
    return [ids[i] for i in idx], idx[0]


def pieces(tok, ids):
    return [tok.decode([i]) for i in ids]


def snippet(text, start, end, pad=24):
    return text[max(0, start - pad):min(len(text), end + pad)]


def one_occurrence(text, part, what):
    if text.count(part) != 1:
        raise SystemExit("STOP: %s occurs %d times in %r (item 3 needs exactly one)" % (what, text.count(part), text))
    return text.index(part)


def compute(inputs, work):
    t0 = time.time()
    st = state(inputs, work)
    GR2 = st["GR2"]
    G2, GR, E = GR2.G2, GR2.GR, GR2.E
    tok, ev, rows = st["tok"], st["ev"], st["rows"]
    sb12 = json.loads(SB12_RESULT.read_text(encoding="utf-8"))
    n_rec = json.loads((GR.REPO / N_RECORD_REL).read_text(encoding="utf-8"))

    # ---- item 1: the dictionary, its hash
    built, fact_ids = build_dictionary(st)
    d = built[1]
    want = sb12["dictionary"]["stage1"]["dictionary_sha256"]
    sha_units = sorted({u["stats"]["dictionary"]["sha256"] for u in sb12["units"] if u.get("stats")})
    dict_check = {"rebuilt_sha256": d.sha256(), "sb12_result_sha256": want, "equal": d.sha256() == want,
                  "sb12_units_stats_sha256": sha_units, "units_equal": sha_units == [want],
                  "keys": {"all": len(d), "bigrams": d.count(2), "trigrams": d.count(3)},
                  "sb12_keys": sb12["dictionary"]["stage1"]["keys"],
                  "record_equal_to_sb12": built["record"]["stage1"] == sb12["dictionary"]["stage1"]}
    print("dictionary: rebuilt sha256 %s; sb12_result.json %s: %s" % (
        d.sha256(), want, "EQUAL" if dict_check["equal"] else "DIFFERENT"), flush=True)
    if not (dict_check["equal"] and dict_check["units_equal"]):
        raise SystemExit("STOP: the rebuilt stage-1 dictionary differs from sb12_result.json's record (item 1)")

    owners = {}
    for s, f in zip(st["seqs"]["batch1"], fact_ids["batch1"]):
        for k in G2.ngrams(s):
            if k in d.row:
                owners.setdefault(k, set()).add(f)
    if set(owners) != set(d.row):
        raise SystemExit("STOP: %d dictionary keys occur in no batch-1 training sequence" % (len(d) - len(owners)))
    own_total, own_trainable = Counter(), Counter()
    for s, f in zip(st["seqs"]["batch1"], fact_ids["batch1"]):
        own_total[f] = len({k for k in G2.ngrams(s) if k in d.row})
        own_trainable[f] = len({k for k in G2.ngrams(s[:-1]) if k in d.row})
    kd = sb12["dictionary"]["stage1"]["keys_per_fact"]
    v = list(own_total.values())
    if (min(v), statistics.median(v), max(v), len(v)) != (kd["min"], kd["median"], kd["max"], kd["facts"]):
        raise SystemExit("STOP: own keys per fact differ from sb12's record %s" % kd)

    # ---- the QA inputs: the constructor of the evaluation path, and the sequences evaluate_model batches
    facts = {f["fact_id"]: f for f in rows["facts.jsonl"]}
    cands = rows["candidates.json"]
    tpl = {t["template_id"]: t for t in st["fz"].v1b.templates}
    train_text = {r["fact_id"]: r["text"] for r in rows["train_F.jsonl"]}
    b1, b2 = list(st["batches"]["batch1"]), list(st["batches"]["batch2"])
    if (b1, b2) != (sb12["eval_facts"]["batch1"], sb12["eval_facts"]["batch2"]):
        raise SystemExit("STOP: the batches differ from sb12_result.json eval_facts")
    stratum = sb12["eval_facts"]["stratum"]
    units, flat = [], []
    for q in rows["dev_qa.jsonl"]:
        cs = cands[q["fact_id"]]
        inputs_ = [E.qa_input(tok, q["question"], c, ev.answer_prefix) for c in cs]
        starts = {s for _, s in inputs_}
        ctx = inputs_[0][0][:inputs_[0][1]]
        if len(starts) != 1 or any(ids[:s] != ctx for ids, s in inputs_):
            raise SystemExit("STOP: the 4 candidate inputs of %s do not share one context" % q["fact_id"])
        units.append({"q": q, "inputs": inputs_, "context": ctx,
                      "answer_index": cs.index(facts[q["fact_id"]]["answer"])})
        flat += [ids for ids, _ in inputs_]
    ref = E.part_sequences(tok, rows, "dev", "qa", ev)
    seq_check = {"function": "metrix_e2b.evaluate.qa_input (called by _qa_unit / score_qa: the scans' "
                             "acquisition_check and evaluate_model's QA part)",
                 "compared_with": "metrix_e2b.evaluate.part_sequences(tok, data, 'dev', 'qa', ev): the id sequences "
                                  "evaluate_model's QA part batches, in its order",
                 "sequences": len(flat), "reference_sequences": len(ref), "tokens": sum(len(s) for s in flat),
                 "equal": flat == ref,
                 "context_is_chat_plus_prefix": all(
                     u["context"] == E.encode(tok, E.chat_prompt(tok, u["q"]["question"]) + ev.answer_prefix)
                     for u in units),
                 "answer_prefix": ev.answer_prefix, "enable_thinking": E.ENABLE_THINKING}
    print("QA inputs: %d sequences, %d tokens; equal to evaluate.part_sequences token for token: %s" % (
        seq_check["sequences"], seq_check["tokens"], seq_check["equal"]), flush=True)
    if not (seq_check["equal"] and seq_check["context_is_chat_plus_prefix"]):
        raise SystemExit("STOP: the QA input sequences differ from the evaluation path's")

    # ---- the scores (per question)
    def correct_of(qa_rows, what):
        out = {}
        for r in qa_rows:
            out[(r["fact_id"], r["template_id"])] = bool(r["correct"])
        if len(out) != len(qa_rows):
            raise SystemExit("STOP: %s has a question twice" % what)
        return out
    by_unit = {u["name"]: u for u in sb12["units"]}
    correct, fact_score, steps = {}, {}, {}
    for c in CONFIGS:
        ev_ = by_unit[c]["evaluation"]
        correct[c] = correct_of(ev_["units"]["qa"], c)
        fact_score[c] = ev_["units"]["scores"]
        steps[c] = {"evaluation_step": ev_["step"], "acq1": ev_["summary"]["acq1"], "acq2": ev_["summary"]["acq2"],
                    "outcome": by_unit[c].get("outcome"), "steps_run": by_unit[c].get("steps_run")}
    correct["N"] = correct_of(n_rec["units"]["qa"], "N")
    fact_score["N"] = n_rec["units"]["scores"]
    steps["N"] = {"acq1": n_rec["summary"]["acq1"], "acq2": n_rec["summary"]["acq2"],
                  "state_sha256": n_rec["state_sha256"], "sb12_n_state_sha256": sb12["n"]["state_sha256"]}
    if n_rec["state_sha256"] != sb12["n"]["state_sha256"]:
        raise SystemExit("STOP: n_dev_record.json is not the N of SB12's run")

    # ---- items 1, 3, 4: per question
    in1, in2 = set(b1), set(b2)
    q1, q2, token_rows = [], [], []
    py_hits = {PRIMARY: 0, SECONDARY: 0}
    for u in units:
        q = u["q"]
        f = q["fact_id"]
        if f not in in1 and f not in in2:
            continue
        key = (f, q["template_id"])
        full = u["inputs"][u["answer_index"]][0]
        row = {"fact_id": f, "template_id": q["template_id"], "relation": facts[f]["relation"],
               "stratum": stratum[f], "question": q["question"]}
        for c in list(CONFIGS) + ["N"]:
            row[c] = correct[c][key]
        for name, ids in ((PRIMARY, u["context"]), (SECONDARY, full)):
            kc = key_counts(ids, d.row, owners, f)
            py_hits[name] += kc["hit_occurrences"]
            for k2 in ("tokens", "hit_positions", "hit_occurrences", "keys", "own", "other", "shared", "own_keys"):
                row["%s_%s" % (name, k2)] = kc[k2]
            if f in in1:
                row["%s_ratio" % name] = Fraction(kc["own"], own_total[f])
        if f in in1:
            row["own_total"], row["own_trainable_total"] = own_total[f], own_trainable[f]
            q1.append(row)
            # item 3
            ent, text = facts[f]["entity"], train_text[f]
            ts = one_occurrence(text, ent, "the entity")
            t_ids, _ = span_tokens(tok, text, ts, ts + len(ent))
            ctx_text = E.chat_prompt(tok, q["question"]) + ev.answer_prefix
            qs = one_occurrence(ctx_text, q["question"], "the question") + one_occurrence(q["question"], ent,
                                                                                         "the entity")
            q_ids, _ = span_tokens(tok, ctx_text, qs, qs + len(ent))
            token_rows.append({"fact_id": f, "template_id": q["template_id"], "entity": ent,
                               "category": compare_tokens(t_ids, q_ids),
                               "train_snippet": snippet(text, ts, ts + len(ent)),
                               "question_snippet": snippet(ctx_text, qs, qs + len(ent)),
                               "train_ids": t_ids, "question_ids": q_ids,
                               "train_tokens": pieces(tok, t_ids), "question_tokens": pieces(tok, q_ids)})
        else:
            q2.append(row)
    if (len(q1), len(q2)) != (2 * len(b1), 2 * len(b2)):
        raise SystemExit("STOP: %d batch-1 and %d batch-2 questions" % (len(q1), len(q2)))
    seqs_p = [u["context"] for u in units if u["q"]["fact_id"] in in1 | in2]
    seqs_s = [u["inputs"][u["answer_index"]][0] for u in units if u["q"]["fact_id"] in in1 | in2]
    lk = {PRIMARY: lookup_count(G2, d, seqs_p, ev.endoftext_id), SECONDARY: lookup_count(G2, d, seqs_s,
                                                                                        ev.endoftext_id)}
    lookup_check = {"python_hits": py_hits, "grow2_lookup_hits": lk, "equal": py_hits == lk}
    print("hits (position, n) over the batch-1 and batch-2 questions: this script %s; grow2.lookup %s: %s" % (
        py_hits, lk, "EQUAL" if lookup_check["equal"] else "DIFFERENT"), flush=True)
    if not lookup_check["equal"]:
        raise SystemExit("STOP: the hit counts differ from grow2.lookup's")
    f2 = []
    for f in b2:
        qs_ = [r for r in q2 if r["fact_id"] == f]
        row = {"fact_id": f, **{c: fact_score[c][f] for c in list(CONFIGS) + ["N"]}}
        for name in (PRIMARY, SECONDARY):
            row["%s_keys_max" % name] = max(r["%s_keys" % name] for r in qs_)
        for c in list(CONFIGS) + ["N"]:
            if Fraction(row[c]) != Fraction(sum(1 for r in qs_ if r[c]), len(qs_)):
                raise SystemExit("STOP: %s: the fact score of %s is not the mean of its questions" % (c, f))
        f2.append(row)
    for c in CONFIGS:
        for acq, qs_, n in (("acq1", q1, len(b1)), ("acq2", q2, len(b2))):
            if acc_of(qs_, c) != Fraction(steps[c][acq]):
                raise SystemExit("STOP: %s: the mean of correct (%s) is not %s %s" % (c, acc_of(qs_, c), acq,
                                                                                    steps[c][acq]))
    if (acc_of(q1, "N"), acc_of(q2, "N")) != (Fraction(steps["N"]["acq1"]), Fraction(steps["N"]["acq2"])):
        raise SystemExit("STOP: N's per-question rows do not give its Acq1 / Acq2")

    templates = sorted({r["template_id"] for r in q1})
    return {"what": "SB15: cause analysis of SB12 (CPU, tokenizer only)",
            "run": {"started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)), "host": os.uname().nodename,
                    "environment": "Claude Code 远程云容器（Linux），仅 CPU；只加载分词器，不加载模型权重",
                    "python": sys.version.split()[0], "libraries": versions(),
                    "sb12_result_sha256": hashlib.sha256(SB12_RESULT.read_bytes()).hexdigest(),
                    "sb12_code_commit": sb12["code_commit"], "sb12_started_utc": sb12["started_utc"],
                    "n_record": N_RECORD_REL, "data_checked": st["prep"]["step1"],
                    "input_sha256": st["prep"]["input_sha256"],
                    "test_guard_refused": list(GR.SD._GUARD["refused"])},
            "choices": list(CHOICES),
            "checks": {"dictionary": dict_check, "qa_sequences": seq_check, "lookup": lookup_check,
                       "scores": steps},
            "templates": {t: {"relation": tpl[t]["relation"], "kind": tpl[t]["kind"], "text": tpl[t]["text"]}
                          for t in templates},
            "train_templates": {t["relation"]: t["text"] for t in st["fz"].v1b.templates if t["kind"] == "TRAIN"},
            "own_keys_per_fact": {"total": dist(own_total.values()), "trainable": dist(own_trainable.values())},
            "batch1_questions": q1, "batch2_questions": q2, "batch2_facts": f2, "entity_tokens": token_rows}


def versions():
    import tokenizers
    import torch
    import transformers
    return {"torch": torch.__version__, "transformers": transformers.__version__,
            "tokenizers": tokenizers.__version__}


def token_table(token_rows):
    """Item 3: per template the counts of the three categories and up to 3 examples of each."""
    out = {}
    for t in sorted({r["template_id"] for r in token_rows}):
        sel = [r for r in token_rows if r["template_id"] == t]
        out[t] = {"n": len(sel), "counts": {c: sum(1 for r in sel if r["category"] == c) for c in CATEGORIES},
                  "examples": {c: [r for r in sel if r["category"] == c][:EXAMPLES] for c in CATEGORIES}}
    return out


# ------------------------------------------------------------------------------------------------ outputs

def plain(o):
    if isinstance(o, Fraction):
        return {"fraction": "%d/%d" % (o.numerator, o.denominator), "value": float(o)}
    if isinstance(o, dict):
        return {str(k): plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [plain(v) for v in o]
    return o


def unplain(o):
    if isinstance(o, dict):
        if set(o) == {"fraction", "value"}:
            return Fraction(o["fraction"])
        return {k: unplain(v) for k, v in o.items()}
    if isinstance(o, list):
        return [unplain(v) for v in o]
    return o


def fx(x, digits=4):
    return "—" if x is None else "%.*f" % (digits, float(x))


def sc_cell(c):
    return "—" if c["acc"] is None else "%d（%s）" % (c["correct"], fx(c["acc"]))


def conclusion_sentence(i5):
    p0 = "p0 = %d / %d = %s" % (i5["p0_questions"][0], i5["p0_questions"][1], fx(i5["p0"]))
    a = "；".join("a_hit（%s）= %s" % (c, fx(i5["a_hit"][c])) for c in CONFIGS)
    v = "；".join("%s 判读「%s」" % (c, i5["verdicts"][c]) for c in CONFIGS)
    return "结论：%s。%s；%s（本事实键 ≥ %d 的题 %d 道）。%s%s。" % (
        i5["conclusion"], p0, a, HIT_MIN, i5["a_hit_questions"], v,
        "" if i5["consistent"] else "；两个配置判读不一致，按规则结论句写「两者都有」")


def bucket_lines(tb, unit="题数"):
    L = ["| 本事实键个数 | %s | H1 答对（准确率） | H3 答对（准确率） | N 答对（准确率） |" % unit, "|---|---|---|---|---|"]
    for r in tb:
        L.append("| %s | %d | %s | %s | %s |" % (r["bucket"], r["n"], sc_cell(r["H1"]), sc_cell(r["H3"]),
                                                 sc_cell(r["N"])))
    return L


def group_lines(tb, head, text=None):
    L = ["| %s | 题数 | 平均本事实键个数 | H1 准确率 | H3 准确率 | N 准确率 |" % head, "|---|---|---|---|---|---|"]
    for r in tb:
        name = r["group"] if not text else "%s：`%s`" % (r["group"], text[r["group"]]["text"])
        L.append("| %s | %d | %s | %s | %s | %s |" % (name, r["n"], fx(r["mean_keys"], 2), fx(r["H1"]["acc"]),
                                                      fx(r["H3"]["acc"]), fx(r["N"]["acc"])))
    return L


def dist_txt(d):
    return "最小 %s / 中位 %s / 平均 %s / 最大 %s" % (fx(d["min"], 2) if isinstance(d["min"], Fraction) else d["min"],
                                              fx(d["median"], 2) if isinstance(d["median"], Fraction) else
                                              d["median"], fx(d["mean"], 2),
                                              fx(d["max"], 2) if isinstance(d["max"], Fraction) else d["max"])


def summary_md(res, an, tt):
    p, s = an[PRIMARY], an[SECONDARY]
    ck = res["checks"]
    L = ["%s · SB15：SB12 的原因分析（纯 CPU，只用分词器与字典）" % LABEL, "",
         conclusion_sentence(p["item5"]) + "（主口径：chat(q) + \"The answer is\"；规则写死在 sb15_analysis.py 的 "
         "verdict / conclusion：p0 ≥ 0.15 或 a_hit ≥ 0.85 →「寻址问题为主」；p0 < 0.05 且 a_hit < 0.80 →「学习问题为主」；"
         "其余「两者都有」；H1 与 H3 不一致时写「两者都有」。）副口径（正确候选的整条序列）下：" +
         conclusion_sentence(s["item5"]), "",
         "依据：metrix/sandbox/sb15/OWNER_MESSAGE.md。数据：sb12_result.json（SB12，A100，提交 %s）与 %s（N，DEV）。"
         "只用 TRAIN 与 DEV，不生成、不打开任何 TEST 文件；不加载模型权重，不做模型推理。" % (
             res["run"]["sb12_code_commit"][:8], res["run"]["n_record"]), "",
         "- 运行：%s；主机 %s；%s；Python %s；%s" % (res["run"]["started_utc"], res["run"]["host"],
                                              res["run"]["environment"], res["run"]["python"],
                                              ", ".join("%s %s" % kv for kv in res["run"]["libraries"].items())),
         "- 字典哈希核对：重建的阶段 1 字典 sha256 `%s`；sb12_result.json 记录 `%s`：%s（键数 %d = 二元 %d + 三元 %d；"
         "字典记录整体与 SB12 的相等：%s）" % (
             ck["dictionary"]["rebuilt_sha256"], ck["dictionary"]["sb12_result_sha256"],
             "相等" if ck["dictionary"]["equal"] else "不等", ck["dictionary"]["keys"]["all"],
             ck["dictionary"]["keys"]["bigrams"], ck["dictionary"]["keys"]["trigrams"],
             ck["dictionary"]["record_equal_to_sb12"]),
         "- QA 输入序列：用评测路径的构造函数 `metrix_e2b.evaluate.qa_input`；全部 %d 条序列（%d 个 token）与 "
         "`evaluate.part_sequences`（evaluate_model 的 QA 部分实际分批的序列）逐 token 相同：%s" % (
             ck["qa_sequences"]["sequences"], ck["qa_sequences"]["tokens"], ck["qa_sequences"]["equal"]),
         "- 命中计数与模型用的寻址函数 `grow2.lookup` 的命中数相同：%s（%s）" % (ck["lookup"]["equal"],
                                                               ck["lookup"]["grow2_lookup_hits"]),
         "- 得分核对：H1 终点（第 %s 步）Acq1 %s、Acq2 %s；H3 终点（第 %s 步）Acq1 %s、Acq2 %s；N Acq1 %s、Acq2 %s；"
         "逐题 correct 的平均与这些值相等。" % (
             ck["scores"]["H1"]["evaluation_step"], fx(Fraction(ck["scores"]["H1"]["acq1"])),
             fx(Fraction(ck["scores"]["H1"]["acq2"])), ck["scores"]["H3"]["evaluation_step"],
             fx(Fraction(ck["scores"]["H3"]["acq1"])), fx(Fraction(ck["scores"]["H3"]["acq2"])),
             fx(Fraction(ck["scores"]["N"]["acq1"])), fx(Fraction(ck["scores"]["N"]["acq2"]))),
         "- TEST 守卫拒绝的路径：%s（strace 核对见 results/command_output/）" % (res["run"]["test_guard_refused"] or "无"),
         "", "## 1. 触发分析（批 1 的 240 道 DEV 题）", "",
         "每条事实的训练句中的本事实键总数：%s（去掉以句末 <|endoftext|> 结尾的键：%s）。" % (
             dist_txt(res["own_keys_per_fact"]["total"]), dist_txt(res["own_keys_per_fact"]["trainable"])), "",
         "| 口径 | 命中的字典键个数 | 本事实键个数 | 他事实键个数 | 本事实键 / 该事实训练句的本事实键总数 |", "|---|---|---|---|---|"]
    for name, a in (("主：chat(q) + \"The answer is\"", p), ("副：正确候选的整条序列", s)):
        L.append("| %s | %s | %s | %s | %s |" % (name, dist_txt(a["keys_distribution"]),
                                                 dist_txt(a["own_distribution"]), dist_txt(a["other_distribution"]),
                                                 dist_txt(a["ratio_distribution"])))
    L += ["", "逐题的数（含命中的本事实键的 token id）见 sb15_result.json 的 batch1_questions。", "",
          "## 2. 与得分连接（逐题；H1、H3 为终点完整评测，N 为 E2B 的 DEV 记录）", "",
          "sb12_result.json 有逐题得分，以下都按题（240 题）。全体：H1 %s，H3 %s，N %s。" % (
              fx(an["batch1_all"]["H1"]), fx(an["batch1_all"]["H3"]), fx(an["batch1_all"]["N"])), "",
          "按本事实键个数分桶（主口径：chat(q) + \"The answer is\"）：", ""] + bucket_lines(p["buckets"])
    L += ["", "同上，副口径（正确候选的整条序列）：", ""] + bucket_lines(s["buckets"])
    L += ["", "按 relation（主口径）：", ""] + group_lines(p["by_relation"], "relation")
    L += ["", "按 DEV 模板（主口径）：", ""] + group_lines(p["by_template"], "DEV 模板", res["templates"])
    L += ["", "按 stratum（主口径；消息未要求，附列）：", ""] + group_lines(p["by_stratum"], "stratum")
    L += ["", "TRAIN 模板：" + "；".join("%s：`%s`" % kv for kv in sorted(res["train_templates"].items())), "",
          "## 3. 实体名在训练句与在问题中的 token 序列", "",
          "| DEV 模板 | 题数 | 相同 | 仅首 token 不同 | 其他 |", "|---|---|---|---|---|"]
    for t, v in tt.items():
        L.append("| %s：`%s` | %d | %d | %d | %d |" % (t, res["templates"][t]["text"], v["n"], v["counts"][SAME],
                                                      v["counts"][FIRST], v["counts"][OTHER]))
    L += ["", "例子（每个模板每类至多 3 个；没有该类的不列）：", ""]
    for t, v in tt.items():
        for c in CATEGORIES:
            for r in v["examples"][c]:
                L.append("- %s · %s · %s：训练句 `…%s…` → %s；问题 `…%s…` → %s" % (
                    t, c, r["fact_id"], r["train_snippet"], json.dumps(r["train_tokens"], ensure_ascii=False),
                    r["question_snippet"].replace("\n", "\\n"), json.dumps(r["question_tokens"], ensure_ascii=False)))
    L += ["", "## 4. 批 2 的下降（批 2 在阶段 1 没有学；240 道 DEV 题，阶段 1 的字典）", "",
          "全体：H1 %s，H3 %s，N %s。" % tuple(fx(p["batch2"]["all_questions"][k]) for k in ("H1", "H3", "N")), ""]
    for name, a in (("主口径：chat(q) + \"The answer is\"", p), ("副口径：正确候选的整条序列", s)):
        L += ["%s（命中的阶段 1 字典键个数：%s）。按题：" % (name, dist_txt(a["batch2"]["keys_distribution"])), "",
              "| 命中的阶段 1 字典键 | 题数 | H1 准确率 | H3 准确率 | N 准确率 |", "|---|---|---|---|---|"]
        for r in a["batch2"]["questions"]:
            L.append("| %s 个 | %d | %s | %s | %s |" % (r["group"], r["n"], fx(r["H1"]["acc"]), fx(r["H3"]["acc"]),
                                                       fx(r["N"]["acc"])))
        L += ["", "按事实（两题中任一题命中 ≥ 1 个键即归入「≥ 1 个」；得分为各记录的逐事实 Score 的平均）：", "",
              "| 命中的阶段 1 字典键 | 事实数 | H1 的 Acq2 | H3 的 Acq2 | N 的对应准确率 |", "|---|---|---|---|---|"]
        for r in a["batch2"]["facts"]:
            L.append("| %s 个 | %d | %s | %s | %s |" % (r["group"], r["n"], fx(r["H1"]), fx(r["H3"]), fx(r["N"])))
        L.append("")
    L += ["## 定义含糊之处与所做的选择", ""] + ["%d. %s" % (i + 1, c) for i, c in enumerate(res["choices"])]
    return "\n".join(L) + "\n"


def write_atomic(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def result_text(res, an, tt):
    body = dict(res)
    body["analysis"] = an
    body["entity_token_table"] = tt
    head = {"label": LABEL, "conclusion": an[PRIMARY]["item5"]["conclusion"]}
    head.update(body)
    text = json.dumps(plain(head), ensure_ascii=False, indent=1) + "\n"
    if not text.startswith('{\n "label": "%s"' % LABEL):
        raise SystemExit("STOP: the label is not the first key")
    return text


def derived(res):
    return analyze(res["batch1_questions"], res["batch2_questions"], res["batch2_facts"]), \
        token_table(res["entity_tokens"])


def recompute(path):
    text = Path(path).read_text(encoding="utf-8")
    stored = unplain(json.loads(text))
    res = {k: v for k, v in stored.items() if k not in ("label", "conclusion", "analysis", "entity_token_table")}
    an, tt = derived(res)
    same = plain(an) == plain(stored["analysis"]) and plain(tt) == plain(stored["entity_token_table"]) and \
        stored["conclusion"] == an[PRIMARY]["item5"]["conclusion"]
    md = Path(path).with_name(SUMMARY_MD)
    same_md = md.read_text(encoding="utf-8") == summary_md(res, an, tt) if md.exists() else None
    print("first line of the summary: %s" % (md.read_text(encoding="utf-8").split("\n", 1)[0] if md.exists() else
                                             "(no summary)"))
    print(conclusion_sentence(an[PRIMARY]["item5"]))
    print("analysis recomputed from %s: %s" % (path, "equal to the stored one" if same else "DIFFERENT"))
    print("summary regenerated: %s" % ("equal to the stored one" if same_md else "DIFFERENT" if same_md is False
                                       else "not checked"))
    ok = same and same_md is not False
    print("RESULT: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    print(LABEL, flush=True)
    ap = argparse.ArgumentParser(prog="sb15_analysis.py")
    ap.add_argument("--inputs")
    ap.add_argument("--work")
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--recompute")
    a = ap.parse_args(argv)
    if a.recompute:
        return recompute(a.recompute)
    if not a.inputs or not a.work:
        ap.error("--inputs and --work are needed")
    work = Path(a.work).resolve()
    if HERE.parents[2] in work.parents or work == HERE.parents[2]:
        raise SystemExit("REFUSED: --work %s is inside the repository" % work)
    work.mkdir(parents=True, exist_ok=True)
    res = compute(Path(a.inputs).resolve(), work)
    an, tt = derived(res)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    write_atomic(out / RESULT_JSON, result_text(res, an, tt))
    write_atomic(out / SUMMARY_MD, summary_md(res, an, tt))
    i5 = an[PRIMARY]["item5"]
    print(conclusion_sentence(i5))
    print("secondary (the whole input of the correct candidate): " + conclusion_sentence(an[SECONDARY]["item5"]))
    print("TEST guard refused: %s" % (res["run"]["test_guard_refused"] or "nothing"))
    print("written %s and %s" % (out / RESULT_JSON, out / SUMMARY_MD))
    if i5["conclusion"] == UNDEFINED:
        print("RESULT: STOP (item 5 cannot be read by its definition)")
        return 2
    print("RESULT: DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
