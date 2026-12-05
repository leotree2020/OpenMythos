"""Fact names of METRIX E1-V1 (protocol v1 sections 2.1 and 2.2; Pilot sections 2.1 and 2.2).

Protocol 2.2: all Pilot rules apply (draws, form rules, reject_if, the anchor rule, K_st / K_qa, streams, order, the
answer token-length survey and the restarted stream, at most 20,000 draws per stream), with three changes: the E1-V1
DATA_SEED, 40 accepted strings per role and cell (30 learned + 10 unread), and the accepted set pre-seeded with the 320
strings of the Pilot facts regenerated with the Pilot rules and DATA_SEED 20261110.

NameParams is read from one pair of manifests: E1-V1's (DATA_MANIFEST.json, SPLIT_MANIFEST.json at the freeze commit)
for the V1 facts, and the E1-PILOT ones at the Pilot freeze commit (frozen.Frozen.pilot_frozen) for the regeneration
of the Pilot facts (interpretation V1-I3). Where a manifest states a number inside a sentence, the sentence is matched
in full and the number taken from it; a different sentence stops the run (IMPLEMENTATION_FAIL).

The name rules are also used by leakage.py (L7 (b): reject_if against the Pilot strings of the same stratum).

Ported from metrix/e1-pilot/src/metrix_e1/data.py (params, lev_le1, NameGenerator; PROVENANCE.md).
"""
import collections
import re
from dataclasses import dataclass

from . import frozen as FZ
from .errors import ImplementationFail


def match(pattern, text, what):
    m = re.fullmatch(pattern, text) if isinstance(text, str) else None
    if m is None:
        raise ImplementationFail("the frozen text of %s is %r; the implementation expects the form %r" % (what, text, pattern))
    return m


@dataclass(frozen=True)
class NameParams:
    """The 2.1 / 2.2 values the name generator uses, read from one pair of manifests."""
    data_seed: int
    relations: tuple
    strata: tuple
    stratum_short: dict          # natural -> nat, random -> rnd (fact_id format)
    exposure_letter: dict        # learned -> L, unread -> U (SPLIT_MANIFEST fact_ids)
    fact_prefix: str             # E1V1 (E1P for the Pilot)
    fact_fields: tuple
    n_learned: int               # per cell
    n_unread: int                # per cell
    names: dict                  # DATA_MANIFEST name_generation
    natural_min_tokens_exclusive: int
    natural_prefix_chars: int
    natural_max_edit: int
    random_max_hamming: int
    random_digits: int
    survey_size: int
    max_draws: int


def name_params(data_manifest, split_manifest):
    dm, sm = data_manifest, split_manifest
    f, ng = dm["facts"], dm["name_generation"]
    m = match(r"(\w+)-<(\w)\|(\w)>-<relation>-<(\w+)\|(\w+)>-<two-digit index starting at 01>", f["fact_id_format"],
              "facts.fact_id_format")
    prefix_id, short = m.group(1), m.groups()[3:]
    if len(f["strata"]) != len(short):
        raise ImplementationFail("fact_id_format names %d strata, the manifest lists %r" % (len(short), f["strata"]))
    letters = {}
    for exposure in ("learned", "unread"):
        e = match(r"(\w+)-(\w)-\*: (\d+) facts, .*", sm["fact_ids"][exposure], "fact_ids.%s" % exposure)
        if e.group(1) != prefix_id or int(e.group(3)) != f[exposure] or e.group(2) not in m.groups()[1:3]:
            raise ImplementationFail("fact_ids.%s %r disagrees with fact_id_format / facts" % (exposure, sm["fact_ids"][exposure]))
        letters[exposure] = e.group(2)
    cells = len(f["relations"]) * len(f["strata"])
    if (f["per_cell"]["learned"] * cells, f["per_cell"]["unread"] * cells) != (f["learned"], f["unread"]):
        raise ImplementationFail("facts.per_cell disagrees with facts.learned / facts.unread")
    nat = ng["natural"]
    match(r"length_chars", nat["form_rules"][0], "natural form rule 1")
    tok_min = int(match(r"len\(encode\(' ' \+ s\)\) > (\d+) \(not a single token with a leading space\)",
                        nat["form_rules"][1], "natural form rule 2").group(1))
    match(r"equals an accepted string after lowercasing both", nat["reject_if"][0], "natural reject_if 1")
    prefix = int(match(r"same first (\d+) characters as an accepted string \(case-sensitive\)", nat["reject_if"][1],
                       "natural reject_if 2").group(1))
    edit = int(match(r"Levenshtein distance <= (\d+) to an accepted string after lowercasing both", nat["reject_if"][2],
                     "natural reject_if 3").group(1))
    if len(nat["reject_if"]) != 3 or len(nat["form_rules"]) != 2:
        raise ImplementationFail("natural reject_if / form_rules have an unexpected number of rules")
    rnd = ng["random"]
    match(r"equals an accepted string", rnd["reject_if"][0], "random reject_if 1")
    match(r"same letter block as an accepted string \(letter block = the part before '-'; the whole string if it has no '-'\)",
          rnd["reject_if"][1], "random reject_if 2")
    ham = int(match(r"Hamming distance <= (\d+) to an accepted string of the same length", rnd["reject_if"][2],
                    "random reject_if 3").group(1))
    if len(rnd["reject_if"]) != 3 or rnd["form_rules"] != ["length_chars"]:
        raise ImplementationFail("random reject_if / form_rules have an unexpected number of rules")
    if sorted(rnd["L"]) != ["3", "4", "5"] or sorted(nat["syllables"]) != ["2", "3"]:
        raise ImplementationFail("syllable or letter-count distribution has unexpected support")
    digits = int(match(r"u = rng\.random\(\); L = 3 if u < 0\.25 else 4 if u < 0\.75 else 5; L times rng\.choice\(letters\); "
                       r"'-'; (\d+) times rng\.choice\(digits\)", ng["draw"]["random"], "draw.random").group(1))
    match(r"n = 2 if rng\.random\(\) < 0\.5 else 3; concatenate n times rng\.choice\(onsets\) \+ rng\.choice\(nuclei\) \+ "
          r"rng\.choice\(codas\); capitalize the first letter", ng["draw"]["natural"], "draw.natural")
    survey = int(match(r"from the start of the answer stream, the first (\d+) draws that satisfy the form rules \(reject_if "
                       r"and the anchor rule are NOT applied; repeats count\); count \(K_st, K_qa\); target = the most "
                       r"frequent pair, ties broken by the smaller pair compared as a tuple",
                       ng["answer_token_length_rule"]["survey"], "answer_token_length_rule.survey").group(1))
    per_cell = f["per_cell"]["learned"] + f["per_cell"]["unread"]
    for key, text in (("entity_procedure", ng["entity_procedure"]), ("answer_token_length_rule.accept",
                                                                      ng["answer_token_length_rule"]["accept"])):
        n = int(match(r".*, until (\d+) are accepted", text, key).group(1))
        if n != per_cell:
            raise ImplementationFail("%s accepts %d strings, facts.per_cell gives %d" % (key, n, per_cell))
    return NameParams(
        data_seed=dm["seeds"]["DATA_SEED"], relations=tuple(f["relations"]), strata=tuple(f["strata"]),
        stratum_short=dict(zip(f["strata"], short)), exposure_letter=letters, fact_prefix=prefix_id,
        fact_fields=tuple(ng["expected_facts_fields"]), n_learned=f["per_cell"]["learned"],
        n_unread=f["per_cell"]["unread"], names=ng, natural_min_tokens_exclusive=tok_min, natural_prefix_chars=prefix,
        natural_max_edit=edit, random_max_hamming=ham, random_digits=digits, survey_size=survey,
        max_draws=ng["max_draws_per_stream"])


def lev_le1(a, b):
    """Levenshtein distance between a and b is at most 1."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:]


def clash(p, s, stratum, accepted):
    """Pilot 2.2 reject_if of string s (stratum `stratum`) against the strings `accepted`."""
    if stratum == "natural":
        low, k = s.lower(), p.natural_prefix_chars
        return any(a.lower() == low or a[:k] == s[:k] or lev_le1(a.lower(), low) for a in accepted)
    block, h = s.split("-")[0], p.random_max_hamming
    return any(a == s or a.split("-")[0] == block or (len(a) == len(s) and sum(x != y for x, y in zip(a, s)) <= h)
               for a in accepted)


class NameGenerator:
    """Protocol 2.2 (Pilot 2.2 with the three E1-V1 changes, which come in through NameParams and `preseed`)."""

    def __init__(self, p, tok, anchor_texts):
        if p.natural_max_edit != 1:
            raise ImplementationFail("the edit-distance test is implemented for distance <= 1, the manifest says %d" % p.natural_max_edit)
        self.p = p
        self.ng = p.names
        self.tok = tok
        self.anchor_low = [t.lower() for t in anchor_texts]

    def ids(self, text):
        return self.tok.encode(text, add_special_tokens=False)

    def draw(self, r, stratum):
        g = self.ng[stratum]
        if stratum == "natural":
            n = 2 if r.random() < g["syllables"]["2"] else 3
            s = "".join(r.choice(g["onsets"]) + r.choice(g["nuclei"]) + r.choice(g["codas"]) for _ in range(n))
            return s[0].upper() + s[1:]
        u = r.random()
        p3, p4 = g["L"]["3"], g["L"]["4"]
        n = 3 if u < p3 else (4 if u < p3 + p4 else 5)
        return "".join(r.choice(g["letters"]) for _ in range(n)) + "-" + "".join(
            r.choice(g["digits"]) for _ in range(self.p.random_digits))

    def form_ok(self, s, stratum):
        lo, hi = self.ng[stratum]["length_chars"]
        if not lo <= len(s) <= hi:
            return False
        return stratum != "natural" or len(self.ids(" " + s)) > self.p.natural_min_tokens_exclusive

    def in_anchor(self, s):
        """Anchor rule: case-insensitive substring of any anchor text."""
        low = s.lower()
        return any(low in t for t in self.anchor_low)

    def pair(self, s):
        """(K_st, K_qa) = (len(encode(" " + s)), len(encode(s)))."""
        return (len(self.ids(" " + s)), len(self.ids(s)))

    def _stream(self, rel, st, role):
        return FZ.rng_rule(self.p.data_seed, "names:%s:%s:%s" % (rel, st, role))

    def _take(self, r, want, ok, cell, what):
        out, n = [], 0
        while len(out) < want:
            if n >= self.p.max_draws:
                raise ImplementationFail("%s stream exhausted in %s after %d draws" % (what, cell, n))
            s = self.draw(r, cell[1])
            n += 1
            if ok(s):
                out.append(s)
        return out, n

    def build(self, preseed=()):
        """The facts in generation order and a log of the draws per cell. `preseed`: strings placed in the accepted
        set before the first draw (protocol 2.2 change 3: the 320 Pilot strings); they are not facts."""
        p = self.p
        per_cell = p.n_learned + p.n_unread
        accepted, facts, log = list(preseed), [], []
        for rel in p.relations:
            for st in p.strata:
                cell = (rel, st)
                ents, n_e = self._take(self._stream(rel, st, "entity"), per_cell,
                                       lambda s: self._accept(s, st, accepted), cell, "entity")
                survey, _ = self._take(self._stream(rel, st, "answer"), p.survey_size,
                                       lambda s: self.form_ok(s, st), cell, "survey")
                cnt = collections.Counter(self.pair(s) for s in survey)
                best = max(cnt.values())
                target = min(k for k, v in cnt.items() if v == best)
                ans, n_a = self._take(self._stream(rel, st, "answer"), per_cell,      # restarted stream
                                      lambda s: self._accept(s, st, accepted, target), cell, "answer")
                log.append({"cell": "%s/%s" % cell, "entity_draws": n_e, "target_pair": list(target), "answer_draws": n_a})
                for i, (e, a) in enumerate(zip(ents, ans)):
                    exposure = "learned" if i < p.n_learned else "unread"
                    idx = i + 1 if i < p.n_learned else i - p.n_learned + 1
                    fid = "%s-%s-%s-%s-%02d" % (p.fact_prefix, p.exposure_letter[exposure], rel, p.stratum_short[st], idx)
                    fact = {"fact_id": fid, "exposure": exposure, "relation": rel, "stratum": st, "entity": e, "answer": a}
                    if sorted(fact) != sorted(p.fact_fields):
                        raise ImplementationFail("fact fields %s differ from the manifest's %s" % (sorted(fact), p.fact_fields))
                    facts.append(fact)
        return facts, log

    def _accept(self, s, st, accepted, target=None):
        """Form rules, (for answers) the target (K_st, K_qa) pair, reject_if and the anchor rule, in this order; an
        accepted string joins the accepted set."""
        if (self.form_ok(s, st) and (target is None or self.pair(s) == target) and not clash(self.p, s, st, accepted)
                and not self.in_anchor(s)):
            accepted.append(s)
            return True
        return False


def strings_of(facts):
    """The entity and answer strings of the facts (fact order, entity before answer)."""
    return [x for f in facts for x in (f["entity"], f["answer"])]
