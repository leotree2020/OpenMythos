"""SANDBOX: not evidence.

exam_v1 - the English texts derived from the rule base: one manual section per rule (the retrieval library), the
settings guide, one training sentence per rule, and the retrieval of metrix/e2b/src/metrix_e2b/rag.py.
"""
import re

import world as W
import rulebook as RB

WORD_PATTERN = "[0-9a-z]+"     # metrix_e2b.contract_e2.Rag.word_pattern
TOP_K = 4                      # metrix_e2b.contract_e2.Rag.top_k (E2B protocol 8)
LABEL = "SANDBOX：不是证据"


def join_or(vals):
    vals = list(vals)
    if len(vals) == 1:
        return vals[0]
    return ", ".join(vals[:-1]) + " or " + vals[-1]


def cond_text(rule):
    return " and ".join("%s is %s" % (s, join_or(vals)) for s, vals in rule["cond"])


def is_identity(rule):
    t = rule["table"]
    return list(t) == W.DOMAIN[rule["src"]] and all(v == [k] for k, v in t.items())


def requirement(rule):
    """The constraint of a config rule as a clause (no leading capital, no final period)."""
    if is_identity(rule):
        body = "%s must have the same value as %s" % (rule["dst"], rule["src"])
    else:
        body = "; ".join("if %s is %s, %s must be %s" % (rule["src"], k, rule["dst"], join_or(v))
                         for k, v in rule["table"].items())
        free = [v for v in W.DOMAIN[rule["src"]] if v not in rule["table"]]
        if free:
            body += "; other values of %s (%s) are not restricted by this rule" % (rule["src"], ", ".join(free))
    if rule["cond"]:
        body = "when %s: %s" % (cond_text(rule), body)
    return body


def section(rule):
    """The manual section of a rule: the unit of the retrieval library and of prompt (b)."""
    head = "%s - %s" % (rule["id"], rule["title"])
    meta = "Category: %s. OSI layer: %d. Systems: %s. Kind: %s rule." % (
        rule["category"], rule["layer"], ", ".join(rule["systems"]),
        "configuration" if rule["kind"] == "config" else "knock-on")
    test = W.TEST_NAME[rule["service"]]
    if rule["kind"] == "config":
        req = requirement(rule)
        first = req.split(" ", 1)[0]
        body = "Rule: %s. %s" % (req if "." in first else req[0].upper() + req[1:], rule["why"])
        tail = ("If violated: the %s fails with: \"%s\". The misconfiguration is counted as an OSI layer %d fault."
                % (test, rule["error"], rule["layer"]))
    else:
        need = W.TEST_NAME[rule["needs"]]
        pre = "When %s, the" % cond_text(rule) if rule["cond"] else "The"
        body = "Rule: %s %s fails whenever the %s is failing, whatever broke it. %s" % (pre, test, need, rule["why"])
        tail = ("Symptom: the %s fails with: \"%s\". This symptom appears at OSI layer %d, but the root cause is the "
                "misconfiguration that broke the %s, and the fault is counted at that misconfiguration's own layer."
                % (test, rule["error"], rule["layer"], need))
    return "\n".join([head, meta, body, tail])


def training_sentence(rule):
    """One statement per rule (the use of E2B's fact training sentences)."""
    test = W.TEST_NAME[rule["service"]]
    if rule["kind"] == "config":
        return ("In a %s deployment, %s, and if this is violated the %s fails with \"%s\", which is an OSI layer %d "
                "fault." % (W.PRODUCT, requirement(rule), test, rule["error"], rule["layer"]))
    need = W.TEST_NAME[rule["needs"]]
    pre = "when %s, " % cond_text(rule) if rule["cond"] else ""
    return ("In a %s deployment, %sthe %s fails with \"%s\" whenever the %s is failing, a knock-on symptom at OSI "
            "layer %d whose root cause is whatever broke the %s." % (W.PRODUCT, pre, test, rule["error"], need,
                                                                    rule["layer"], need))


def training_rows():
    """Rows in the format of E2B's train_F.jsonl: {"fact_id", "template_id", "text"}."""
    return [{"fact_id": r["id"], "template_id": "RULE-STATEMENT", "text": training_sentence(r)} for r in RB.RULES]


def rule_manual_md():
    out = [LABEL, "", "# %s integration rule manual (exam_v1; fictional)" % W.PRODUCT, "",
           "Everything in this manual is invented for an exam. %s is not a real product." % W.PRODUCT, "",
           "Layer convention of this rule base: " + " ".join(
               RB.__doc__.split("Layer convention of this rule base:")[1].split()), "",
           "A configuration rule is violated when its condition holds and the stated requirement is not met; a "
           "knock-on rule describes a check that fails because another check is failing. A rule applies only in "
           "environments that contain all the systems it names.", ""]
    for r in RB.RULES:
        lines = section(r).split("\n")
        out += ["## " + lines[0], ""] + [x + "  " for x in lines[1:-1]] + [lines[-1], ""]
    return "\n".join(out)


def settings_guide_md():
    out = [LABEL, "", "# %s integration settings guide (exam_v1; fictional)" % W.PRODUCT, "",
           "Everything in this guide is invented for an exam. A setting is written <system>.<setting>.", "",
           "## Checks", ""]
    out += ["- %s (needs the system %s)" % (name, home) for _, name, home in W.SERVICES]
    for sid in W.SYSTEM_IDS:
        out += ["", "## %s - %s" % (sid, W.ROLE[sid]), "", W.SYSTEM_DESC[sid], ""]
        for k in W.SETTINGS_OF[sid]:
            out.append("- `%s`: %s Values: %s." % (k, W.SETTING_DESC[k], ", ".join(W.DOMAIN[k])))
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------- retrieval (rag.py's method)
def words(text, pattern=WORD_PATTERN):
    return set(re.findall(pattern, text.lower()))


class Library:
    """rag.Library's retrieval over the manual sections: score = |words(q) & words(d)|, score descending, library
    index ascending, the first TOP_K."""

    def __init__(self):
        self.ids = [r["id"] for r in RB.RULES]
        self.texts = [section(r) for r in RB.RULES]
        self.words = [words(t) for t in self.texts]

    def retrieve(self, question):
        q = words(question)
        order = sorted(range(len(self.texts)), key=lambda i: (-len(q & self.words[i]), i))
        return order[:TOP_K]
