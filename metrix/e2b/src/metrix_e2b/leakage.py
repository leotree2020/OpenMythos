"""Leakage checks L1-L8 of METRIX E2 (E2 protocol 3; SPLIT_MANIFEST.json leakage_checks).

E2 protocol 3: the v1 definitions and limits (v1b section 3 unchanged) with these changes, every one read from the
frozen E2 SPLIT_MANIFEST.json (a different sentence stops the run, IMPLEMENTATION_FAIL):
  L1, L2  unchanged (the 32 frozen v1b templates; L2 word 4-gram Jaccard)
  L3a     occurrences (case-insensitive substring) of the 160 E2 unread entity and answer strings in train_F and
          anchor_text (no train_S, train_Y)
  L3b, L4, L5  unchanged, on the E2 data; the L4 corpora are train_F and anchor_text
  L6      word 13-grams shared with anchor_text, on the E2 general_dev, d2_dev (DEV) and general_test (the kept
          windows), d2_test (TEST)
  L7      v1 2.7 (a) + (b) + (c) against the Pilot facts and against the V1 facts; L7 = the sum of the six
  L8      the 640 E2 strings as whole words in the E2 damage sets
DEV part (protocol 12 step 1, ST1): run_dev_part(). TEST part (step 10, ST10): run_test_part(), reachable only with a
TestAuthorization that verify_authorization() accepts; its report holds counts only for everything that concerns TEST
rows. The counting functions are copied unchanged from v1b; the matchers of L6 and L8 (shares_ngram, V1StringMatcher;
the class name is v1b's, E2 passes it the E2 strings) are also the exclusion rules of the damage sets.

  python -m metrix_e2b.leakage --data DIR --out FILE     (the DEV part; RESULT: PASS / FAIL)

Copied from metrix/e1-v1b/src/metrix_e1v1b/leakage.py (commit b76a77d) and rewritten for E2 (SUBMISSION_NOTE.md): the
counting functions, TestAuthorization and verify_authorization unchanged; rules, the data, the DEV and TEST parts and
the command rewritten.
"""
import argparse
import itertools
import json
import re
import sys
from pathlib import Path

from . import frozen as FZ
from . import frozen_e2 as FE
from . import interpretations as INT
from . import names as NM
from ._cli import run_guarded
from .errors import ImplementationFail

CHECKS = ("L1", "L2", "L3a", "L3b", "L4", "L5", "L6", "L7", "L8")
KEYS = {"L1": "L1_template_hash", "L2": "L2_template_ngram", "L3a": "L3a_unread_fact",
        "L3b": "L3b_learned_answer_in_anchor", "L4": "L4_question_text", "L5": "L5_identity", "L6": "L6_anchor_ngram",
        "L7": "L7_prior_disjoint", "L8": "L8_fictional_strings_in_damage_sets"}


def _v1b_numbers(v1b_split_manifest):
    """The n-gram orders of the v1b rules that E2 keeps (L2, L6), from the v1b SPLIT_MANIFEST.json."""
    lc = v1b_split_manifest["leakage_checks"]
    m2 = NM.match(r"Jaccard overlap of word (\d+)-gram sets of normalized templates, every pair from different sets",
                  lc["L2_template_ngram"]["rule"], "v1b L2 rule")
    m6 = NM.match(r"word (\d+)-grams shared between anchor_text and general_dev, general_test \(D1\) and d2_dev, d2_test "
                  r"\(D2, the prompt text p\); word = an element of Python str\.split\(\) \(split on whitespace, "
                  r"case-sensitive\)", lc["L6_anchor_ngram"]["rule"], "v1b L6 rule")
    return int(m2.group(1)), int(m6.group(1))


def rules(fz):
    """Limits, n-gram orders, corpora and the number of E2 strings of the nine checks, from the frozen E2
    SPLIT_MANIFEST.json (the n-gram orders checked against the v1b rules they keep)."""
    lc = fz.split_manifest["leakage_checks"]
    l2_v1b, l6_v1b = _v1b_numbers(fz.v1b.split_manifest)
    rule = {c: lc[k]["rule"] for c, k in KEYS.items()}
    NM.match(r"v1 L1, unchanged \(same 32 templates\)", rule["L1"], "L1 rule")
    l2 = int(NM.match(r"v1 L2, unchanged \(word (\d+)-gram Jaccard\)", rule["L2"], "L2 rule").group(1))
    n_unread, c1, c2 = NM.match(r"occurrences \(case-insensitive substring\) of every E2 unread entity and answer "
                                r"\((\d+) strings\) in (\w+) and (\w+)", rule["L3a"], "L3a rule").groups()
    NM.match(r"v1 L3b on the E2 learned answers", rule["L3b"], "L3b rule")
    corpora = NM.match(r"v1 L4; corpora (\w+) and (\w+)", rule["L4"], "L4 rule").groups()
    NM.match(r"v1 L5 on the E2 facts", rule["L5"], "L5 rule")
    l6 = int(NM.match(r"v1 L6 \(word (\d+)-grams shared between anchor_text and the damage sets, str\.split\(\), "
                      r"case-sensitive\) on the E2 general_dev, general_test, d2_dev, d2_test", rule["L6"],
                      "L6 rule").group(1))
    NM.match(r"v1 2\.7 \(a\) \+ \(b\) \+ \(c\) computed against the Pilot facts and against the V1 facts; L7 = the "
             r"sum of the six", rule["L7"], "L7 rule")
    n8 = int(NM.match(r"v1 L8 with the (\d+) E2 strings, on the E2 damage sets", rule["L8"], "L8 rule").group(1))
    if (l2, l6) != (l2_v1b, l6_v1b) or (c1, c2) != corpora:
        raise ImplementationFail("E2 leakage rules: n-gram orders (%d, %d) vs v1b (%d, %d), corpora %r vs %r" % (
            l2, l6, l2_v1b, l6_v1b, (c1, c2), corpora))
    return {"limits": {c: lc[k]["limit"] for c, k in KEYS.items()}, "l2_n": l2, "l6_n": l6, "l8_strings": n8,
            "l3a_strings": int(n_unread), "corpora": corpora}


# --------------------------------------------------------------------------------------------- counting functions

def l1_template_hash(templates):
    """L1: number of normalized_sha256 values that occur in more than one of the four template sets."""
    sets_of = {}
    for t in templates:
        h = FZ.sha256_hex(FZ.normalize_template(t["text"]).encode("utf-8"))
        sets_of.setdefault(h, set()).add(t["set"])
    shared = sorted(h for h, s in sets_of.items() if len(s) > 1)
    return len(shared), {"shared_hashes": shared}


def word_ngrams(words, n):
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def l2_template_ngram(templates, n):
    """L2: maximum Jaccard overlap of the word n-gram sets of two normalized templates from different sets (a
    template with fewer than n words has no n-gram; its Jaccard with any template is 0, Pilot reading)."""
    best, pair = 0.0, None
    for x, y in itertools.combinations(templates, 2):
        if x["set"] == y["set"]:
            continue
        gx = word_ngrams(FZ.normalize_template(x["text"]).split(), n)
        gy = word_ngrams(FZ.normalize_template(y["text"]).split(), n)
        j = len(gx & gy) / len(gx | gy) if gx and gy else 0.0
        if pair is None or j > best:
            best, pair = j, [x["template_id"], y["template_id"]]
    return best, {"pair": pair}


def substring_hits(strings, corpora, case_insensitive):
    """Occurrences of every string in every corpus (a corpus = list of texts; counts are summed over texts, never
    across text boundaries). Returns (total, {corpus: {string: count}} with non-zero counts only)."""
    total, found = 0, {}
    for name, texts in corpora.items():
        texts = [t.lower() for t in texts] if case_insensitive else list(texts)
        for s in strings:
            key = s.lower() if case_insensitive else s
            k = sum(t.count(key) for t in texts)
            if k:
                found.setdefault(name, {})[s] = k
                total += k
    return total, found


def l5_identity(facts):
    """L5: |learned fact_ids & unread fact_ids| + (number of entity and answer strings - number of distinct ones)."""
    learned = {f["fact_id"] for f in facts if f["exposure"] == "learned"}
    unread = {f["fact_id"] for f in facts if f["exposure"] == "unread"}
    strings = NM.strings_of(facts)
    overlap, dup = len(learned & unread), len(strings) - len(set(strings))
    return overlap + dup, {"fact_id_overlap": overlap, "duplicate_strings": dup, "learned": len(learned),
                           "unread": len(unread), "strings": len(strings)}


def ngram_set(docs, n):
    """The n-grams of a document collection, taken within each document and merged into one set (protocol 3, L6).
    A document is a sequence (words or token ids)."""
    return set().union(*(word_ngrams(list(d), n) for d in docs))


def shared_ngrams(docs_a, docs_b, n):
    """Distinct n-grams shared by two document collections (L6)."""
    return ngram_set(docs_a, n) & ngram_set(docs_b, n)


def shares_ngram(anchor_words, text, n):
    """True if the word n-grams of `text` (str.split()) meet the set `anchor_words` (damage-set exclusion, L6)."""
    return bool(word_ngrams(text.split(), n) & anchor_words)


_ALNUM = re.compile(r"[a-z0-9]")


class V1StringMatcher:
    """L8 (SPLIT_MANIFEST.json L8 rule; protocol 3): does a text contain one of the V1 strings case-insensitively
    with no ASCII letter or digit immediately before or after (or at a text boundary)? The text and the strings are
    lowercased with str.lower() and the neighbours are read from the lowercased text (interpretation V1-I5)."""

    def __init__(self, strings):
        self.strings = list(strings)
        self.lowered = [s.lower() for s in self.strings]

    def hits(self, text):
        """The V1 strings found in `text` (each at most once, in the order of the strings)."""
        low = text.lower()
        out = []
        for s, k in zip(self.strings, self.lowered):
            start = 0
            while True:
                i = low.find(k, start)
                if i < 0:
                    break
                before = low[i - 1] if i > 0 else ""
                after = low[i + len(k)] if i + len(k) < len(low) else ""
                if not _ALNUM.match(before) and not _ALNUM.match(after):
                    out.append(s)
                    break
                start = i + 1
        return out


def l6_part(anchor_rows, unit_texts, n, unit_ids=None, counts_only=False):
    """L6 for one damage part: distinct word n-grams shared by the anchor texts and the unit texts; with unit_ids,
    the token-id n-grams of the anchor ids and the unit ids are reported too (no limit). counts_only (the TEST part,
    protocol 3 "只输出计数"): the detail holds numbers only, no shared n-gram."""
    words = shared_ngrams([r["text"].split() for r in anchor_rows], [t.split() for t in unit_texts], n)
    detail = {"units": len(unit_texts)}
    if not counts_only:
        detail["examples"] = [list(g) for g in sorted(words)[:5]]
    if unit_ids is not None:
        detail["report_only_token_id_ngrams"] = len(shared_ngrams([r["ids"] for r in anchor_rows], unit_ids, n))
    return len(words), detail


def l7_pilot_disjoint(p, facts, pilot_facts):
    """L7: (a) + (b) + (c) of protocol 2.7. `p`: the V1 NameParams (the reject_if rule)."""
    pilot_strings = NM.strings_of(pilot_facts)
    pilot_low = {s.lower() for s in pilot_strings}
    by_stratum = {}
    for f in pilot_facts:
        by_stratum.setdefault(f["stratum"], []).extend([f["entity"], f["answer"]])
    a, b = [], []
    for f in facts:
        for s in (f["entity"], f["answer"]):
            if s.lower() in pilot_low:
                a.append(s)
            if NM.clash(p, s, f["stratum"], by_stratum.get(f["stratum"], [])):
                b.append(s)
    c = sorted({f["fact_id"] for f in facts} & {f["fact_id"] for f in pilot_facts})
    return len(a) + len(b) + len(c), {"a": len(a), "b": len(b), "c": len(c), "a_strings": a[:10], "b_strings": b[:10],
                                      "c_fact_ids": c[:10], "pilot_strings": len(pilot_strings)}


def l8_part(matcher, unit_texts, counts_only=False):
    """L8 for one damage part: the number of units whose text contains a V1 string as a whole word. counts_only (the
    TEST part): the detail holds numbers only, no unit position."""
    hit = [i for i, t in enumerate(unit_texts) if matcher.hits(t)]
    detail = {"units": len(unit_texts)}
    if not counts_only:
        detail["units_hit"] = hit[:10]
    return len(hit), detail


# --------------------------------------------------------------------------------------------- DEV part (step 1)

DATA_NAMES = ("facts", "train_F", "dev_qa", "anchor_text", "general_dev", "d2_dev", "pilot_facts", "v1_facts")


def load_data(data_dir):
    """The non-TEST files the checks need and the auxiliary Pilot and V1 facts (no TEST file is opened)."""
    d = Path(data_dir)
    return {name: FZ.read_jsonl(d / ("%s.jsonl" % name)) for name in DATA_NAMES}


def training_corpora(r, data):
    """Texts of every training corpus of L3a and L4 (E2: train_F and anchor_text)."""
    return {name: [row["text"] for row in data[name]] for name in r["corpora"]}


def _report(part, values, r):
    out = {"part": part, "checks": {}}
    for c, (value, detail) in values.items():
        limit = r["limits"][c]
        ok = all(v <= limit for v in value.values()) if isinstance(value, dict) else value <= limit
        out["checks"][c] = {"value": value, "limit": limit, "within_limit": ok, "detail": detail}
    out["result"] = "PASS" if all(v["within_limit"] for v in out["checks"].values()) else "FAIL"
    return out


def _fact_checks(r, data):
    """L3a, L3b, L5 (the checks the TEST part re-runs as on DEV, v1 interpretation B19)."""
    facts = data["facts"]
    corpora = training_corpora(r, data)
    unread = NM.strings_of([f for f in facts if f["exposure"] == "unread"])
    if len(unread) != r["l3a_strings"]:
        raise ImplementationFail("L3a names %d unread strings, the facts have %d" % (r["l3a_strings"], len(unread)))
    learned_answers = [f["answer"] for f in facts if f["exposure"] == "learned"]
    out = {}
    total, found = substring_hits(unread, corpora, case_insensitive=True)
    out["L3a"] = (total, {"strings": len(unread), "corpora": sorted(corpora), "found": found})
    total, found = substring_hits(learned_answers, {"anchor_text": corpora["anchor_text"]}, case_insensitive=True)
    out["L3b"] = (total, {"strings": len(learned_answers), "found": found})
    out["L5"] = l5_identity(facts)
    return out


def e2_matcher(r, facts):
    """The L8 matcher with the E2 strings (their number must be the rule's)."""
    matcher = V1StringMatcher(NM.strings_of(facts))
    if len(matcher.strings) != r["l8_strings"]:
        raise ImplementationFail("L8 names %d E2 strings, the facts have %d" % (r["l8_strings"], len(matcher.strings)))
    return matcher


def _damage_checks(r, data, d1_rows, d2_rows, name1, name2, counts_only=False):
    """L6 and L8 for a D1 file and a D2 file (DEV, or TEST with counts_only)."""
    matcher = e2_matcher(r, data["facts"])
    d1_texts, d2_texts = [w["text"] for w in d1_rows], [x["prompt"] for x in d2_rows]
    v6 = {"D1": l6_part(data["anchor_text"], d1_texts, r["l6_n"], [w["ids"] for w in d1_rows], counts_only),
          "D2": l6_part(data["anchor_text"], d2_texts, r["l6_n"], counts_only=counts_only)}
    v8 = {"D1": l8_part(matcher, d1_texts, counts_only), "D2": l8_part(matcher, d2_texts, counts_only)}
    return {"L6": ({k: v[0] for k, v in v6.items()}, {"n": r["l6_n"], "files": [name1, name2],
                                                      "anchor_documents": len(data["anchor_text"]),
                                                      **{k: v[1] for k, v in v6.items()}}),
            "L8": ({k: v[0] for k, v in v8.items()}, {"files": [name1, name2], "strings": len(matcher.strings),
                                                      **{k: v[1] for k, v in v8.items()}})}


def l7_prior_disjoint(fz, facts, pilot_facts, v1_facts):
    """L7 of E2 protocol 2.2: v1 2.7 (a) + (b) + (c) against the Pilot facts and against the V1 facts; the sum of the
    six. The reject_if rule is that of the E2 names (the V1 rules, protocol 2.1)."""
    from . import data as D
    p = D.params(fz).names
    vs_pilot = l7_pilot_disjoint(p, facts, pilot_facts)
    vs_v1 = l7_pilot_disjoint(p, facts, v1_facts)
    return vs_pilot[0] + vs_v1[0], {"vs_Pilot": vs_pilot[1], "vs_V1": vs_v1[1]}


def run_dev_part(fz, data):
    """All DEV-part checks (protocol 12 step 1, ST1). Returns the report (value, limit, within_limit and details per
    check; L6 and L8 values are {"D1": n, "D2": n})."""
    r = rules(fz)
    templates = fz.v1b.split_manifest["templates"]
    corpora = training_corpora(r, data)
    out = {"L1": l1_template_hash(templates), "L2": l2_template_ngram(templates, r["l2_n"])}
    out["L2"][1]["n"] = r["l2_n"]
    out.update(_fact_checks(r, data))
    questions = [q["question"] for q in data["dev_qa"]]
    total, found = substring_hits(questions, corpora, case_insensitive=False)
    out["L4"] = (total, {"part": "DEV", "questions": len(questions), "corpora": sorted(corpora), "found": found})
    out["L7"] = l7_prior_disjoint(fz, data["facts"], data["pilot_facts"], data["v1_facts"])
    out.update(_damage_checks(r, data, data["general_dev"], data["d2_dev"], "general_dev.jsonl", "d2_dev.jsonl"))
    report = _report("dev", {c: out[c] for c in CHECKS}, r)
    report["frozen_commit"] = fz.record.commit
    return report


# ----------------------------------------------------------------------------------------- TEST part (step 10)

class TestAuthorization:
    """The permission of a TEST path (E2 protocol 12 steps 10 and 11), built by testgate.authorize once its
    preconditions hold (the sha256 of the pushed selection freeze record and of the approval of test_generation; E2 has
    no Gate 0 or Gate D record, those two fields stay None); every TEST path re-checks it with verify_authorization()."""
    __test__ = False        # not a pytest test class

    def __init__(self, frozen_commit, selection_record_sha256, approval_sha256, gate0_record_sha256=None,
                 gate_d_record_sha256=None):
        self.frozen_commit = frozen_commit
        self.selection_record_sha256 = selection_record_sha256
        self.approval_sha256 = approval_sha256
        self.gate0_record_sha256 = gate0_record_sha256
        self.gate_d_record_sha256 = gate_d_record_sha256


def verify_authorization(authorization, fz, session=None):
    """Every TEST path (damage_e2.v1b_tests, build_d1_test, build_d2_test, damage_data.build_d1_test, build_d2_test,
    run_test_part, test_data.build_test_qa, evaluate.evaluate_model on TEST) calls this first. Refuses (IMPLEMENTATION_FAIL) without a TestAuthorization for
    the freeze commit `fz` runs with, while an interpretation of interpretations.py is PENDING (Task Order section 2),
    and unless the authorization is still bound to the committed and pushed records and approval of the repository of
    `fz` (testgate.verify: the checkout at the remote branch's latest commit, ST13, ST16). With `session` (the TEST
    evaluation of step 11, evaluate.evaluate_model) testgate.verify checks the checkout at the session's marker commit
    without fetching (Review Gate ruling on stage B, 2026-11-29, item 3, IB-24)."""
    if not isinstance(authorization, TestAuthorization):
        raise ImplementationFail("TEST paths run only in section 10 step 10 (no TestAuthorization)")
    if authorization.frozen_commit != fz.record.commit:
        raise ImplementationFail("TEST path refused: authorization for freeze commit %s, PROTOCOL_FROZEN names %s" % (
            authorization.frozen_commit, fz.record.commit))
    problem = INT.pending_problem()
    if problem:
        raise ImplementationFail("TEST path refused: %s" % problem)
    from . import testgate as TG
    return TG.verify(authorization, fz, fz.repo_root, session=session)


TEST_CHECKS = ("L3a", "L3b", "L4", "L5", "L6", "L8")


def run_test_part(fz, data, test_qa, general_test, d2_test, authorization):
    """Protocol 12 step 10, after test_qa.jsonl, general_test.jsonl (the kept windows) and d2_test.jsonl exist: L4 on
    the TEST questions; L6 and L8 on general_test and d2_test (each counted separately; the data-auditor computes them
    too and the two results must be equal, ST10); L3a, L3b and L5 re-run as on DEV (v1 interpretation B19). Every
    detail that concerns TEST rows holds counts only (protocol 3 "只输出计数")."""
    verify_authorization(authorization, fz)
    r = rules(fz)
    out = {c: (v, dict(d, part="re-run as on DEV (B19)")) for c, (v, d) in _fact_checks(r, data).items()}
    questions = [q["question"] for q in test_qa]
    total, _ = substring_hits(questions, training_corpora(r, data), case_insensitive=False)
    out["L4"] = (total, {"part": "TEST", "questions": len(questions)})
    out.update(_damage_checks(r, data, general_test, d2_test, "general_test.jsonl", "d2_test.jsonl", counts_only=True))
    report = _report("test", {c: out[c] for c in TEST_CHECKS}, r)
    report["frozen_commit"] = fz.record.commit
    return report


# ------------------------------------------------------------------------------------------------------- command

def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e2b.leakage")
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    fz = FE.load()
    from . import data as D
    for key, sha in sorted(dict(fz.check_data_dir(a.data), **D.check_aux(fz, a.data)).items()):
        print("ST12 range (1): %-28s %s = reference" % (key, sha))
    report = run_dev_part(fz, load_data(a.data))
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for c, v in report["checks"].items():
        print("%-4s value %-26s limit %-5r %s" % (c, json.dumps(v["value"]), v["limit"],
                                                  "within limit" if v["within_limit"] else "OVER LIMIT"))
    print("report written to %s" % a.out)
    print("RESULT: %s" % report["result"])
    sys.exit(0 if report["result"] == "PASS" else 1)


if __name__ == "__main__":
    run_guarded(main)
