"""SANDBOX: not evidence.

exam_v1 - build everything (CPU, no model, no TEST):

    python metrix/specialist/exam_v1/build_exam.py [--out DIR]

writes DIR/data (settings, rules, manual, settings guide, training sentences, DEV questions, seed), DIR/reports
(quality.json, QUALITY_REPORT.md) and DIR/SAMPLES.md. DIR defaults to this directory. The output is a function of the
code and DEV_SEED only. Exit code 2: a shortcut of part C3 is over its limit (the files are still written).
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import world as W          # noqa: E402
import rulebook as RB      # noqa: E402
import texts as T          # noqa: E402
import questions as Q      # noqa: E402
import quality as QL       # noqa: E402


def canonical(obj):
    """metrix_e2b.frozen.canonical_bytes"""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def jsonl(rows):
    """metrix_e2b.frozen.jsonl_bytes"""
    return b"".join(canonical(r) + b"\n" for r in rows)


def pretty(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def with_reference(q, library):
    by_id = dict(zip(library.ids, library.texts))
    q["prompt_b"] = ("Reference material (the rules that apply to this question):\n\n"
                     + "\n\n".join(by_id[i] for i in q["rules_used"]) + "\n\n" + q["prompt_a"])
    idx = library.retrieve(q["prompt_a"])
    got = [library.ids[i] for i in idx]
    q["prompt_c"] = ("Reference material (retrieved from the rule manual):\n\n"
                     + "\n\n".join(library.texts[i] for i in idx) + "\n\n" + q["prompt_a"])
    hit = [i for i in q["rules_used"] if i in got]
    q["retrieval"] = {"k": T.TOP_K, "retrieved": got, "hit_count": len(hit), "hit_all": len(hit) == len(q["rules_used"])}
    return q


def samples_md(questions):
    out = [T.LABEL, "", "# exam_v1 sample questions (DEV)", "",
           "Two questions per type and step count (the first generic and the first proprietary one of each cell), 18 "
           "in all. For each: the question as in prompt (a), the correct answer, the manual sections of the rules "
           "used, and the reasoning steps. Everything is fictional.", ""]
    for t in QL.TYPES:
        for s in Q.STEPS:
            for c in (RB.G, RB.P):
                q = next(x for x in questions if x["type"] == t and x["steps"] == s and x["category"] == c)
                out += ["## %s - %s, %d step%s, %s" % (q["id"], t, s, "" if s == 1 else "s", c), "", "```",
                        q["prompt_a"], "```", "",
                        "Correct answer: **%s** (%s)" % (q["answer"], q["options"][q["answer_index"]]), "",
                        "Rules used:", ""]
                for i in q["rules_used"]:
                    out += ["```", T.section(RB.BY_ID[i]), "```", ""]
                out += ["Reasoning:", ""] + ["%d. %s" % (n + 1, e) for n, e in enumerate(q["explanation"])] + [""]
    return "\n".join(out)


def build():
    RB.validate()
    library = T.Library()
    questions = [with_reference(q, library) for q in Q.generate()]
    questions = json.loads(canonical(questions))        # as a reader of the file sees them
    report = QL.check_all(questions)
    files = {
        "data/settings.json": pretty({
            "label": T.LABEL, "product": W.PRODUCT,
            "systems": [{"id": s, "role": W.ROLE[s], "description": W.SYSTEM_DESC[s],
                         "settings": [{"id": k, "values": W.DOMAIN[k], "description": W.SETTING_DESC[k]}
                                      for k in W.SETTINGS_OF[s]]} for s in W.SYSTEM_IDS],
            "checks": [{"id": i, "name": n, "needs_system": h} for i, n, h in W.SERVICES]}),
        "data/rules.json": pretty({
            "label": T.LABEL,
            "form": "config: when every cond atom holds and src has a value listed in table, dst must be one of "
                    "table[src]; otherwise the check `service` fails with `error`. dependency: when every cond atom "
                    "holds and the check `needs` is failing, the check `service` fails with `error`.",
            "rules": [dict(r, section=T.section(r), training_sentence=T.training_sentence(r)) for r in RB.RULES]}),
        "data/RULE_MANUAL.md": T.rule_manual_md().encode("utf-8"),
        "data/SETTINGS_GUIDE.md": T.settings_guide_md().encode("utf-8"),
        "data/train_rules.jsonl": jsonl(T.training_rows()),
        "data/dev_questions.jsonl": jsonl(questions),
        "data/SEED.json": pretty({
            "label": T.LABEL, "split": "DEV", "DEV_SEED": Q.DEV_SEED,
            "rng_rule": "random.Random(int.from_bytes(sha256(f'{DEV_SEED}:{purpose}'.encode('utf-8')).digest()[:8], "
                        "'big')); purposes: layer, conflict, match",
            "test": "not generated; the TEST seed is to be decided separately and is not in this repository"}),
        "reports/quality.json": pretty(report),
        "reports/QUALITY_REPORT.md": QL.report_md(report).encode("utf-8"),
        "SAMPLES.md": samples_md(questions).encode("utf-8"),
    }
    return files, report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE))
    out = Path(ap.parse_args().out)
    files, report = build()
    for rel, blob in files.items():
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
        print("%s  %s" % (hashlib.sha256(blob).hexdigest(), rel))
    print("quality ok: %s" % report["ok"])
    if report["c3_stop"]:
        print("STOP (C3): " + "; ".join(report["c3_stop"]))
        return 2
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
