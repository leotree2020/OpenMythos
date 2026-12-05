"""Leakage checks L1-L8 of METRIX E1-V1.

Protocol v1 section 3 ("泄漏检查(8 项,全部可执行)", "时机", "损伤评测集的排除规则") and SPLIT_MANIFEST.json
leakage_checks; section 9.1 G0.1; section 10 steps 1 and 10; section 13 ST1, ST10. Rules, limits, corpora and n-gram
orders are read from the frozen SPLIT_MANIFEST.json.

DEV part (section 10 step 1, G0.1), run_gate0():
  L1   normalized_sha256 values shared between the TRAIN, DEV, TEST and Y template sets
  L2   max word n-gram Jaccard over template pairs from different sets
  L3a  occurrences (case-insensitive substring) of every unread entity and unread answer in the training corpora
  L3b  occurrences (case-insensitive substring) of every learned answer in anchor_text
  L4   occurrences (verbatim) of every instantiated DEV question in the training corpora
  L5   learned / unread fact_id overlap + duplicates among the 640 entity and answer strings
  L6   distinct word 13-grams (str.split(), case-sensitive, within each document) shared between the 512 anchor
       documents and the D1 DEV windows, and between the anchor documents and the D2 DEV prompts, counted for D1 and
       D2 separately (interpretation V1-I4); the text of a window or anchor document is the decode of the ids fed to
       the model, of a D2 item the prompt p; Qwen token-id 13-grams of the D1 ids are reported, no limit
  L7   (a) V1 strings equal (lowercased) to a Pilot string + (b) V1 strings that trigger the 2.2 reject_if against a
       Pilot string of the same stratum + (c) fact_ids shared with the Pilot
  L8   D1 DEV windows and D2 DEV items whose text contains a V1 string as a whole word (case-insensitive, no ASCII
       letter or digit immediately before or after), counted for D1 and D2 separately
  The training corpora are those of SPLIT_MANIFEST.json L4 corpora (train_F, train_S, train_Y, anchor_text).
L1 and L2 use the 32 frozen templates only (template texts, including the TEST templates, are part of the protocol;
no TEST question is instantiated). The matchers of L6 and L8 (shares_ngram, V1StringMatcher) are also the exclusion
rules of the damage sets (damage_data.py), so L6 and L8 are 0 by construction; the checks still run (protocol 3).

TEST part (section 10 step 10): run_test_part(), reachable only with a TestAuthorization that verify_authorization()
accepts; its report holds counts only for everything that concerns TEST rows (protocol 3 "只输出计数").
verify_authorization() re-checks the authorization against the committed and pushed records and the Owner approval
(testgate.verify; stage B); while an interpretation is PENDING it refuses every TEST path. The counting
functions below take in-memory lists and read no file, so the same functions serve both parts.

Command (SPLIT_MANIFEST.json leakage_checks.command, a v1 record naming v1's module; in v1b, V1B-I21):
  python -m metrix.e1_v1b.check_leakage --data <DATA_DIR> --split-manifest metrix/e1-v1b/SPLIT_MANIFEST.json \
      --damage-manifest metrix/e1-v1b/DAMAGE_MANIFEST.json --out <DATA_DIR>/leakage_report.json
Before the checks the command compares the two manifests given with the freeze commit (byte for byte) and runs the
ST12 range (1) check of the data directory (frozen.Frozen.check_data_dir); a difference stops it (ST12) without a
report. Exit code 0 only if every DEV-part check is within its limit (RESULT: PASS); otherwise RESULT: FAIL, exit 1.

Ported from metrix/e1-pilot/src/metrix_e1/leakage.py (PROVENANCE.md). Copied from metrix/e1-v1/src/metrix_e1v1/leakage.py
(commit a8de7a43; SUBMISSION_NOTE.md): the command name (V1B-I21) and the package name changed.
"""
import argparse
import itertools
import json
import re
import sys
from pathlib import Path

from . import frozen as FZ
from . import interpretations as INT
from . import names as NM
from ._cli import run_guarded
from .errors import ImplementationFail, ST12Error

CHECKS = ("L1", "L2", "L3a", "L3b", "L4", "L5", "L6", "L7", "L8")


def rules(split_manifest):
    """Limits, n-gram orders and corpora of the eight checks, from the frozen SPLIT_MANIFEST.json."""
    lc = split_manifest["leakage_checks"]
    m2 = NM.match(r"Jaccard overlap of word (\d+)-gram sets of normalized templates, every pair from different sets",
                  lc["L2_template_ngram"]["rule"], "L2 rule")
    m6 = NM.match(r"word (\d+)-grams shared between anchor_text and general_dev, general_test \(D1\) and d2_dev, d2_test "
                  r"\(D2, the prompt text p\); word = an element of Python str\.split\(\) \(split on whitespace, "
                  r"case-sensitive\)", lc["L6_anchor_ngram"]["rule"], "L6 rule")
    corpora = NM.match(r"(\w+), (\w+), (\w+) and (\w+)", lc["L4_question_text"]["corpora"], "L4 corpora").groups()
    NM.match(r"occurrences \(case-insensitive substring\) of every unread entity and every unread answer in %s"
             % re.escape("%s, %s, %s and %s" % corpora), lc["L3a_unread_fact"]["rule"], "L3a rule")
    m8 = NM.match(r"D1 windows and D2 items whose text contains one of the (\d+) V1 strings case-insensitively with no "
                  r"ASCII letter or digit immediately before or after \(or at a text boundary\); one unit counts 1",
                  lc["L8_fictional_strings_in_damage_sets"]["rule"], "L8 rule")
    keys = {"L1": "L1_template_hash", "L2": "L2_template_ngram", "L3a": "L3a_unread_fact",
            "L3b": "L3b_learned_answer_in_anchor", "L4": "L4_question_text", "L5": "L5_identity",
            "L6": "L6_anchor_ngram", "L7": "L7_pilot_disjoint", "L8": "L8_fictional_strings_in_damage_sets"}
    return {"limits": {c: lc[k]["limit"] for c, k in keys.items()}, "l2_n": int(m2.group(1)), "l6_n": int(m6.group(1)),
            "l8_strings": int(m8.group(1)), "corpora": corpora}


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

DATA_NAMES = ("facts", "train_F", "train_S", "train_Y", "dev_qa", "anchor_text", "general_dev", "d2_dev")


def load_data(data_dir):
    """The non-TEST files the DEV part needs and the auxiliary Pilot facts (no TEST file is opened)."""
    d = Path(data_dir)
    out = {name: FZ.read_jsonl(d / ("%s.jsonl" % name)) for name in DATA_NAMES}
    out["pilot_facts"] = FZ.read_jsonl(d / FZ.PILOT_FACTS_FILE)
    return out


def training_corpora(r, data):
    """Texts of every training corpus of L3a and L4 (SPLIT_MANIFEST.json L4 corpora)."""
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
    """L3a, L3b, L5 (the checks the TEST part re-runs as on DEV, interpretation B19)."""
    facts = data["facts"]
    corpora = training_corpora(r, data)
    unread = NM.strings_of([f for f in facts if f["exposure"] == "unread"])
    learned_answers = [f["answer"] for f in facts if f["exposure"] == "learned"]
    out = {}
    total, found = substring_hits(unread, corpora, case_insensitive=True)
    out["L3a"] = (total, {"strings": len(unread), "corpora": sorted(corpora), "found": found})
    total, found = substring_hits(learned_answers, {"anchor_text": corpora["anchor_text"]}, case_insensitive=True)
    out["L3b"] = (total, {"strings": len(learned_answers), "found": found})
    out["L5"] = l5_identity(facts)
    return out


def _damage_checks(r, data, d1_rows, d2_rows, name1, name2, counts_only=False):
    """L6 and L8 for a D1 file and a D2 file (DEV, or TEST with counts_only)."""
    matcher = V1StringMatcher(NM.strings_of(data["facts"]))
    if len(matcher.strings) != r["l8_strings"]:
        raise ImplementationFail("L8 names %d V1 strings, the facts have %d" % (r["l8_strings"], len(matcher.strings)))
    d1_texts, d2_texts = [w["text"] for w in d1_rows], [x["prompt"] for x in d2_rows]
    v6 = {"D1": l6_part(data["anchor_text"], d1_texts, r["l6_n"], [w["ids"] for w in d1_rows], counts_only),
          "D2": l6_part(data["anchor_text"], d2_texts, r["l6_n"], counts_only=counts_only)}
    v8 = {"D1": l8_part(matcher, d1_texts, counts_only), "D2": l8_part(matcher, d2_texts, counts_only)}
    return {"L6": ({k: v[0] for k, v in v6.items()}, {"n": r["l6_n"], "files": [name1, name2],
                                                      "anchor_documents": len(data["anchor_text"]),
                                                      **{k: v[1] for k, v in v6.items()}}),
            "L8": ({k: v[0] for k, v in v8.items()}, {"files": [name1, name2], "strings": len(matcher.strings),
                                                      **{k: v[1] for k, v in v8.items()}})}


def run_gate0(fz, data):
    """All DEV-part checks (G0.1, section 10 step 1). Returns the report dict (value, limit, within_limit and details
    per check; L6 and L8 values are {"D1": n, "D2": n}, each within the limit)."""
    r = rules(fz.split_manifest)
    facts = data["facts"]
    corpora = training_corpora(r, data)
    out = {}
    out["L1"] = l1_template_hash(fz.split_manifest["templates"])
    out["L2"] = l2_template_ngram(fz.split_manifest["templates"], r["l2_n"])
    out["L2"][1]["n"] = r["l2_n"]
    out.update(_fact_checks(r, data))
    questions = [q["question"] for q in data["dev_qa"]]
    total, found = substring_hits(questions, corpora, case_insensitive=False)
    out["L4"] = (total, {"part": "DEV", "questions": len(questions), "corpora": sorted(corpora), "found": found})
    out["L7"] = l7_pilot_disjoint(NM.name_params(fz.data_manifest, fz.split_manifest), facts, data["pilot_facts"])
    out.update(_damage_checks(r, data, data["general_dev"], data["d2_dev"], "general_dev.jsonl", "d2_dev.jsonl"))
    report = _report("dev", {c: out[c] for c in CHECKS}, r)
    report["frozen_commit"] = fz.record.commit
    return report


# ----------------------------------------------------------------------------------------- TEST part (step 10)

class TestAuthorization:
    """The permission of a TEST path (section 10 steps 10 and 11), built by testgate.authorize once its preconditions
    hold (the sha256 of the pushed selection freeze, Gate 0 and Gate D records and of the approval of test_generation);
    every TEST path re-checks it with verify_authorization()."""
    __test__ = False        # not a pytest test class

    def __init__(self, frozen_commit, selection_record_sha256, approval_sha256, gate0_record_sha256=None,
                 gate_d_record_sha256=None):
        self.frozen_commit = frozen_commit
        self.selection_record_sha256 = selection_record_sha256
        self.approval_sha256 = approval_sha256
        self.gate0_record_sha256 = gate0_record_sha256
        self.gate_d_record_sha256 = gate_d_record_sha256


def verify_authorization(authorization, fz, session=None):
    """Every TEST path (damage_data.build_d1_test, build_d2_test, run_test_part, test_data.build_test_qa,
    evaluate.evaluate_model on TEST) calls this first. Refuses (IMPLEMENTATION_FAIL) without a TestAuthorization for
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
    """Section 10 step 10, after test_qa.jsonl, general_test.jsonl and d2_test.jsonl exist: L4 on the TEST questions;
    L6 and L8 on general_test and d2_test (each counted separately; the data-auditor computes them too and the two
    results must be equal, ST10); L3a, L3b and L5 re-run as on DEV (interpretation B19). Returns the report. Protocol
    3 "只输出计数" and 14 (TEST files are committed as sha256 only): every detail that concerns TEST rows holds counts
    only (no TEST question, n-gram or unit position); the L3a / L3b details name training-corpus strings only."""
    verify_authorization(authorization, fz)
    r = rules(fz.split_manifest)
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
    ap = argparse.ArgumentParser(prog="python -m metrix.e1_v1b.check_leakage")
    ap.add_argument("--data", required=True)
    ap.add_argument("--split-manifest", required=True)
    ap.add_argument("--damage-manifest", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    fz = FZ.load()
    for opt, path, rel in (("--split-manifest", a.split_manifest, FZ.SPLIT_MANIFEST_REL),
                           ("--damage-manifest", a.damage_manifest, FZ.DAMAGE_MANIFEST_REL)):
        try:
            same = Path(path).read_bytes() == fz.blobs[rel]
        except OSError:
            same = False
        if not same:
            raise ST12Error("%s %s differs from %s at the freeze commit" % (opt, path, rel))
    for key, sha in fz.check_data_dir(a.data).items():
        print("ST12 range (1): %-22s %s = PROTOCOL_FROZEN" % (key, sha))
    report = run_gate0(fz, load_data(a.data))
    Path(a.out).write_text(json.dumps(report, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for c, v in report["checks"].items():
        print("%-4s value %-26s limit %-5r %s" % (c, json.dumps(v["value"]), v["limit"],
                                                  "within limit" if v["within_limit"] else "OVER LIMIT"))
    l6 = report["checks"]["L6"]["detail"]
    print("L6 report only: shared Qwen token-id %d-grams (D1) %d" % (l6["n"], l6["D1"]["report_only_token_id_ngrams"]))
    l7 = report["checks"]["L7"]["detail"]
    print("L7 parts: a %d, b %d, c %d (Pilot strings %d)" % (l7["a"], l7["b"], l7["c"], l7["pilot_strings"]))
    print("report written to %s" % a.out)
    print("RESULT: %s" % report["result"])
    sys.exit(0 if report["result"] == "PASS" else 1)


if __name__ == "__main__":
    run_guarded(main)
