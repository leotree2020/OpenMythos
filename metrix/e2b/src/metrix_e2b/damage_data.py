"""Damage evaluation sets of METRIX E1-V1: D1 (general-text windows) and D2 (MMLU items).

Protocol v1 sections 7.1 (D1, D2 prompt and letters), 7.2 (sets and splits), 3 (exclusion rules: L8, L6, and for TEST
the units equal to a DEV unit), 0 ("读取 TEST 数据"); DAMAGE_MANIFEST.json d1, d2. Every number and rule is read from
the frozen DAMAGE_MANIFEST.json; where the manifest states a rule as a sentence, the sentence is matched in full and
its numbers taken from it (a different sentence stops the run, IMPLEMENTATION_FAIL).

DEV (section 10 step 1, called by data.generate):
  general_dev.jsonl  per domain (manifest order) every row of eval_sets.jsonl with split 'dev', file order; window =
                     the first 256 ids of the protocol tokenizer for the parcae-decoded text (special tokens skipped);
                     text = decode of those ids; windows triggering L8, then L6, are excluded.
                     Rows {"domain", "doc_id", "ids", "text"}.
  d2_dev.jsonl       the D2 DEV source rows in the order rng_rule(DATA_SEED, <purpose>).shuffle(list(range(n))); items
                     without exactly 4 options or with an answer outside 0-3, then L8 hits, then L6 hits are excluded;
                     the first 800 are kept. Rows {"item", "source_row", "subject", "prompt", "answer"}.
TEST (section 10 step 10 only): build_d1_test, build_d2_test; both call leakage.verify_authorization first, which
refuses unless the TEST authorization of testgate.py holds (no PENDING interpretation; the pushed records and the
approval of test_generation). Before step 10 the TEST sources are only hashed as whole files (data.check_inputs), the
eval_sets.jsonl rows matched on the row-prefix bytes and counted (count_rows), and the D2 TEST parquet's row count read
from the file footer (parquet_rows). No test row is decoded or parsed before step 10.

The D2 letters ' A' .. ' D' must each be one token of the protocol tokenizer with the ids the manifest states
(Implementation Task Order section 12: otherwise HALTED); check_letter_tokens.

New module (the Pilot's general DEV windows, metrix/e1-pilot/src/metrix_e1/data.py build_general_dev, are its D1 part;
PROVENANCE.md).
"""
import collections
import json
import re
from dataclasses import dataclass

from . import frozen as FZ
from . import leakage as LK
from . import names as NM
from .errors import Halted, ImplementationFail, ProtocolStop, ST12Error

# Protocol section 0: the row-prefix byte regex of eval_sets.jsonl (domain and split fields); tests check that the
# frozen protocol text states exactly this pattern.
ROW_PREFIX = rb'^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", '
_ROW_PREFIX = re.compile(ROW_PREFIX)


class ST10Error(ProtocolStop):
    """Protocol section 13, ST10 (Pilot ST10, extended): a TEST part of L6 / L8 over its limit or the Executor and
    data-auditor counts differ, or a TEST set of section 7.2 has too few units -> stop, no TEST evaluation; BLOCKED."""

    def __init__(self, message):
        super().__init__("ST10", "BLOCKED", message)


@dataclass(frozen=True)
class DamageParams:
    data_seed: int
    l6_n: int
    d1_source: str               # repository path of eval_sets.jsonl
    d1_domains: tuple
    d1_max_tokens: int
    d1_dev_split: str
    d1_dev_per_domain: int
    d1_test_split: str
    d1_test_skip: int
    d1_test_per_domain: int
    parcae: tuple                # (repo, revision) of the decoding tokenizer
    d2_name: str                 # the Owner-selected dataset (C2)
    d2_repo: str
    d2_revision: str
    d2_dev_file: str
    d2_test_file: str
    d2_dev_rows: int
    d2_test_rows: int
    d2_dev_purpose: str
    d2_test_purpose: str
    d2_dev_items: int
    d2_test_items: int
    d2_instruction: str
    d2_letters: tuple
    d2_letter_ids: tuple


def damage_params(fz):
    dm = fz.damage_manifest
    d1, d2 = dm["d1"], dm["d2"]
    n_tok = NM.match(r"each window has at most (\d+) tokens of the protocol tokenizer \(the first (\d+)\); a window with "
                     r"fewer tokens is used at its full length; the ids fed to the model are these truncated ids "
                     r"themselves, not decoded and re-encoded; n_w \(protocol section 5\) is their number",
                     d1["window_rule"], "d1.window_rule").groups()
    dev = NM.match(r"per domain all (\d+) rows with split == '(\w+)', file order; exclude units triggering L8, then L6",
                   d1["dev"]["rule"], "d1.dev.rule").groups()
    test = NM.match(r"per domain the rows with split == '(\w+)' in file order, skipping the first (\d+) test rows of the "
                    r"domain \(the E1-PILOT TEST windows\); exclude units triggering L8, then L6, then windows whose ids "
                    r"equal those of a DEV window; take the first (\d+) per domain; fewer than (\d+) -> ST10",
                    d1["test"]["rule"], "d1.test.rule").groups()
    if (n_tok[0] != n_tok[1] or int(dev[0]) != d1["dev"]["per_domain"] or test[2] != test[3]
            or int(test[2]) != d1["test"]["per_domain"]):
        raise ImplementationFail("d1 rule numbers disagree with each other or with the manifest counts")
    parcae = NM.match(r"([\w.-]+/[\w.-]+)@([0-9a-f]{40}), special tokens skipped", d1["decode_with"],
                      "d1.decode_with").groups()
    name, ds = fz.d2_dataset
    if name != "mmlu":
        raise Halted("D2 dataset %r: the implementation reads the MMLU fields only (Owner choice C2 is mmlu)" % name)
    NM.match(r"question, subject, choices \(list of 4\), answer \(0-3\)", ds["fields"], "d2.datasets.mmlu.fields")
    orders = []
    for key, src in (("dev_order", ds["dev_source"]), ("test_order", ds["test_source"])):
        purpose, n = NM.match(r"rng_rule\(DATA_SEED, '([^']+)'\)\.shuffle\(list\(range\((\d+)\)\)\)", ds[key],
                              "d2.datasets.mmlu.%s" % key).groups()
        if int(n) != src["rows"]:
            raise ImplementationFail("d2 %s shuffles %s rows, the source has %d" % (key, n, src["rows"]))
        orders.append(purpose)
    dev_n = int(NM.match(r"in dev_order, exclude: not exactly 4 options or answer outside A-D; L8 hit \(a V1 string as a "
                         r"whole word\); L6 hit \(shares a word 13-gram with anchor_text\); take the first (\d+)",
                         d2["dev"]["rule"], "d2.dev.rule").group(1))
    test_n = int(NM.match(r"in test_order, exclude the same and items whose prompt equals a DEV prompt; take the first "
                          r"(\d+); fewer -> ST10", d2["test"]["rule"], "d2.test.rule").group(1))
    if (dev_n, test_n) != (d2["dev"]["items"], d2["test"]["items"]):
        raise ImplementationFail("d2 rule counts disagree with the manifest counts")
    instruction = NM.match(r"I \+ '\\n\\n' \+ question\.strip\(\) \+ '\\n' \+ 'A\. ' \+ c0 \+ '\\n' \+ 'B\. ' \+ c1 \+ "
                           r"'\\n' \+ 'C\. ' \+ c2 \+ '\\n' \+ 'D\. ' \+ c3; I = '([^']+)'; ci = str\(option i\)\.strip\(\), "
                           r"dataset order", d2["prompt"], "d2.prompt").group(1)
    letters = tuple(d2["letter_token_ids"])
    ids = tuple(d2["letter_token_ids"][x] for x in letters)
    stated = NM.match(r".*; ' A', ' B', ' C', ' D' are single tokens (\d+), (\d+), (\d+), (\d+); .*", d2["scoring"],
                      "d2.scoring").groups()
    if letters != ("A", "B", "C", "D") or tuple(int(x) for x in stated) != ids:
        raise ImplementationFail("d2.letter_token_ids %r disagrees with the prompt letters or d2.scoring" % d2["letter_token_ids"])
    l6 = NM.match(r"word (\d+)-grams shared between .*", fz.split_manifest["leakage_checks"]["L6_anchor_ngram"]["rule"],
                  "L6 rule").group(1)
    return DamageParams(
        data_seed=fz.seeds["DATA_SEED"], l6_n=int(l6), d1_source=d1["source_file"], d1_domains=tuple(d1["domains"]),
        d1_max_tokens=int(n_tok[0]), d1_dev_split=dev[1], d1_dev_per_domain=int(dev[0]), d1_test_split=test[0],
        d1_test_skip=int(test[1]), d1_test_per_domain=int(test[2]), parcae=parcae, d2_name=name, d2_repo=ds["repo"],
        d2_revision=ds["revision"], d2_dev_file=ds["dev_source"]["file"], d2_test_file=ds["test_source"]["file"],
        d2_dev_rows=ds["dev_source"]["rows"], d2_test_rows=ds["test_source"]["rows"], d2_dev_purpose=orders[0],
        d2_test_purpose=orders[1], d2_dev_items=dev_n, d2_test_items=test_n, d2_instruction=instruction,
        d2_letters=letters, d2_letter_ids=ids)


def check_letter_tokens(dp, tok):
    """Protocol 0 and 7.1: ' A', ' B', ' C', ' D' are each one token, with the ids the manifest states. Otherwise
    HALTED (Implementation Task Order section 12). Returns {letter: id}."""
    got = {x: tok.encode(" " + x, add_special_tokens=False) for x in dp.d2_letters}
    if [got[x] for x in dp.d2_letters] != [[i] for i in dp.d2_letter_ids]:
        raise Halted("D2 letters are not the single tokens %r of the protocol: %r" % (dp.d2_letter_ids, got))
    return {x: got[x][0] for x in dp.d2_letters}


# ------------------------------------------------------------------------------------------------------------ D1

def count_rows(path):
    """Counts of eval_sets.jsonl rows by (domain, split), read from the row-prefix bytes only (protocol 0: matching
    the domain and split fields and counting is not reading TEST). Every row must start with the prefix."""
    counts = collections.Counter()
    with open(path, "rb") as fh:
        for lineno, line in enumerate(fh, 1):
            m = _ROW_PREFIX.match(line)
            if m is None:
                raise ImplementationFail("eval_sets.jsonl line %d does not start with the domain and split fields" % lineno)
            counts[(m.group(1).decode("ascii", "replace"), m.group(2).decode("ascii", "replace"))] += 1
    return counts


def _rows_of_split(path, split, per_domain_skip=0):
    """Rows of eval_sets.jsonl whose split field (row prefix) is `split`, decoded and parsed, by domain in file order;
    the first `per_domain_skip` such rows of each domain are skipped without being decoded. No row of another split is
    decoded."""
    want = split.encode("ascii")
    seen = collections.Counter()
    out = collections.defaultdict(list)
    with open(path, "rb") as fh:
        for lineno, line in enumerate(fh, 1):
            m = _ROW_PREFIX.match(line)
            if m is None:
                raise ImplementationFail("eval_sets.jsonl line %d does not start with the domain and split fields" % lineno)
            if m.group(2) != want:
                continue
            dom = m.group(1).decode("ascii", "replace")
            seen[dom] += 1
            if seen[dom] <= per_domain_skip:
                continue
            r = json.loads(line.decode("utf-8"))
            if (r["domain"], r["split"]) != (dom, split):
                raise ImplementationFail("eval_sets.jsonl line %d: parsed domain / split differ from the row prefix" % lineno)
            out[dom].append(r)
    return out


def _window(dp, tok, ptok, domain, row):
    ids = tok.encode(ptok.decode(row["tokens"], skip_special_tokens=True), add_special_tokens=False)[:dp.d1_max_tokens]
    return {"domain": domain, "doc_id": row["doc_id"], "ids": ids, "text": tok.decode(ids)}


class _Exclusion:
    """The exclusion rules of protocol 3 / 7.2: L8 (a V1 string as a whole word), L6 (a word 13-gram shared with the
    anchor texts); the matchers are those of leakage.py."""

    def __init__(self, dp, anchor_rows, v1_strings):
        self.matcher = LK.V1StringMatcher(v1_strings)
        self.anchor = LK.ngram_set([r["text"].split() for r in anchor_rows], dp.l6_n)
        self.n = dp.l6_n

    def reason(self, text):
        if self.matcher.hits(text):
            return "L8"
        if LK.shares_ngram(self.anchor, text, self.n):
            return "L6"
        return None


def build_d1_dev(dp, tok, ptok, eval_sets_path, anchor_rows, v1_strings):
    """general_dev.jsonl (protocol 7.2 D1 DEV). Returns (rows, info)."""
    rows = _rows_of_split(eval_sets_path, dp.d1_dev_split)
    if sorted(rows) != sorted(dp.d1_domains) or any(len(rows[d]) != dp.d1_dev_per_domain for d in dp.d1_domains):
        raise ImplementationFail("D1 DEV: rows with split %r per domain %s, the rule says all %d" % (
            dp.d1_dev_split, {d: len(v) for d, v in rows.items()}, dp.d1_dev_per_domain))
    ex = _Exclusion(dp, anchor_rows, v1_strings)
    out, excluded = [], collections.Counter()
    for d in dp.d1_domains:
        for r in rows[d]:
            w = _window(dp, tok, ptok, d, r)
            why = ex.reason(w["text"])
            if why:
                excluded["%s:%s" % (d, why)] += 1
            else:
                out.append(w)
    info = {"parsed_rows": sum(len(v) for v in rows.values()), "kept": dict(collections.Counter(w["domain"] for w in out)),
            "excluded": dict(sorted(excluded.items()))}
    return out, info


def build_d1_test(fz, dp, tok, ptok, eval_sets_path, dev_windows, anchor_rows, v1_strings, authorization):
    """general_test.jsonl (protocol 7.2 D1 TEST; section 10 step 10 only). Per domain the test rows in file order
    after the first d1_test_skip; excluded: L8, L6, ids equal to those of a DEV window; the first d1_test_per_domain
    per domain are kept; fewer -> ST10. Returns (rows, info)."""
    LK.verify_authorization(authorization, fz)
    rows = _rows_of_split(eval_sets_path, dp.d1_test_split, per_domain_skip=dp.d1_test_skip)
    ex = _Exclusion(dp, anchor_rows, v1_strings)
    dev_ids = {tuple(w["ids"]) for w in dev_windows}
    out, excluded = [], collections.Counter()
    for d in dp.d1_domains:
        kept = []
        for r in rows.get(d, []):
            if len(kept) == dp.d1_test_per_domain:
                break
            w = _window(dp, tok, ptok, d, r)
            why = ex.reason(w["text"]) or ("DEV" if tuple(w["ids"]) in dev_ids else None)
            if why:
                excluded["%s:%s" % (d, why)] += 1
            else:
                kept.append(w)
        if len(kept) < dp.d1_test_per_domain:
            raise ST10Error("D1 TEST: domain %s has %d windows, the protocol needs %d" % (d, len(kept), dp.d1_test_per_domain))
        out.extend(kept)
    return out, {"kept": dict(collections.Counter(w["domain"] for w in out)), "excluded": dict(sorted(excluded.items()))}


# ------------------------------------------------------------------------------------------------------------ D2

def d2_prompt(dp, question, choices):
    """Protocol 7.1: I + "\\n\\n" + question.strip() + "\\n" + "A. " + c0 + "\\n" + ... + "D. " + c3,
    ci = str(option i).strip(), options in dataset order."""
    return dp.d2_instruction + "\n\n" + question.strip() + "\n" + "\n".join(
        "%s. %s" % (x, str(c).strip()) for x, c in zip(dp.d2_letters, choices))


def parquet_rows(path):
    """Number of rows of a parquet file, read from the file footer only (protocol 0: the D2 TEST source may only be
    hashed as a whole file and its footer row count read before section 10 step 10)."""
    import pyarrow.parquet as pq
    return pq.ParquetFile(str(path)).metadata.num_rows


def _read_items(path, n_rows):
    import pyarrow.parquet as pq
    rows = pq.read_table(str(path), columns=["question", "subject", "choices", "answer"]).to_pylist()
    if len(rows) != n_rows:
        raise ST12Error("D2 source %s has %d rows, the manifest says %d" % (path, len(rows), n_rows))
    return rows


def _select_d2(dp, rows, purpose, want, ex, dev_prompts=None):
    order = list(range(len(rows)))
    FZ.rng_rule(dp.data_seed, purpose).shuffle(order)
    out, excluded, visited = [], collections.Counter(), 0
    for i in order:
        if len(out) == want:
            break
        visited += 1
        r = rows[i]
        a = r["answer"]
        if not isinstance(r["choices"], list) or len(r["choices"]) != len(dp.d2_letters) or type(a) is not int \
                or not 0 <= a < len(dp.d2_letters):
            excluded["not_4_choices_or_answer"] += 1
            continue
        p = d2_prompt(dp, r["question"], r["choices"])
        why = ex.reason(p) or ("DEV" if dev_prompts is not None and p in dev_prompts else None)
        if why:
            excluded[why] += 1
            continue
        out.append({"item": len(out), "source_row": i, "subject": r["subject"], "prompt": p, "answer": dp.d2_letters[a]})
    return out, {"items": len(out), "rows_visited": visited, "excluded": dict(sorted(excluded.items()))}


def build_d2_dev(dp, dev_parquet, anchor_rows, v1_strings):
    """d2_dev.jsonl (protocol 7.2 D2 DEV). Returns (rows, info)."""
    rows = _read_items(dev_parquet, dp.d2_dev_rows)
    out, info = _select_d2(dp, rows, dp.d2_dev_purpose, dp.d2_dev_items, _Exclusion(dp, anchor_rows, v1_strings))
    if len(out) != dp.d2_dev_items:
        raise ImplementationFail("D2 DEV: %d items, the protocol takes %d" % (len(out), dp.d2_dev_items))
    return out, info


def build_d2_test(fz, dp, test_parquet, dev_items, anchor_rows, v1_strings, authorization):
    """d2_test.jsonl (protocol 7.2 D2 TEST; section 10 step 10 only): as DEV in the TEST order, also excluding items
    whose prompt equals a DEV prompt; fewer than d2_test_items -> ST10. Returns (rows, info)."""
    LK.verify_authorization(authorization, fz)
    rows = _read_items(test_parquet, dp.d2_test_rows)
    out, info = _select_d2(dp, rows, dp.d2_test_purpose, dp.d2_test_items, _Exclusion(dp, anchor_rows, v1_strings),
                           dev_prompts={x["prompt"] for x in dev_items})
    if len(out) < dp.d2_test_items:
        raise ST10Error("D2 TEST: %d items, the protocol needs %d" % (len(out), dp.d2_test_items))
    return out, info
