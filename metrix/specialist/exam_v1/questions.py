"""SANDBOX: not evidence.

exam_v1 - the question generator (DEV only). Three types, 120 questions each, 40 per step count (1, 2, 3):

  LAYER     an environment with exactly one violated config rule (the root fault). The observation is one failing
            check: the root rule's own symptom (1 step) or the symptom at the end of a chain of k-1 knock-on rules
            (k steps). Answer: the OSI layer of the root rule. Rules used: the root rule and the knock-on chain.
  CONFLICT  8 to 12 listed settings; unlisted settings are open. Exactly one pair of listed settings is infeasible
            whatever the open settings are. Rules used: the smallest rule set that proves the pair infeasible.
  MATCH     the gateway's settings and some settings of other systems are listed; unlisted settings are open. Exactly
            one value of the target setting admits a fault-free completion. Rules used: the smallest rule set under
            which every other value is infeasible.

steps = number of rules used. For CONFLICT and MATCH it is checked that no smaller rule set does the job, and for a
question labelled "proprietary" that the generic rules alone do not.
"""
import hashlib
import itertools
import random

import world as W
import rulebook as RB
import solver as S
import texts as T

DEV_SEED = 20261221
G, P = RB.G, RB.P
LETTERS = "ABCDEFG"
INSTRUCTION = "Answer with the letter of the correct option only."
STEPS = (1, 2, 3)
PER_CELL = 40
# generic questions per step count (the rest of the 40 are proprietary), per type
GENERIC_QUOTA = {"CONFLICT": {1: 16, 2: 14, 3: 12}, "MATCH": {1: 18, 2: 14, 3: 10}}
# LAYER: questions per (step, layer); totals per layer 17 or 18. In each cell floor(n/2) are generic.
LAYER_CELLS = {1: [6, 6, 6, 6, 6, 5, 5], 2: [5, 5, 6, 6, 6, 6, 6], 3: [6, 6, 5, 5, 6, 6, 6]}


def rng_for(purpose):
    """E2B's rng_rule: random.Random(int.from_bytes(sha256(f'{SEED}:{purpose}').digest()[:8], 'big'))."""
    return random.Random(int.from_bytes(hashlib.sha256(("%d:%s" % (DEV_SEED, purpose)).encode("utf-8")).digest()[:8],
                                        "big"))


def category(rules):
    return P if any(r["category"] == P for r in rules) else G


def ordered(settings):
    return sorted(settings, key=W.ORDER.get)


def pick_present(needed, rng):
    """6 to 10 systems besides the gateway, containing `needed`."""
    needed = [s for s in W.OTHER_SYSTEMS if s in needed]
    n = rng.randint(max(6, len(needed)), 10)
    extra = rng.sample([s for s in W.OTHER_SYSTEMS if s not in needed], n - len(needed))
    return [s for s in W.OTHER_SYSTEMS if s in needed or s in extra]


NAME_A = ["bren", "cor", "dun", "fal", "gar", "hol", "ist", "jor", "kel", "lor", "mar", "nev", "orl", "pel", "quin",
          "ros", "sel", "tav", "ulm", "ver", "wil", "yar"]
NAME_B = ["vask", "wyth", "mexo", "danu", "holt", "wix", "stey", "forq", "crol", "byne", "morz", "ridj"]
SUBNETS = ["192.0.2.0/26", "192.0.2.64/26", "192.0.2.128/26", "192.0.2.192/26",
           "198.51.100.0/26", "198.51.100.64/26", "198.51.100.128/26", "198.51.100.192/26"]


def preamble(present, rng):
    name = rng.choice(NAME_A) + rng.choice(NAME_B)
    systems = ", ".join("%s (%s)" % (s, W.ROLE[s]) for s in present)
    return ("An enterprise (internal domain %s.example, site network %s) is deploying the %s secure gateway. "
            "Systems connected to the gateway in this environment: %s." % (name, rng.choice(SUBNETS), W.PRODUCT, systems))


def setting_lines(shown):
    return ["- %s = %s" % (k, shown[k]) for k in ordered(shown)]


def assemble(q, body_lines, options, answer_index):
    q["options"] = list(options)
    q["answer_index"] = answer_index
    q["answer"] = LETTERS[answer_index]
    q["stem"] = "\n".join(body_lines)
    q["prompt_a"] = "\n".join([q["stem"]] + ["%s. %s" % (LETTERS[i], o) for i, o in enumerate(options)] + [INSTRUCTION])
    return q


# ---------------------------------------------------------------- LAYER
def dep_paths(service, n):
    """All chains of n knock-on rules that start from a failing `service`."""
    if n == 0:
        return [[]]
    out = []
    for d in S.DEPENDENCY:
        if d["needs"] == service:
            out += [[d] + rest for rest in dep_paths(d["service"], n - 1)]
    return out


def derivations(root_service, target_rule, fired):
    """Number of chains of fired knock-on rules from the root's service to `target_rule`."""
    n = 1 if target_rule["needs"] == root_service else 0
    return n + sum(derivations(root_service, d, fired) for d in fired if d["service"] == target_rule["needs"])


def add_conds(fixed, rules, rng):
    for r in rules:
        for s, vals in r["cond"]:
            if s in fixed:
                if fixed[s] not in vals:
                    return False
            else:
                fixed[s] = rng.choice(vals)
    return True


def layer_candidate(step, layer, cat, rng):
    roots = [r for r in S.CONFIG if r["layer"] == layer]
    root = rng.choice(roots)
    paths = dep_paths(root["service"], step - 1)
    if not paths:
        return None
    path = rng.choice(paths)
    if category([root] + path) != cat or len({d["service"] for d in path} | {root["service"]}) != step:
        return None
    sv = rng.choice(list(root["table"]))
    bad = [v for v in W.DOMAIN[root["dst"]] if v not in root["table"][sv]]
    if not bad:
        return None
    fixed = {root["src"]: sv, root["dst"]: rng.choice(bad)}
    if not add_conds(fixed, [root] + path, rng):
        return None
    present = pick_present({s for r in [root] + path for s in r["systems"]}, rng)
    env = S.random_env(present, fixed, rng, rules=[r for r in S.CONFIG if r is not root])
    if env is None:
        return None
    d = S.diagnose(env, present)
    if [f["rule"] for f in d["root"]] != [root["id"]]:
        return None
    fired = [RB.BY_ID[f["rule"]] for f in d["knock_on"]]
    if path and (path[-1] not in fired or derivations(root["service"], path[-1], fired) != 1):
        return None
    reported = path[-1] if path else root
    n_show = max(rng.randint(8, 12), len(fixed))
    others = [k for k in env if k not in fixed]
    shown = {k: env[k] for k in list(fixed) + rng.sample(others, n_show - len(fixed))}
    picked = rng.sample(d["passing"], min(3, len(d["passing"])))
    passing = [s for s in W.SERVICE_IDS if s in picked]
    return {"type": "LAYER", "steps": step, "category": cat, "rules_used": [r["id"] for r in [root] + path],
            "systems_present": present, "shown": {k: shown[k] for k in ordered(shown)}, "env": env,
            "observation": {"failed_test": W.TEST_NAME[reported["service"]], "error": reported["error"],
                            "reported_rule": reported["id"], "passing_tests": [W.TEST_NAME[s] for s in passing]},
            "root_rule": root["id"], "key": ("LAYER", tuple(sorted(shown.items())), reported["id"])}


def layer_finish(q, rng):
    o = q["observation"]
    obs = "Observation: the %s fails with this message: \"%s\"." % (o["failed_test"], o["error"])
    if o["passing_tests"]:
        obs += " These checks pass: %s." % "; ".join(o["passing_tests"])
    body = [preamble(q["systems_present"], rng), "Relevant settings:"] + setting_lines(q["shown"]) + [
        "Only the relevant settings are listed; every setting that is not listed is set correctly. Exactly one "
        "misconfiguration exists, and it is among the listed settings.",
        obs + " No other checks were run.",
        "Question: at which OSI layer is the misconfiguration that causes this failure?"]
    layer = RB.BY_ID[q["root_rule"]]["layer"]
    return assemble(q, body, ["Layer %d" % i for i in range(1, 8)], layer - 1)


def layer_explain(q):
    out, rules = [], [RB.BY_ID[i] for i in q["rules_used"]]
    root, path = rules[0], rules[1:]
    for d in reversed(path):
        cond = (" (its condition holds: %s)" % ", ".join("%s = %s" % (s, q["shown"][s]) for s, _ in d["cond"])
                if d["cond"] else "")
        out.append("%s: a failing %s with this message is the knock-on symptom of this rule%s, so the %s must be "
                   "failing." % (d["id"], W.TEST_NAME[d["service"]], cond, W.TEST_NAME[d["needs"]]))
    atoms = ", ".join("%s = %s" % (s, q["shown"][s]) for s in RB.settings_of(root))
    out.append("%s: the listed settings violate this rule (%s; allowed for %s here: %s), which breaks the %s. It is a "
               "layer %d rule, so the misconfiguration is at layer %d." % (
                   root["id"], atoms, root["dst"], T.join_or(root["table"][q["shown"][root["src"]]]),
                   W.TEST_NAME[root["service"]], root["layer"], root["layer"]))
    return out


# ---------------------------------------------------------------- rule chains for CONFLICT and MATCH
def chains(k):
    """Simple paths of k config rules through the settings: [(settings s0..sk, rules r1..rk)]."""
    out = []

    def walk(settings, rules):
        if len(rules) == k:
            out.append((list(settings), list(rules)))
            return
        for r in S.CONFIG:
            if r in rules:
                continue
            for a, b in ((r["src"], r["dst"]), (r["dst"], r["src"])):
                if a == settings[-1] and b not in settings:
                    walk(settings + [b], rules + [r])

    for s in W.ALL_SETTINGS:
        walk([s], [])
    return out


def chain_conds(settings, rules):
    """{cond setting: allowed values} of a chain, or None if a cond setting is on the chain or the conds clash."""
    conds = {}
    for r in rules:
        for s, vals in r["cond"]:
            if s in settings:
                return None
            vals = [v for v in vals if v in conds.get(s, vals)]
            if not vals:
                return None
            conds[s] = vals
    return conds


def systems_of(rules):
    return {s for r in rules for s in r["systems"]}


def hop_sets(settings, rules, fixed):
    """Value sets along a chain: start {fixed[s0]}, each rule keeps the values of the next setting that it allows
    together with some value of the previous set (cond atoms taken from `fixed`)."""
    sets = [[fixed[settings[0]]]]
    for i, r in enumerate(rules):
        p, q = settings[i], settings[i + 1]
        keep = []
        for v in W.DOMAIN[q]:
            for u in sets[-1]:
                if not S.violated(r, dict(fixed, **{p: u, q: v})):
                    keep.append(v)
                    break
        sets.append(keep)
    return sets


def smaller_set(k, sufficient, must_read, present):
    """A rule set with fewer than k rules that is sufficient, or None. Only sets with a rule that reads one of
    `must_read` can be sufficient."""
    rules = [r for r in S.CONFIG if S.active(r, present)]
    for size in range(1, k):
        for combo in itertools.combinations(rules, size):
            if any(m in RB.settings_of(r) for r in combo for m in must_read) and sufficient(list(combo)):
                return [r["id"] for r in combo]
    return None


GENERIC_RULES = [r for r in S.CONFIG if r["category"] == G]


def conflict_cores():
    cores = []
    for k in STEPS:
        for settings, rules in chains(k):
            x, y = settings[0], settings[-1]
            if W.ORDER[x] > W.ORDER[y] or any(r["cond"] for r in rules):
                continue
            present = systems_of(rules)
            for a in W.DOMAIN[x]:
                for c in W.DOMAIN[y]:
                    pair = {x: a, y: c}
                    if S.feasible(rules, pair, present):
                        continue
                    if any(not S.feasible([r for r in rules if r is not skip], pair, present) for skip in rules):
                        continue
                    cores.append({"steps": k, "rules": rules, "settings": settings, "pair": pair,
                                  "category": category(rules)})
    return cores


def match_cores():
    cores = []
    for k in STEPS:
        for settings, rules in chains(k):
            target = settings[-1]
            if (W.system_of(target) == W.GATEWAY or len(W.DOMAIN[target]) < 4
                    or any(W.system_of(s) == W.GATEWAY for s in settings[1:-1])):
                continue
            conds = chain_conds(settings, rules)
            if conds is None:
                continue
            present = systems_of(rules)
            base = {s: vals[0] for s, vals in conds.items()}
            for a in W.DOMAIN[settings[0]]:
                fixed = dict(base, **{settings[0]: a})

                def values(rs):
                    return [v for v in W.DOMAIN[target] if S.feasible(rs, dict(fixed, **{target: v}), present)]

                got = values(rules)
                if len(got) != 1:
                    continue
                if any(len(values([r for r in rules if r is not skip])) == 1 for skip in rules):
                    continue
                cores.append({"steps": k, "rules": rules, "settings": settings, "source_value": a, "conds": conds,
                              "target": target, "answer": got[0], "category": category(rules)})
    return cores


# ---------------------------------------------------------------- CONFLICT
def conflict_candidate(core, rng):
    rules, (x, y) = core["rules"], (core["settings"][0], core["settings"][-1])
    hidden, pair, k = core["settings"][1:-1], core["pair"], core["steps"]
    present = pick_present(systems_of(rules), rng)
    env = S.random_env(present, {x: pair[x]}, rng)
    if env is None:
        return None
    pool = [s for s in env if s not in (x, y) and s not in hidden]
    near = [s for s in pool if any(s in RB.settings_of(r) and (x in RB.settings_of(r) or y in RB.settings_of(r))
                                   for r in S.CONFIG) and S.feasible(S.CONFIG, {s: env[s], y: pair[y]}, present)]
    fill = rng.sample(near, min(3, len(near)))
    n = rng.randint(8, 12)
    fill += rng.sample([s for s in pool if s not in fill], n - 2 - len(fill))
    listed = {s: env[s] for s in fill}
    listed.update(pair)
    if len({W.system_of(s) for s in listed}) < 3:
        return None
    if not S.feasible(S.CONFIG, {s: v for s, v in listed.items() if s != x}, present):
        return None                      # y's value clashes with something else: more than one conflict
    if S.feasible(S.CONFIG, pair, present):
        return None
    if smaller_set(k, lambda rs: not S.feasible(rs, pair, present), [x, y], present):
        return None
    if core["category"] == P and not S.feasible(GENERIC_RULES, pair, present):
        return None                      # the generic rules alone already prove it: not a proprietary question
    # settings for the wrong options: first those tied to x or y by a rule, then those of the same systems, then any
    related = [s for s in fill if s in near]
    same = [s for s in fill if s not in near and W.system_of(s) in (W.system_of(x), W.system_of(y))]
    others = [s for s in fill if s not in related and s not in same]
    for group in (related, same, others):
        rng.shuffle(group)
    f = (related + same + others)[:3]
    rng.shuffle(f)
    shape = rng.choice(["star", "cycle", "path"])
    if shape == "star":
        c = rng.choice([x, y])
        pairs = [(x, y)] + [(c, z) for z in f]
    elif shape == "cycle":
        pairs = [(x, y), (y, f[0]), (f[0], f[1]), (f[1], x)]
    else:
        j = rng.randrange(4)
        nodes = f[:j] + rng.sample([x, y], 2) + f[j:]
        pairs = [(x, y)] + [(nodes[i], nodes[i + 1]) for i in range(4) if i != j]
    wrong = pairs[1:]
    rng.shuffle(wrong)
    return {"type": "CONFLICT", "steps": k, "category": core["category"], "rules_used": [r["id"] for r in rules],
            "systems_present": present, "shown": {s: listed[s] for s in ordered(listed)}, "hidden": hidden,
            "pair": ordered([x, y]), "chain_settings": core["settings"], "option_shape": shape,
            "wrong_pairs": [ordered(p) for p in wrong], "key": ("CONFLICT", tuple(sorted(listed.items())))}


def conflict_finish(q, rng, position):
    pairs = list(q.pop("wrong_pairs"))
    pairs.insert(position, q["pair"])
    q["option_pairs"] = pairs
    body = [preamble(q["systems_present"], rng),
            "The following settings have been proposed. Settings that are not listed are still open and can be given "
            "any value."] + setting_lines(q["shown"]) + [
        "Exactly one pair of the listed settings can never work together, whatever values the open settings take.",
        "Question: which pair of settings is in conflict?"]
    return assemble(q, body, ["%s and %s" % tuple(p) for p in pairs], position)


def chain_explain(q, settings, last_line):
    rules = [RB.BY_ID[i] for i in q["rules_used"]]
    sets = hop_sets(settings, rules, q["shown"] if q["type"] == "MATCH" else dict(q["shown"]))
    out = []
    for i, r in enumerate(rules[:-1] if q["type"] == "CONFLICT" else rules):
        out.append("%s: with %s = %s, this rule leaves only %s = %s%s." % (
            r["id"], settings[i], T.join_or(sets[i]), settings[i + 1], T.join_or(sets[i + 1]),
            " (not listed, so it has to be set that way)" if settings[i + 1] in q.get("hidden", []) else ""))
    out.append(last_line(rules, sets))
    return out


def conflict_explain(q):
    s = q["chain_settings"]
    return chain_explain(q, s, lambda rules, sets: (
        "%s: with %s = %s, this rule does not allow %s = %s. So %s and %s cannot both stay as listed." % (
            rules[-1]["id"], s[-2], T.join_or(sets[-2]), s[-1], q["shown"][s[-1]], s[0], s[-1])))


# ---------------------------------------------------------------- MATCH
def match_candidate(core, rng):
    rules, settings, target, k = core["rules"], core["settings"], core["target"], core["steps"]
    hidden = settings[1:-1]
    present = pick_present(systems_of(rules), rng)
    fixed = {settings[0]: core["source_value"], target: core["answer"]}
    for s, vals in core["conds"].items():
        fixed[s] = rng.choice(vals)
    env = S.random_env(present, fixed, rng)
    if env is None:
        return None
    need = [s for s in fixed if s != target and W.system_of(s) != W.GATEWAY]
    pool = [s for s in env if W.system_of(s) != W.GATEWAY and s not in fixed and s not in hidden]
    extra = rng.sample(pool, max(0, rng.randint(5, 8) - len(need)))
    shown = {s: env[s] for s in W.SETTINGS_OF[W.GATEWAY] + need + extra}
    wrong = [v for v in W.DOMAIN[target] if v != core["answer"]]

    def sufficient(rs):
        return all(not S.feasible(rs, dict(shown, **{target: w}), present) for w in wrong)

    if not sufficient(rules) or smaller_set(k, sufficient, [target], present):
        return None
    if core["category"] == P and sufficient(GENERIC_RULES):
        return None
    return {"type": "MATCH", "steps": k, "category": core["category"], "rules_used": [r["id"] for r in rules],
            "systems_present": present, "shown": {s: shown[s] for s in ordered(shown)}, "hidden": hidden,
            "target": target, "answer_value": core["answer"], "chain_settings": settings,
            "wrong_values": rng.sample(wrong, 3), "key": ("MATCH", tuple(sorted(shown.items())), target)}


def match_finish(q, rng, position):
    options = list(q.pop("wrong_values"))
    options.insert(position, q["answer_value"])
    gw = {k: v for k, v in q["shown"].items() if W.system_of(k) == W.GATEWAY}
    other = {k: v for k, v in q["shown"].items() if W.system_of(k) != W.GATEWAY}
    body = [preamble(q["systems_present"], rng), "Settings on the %s side:" % W.PRODUCT] + setting_lines(gw) + [
        "Existing settings of the other systems:"] + setting_lines(other) + [
        "Settings that are not listed are still open and will be set to whatever is needed.",
        "Question: for everything to connect without any fault, which value must %s take?" % q["target"]]
    return assemble(q, body, options, position)


def match_explain(q):
    return chain_explain(q, q["chain_settings"], lambda rules, sets: (
        "Therefore %s must be %s; every other value breaks one of these rules." % (q["target"], q["answer_value"])))


# ---------------------------------------------------------------- the exam
def fill(name, cores, quota, candidate, rng, seen):
    """`quota` questions from `cores`, going round the (shuffled) cores so that they are used evenly."""
    cores = list(cores)
    rng.shuffle(cores)
    out, rounds = [], 0
    while len(out) < quota:
        rounds += 1
        if not cores or rounds > 60:
            raise RuntimeError("%s: only %d of %d questions could be generated" % (name, len(out), quota))
        for core in cores:
            if len(out) == quota:
                break
            q = candidate(core, rng)
            if q is not None and q["key"] not in seen:
                seen.add(q["key"])
                out.append(q)
    return out


def positions(rng, n_options, n=3 * PER_CELL):
    pos = [i % n_options for i in range(n)]
    rng.shuffle(pos)
    return pos


def generate():
    """The 360 DEV questions (without prompts (b) and (c); build_exam adds them)."""
    questions, seen = [], set()
    # LAYER
    rng = rng_for("layer")
    for step in STEPS:
        for layer in range(1, 8):
            n = LAYER_CELLS[step][layer - 1]
            for cat, quota in ((G, n // 2), (P, n - n // 2)):
                got, tries = 0, 0
                while got < quota:
                    tries += 1
                    if tries > 4000:
                        raise RuntimeError("LAYER step %d layer %d %s: %d of %d" % (step, layer, cat, got, quota))
                    q = layer_candidate(step, layer, cat, rng)
                    if q is not None and q["key"] not in seen:
                        seen.add(q["key"])
                        questions.append(layer_finish(q, rng))
                        got += 1
    # CONFLICT and MATCH
    for name, cores, candidate, finish in (("CONFLICT", conflict_cores(), conflict_candidate, conflict_finish),
                                           ("MATCH", match_cores(), match_candidate, match_finish)):
        rng = rng_for(name.lower())
        batch = []
        for step in STEPS:
            for cat in (G, P):
                quota = GENERIC_QUOTA[name][step] if cat == G else PER_CELL - GENERIC_QUOTA[name][step]
                pool = [c for c in cores if c["steps"] == step and c["category"] == cat]
                batch += fill("%s step %d %s" % (name, step, cat), pool, quota, candidate, rng, seen)
        for q, pos in zip(batch, positions(rng, 4)):
            questions.append(finish(q, rng, pos))
    count = {}
    for q in questions:
        count[q["type"]] = count.get(q["type"], 0) + 1
        q["id"] = "%s-%03d" % (q["type"], count[q["type"]])
        q["explanation"] = {"LAYER": layer_explain, "CONFLICT": conflict_explain, "MATCH": match_explain}[q["type"]](q)
    for q in questions:
        del q["key"]
    return questions
