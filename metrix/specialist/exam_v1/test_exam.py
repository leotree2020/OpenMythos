"""SANDBOX: not evidence.

exam_v1 - tests (CPU; no model, no TEST):

    python -m pytest -q -p no:cacheprovider metrix/specialist/exam_v1/test_exam.py
"""
import ast
import hashlib
import ipaddress
import itertools
import json
import os
import random
import re
import subprocess
import sys
import types
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(HERE))

import world as W          # noqa: E402
import rulebook as RB      # noqa: E402
import solver as S         # noqa: E402
import texts as T          # noqa: E402
import questions as Q      # noqa: E402
import quality as QL       # noqa: E402
import build_exam as B     # noqa: E402

GENERATED = ["data/settings.json", "data/rules.json", "data/RULE_MANUAL.md", "data/SETTINGS_GUIDE.md",
             "data/train_rules.jsonl", "data/dev_questions.jsonl", "data/SEED.json", "reports/quality.json",
             "reports/QUALITY_REPORT.md", "SAMPLES.md"]


@pytest.fixture(scope="module")
def questions():
    raw = (HERE / "data/dev_questions.jsonl").read_bytes()
    return [json.loads(line) for line in raw[:-1].split(b"\n")]


# ---------------------------------------------------------------- world and rule base (part A)
def test_world_shape():
    roles = " ".join(W.ROLE.values())
    for word in ("DNS", "firewall", "router", "tunnel", "proxy", "PAC", "TLS inspection", "certificates",
                 "identity provider", "single sign-on", "time synchronization", "directory", "groups",
                 "endpoint agent", "log forwarding"):
        assert word in roles
    for s in W.SYSTEM_IDS:
        assert 4 <= len(W.SETTINGS_OF[s]) <= 8
        for k in W.SETTINGS_OF[s]:
            assert len(W.DOMAIN[k]) >= 2 and len(set(W.DOMAIN[k])) == len(W.DOMAIN[k])


def test_rule_base_counts():
    assert RB.validate()
    assert len(RB.RULES) >= 40
    per_layer = {n: sum(r["layer"] == n for r in RB.RULES) for n in range(1, 8)}
    assert all(per_layer[n] >= 1 for n in per_layer) and all(per_layer[n] >= 6 for n in (3, 4, 7))
    assert sum(r["category"] == RB.G for r in RB.RULES) >= 20
    assert sum(r["category"] == RB.P for r in RB.RULES) >= 15
    assert all(1 <= len(r["systems"]) <= 3 for r in RB.RULES)
    assert len({T.section(r) for r in RB.RULES}) == len(RB.RULES)


def test_no_environment_is_impossible():
    rng = random.Random(7)
    for _ in range(200):
        present = rng.sample(W.OTHER_SYSTEMS, rng.randint(6, 10))
        env = S.random_env(present, {}, rng)
        d = S.diagnose(env, present)
        assert not d["root"] and not d["knock_on"] and not d["broken"]


def env_with(rule, atoms, rng, present=None):
    """A complete environment over all systems that contains `atoms` and violates no config rule other than
    (possibly) `rule`."""
    present = present or W.OTHER_SYSTEMS
    return S.random_env(present, atoms, rng, rules=[r for r in S.CONFIG if r is not rule])


@pytest.mark.parametrize("rule", S.CONFIG, ids=lambda r: r["id"])
def test_config_rule_positive_and_negative(rule):
    """Every (src value, dst value) of the rule: violated exactly where the rule base says, with its symptom and
    layer, and as the only root fault; never when a cond atom is false."""
    rng = random.Random(int(rule["id"][-3:]))
    seen = {True: 0, False: 0}
    for sv in W.DOMAIN[rule["src"]]:
        for dv in W.DOMAIN[rule["dst"]]:
            expect = sv in rule["table"] and dv not in rule["table"][sv]
            atoms = {s: vals[0] for s, vals in rule["cond"]}
            atoms.update({rule["src"]: sv, rule["dst"]: dv})
            env = env_with(rule, atoms, rng)
            if env is None:          # the combination is excluded by other rules; nothing to compare
                continue
            d = S.diagnose(env, W.OTHER_SYSTEMS)
            seen[expect] += 1
            if not expect:
                assert not d["root"]
                continue
            assert len(d["root"]) == 1
            f = d["root"][0]
            assert (f["rule"], f["layer"], f["category"]) == (rule["id"], rule["layer"], rule["category"])
            assert f["error"] == rule["error"] and f["failed_test"] == W.TEST_NAME[rule["service"]]
            assert rule["service"] in d["broken"] and rule["service"] not in d["passing"]
            for s, vals in rule["cond"]:          # the same settings with the cond atom false: no fault
                other = [v for v in W.DOMAIN[s] if v not in vals]
                env2 = env_with(rule, dict(atoms, **{s: other[0]}), rng)
                if env2 is not None:
                    assert not S.diagnose(env2, W.OTHER_SYSTEMS)["root"]
            absent = [s for s in W.OTHER_SYSTEMS if s not in rule["systems"]]
            if len(absent) < len(W.OTHER_SYSTEMS):   # a system of the rule is missing: the rule is not active
                gone = [s for s in rule["systems"] if s != W.GATEWAY][0]
                rest = [s for s in W.OTHER_SYSTEMS if s != gone]
                sub = {k: v for k, v in env.items() if W.system_of(k) != gone}
                assert rule["id"] not in [x["rule"] for x in S.diagnose(sub, rest)["root"]]
    assert seen[True] >= 1 and seen[False] >= 1


@pytest.mark.parametrize("rule", S.DEPENDENCY, ids=lambda r: r["id"])
def test_dependency_rule_positive_and_negative(rule):
    """The knock-on rule fires when its cond holds and the check it needs is failing, with its symptom; it does not
    fire when the cond is false or when nothing is failing."""
    rng = random.Random(int(rule["id"][-3:]))
    cond = {s: vals[0] for s, vals in rule["cond"]}
    fired = 0
    for root in S.CONFIG:
        if root["service"] != rule["needs"]:
            continue
        for sv in root["table"]:
            bad = [v for v in W.DOMAIN[root["dst"]] if v not in root["table"][sv]]
            atoms = {s: vals[0] for s, vals in root["cond"]}
            atoms.update({root["src"]: sv})
            if not bad or any(k in atoms and atoms[k] != v for k, v in cond.items()):
                continue
            atoms.update(cond)
            if root["dst"] in atoms and atoms[root["dst"]] not in bad:
                continue
            atoms.setdefault(root["dst"], bad[0])
            env = env_with(root, atoms, rng)
            if env is None:
                continue
            d = S.diagnose(env, W.OTHER_SYSTEMS)
            got = [f for f in d["knock_on"] if f["rule"] == rule["id"]]
            assert len(got) == 1 and got[0]["error"] == rule["error"] and got[0]["layer"] == rule["layer"]
            assert got[0]["failed_test"] == W.TEST_NAME[rule["service"]] and got[0]["because"] == rule["needs"]
            assert rule["service"] in d["broken"]
            fired += 1
            for s, vals in rule["cond"]:
                other = [v for v in W.DOMAIN[s] if v not in vals]
                if s in RB.settings_of(root):
                    continue
                env2 = env_with(root, dict(atoms, **{s: other[0]}), rng)
                if env2 is not None:
                    d2 = S.diagnose(env2, W.OTHER_SYSTEMS)
                    assert rule["id"] not in [f["rule"] for f in d2["knock_on"]]
    assert fired >= 1
    clean = S.random_env(W.OTHER_SYSTEMS, cond, rng)
    assert clean is not None and not S.diagnose(clean, W.OTHER_SYSTEMS)["knock_on"]


def test_solver_hand_written_cases():
    """Expected results written by hand, not read from the rule base."""
    rng = random.Random(3)
    base = S.random_env(W.OTHER_SYSTEMS, {"gateway.relay_lane": "amber", "uplink.duplex": "full",
                                          "gateway.steering_mode": "tunnel", "gateway.auth_method": "saml",
                                          "gateway.tunnel_proto": "gre", "idp.assertion_ttl": "60s"}, rng)
    assert S.diagnose(base, W.OTHER_SYSTEMS)["root"] == []

    def root(change):
        d = S.diagnose(dict(base, **change), W.OTHER_SYSTEMS)
        return [(f["layer"], f["category"], f["failed_test"]) for f in d["root"]], d

    got, d = root({"router.wan_duplex": "auto"})
    assert got == [(1, "generic", "uplink link-state check")]
    assert "the next hop does not answer address resolution, so no IP packet leaves the site" in [
        f["error"] for f in d["knock_on"]]                      # layer 1 fault seen two checks further up
    assert {"link", "l2", "path", "tunnel", "relay"} <= set(d["broken"])
    got, _ = root({"firewall.relay_prefix": "203.0.113.64/26"})
    assert got == [(3, "proprietary", "IP path check to the relay address")]
    got, _ = root({"firewall.tunnel_permit": "ip_proto_50"})   # GRE is IP protocol 47
    assert got == [(3, "generic", "site tunnel check")]
    got, _ = root({"firewall.egress_tcp_set": "80_443"})       # lane amber needs TCP 7443
    assert got == [(4, "proprietary", "relay session check")]
    got, _ = root({"idp.protocol": "oidc", "idp.binding": "http_redirect", "agent.enroll_mode": "device_code"})
    assert (7, "generic", "single sign-on check") in got
    got, _ = root({"ntp.max_skew": "unbounded"})
    assert got == [(7, "generic", "single sign-on check")]


def test_solver_against_second_implementation():
    """diagnose against a separate evaluation of data/rules.json on random, mostly faulty environments."""
    rules = json.loads((HERE / "data/rules.json").read_text(encoding="utf-8"))["rules"]
    rng = random.Random(11)
    for _ in range(400):
        present = rng.sample(W.OTHER_SYSTEMS, rng.randint(6, 10))
        env = {k: rng.choice(W.DOMAIN[k]) for s in present + [W.GATEWAY] for k in W.SETTINGS_OF[s]}
        on = [r for r in rules if all(s == "gateway" or s in present for s in r["systems"])]
        hold = [r for r in on if all(env[s] in vals for s, vals in r["cond"])]
        root = [r["id"] for r in hold if r["kind"] == "config" and env[r["src"]] in r["table"]
                and env[r["dst"]] not in r["table"][env[r["src"]]]]
        broken = {r["service"] for r in rules if r["id"] in root}
        knock = set()
        for _ in range(len(rules)):
            for r in hold:
                if r["kind"] == "dependency" and r["needs"] in broken:
                    knock.add(r["id"])
                    broken.add(r["service"])
        d = S.diagnose(env, present)
        assert [f["rule"] for f in d["root"]] == root
        assert {f["rule"] for f in d["knock_on"]} == knock and set(d["broken"]) == broken


# ---------------------------------------------------------------- questions (part B) and quality (part C)
def test_counts_and_positions(questions):
    assert len(questions) == 360 and len({q["id"] for q in questions}) == 360
    for t in QL.TYPES:
        qs = [q for q in questions if q["type"] == t]
        assert len(qs) == 120
        assert [sum(q["steps"] == s for q in qs) for s in (1, 2, 3)] == [40, 40, 40]
        assert sum(q["category"] == "proprietary" for q in qs) >= 50
        assert sum(q["category"] == "generic" for q in qs) >= 40
        n = 7 if t == "LAYER" else 4
        assert all(len(q["options"]) == n for q in qs)
        pos = [sum(q["answer_index"] == i for q in qs) for i in range(n)]
        assert max(pos) - min(pos) <= 2
        for q in qs:
            assert 6 <= len(q["systems_present"]) <= 10 and "gateway" not in q["systems_present"]
            assert q["prompt_a"].endswith(Q.INSTRUCTION) and q["prompt_b"].endswith(q["prompt_a"])
            assert q["prompt_c"].endswith(q["prompt_a"]) and len(q["explanation"]) == q["steps"] + (t == "MATCH")
            assert all(T.section(RB.BY_ID[i]) in q["prompt_b"] for i in q["rules_used"])
    assert [q["options"] for q in questions if q["type"] == "LAYER"] == [["Layer %d" % i for i in range(1, 8)]] * 120


def test_every_question_has_exactly_one_correct_option(questions):
    for q in questions:
        holds, problems = QL.options_that_hold(q)
        assert holds == [q["answer_index"]] and not problems, q["id"]
        assert q["answer"] == Q.LETTERS[q["answer_index"]]


def test_steps_equal_rules_needed(questions):
    for q in questions:
        assert QL.step_problems(q) == [], q["id"]


def test_step_check_detects_a_wrong_label(questions):
    """The step check is not vacuous: a 2-step question relabelled, or given a superfluous rule, is reported."""
    q = dict(next(x for x in questions if x["type"] == "MATCH" and x["steps"] == 2))
    assert QL.step_problems(dict(q, steps=3))
    extra = next(r["id"] for r in S.CONFIG if r["id"] not in q["rules_used"] and r["category"] == q["category"])
    assert QL.step_problems(dict(q, steps=3, rules_used=q["rules_used"] + [extra]))
    assert QL.step_problems(dict(q, steps=1, rules_used=q["rules_used"][:1]))
    c = dict(next(x for x in questions if x["type"] == "CONFLICT" and x["steps"] == 3))
    assert QL.step_problems(dict(c, steps=2, rules_used=c["rules_used"][:2]))
    m = next(x for x in questions if x["type"] == "MATCH" and x["steps"] == 3)
    open_ended = dict(m, shown={k: v for k, v in m["shown"].items() if k != m["chain_settings"][0]
                                and not k.startswith("gateway.")})
    holds, problems = QL.options_that_hold(open_ended)          # without the chain's start nothing is forced
    assert len(holds) > 1 and problems
    for t in QL.TYPES:
        x = next(y for y in questions if y["type"] == t)
        assert QL.options_that_hold(x)[0] != [(x["answer_index"] + 1) % len(x["options"])]


def test_quality_report(questions):
    rep = QL.check_all(questions)
    assert rep["ok"] and rep["c3_stop"] == []
    assert rep["c4_duplicates"]["identical_prompt_a"] == 0
    assert rep["c4_duplicates"]["identical_without_first_sentence"] == 0
    assert not rep["c2_leak"]["problems"]
    for t in QL.TYPES:
        assert all(v <= QL.SHORTCUT_LIMIT[t] for v in rep["types"][t]["c3_shortcut_accuracy"].values())
    assert rep == json.loads((HERE / "reports/quality.json").read_text(encoding="utf-8"))


def test_retrieval_is_rag_py(questions):
    """The retrieval of prompt (c) is metrix_e2b.rag's: its `words` and `Library` are taken from the source file
    (the module itself imports the evaluation code) and run on the manual sections."""
    src = (REPO / "metrix/e2b/src/metrix_e2b/rag.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    keep = [n for n in tree.body if getattr(n, "name", None) in ("words", "Library")]
    assert len(keep) == 2
    ns = {"re": re, "ImplementationFail": RuntimeError}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "rag.py", "exec"), ns)
    rag = types.SimpleNamespace(top_k=T.TOP_K, word_pattern=T.WORD_PATTERN)
    sys.path.insert(0, str(REPO / "metrix/e2b/src"))
    from metrix_e2b import frozen as FZ
    k = json.loads((REPO / "metrix/e2b/ARM_SPACE.json").read_text(encoding="utf-8"))["references"]["RAG"]
    assert "first %d" % T.TOP_K in k["selection"] and "[0-9a-z]+" in k["words"]
    mine = T.Library()
    theirs = ns["Library"]([{"text": t} for t in mine.texts], rag)
    for q in questions:
        idx = theirs.retrieve(q["prompt_a"])
        assert idx == mine.retrieve(q["prompt_a"]) and len(idx) == 4
        assert [mine.ids[i] for i in idx] == q["retrieval"]["retrieved"]
        assert q["prompt_c"] == ("Reference material (retrieved from the rule manual):\n\n"
                                 + "\n\n".join(mine.texts[i] for i in idx) + "\n\n" + q["prompt_a"])
        assert q["retrieval"]["hit_all"] == all(i in q["retrieval"]["retrieved"] for i in q["rules_used"])
    assert FZ.jsonl_bytes(questions) == (HERE / "data/dev_questions.jsonl").read_bytes()


# ---------------------------------------------------------------- reproducibility, wording, format (part D)
def test_same_seed_same_bytes(tmp_path):
    outs = []
    for seed in ("1", "2"):
        out = tmp_path / seed
        env = dict(os.environ, PYTHONHASHSEED=seed)
        r = subprocess.run([sys.executable, str(HERE / "build_exam.py"), "--out", str(out)], env=env,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        outs.append(out)
    for rel in GENERATED:
        a, b = (outs[0] / rel).read_bytes(), (outs[1] / rel).read_bytes()
        assert a == b, rel
        assert a == (HERE / rel).read_bytes(), "%s in the repository is not what the code generates" % rel


def text_files():
    out = []
    for p in sorted(HERE.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix in (".md", ".json", ".jsonl", ".py", ".txt"):
            out.append(p)
    return out


def test_banned_words():
    words = [w.strip().lower() for w in (HERE / "banned_words.txt").read_text(encoding="utf-8").split("\n")
             if w.strip() and not w.startswith("#")]
    assert len(words) >= 60 and len(set(words)) == len(words)
    pattern = re.compile(r"(?<![0-9a-z])(%s)(?![0-9a-z])" % "|".join(re.escape(w) for w in words))
    assert pattern.search("a %s box" % words[0]) and not pattern.search("x%sx" % words[0])
    files = [p for p in text_files() if p.name != "banned_words.txt"]
    assert len(files) >= 15
    for p in files:
        hit = pattern.search(p.read_text(encoding="utf-8").lower())
        assert hit is None, "%s: %s" % (p.name, hit.group(0))


IPV4 = re.compile(r"(?<![0-9.])(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})(?:/(\d{1,2}))?(?![0-9.])")
IPV6 = re.compile(r"(?<![0-9a-f:])((?:[0-9a-f]{1,4}:){2,7}[0-9a-f:]*|(?:[0-9a-f]{1,4})?::[0-9a-f:]+)(?![0-9a-z])")
HOST = re.compile(r"(?<![0-9a-z_.-])((?:[a-z0-9-]+\.)+(?:com|net|org|io|co|jp|de|uk|us|cn|biz|info|dev|app|cloud|"
                  r"local|lan|corp|internal|example|test|invalid))(?![0-9a-z_-])")
DOC_V4 = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]


def test_addresses_and_domains_are_reserved_ones():
    assert IPV4.search("at 10.1.2.3 now") and HOST.search("see www.sample.org ") and IPV6.search(" fe80::1 ")
    found = {"v4": 0, "host": 0}
    names = GENERATED + ["OWNER_MESSAGE.md", "README.md"]
    for rel in names:
        text = (HERE / rel).read_text(encoding="utf-8").lower()
        for m in IPV4.finditer(text):
            addr = ipaddress.ip_address(m.group(1))
            assert any(addr in n for n in DOC_V4), "%s: %s" % (rel, m.group(0))
            found["v4"] += 1
        for m in IPV6.finditer(text):
            if re.fullmatch(r"(\d{1,2}:){2}\d{1,2}", m.group(1)):        # a clock time
                continue
            assert ipaddress.ip_address(m.group(1)) in ipaddress.ip_network("2001:db8::/32"), "%s: %s" % (rel, m.group(0))
        for m in HOST.finditer(text):
            name = m.group(1)
            if name in ("claude.ai",) or (HERE / name).exists() or name.endswith((".json", ".md", ".py")):
                continue
            assert name.endswith(".example") or name in ("example.com", "example.net", "example.org"), "%s: %s" % (
                rel, name)
            found["host"] += 1
    assert found["v4"] > 100 and found["host"] >= 360


def test_training_sentences_have_e2b_format():
    sys.path.insert(0, str(REPO / "metrix/e2b/src"))
    from metrix_e2b import frozen as FZ
    raw = (HERE / "data/train_rules.jsonl").read_bytes()
    rows = FZ.parse_jsonl(raw)
    assert FZ.jsonl_bytes(rows) == raw                       # E2B's canonical JSONL
    assert [r["fact_id"] for r in rows] == [r["id"] for r in RB.RULES]
    for row, rule in zip(rows, RB.RULES):
        assert sorted(row) == ["fact_id", "template_id", "text"]      # the keys of E2B's train_F.jsonl rows
        assert all(isinstance(v, str) for v in row.values())
        text = row["text"]
        assert text == T.training_sentence(rule) and "\n" not in text and text.endswith(".")
        assert rule["error"] in text and "OSI layer %d" % rule["layer"] in text and "VQ-R" not in text
    build = (REPO / "metrix/e2b/src/metrix_e2b/data.py").read_text(encoding="utf-8")
    assert 'out.append({"fact_id": f["fact_id"], "template_id": t["template_id"], "text": fill(t, f)})' in build


def test_manual_and_machine_readable_agree():
    rules = json.loads((HERE / "data/rules.json").read_text(encoding="utf-8"))["rules"]
    manual = (HERE / "data/RULE_MANUAL.md").read_text(encoding="utf-8")
    assert [r["id"] for r in rules] == [r["id"] for r in RB.RULES]
    assert manual.count("\n## VQ-R") == len(rules)
    for r in rules:
        assert r["section"] == T.section(RB.BY_ID[r["id"]])
        for line in r["section"].split("\n"):
            assert line in manual
    settings = json.loads((HERE / "data/settings.json").read_text(encoding="utf-8"))
    guide = (HERE / "data/SETTINGS_GUIDE.md").read_text(encoding="utf-8")
    for s in settings["systems"]:
        for k in s["settings"]:
            assert "`%s`" % k["id"] in guide and W.DOMAIN[k["id"]] == k["values"]
    seed = json.loads((HERE / "data/SEED.json").read_text(encoding="utf-8"))
    assert seed["DEV_SEED"] == Q.DEV_SEED and seed["split"] == "DEV"
    assert not [p for p in HERE.rglob("*") if "test" in p.name.lower() and p.name != "test_exam.py"
                and "__pycache__" not in p.parts and p.name != "test_output.txt"]


def test_readme_hashes():
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    for rel in GENERATED + ["world.py", "rulebook.py", "solver.py", "texts.py", "questions.py", "quality.py",
                            "build_exam.py", "test_exam.py", "banned_words.txt", "OWNER_MESSAGE.md"]:
        if rel == "test_exam.py":
            continue
        digest = hashlib.sha256((HERE / rel).read_bytes()).hexdigest()
        assert "| `%s` | `%s` |" % (rel, digest) in readme, rel
