"""SANDBOX: not evidence.

exam_v1 - quality checks of the generated questions (OWNER_MESSAGE.md part C), recomputed from the question records
with the solver. check_all(questions) returns the report; thresholds of C3 are in SHORTCUT_LIMIT.
"""
import itertools
import re
import statistics

import world as W
import rulebook as RB
import solver as S
import texts as T
import questions as Q

TYPES = ("LAYER", "CONFLICT", "MATCH")
SHORTCUT_LIMIT = {"LAYER": 0.25, "CONFLICT": 0.40, "MATCH": 0.40}
RULE_ID = re.compile(r"VQ-R\d+")


# ---------------------------------------------------------------- C1: every option evaluated by the solver
def options_that_hold(q):
    """Indices of the options the solver accepts, and a list of further problems (empty when all is well)."""
    present, shown, problems = q["systems_present"], q["shown"], []
    if q["type"] == "LAYER":
        broken = S.violated_in_partial(shown, present)
        holds = [i for i in range(7) if len(broken) == 1 and broken[0]["layer"] == i + 1]
        d = S.diagnose(q["env"], present)
        if [f["rule"] for f in d["root"]] != [q["root_rule"]] or len(broken) != 1 or broken[0]["id"] != q["root_rule"]:
            problems.append("root fault is not exactly the recorded rule")
        if any(q["env"][k] != v for k, v in shown.items()):
            problems.append("listed settings differ from the environment")
        o = q["observation"]
        faults = {f["rule"]: f for f in d["root"] + d["knock_on"]}
        f = faults.get(o["reported_rule"])
        if f is None or f["error"] != o["error"] or f["failed_test"] != o["failed_test"]:
            problems.append("the observed failure is not produced by the environment")
        if any(t not in [W.TEST_NAME[s] for s in d["passing"]] for t in o["passing_tests"]):
            problems.append("a check listed as passing fails")
    elif q["type"] == "CONFLICT":
        def clash(pair):
            return not S.feasible(S.CONFIG, {s: shown[s] for s in pair}, present)
        holds = [i for i, pair in enumerate(q["option_pairs"]) if clash(pair)]
        bad = [list(p) for p in itertools.combinations(Q.ordered(shown), 2) if clash(p)]
        if bad != [q["pair"]]:
            problems.append("conflicting pairs among the listed settings: %r" % (bad,))
        for s in q["pair"]:
            if not S.feasible(S.CONFIG, {k: v for k, v in shown.items() if k != s}, present):
                problems.append("still infeasible without %s" % s)
        if not 8 <= len(shown) <= 12 or len({W.system_of(s) for s in shown}) < 3:
            problems.append("number of listed settings or systems")
        if not any(set(p) & set(q["pair"]) for i, p in enumerate(q["option_pairs"]) if i != q["answer_index"]):
            problems.append("no wrong option shares a setting with the correct one")
    else:
        t = q["target"]
        ok = [v for v in W.DOMAIN[t] if S.feasible(S.CONFIG, dict(shown, **{t: v}), present)]
        holds = [i for i, v in enumerate(q["options"]) if v in ok]
        if ok != [q["answer_value"]]:
            problems.append("feasible values of the target: %r" % (ok,))
        if any(v not in W.DOMAIN[t] for v in q["options"]) or len(set(q["options"])) != 4:
            problems.append("options are not 4 values of the target")
    return holds, problems


# ---------------------------------------------------------------- steps = number of rules really needed
def step_problems(q):
    rules = [RB.BY_ID[i] for i in q["rules_used"]]
    present, shown, out = q["systems_present"], q["shown"], []
    if len(rules) != q["steps"] or len(set(q["rules_used"])) != len(rules):
        out.append("steps %d, rules used %d" % (q["steps"], len(rules)))
    if Q.category(rules) != q["category"]:
        out.append("category label")
    if q["type"] == "LAYER":
        root, path = rules[0], rules[1:]
        fired = [RB.BY_ID[f["rule"]] for f in S.diagnose(q["env"], present)["knock_on"]]
        service = root["service"]
        for d in path:
            if d["kind"] != "dependency" or d["needs"] != service or d not in fired:
                out.append("knock-on chain broken at %s" % d["id"])
            service = d["service"]
        if (path[-1] if path else root)["id"] != q["observation"]["reported_rule"]:
            out.append("chain does not end at the observed failure")
        if path and Q.derivations(root["service"], path[-1], fired) != 1:
            out.append("more than one derivation of the observed failure")
        if any(s not in shown for r in rules for s in RB.settings_of(r)):
            out.append("a setting the rules read is not listed")
        return out
    if q["type"] == "CONFLICT":
        fixed, read = {s: shown[s] for s in q["pair"]}, q["pair"]

        def sufficient(rs):
            return not S.feasible(rs, fixed, present)
    else:
        t, read = q["target"], [q["target"]]
        wrong = [v for v in W.DOMAIN[t] if v != q["answer_value"]]

        def sufficient(rs):
            return all(not S.feasible(rs, dict(shown, **{t: w}), present) for w in wrong)
    if not sufficient(rules):
        out.append("the rules used do not determine the answer")
    smaller = Q.smaller_set(q["steps"], sufficient, read, present)
    if smaller:
        out.append("a smaller rule set suffices: %r" % (smaller,))
    if q["category"] == RB.P and sufficient(Q.GENERIC_RULES):
        out.append("labelled proprietary, but the generic rules suffice")
    return out


# ---------------------------------------------------------------- C2: leaks and lengths
def leak_problems(q):
    out, a = [], q["prompt_a"]
    if RULE_ID.search(a):
        out.append("rule id in prompt (a)")
    for i in q["rules_used"]:
        r = RB.BY_ID[i]
        for line in T.section(r).split("\n") + [T.training_sentence(r), r["why"], r["title"]]:
            if line in a:
                out.append("text of %s in prompt (a)" % i)
                break
    return out


def n_words(text):
    return len(text.split())


def dist(values):
    return {"min": min(values), "median": statistics.median(values), "max": max(values)}


# ---------------------------------------------------------------- C3: shortcuts that look at the options only
def option_parts(q, i):
    return list(q["option_pairs"][i]) if q["type"] == "CONFLICT" else [q["options"][i]]


def shortcut_choices(q):
    n = len(q["options"])
    longest = max(range(n), key=lambda i: (len(q["options"][i]), -i))
    count = {}
    for i in range(n):
        for part in set(option_parts(q, i)):
            count[part] = count.get(part, 0) + 1
    frequent = max(range(n), key=lambda i: (sum(count[p] for p in option_parts(q, i)), -i))
    return {"always_first": 0, "longest": longest, "most_frequent": frequent}


# ---------------------------------------------------------------- C4: duplicates
def content(q):
    """The question without its first sentence (the enterprise's name and network)."""
    return (q["type"], tuple(q["stem"].split("\n")[1:]), tuple(sorted(q["options"])))


def rest(q):
    if q["type"] == "LAYER":
        o = q["observation"]
        return (o["failed_test"], o["error"], tuple(o["passing_tests"]))
    if q["type"] == "CONFLICT":
        return tuple(sorted(tuple(p) for p in q["option_pairs"]))
    return (q["target"], tuple(sorted(q["options"])))


def near_duplicates(questions):
    pairs = []
    for a, b in itertools.combinations(questions, 2):
        if a["type"] != b["type"] or sorted(a["shown"]) != sorted(b["shown"]) or rest(a) != rest(b):
            continue
        if sum(a["shown"][k] != b["shown"][k] for k in a["shown"]) == 1:
            pairs.append([a["id"], b["id"]])
    return pairs


def check_all(questions):
    rep = {"label": T.LABEL, "questions": len(questions), "types": {}}
    not_unique, wrong_answer, other, steps_bad, leaks = [], [], [], [], []
    for q in questions:
        holds, problems = options_that_hold(q)
        if len(holds) != 1:
            not_unique.append(q["id"])
        elif holds[0] != q["answer_index"] or Q.LETTERS[holds[0]] != q["answer"]:
            wrong_answer.append(q["id"])
        other += ["%s: %s" % (q["id"], p) for p in problems]
        steps_bad += ["%s: %s" % (q["id"], p) for p in step_problems(q)]
        leaks += ["%s: %s" % (q["id"], p) for p in leak_problems(q)]
        if not q["prompt_a"].endswith(Q.INSTRUCTION) or not q["prompt_b"].endswith(q["prompt_a"]) \
                or not q["prompt_c"].endswith(q["prompt_a"]):
            other.append("%s: prompt layout" % q["id"])
    rep["c1_uniqueness"] = {"not_exactly_one_option": not_unique, "recorded_answer_is_not_the_one": wrong_answer,
                            "other_problems": other}
    rep["steps"] = {"problems": steps_bad}
    rep["c2_leak"] = {"problems": leaks, "note": "LAYER prompts quote the observed error message, which is also "
                      "quoted inside the manual section of the rule that produces it; whole lines of a section, "
                      "the rule's title, its explanation sentence and its training sentence do not appear."}
    exact_prompt = len(questions) - len({q["prompt_a"] for q in questions})
    exact_content = len(questions) - len({content(q) for q in questions})
    near = near_duplicates(questions)
    rep["c4_duplicates"] = {"identical_prompt_a": exact_prompt, "identical_without_first_sentence": exact_content,
                            "near_duplicate_pairs": len(near),
                            "questions_in_a_near_duplicate_pair": len({i for p in near for i in p}),
                            "near_duplicate_definition": "same type, same listed setting names, same observation / "
                            "option set / target, and the listed values differ in exactly one setting",
                            "pairs": near}
    stop = []
    for t in TYPES:
        qs = [q for q in questions if q["type"] == t]
        table = {}
        for s in Q.STEPS:
            for c in (RB.G, RB.P):
                table["%d step, %s" % (s, c)] = sum(q["steps"] == s and q["category"] == c for q in qs)
        pos = [sum(q["answer_index"] == i for q in qs) for i in range(len(qs[0]["options"]))]
        short = {}
        for name in ("always_first", "longest", "most_frequent"):
            acc = sum(shortcut_choices(q)[name] == q["answer_index"] for q in qs) / len(qs)
            short[name] = round(acc, 4)
            if acc > SHORTCUT_LIMIT[t]:
                stop.append("%s %s %.4f > %.2f" % (t, name, acc, SHORTCUT_LIMIT[t]))
        hits = {}
        for s in Q.STEPS:
            sub = [q for q in qs if q["steps"] == s]
            hits["%d step" % s] = {"n": len(sub),
                                   "hit_at_k": round(sum(q["retrieval"]["hit_all"] for q in sub) / len(sub), 4),
                                   "mean_share_of_needed_rules_retrieved": round(
                                       sum(q["retrieval"]["hit_count"] / q["steps"] for q in sub) / len(sub), 4)}
        hits["all"] = {"n": len(qs), "hit_at_k": round(sum(q["retrieval"]["hit_all"] for q in qs) / len(qs), 4)}
        chains = {}
        for q in qs:
            chains[tuple(q["rules_used"])] = chains.get(tuple(q["rules_used"]), 0) + 1
        rep["types"][t] = {
            "questions": len(qs), "by_step_and_category": table,
            "generic": sum(q["category"] == RB.G for q in qs), "proprietary": sum(q["category"] == RB.P for q in qs),
            "answer_positions": pos,
            "words": {p: dist([n_words(q["prompt_" + p]) for q in qs]) for p in "abc"},
            "c3_shortcut_accuracy": short, "c3_limit": SHORTCUT_LIMIT[t],
            "c5_hit_at_k": hits,
            "distinct_rule_chains": len(chains), "most_used_rule_chain": max(chains.values()),
            "distinct_rules_used": len({i for q in qs for i in q["rules_used"]})}
    rep["retrieval"] = {"k": T.TOP_K, "word_pattern": T.WORD_PATTERN, "library_sections": len(RB.RULES),
                        "query": "prompt (a)", "hit_at_k": "all rules used are among the k retrieved sections"}
    lib, alt = T.Library(), {}
    for t in TYPES:
        qs = [q for q in questions if q["type"] == t]
        hit = 0
        for q in qs:
            got = [lib.ids[i] for i in lib.retrieve("\n".join(q["prompt_a"].split("\n")[1:]))]
            hit += all(i in got for i in q["rules_used"])
        alt[t] = round(hit / len(qs), 4)
    rep["c5_informational"] = {"note": "not used in any prompt: hit@k when the query is prompt (a) without its first "
                               "sentence (the enterprise and the list of systems)", "hit_at_k": alt}
    top = {}
    for q in questions:
        for i in q["retrieval"]["retrieved"]:
            top[i] = top.get(i, 0) + 1
    rep["c5_most_retrieved"] = sorted(([n, i] for i, n in top.items()), reverse=True)[:5]
    rep["c3_stop"] = stop
    rep["ok"] = not (not_unique or wrong_answer or other or steps_bad or leaks or exact_prompt or exact_content or stop)
    return rep


def report_md(rep):
    out = [T.LABEL, "", "# exam_v1 quality report (DEV)", "",
           "Recomputed from data/dev_questions.jsonl with the solver by quality.py. Overall: %s." % (
               "all checks hold" if rep["ok"] else "PROBLEMS - see below"), "",
           "## C1 uniqueness", "",
           "- questions where the solver does not accept exactly one option: %d" % len(
               rep["c1_uniqueness"]["not_exactly_one_option"]),
           "- questions whose recorded answer is not the accepted option: %d" % len(
               rep["c1_uniqueness"]["recorded_answer_is_not_the_one"]),
           "- other problems (single root fault, single conflicting pair among all listed pairs, target value unique "
           "among all values, observation reproduced): %d" % len(rep["c1_uniqueness"]["other_problems"]),
           "- step labels that differ from the number of rules needed (smallest sufficient rule set; proprietary "
           "label requires that the generic rules alone do not suffice): %d" % len(rep["steps"]["problems"]), "",
           "## C2 no leak, prompt lengths", "",
           "- prompts (a) with a rule id or with text of a rule used: %d" % len(rep["c2_leak"]["problems"]),
           "- " + rep["c2_leak"]["note"], "",
           "| type | prompt | min words | median | max |", "|---|---|---|---|---|"]
    for t in TYPES:
        for p in "abc":
            w = rep["types"][t]["words"][p]
            out.append("| %s | (%s) | %d | %s | %d |" % (t, p, w["min"], w["median"], w["max"]))
    out += ["", "## C3 shortcuts that read the options only", "",
            "| type | always first | longest option | most frequent value | limit |", "|---|---|---|---|---|"]
    for t in TYPES:
        s = rep["types"][t]["c3_shortcut_accuracy"]
        out.append("| %s | %.4f | %.4f | %.4f | %.2f |" % (t, s["always_first"], s["longest"], s["most_frequent"],
                                                           rep["types"][t]["c3_limit"]))
    out += ["", "Ties go to the first option. Over the limit: %s." % ("; ".join(rep["c3_stop"]) or "none"), "",
            "## C4 duplicates", ""]
    d = rep["c4_duplicates"]
    out += ["- identical prompts (a): %d" % d["identical_prompt_a"],
            "- identical after removing the first sentence (enterprise name and network): %d" % d[
                "identical_without_first_sentence"],
            "- near-duplicate pairs (%s): %d pairs, %d questions" % (
                d["near_duplicate_definition"], d["near_duplicate_pairs"], d["questions_in_a_near_duplicate_pair"]),
            "", "## C5 retrieval hit@k (prompt (c))", "",
            "k = %d, word pattern %s, library = the %d manual sections, query = prompt (a). hit = every rule the "
            "question uses is among the k sections." % (rep["retrieval"]["k"], rep["retrieval"]["word_pattern"],
                                                        rep["retrieval"]["library_sections"]), "",
            "| type | 1 step | 2 steps | 3 steps | all | share of needed rules retrieved (1 / 2 / 3 steps) |",
            "|---|---|---|---|---|---|"]
    for t in TYPES:
        h = rep["types"][t]["c5_hit_at_k"]
        out.append("| %s | %.4f | %.4f | %.4f | %.4f | %.4f / %.4f / %.4f |" % (
            t, h["1 step"]["hit_at_k"], h["2 step"]["hit_at_k"], h["3 step"]["hit_at_k"], h["all"]["hit_at_k"],
            h["1 step"]["mean_share_of_needed_rules_retrieved"], h["2 step"]["mean_share_of_needed_rules_retrieved"],
            h["3 step"]["mean_share_of_needed_rules_retrieved"]))
    out += ["", "Sections retrieved most often (times retrieved over the %d questions): %s." % (
        rep["questions"], ", ".join("%s %d" % (i, n) for n, i in rep["c5_most_retrieved"])),
        "", "Informational only (%s): %s." % (rep["c5_informational"]["note"], ", ".join(
            "%s %.4f" % (t, rep["c5_informational"]["hit_at_k"][t]) for t in TYPES))]
    out += ["", "## Counts", "", "| type | step | generic | proprietary |", "|---|---|---|---|"]
    for t in TYPES:
        b = rep["types"][t]["by_step_and_category"]
        for s in Q.STEPS:
            out.append("| %s | %d | %d | %d |" % (t, s, b["%d step, generic" % s], b["%d step, proprietary" % s]))
        out.append("| %s | all | %d | %d |" % (t, rep["types"][t]["generic"], rep["types"][t]["proprietary"]))
    out += ["", "| type | answer positions (A, B, ...) | distinct rule chains | most questions on one chain | distinct "
            "rules used |", "|---|---|---|---|---|"]
    for t in TYPES:
        x = rep["types"][t]
        out.append("| %s | %s | %d | %d | %d |" % (t, ", ".join(str(n) for n in x["answer_positions"]),
                                                   x["distinct_rule_chains"], x["most_used_rule_chain"],
                                                   x["distinct_rules_used"]))
    problems = (rep["c1_uniqueness"]["other_problems"] + rep["steps"]["problems"] + rep["c2_leak"]["problems"])
    if problems:
        out += ["", "## Problems", ""] + ["- " + p for p in problems]
    return "\n".join(out) + "\n"
