"""Part D (protocol section 5 table, 6.2-6.4 rule 9, 6.3 two-stage checks, 6.9; TARGET_SPACE.json acquisition_check):
(0) static reading of evaluate.acquisition_check / smoke_subset (audited tree) and the auditor's own determination
    of the learned set from the manifests and the data files: formal mode scores exactly the 240 learned facts'
    DEV-QA questions (480 x 4 candidates), no unread, TRAIN closed book, D1, D2, EM;
(1) every check of the smoke (main runs, L selection, GPU trial runs of both smoke repositories): fact_scores only
    learned facts, equal to the smoke_subset reduction (first eval_units = 1 fact of each exposure x stratum group);
(2) a_q_measured (smoke) / a_q (trial) == mean of the per-fact Scores (exact); designed a_q == min(480, 6q + c)/480;
(3) check steps of every run against the two-stage rule (coarse 15 until the first a_q >= 0.50, then every 3, stop
    at a_q >= 0.80 or the check at 240), with the recorded (designed) a_q; q0 and the stop step against the records.
data-auditor; independent; standard library only."""
import json
import os
import re
import sys
from fractions import Fraction as Fr

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc1_r1_lib import (TREE, FREEZE, V1B, SMOKE_WORK, git_blob, git_text, read_jsonl, header, Tally,  # noqa
                                clone_dirs, repo_json, frac)

header("da_impl_wc1_r1_d_acquisition.py")
T = Tally()
SWITCH, T80 = Fr("0.50"), Fr("0.80")
COARSE, FINE, SMAX = 15, 3, 240

print("== D0a. static reading: evaluate.py acquisition_check and smoke_subset, mode.py (audited tree)")
ev = git_text(TREE, V1B + "/src/metrix_e1v1b/evaluate.py")
lines = ev.split("\n")


def func(name, text_lines):
    i = next(k for k, ln in enumerate(text_lines) if ln.startswith("def %s(" % name))
    j = next((k for k in range(i + 1, len(text_lines)) if text_lines[k].startswith(("def ", "class ", "# ---"))),
             len(text_lines))
    return i + 1, j, "\n".join(text_lines[i:j])


a0, a1, acq = func("acquisition_check", lines)
s0, s1, sub = func("smoke_subset", lines)
print("  evaluate.py:%d-%d acquisition_check; evaluate.py:%d-%d smoke_subset" % (a0, a1, s0, s1))
body = [ln for ln in acq.split("\n") if not ln.strip().startswith(('"""', "learned facts", "autocast", "(TARGET", "\"fact"))]
code = "\n".join(ln for ln in acq.split("\n")[acq.split("\n").index(next(l for l in acq.split("\n") if l.strip().startswith("from . import stats"))):])
print("  acquisition_check code after the docstring:")
for ln in code.split("\n"):
    print("    | " + ln)
checks = [
    ("reduces only through smoke_subset", "data = smoke_subset(data, mode, ev)" in code),
    ("learned = facts with exposure == 'learned'", 'learned = [f["fact_id"] for f in facts if f["exposure"] == "learned"]' in code),
    ("questions = dev_qa.jsonl rows whose fact is learned", 'questions = [q for q in data["dev_qa.jsonl"] if q["fact_id"] in keep]' in code),
    ("scored with score_qa only (4 candidates of candidates.json)", 'score_qa(model, tok, questions, data["candidates.json"], facts' in code),
    ("a_q = S.acc(scores, learned) (mean of per-fact Score over the learned facts)", 'S.acc(scores, learned)' in code),
    ("no score_cb / general_nll / score_d2 / em / score_s_mapping call",
     not re.search(r"\b(score_cb|general_nll|score_d2|em|score_s_mapping)\(", code)),
    ("no other data file read", set(re.findall(r'data\["([^"]+)"\]', code)) == {"facts.jsonl", "dev_qa.jsonl", "candidates.json"}),
]
for lab, ok in checks:
    T.true(lab, ok, width=90)
print("  smoke_subset first lines:")
for ln in sub.split("\n")[4:8]:
    print("    | " + ln)
T.true("smoke_subset returns data unchanged unless mode.smoke and eval_units is not None",
       "if not mode.smoke or mode.eval_units is None:\n        return data" in sub, width=90)
T.true("smoke_subset keeps the first n facts of each (exposure, stratum) in file order",
       'g = (f["exposure"], f["stratum"])' in sub and "if seen.get(g, 0) < n:" in sub, width=90)
md = git_text(TREE, V1B + "/src/metrix_e1v1b/mode.py")
m0 = md.index("def __post_init__")
post = md[m0:md.index("@property", m0)]
print("  mode.py RunMode.__post_init__ (formal mode refuses steps_per_pass / eval_units):")
for ln in post.split("\n")[:10]:
    print("    | " + ln)
T.true("formal mode: no smoke reduction accepted (given -> ValueError)",
       re.search(r"if self\.name == FORMAL:\n\s+if given:\n\s+raise ValueError", post) is not None, width=90)
st = git_text(TREE, V1B + "/src/metrix_e1v1b/stats.py")
a = st[st.index("def acc(scores, fact_ids):"):]
a = a[:a.index("\ndef ", 5)]
T.true("stats.acc = exact sum of Fraction(Score) / number of facts",
       "return sum((Fraction(scores[f]) for f in fact_ids), Fraction(0)) / len(fact_ids)" in a, width=90)
fs = st[st.index("def fact_scores("):]
fs = fs[:fs.index("\ndef ", 5)]
T.true("stats.fact_scores = correct questions / questions per fact (Fraction)",
       "Fraction(num[f], den[f])" in fs, width=90)
pipe = git_text(TREE, V1B + "/src/metrix_e1v1b/pipeline.py")
k = pipe.index("    def acquisition_check(self, spec, event):")
pa = pipe[k:pipe.index("    # -- one training run", k)]
T.true("pipeline Run.acquisition_check: designed a_q only when smoke_acq is set, refused outside smoke mode",
       "if self.smoke_acq is not None:\n            if not self.mode.smoke:\n                raise ImplementationFail" in pa, width=90)
print()

print("== D0b. the auditor's own learned set (manifests at the freeze commit; smoke <work>/data)")
dm = json.loads(git_blob(FREEZE, V1B + "/DATA_MANIFEST.json"))
sm = json.loads(git_blob(FREEZE, V1B + "/SPLIT_MANIFEST.json"))
print("  DATA_MANIFEST facts: total %s, learned %s, unread %s; SPLIT_MANIFEST fact_ids.learned: %s" % (
    dm["facts"]["total"], dm["facts"]["learned"], dm["facts"]["unread"], sm["fact_ids"]["learned"]))
D = SMOKE_WORK + "/data"
facts = read_jsonl(D + "/facts.jsonl")
trainF = read_jsonl(D + "/train_F.jsonl")
dev = read_jsonl(D + "/dev_qa.jsonl")
cands = json.load(open(D + "/candidates.json", encoding="utf-8"))
nstate = {}
for r in trainF:
    nstate[r["fact_id"]] = nstate.get(r["fact_id"], 0) + 1
learned = [f["fact_id"] for f in facts if f["fact_id"].startswith("E1V1-L-")]
T.eq("learned by fact_id prefix E1V1-L- == learned by exposure field",
     learned, [f["fact_id"] for f in facts if f["exposure"] == "learned"], width=90)
T.eq("learned facts: 240", len(learned), dm["facts"]["learned"], width=90)
T.true("each learned fact has exactly one train_F statement; no other fact has one",
       all(nstate.get(f) == 1 for f in learned) and set(nstate) == set(learned), width=90)
lq = [q for q in dev if q["fact_id"] in set(learned)]
uq = [q for q in dev if q["fact_id"] not in set(learned)]
T.eq("DEV-QA learned questions: 480 (2 per learned fact, DEV templates)", (len(lq), all(
    sum(1 for q in lq if q["fact_id"] == f) == 2 for f in learned), {q["template_id"].split(".")[1] for q in lq}),
     (480, True, {"DEV"}), width=90)
T.eq("candidates per learned fact: 4, the answer among them (480 x 4 = 1920 scored inputs)",
     (all(len(cands[f]) == 4 for f in learned), all(next(x["answer"] for x in facts if x["fact_id"] == f) in cands[f]
                                                     for f in learned), 4 * len(lq)), (True, True, 1920), width=90)
print("  excluded from the check: unread facts %d (DEV-QA unread questions %d), TRAIN closed book, D1, D2, EM" % (
    sum(f["exposure"] == "unread" for f in facts), len(uq)))
seen, smoke_keep = {}, []
for f in facts:
    g = (f["exposure"], f["stratum"])
    if seen.get(g, 0) < 1:
        seen[g] = seen.get(g, 0) + 1
        smoke_keep.append(f)
smoke_learned = [f["fact_id"] for f in smoke_keep if f["exposure"] == "learned"]
print("  smoke reduction (eval_units 1; first fact of each exposure x stratum group, file order): %s" % (
    [(f["fact_id"], f["exposure"], f["stratum"]) for f in smoke_keep]))
print("  -> the learned facts a smoke check scores: %s" % smoke_learned)
print()

d = clone_dirs()
S = d["smoke"]
C_OFF = {"F": 0, "A": 3, "L": 6}


def validate(seq):
    q_exp, fine, q0 = COARSE, False, None
    for i, (q, a) in enumerate(seq):
        if q != q_exp:
            return False, q0, None, "check %d at step %d, expected %d" % (i, q, q_exp)
        last = a >= T80 or q == SMAX
        if last and i != len(seq) - 1:
            return False, q0, None, "checks continue after the stop at %d" % q
        if not fine and a >= SWITCH:
            fine, q0 = True, q
        q_exp = q + (FINE if fine else COARSE)
    q, a = seq[-1]
    if not (a >= T80 or q == SMAX):
        return False, q0, q, "incomplete"
    return True, q0, q, "ok"


def check_items(label, checks, code, designed=True):
    """(1), (2) for every check of one run."""
    for c in checks:
        scores = {k: frac(v) for k, v in c["fact_scores"].items()}
        mean = sum(scores.values(), Fr(0)) / len(scores)
        meas = frac(c["a_q_measured"]) if designed else frac(c["a_q"])
        T.eq("%s q=%-3d fact_scores facts == smoke learned subset" % (label, c["step"]), sorted(scores),
             sorted(smoke_learned), width=72)
        T.true("%s q=%-3d every Score in {0, 1/2, 1}" % (label, c["step"]),
               all(v in (Fr(0), Fr(1, 2), Fr(1)) for v in scores.values()), width=72)
        T.eq("%s q=%-3d %s == mean(Score) = %s" % (label, c["step"], "a_q_measured" if designed else "a_q", mean),
             meas, mean, width=72)
        if designed:
            T.eq("%s q=%-3d designed a_q == min(480, 6q+%d)/480" % (label, c["step"], C_OFF[code]), frac(c["a_q"]),
                 Fr(min(480, 6 * c["step"] + C_OFF[code]), 480), width=72)


print("== D1-D3. smoke main runs (results/runs/<run>.json)")
for m in ("F", "A", "L"):
    for s in (101, 202, 303):
        rec = repo_json(S, V1B + "/results/runs/%s-seed%d.json" % (m, s))
        name = rec["run"]
        print(" %s (learning rate %r, steps_run %d, q0 %r, stop_step %r, stop_reason %r)" % (
            name, rec["learning_rate"], rec["steps_run"], rec["q0"], rec["stop_step"], rec["stop_reason"]))
        check_items("  " + name, rec["checks"], m)
        seq = [(c["step"], frac(c["a_q"])) for c in rec["checks"]]
        ok, q0, stop, msg = validate(seq)
        print("    steps %s" % [q for q, _ in seq])
        T.true("  %s two-stage schedule (%s)" % (name, msg), ok, width=72)
        T.eq("  %s q0 / stop step vs record" % name, (q0, stop), (rec["q0"], rec["stop_step"]), width=72)
        T.eq("  %s steps_run == stop step" % name, rec["steps_run"], stop, width=72)
        T.eq("  %s stop_reason" % name, rec["stop_reason"], "a_q >= 0.80" if seq[-1][1] >= T80 else "S_max", width=72)
print()
print("== D1-D3. smoke L selection (results/l_selection_record.json)")
ls = repo_json(S, V1B + "/results/l_selection_record.json")
for key in sorted(ls["candidates"]):
    c = ls["candidates"][key]
    lab = "  L_select lr %s" % key
    print(" %s: keys %s" % (lab.strip(), sorted(k for k in c if k not in ("log", "checks"))))
    check_items(lab, c["checks"], "L")
    seq = [(x["step"], frac(x["a_q"])) for x in c["checks"]]
    ok, q0, stop, msg = validate(seq)
    print("    steps %s" % [q for q, _ in seq])
    T.true("%s two-stage schedule (%s)" % (lab, msg), ok, width=72)
    T.eq("%s q0 / stop step vs record" % lab, (q0, stop), (c.get("q0"), c.get("stop_step")), width=72)
    T.eq("%s learning rate" % lab, c["learning_rate"], float(key), width=72)
print()
print("== D1-D2. GPU trial checks (fixed steps 3, 6, 9, 12; measured a_q, no designed value)")
for name, repo in sorted(d.items()):
    tr = repo_json(repo, V1B + "/gpu_trial/trial_record.json")
    for run, v in sorted(tr["runs"].items()):
        check_items("  %s %s" % (name, run), v["checks"], None, designed=False)
        T.true("  %s %s: no designed value in the trial" % (name, run),
               all("a_q_measured" not in c and "designed" not in c for c in v["checks"]), width=72)
print()
print("== D. preflight checks (results/preflight_record.json runs.<m>.check; a_q only, no fact_scores recorded)")
pre = repo_json(S, V1B + "/results/preflight_record.json")["preflight"]
for m in ("F", "L", "A"):
    print("  %s: %s" % (m, pre["runs"][m]["check"]))
T.summary("PART D")
