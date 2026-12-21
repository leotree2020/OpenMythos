"""SANDBOX: not evidence.

exam_v1 - the solver. Everything that is called "correct" in the exam comes from here.

  diagnose(env, present)       the rules violated by a complete environment: root faults (config rules), knock-on
                               faults (dependency rules, to a fixpoint), each with its symptom and layer.
  find(rules, fixed, present)  a constraint search: an assignment of the open settings under which none of the given
                               config rules is violated, or None. Used for "can these settings connect at all".

An environment is {"<system>.<setting>": value} over the settings of the systems in `present` (the gateway is always
present). A rule is active only if all its systems are present.
"""
import world as W
import rulebook as RB

CONFIG = [r for r in RB.RULES if r["kind"] == "config"]
DEPENDENCY = [r for r in RB.RULES if r["kind"] == "dependency"]


def active(rule, present):
    return all(s == W.GATEWAY or s in present for s in rule["systems"])


def cond_holds(rule, env):
    return all(env[s] in vals for s, vals in rule["cond"])


def violated(rule, env):
    """A config rule on an assignment that contains all its settings."""
    if not cond_holds(rule, env):
        return False
    allowed = rule["table"].get(env[rule["src"]])
    return allowed is not None and env[rule["dst"]] not in allowed


def symptom(rule):
    return {"failed_test": W.TEST_NAME[rule["service"]], "service": rule["service"], "error": rule["error"]}


def diagnose(env, present):
    """{"root": [fault], "knock_on": [fault], "broken": [service ids], "passing": [service ids]}; a fault is
    {"rule", "layer", "category", "service", "failed_test", "error"} (+ "because": the failing check a knock-on fault
    follows from). Faults are in rule order."""
    present = set(present) | {W.GATEWAY}
    for s in present:
        for k in W.SETTINGS_OF[s]:
            if env.get(k) not in W.DOMAIN[k]:
                raise ValueError("environment: %s = %r is not a value of the setting" % (k, env.get(k)))
    root, broken = [], set()
    for r in CONFIG:
        if active(r, present) and violated(r, env):
            root.append(dict(symptom(r), rule=r["id"], layer=r["layer"], category=r["category"]))
            broken.add(r["service"])
    fired, changed = [], True
    while changed:
        changed = False
        for r in DEPENDENCY:
            if r["id"] in fired or not active(r, present):
                continue
            if r["needs"] in broken and cond_holds(r, env):
                fired.append(r["id"])
                broken.add(r["service"])
                changed = True
    knock = [dict(symptom(r), rule=r["id"], layer=r["layer"], category=r["category"], because=r["needs"])
             for r in DEPENDENCY if r["id"] in fired]
    exists = [s for s in W.SERVICE_IDS if W.SERVICE_HOME[s] in present]
    return {"root": root, "knock_on": knock, "broken": [s for s in W.SERVICE_IDS if s in broken],
            "passing": [s for s in exists if s not in broken]}


def violated_in_partial(shown, present):
    """The active config rules all of whose settings are in `shown` and which `shown` violates."""
    return [r for r in CONFIG if active(r, present) and all(s in shown for s in RB.settings_of(r)) and violated(r, shown)]


def find(rules, fixed, present, rng=None):
    """An assignment (fixed + the open settings that the given config rules read) under which none of `rules` is
    violated, or None. `rng`: random value order (a random solution); None: domain order."""
    present = set(present) | {W.GATEWAY}
    rules = [r for r in rules if r["kind"] == "config" and active(r, present)]
    assign = dict(fixed)
    dom, by_var = {}, {}
    for r in rules:
        for s in RB.settings_of(r):
            by_var.setdefault(s, []).append(r)
            if s not in assign and s not in dom:
                dom[s] = list(W.DOMAIN[s])
    order = sorted(dom, key=W.ORDER.get)
    if rng is not None:
        for s in order:
            rng.shuffle(dom[s])

    def propagate(rs, saved):
        for r in rs:
            un = [u for u in RB.settings_of(r) if u not in assign]
            if not un:
                if violated(r, assign):
                    return False
            elif len(un) == 1:
                u, keep = un[0], []
                for x in dom[u]:
                    assign[u] = x
                    if not violated(r, assign):
                        keep.append(x)
                    del assign[u]
                if len(keep) < len(dom[u]):
                    saved.append((u, dom[u]))
                    dom[u] = keep
                    if not keep:
                        return False
        return True

    def undo(saved):
        for u, d in reversed(saved):
            dom[u] = d

    def search():
        best = None
        for s in order:
            if s not in assign and (best is None or len(dom[s]) < len(dom[best])):
                best = s
        if best is None:
            return True
        for val in dom[best]:
            assign[best] = val
            saved = []
            if propagate(by_var[best], saved) and search():
                return True
            undo(saved)
            del assign[best]
        return False

    saved = []
    if not propagate(rules, saved):
        return None
    return assign if search() else None


def feasible(rules, fixed, present):
    return find(rules, fixed, present) is not None


def random_env(present, fixed, rng, rules=None):
    """A complete random environment over `present` that contains `fixed` and violates none of `rules` (default: all
    config rules), or None."""
    present = [s for s in W.SYSTEM_IDS if s in set(present) | {W.GATEWAY}]
    got = find(CONFIG if rules is None else rules, fixed, present, rng)
    if got is None:
        return None
    env = {}
    for s in present:
        for k in W.SETTINGS_OF[s]:
            env[k] = got[k] if k in got else rng.choice(W.DOMAIN[k])
    return env
