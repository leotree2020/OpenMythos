# ic_2 (item 2): IB-24, Review Gate ruling on stage B item 3 -- step 11 fetches only at begin (TEST marker) and at
# finish (result); between them every per-model check only checks locally that HEAD is still this session's marker
# commit, without fetching.
# Setting: throw-away checkouts (ic_lib.new_box: the review tree as a commit, the real freeze commit and its five
# frozen files in the history, bare remote .../leotree2020/OpenMythos.git, branch metrix-e1-v1-protocol-v1); the
# auditor's records, approvals, ST10 record and counts (ic_tg); artificial TEST rows (ic_lib.FAKE_TEST, not V1 TEST
# data); one random tiny model per TEST model name. No interpretation check is replaced: since the ruling every entry
# is ACCEPTED, so begin is reached without patching anything (asserted).
# Every git command the package runs goes through a logging wrapper first on PATH (ic_lib.GitLog); the auditor's own
# git commands bypass it. Expectations (own reading of the ruling):
#   (a) the per-model checks -- leakage.verify_authorization(..., session=s), testgate.require_test_session,
#       testgate.claim_checkpoint, and evaluate.evaluate_model(split="test") up to its GPU check -- run no
#       fetch / pull / push / ls-remote (log), and still pass with the remote unreachable (bare repo renamed);
#   (b) after another clone pushes to the branch (removing the test_generation approval on the remote), the per-model
#       checks still pass: they read the records at the marker commit; a local commit on top of the marker is refused;
#   (c) finish fetches and refuses (BLOCKED, nothing written or pushed) when the remote moved; with an unmoved remote
#       it fetches, commits and pushes the result; afterwards TEST is not evaluated again;
#   (d) verify without the session fetches (log), passes when HEAD is the remote tip, and refuses (BLOCKED) when the
#       remote moved or is unreachable.
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

LOG = L.GitLog("ic2")
import ic_tg as TGD  # noqa: E402

from metrix_e1v1 import contract as C  # noqa: E402   (objects under test from here on)
from metrix_e1v1 import evaluate as EV  # noqa: E402
from metrix_e1v1 import frozen as FZ  # noqa: E402
from metrix_e1v1 import interpretations as INT  # noqa: E402
from metrix_e1v1 import leakage as LK  # noqa: E402
from metrix_e1v1 import mode as M  # noqa: E402
from metrix_e1v1 import testgate as TG  # noqa: E402
from metrix_e1v1.errors import ImplementationFail, ProtocolStop  # noqa: E402

c = L.Checker()
NOOP = lambda s: None  # noqa: E731
c(INT.pending() == [] and INT.pending_problem() is None, "no interpretation is PENDING; nothing is patched to reach begin")
contract = C.load(FZ.load())
models, hashes = TGD.models_for_box()
L.out("tiny models: %d, distinct B25 hashes (auditor's b25); N %s" % (len(models), hashes["N"]))


def net(entries):
    return [e for e in entries if L.subcommand(e) in L.NETWORK_SUBCOMMANDS]


def show(tag, entries):
    subs = L.subcommands(entries)
    L.out("  git log %s: %d commands, subcommands %s" % (tag, len(entries), {s: subs.count(s) for s in sorted(set(subs))}))


def per_model(fzb, a, s, work, names, tag):
    """verify with the session, require_test_session, claim, for each name; returns the failures."""
    bad = []
    for n in names:
        m = json.loads(open(os.path.join(work, TG.MARKER_REL), encoding="utf-8").read())["models"][n]
        for what, fn in (("verify_authorization(session)", lambda: LK.verify_authorization(a, fzb, session=s)),
                         ("require_test_session", lambda: TG.require_test_session(fzb, contract, a, s, n, m["parts"],
                                                                                  L.FAKE_TEST, models[n], work)),
                         ("claim_checkpoint", lambda: TG.claim_checkpoint(s, n))):
            e, txt = L.raises(fn)
            if e is not None:
                bad.append((n, what, txt))
    L.out("  %s: per-model checks of %s -> %s" % (tag, names, "all passed" if not bad else bad))
    return bad


# =============================================================================================== scenario A
L.out("== scenario A: begin; per-model checks while the remote is unchanged, moved, unreachable; finish refused")
work, bare = L.new_box("ic2-A")
L.out("box: work %s, remote %s" % (work, bare))
fzb, a, files = TGD.ready_for_step11(work, hashes, hashes["N"], c, "A")
LOG.mark("A-begin")
s = TG.begin_test_evaluation(fzb, contract, a, L.FAKE_TEST, hashes["N"], work, sleep=NOOP)
LOG.mark("A-begin-end")
e_begin = LOG.entries("A-begin", "A-begin-end")
show("begin", e_begin)
marker_commit = L.rgit(work, "rev-parse", "HEAD")
c(s.marker_commit == marker_commit == L.remote_tip(bare), "begin: the session's marker commit is HEAD and the remote tip")
c(L.subcommands(e_begin).count("fetch") >= 1 and "push" in L.subcommands(e_begin),
  "begin fetches (%d) and pushes the marker" % L.subcommands(e_begin).count("fetch"))
marker = json.loads(open(os.path.join(work, TG.MARKER_REL), encoding="utf-8").read())
exp = TGD.expected_marker_models(hashes)
c(marker["models"] == exp, "the marker's models and parts = the auditor's expectation (%d models)" % len(exp))
c(marker["test_files_sha256"] == files and marker["auditor_counts_sha256"] ==
  L.sha(open(os.path.join(work, L.P + "audit/st10_test_counts.json"), "rb").read()),
  "the marker binds the auditor's TEST file hashes and the sha256 of the data-auditor counts file")
names = list(exp)
g1, g2, g3 = names[:4], names[4:8], names[8:]

L.out("-- (a) per-model checks, remote unchanged (incl. evaluate.evaluate_model on TEST up to its GPU check)")
LOG.mark("A-pm1")
ev_e, ev_txt = L.raises(EV.evaluate_model, models["N"], None, L.FAKE_TEST, None, None, M.FORMAL_MODE, "cpu",
                        split="test", parts=list(exp["N"]["parts"]),
                        test={"fz": fzb, "contract": contract, "authorization": a, "session": s, "name": "N",
                              "repo_root": work})
bad1 = per_model(fzb, a, s, work, g1, "remote unchanged")
LOG.mark("A-pm1-end")
L.out("  evaluate_model(split='test', formal, cpu) -> %s" % ev_txt)
c(isinstance(ev_e, ImplementationFail) and "evaluates only on the GPU" in ev_txt,
  "evaluate_model passes the authorization and session checks and stops at the GPU check (CPU)")
e1 = LOG.entries("A-pm1", "A-pm1-end")
show("per-model (unchanged)", e1)
c(not bad1 and not net(e1), "(a) per-model checks pass and run no fetch / pull / push / ls-remote (%d git commands)" % len(e1))

L.out("-- (d) verify without the session, remote unchanged")
LOG.mark("A-d1")
d1_e, d1_txt = L.raises(LK.verify_authorization, a, fzb)
LOG.mark("A-d1-end")
show("verify without session", LOG.entries("A-d1", "A-d1-end"))
c(d1_e is None and "fetch" in L.subcommands(LOG.entries("A-d1", "A-d1-end")),
  "(d) verify without the session fetches and passes while HEAD is the remote tip")

L.out("-- (b) somebody else pushes to the branch (and removes the test_generation approval there)")
other = os.path.join(L.TMP, "ic2-A", "other")
shutil.rmtree(other, ignore_errors=True)
L.rgit(L.TMP, "clone", "-q", "--sparse", "-b", L.BRANCH, bare, other)
L.rgit(other, "sparse-checkout", "add", "metrix/e1-v1")
os.remove(os.path.join(other, L.P + "approvals/02_test_generation.md"))
with open(os.path.join(other, L.P + "pushed_meanwhile.txt"), "w") as f:
    f.write("another push during step 11\n")
L.rgit(other, "add", "-A", L.P)
L.rgit(other, "commit", "-q", "-m", "another push during step 11")
L.rgit(other, "push", "-q", "origin", "HEAD:refs/heads/%s" % L.BRANCH)
moved = L.remote_tip(bare)
L.out("  remote tip %s (marker commit %s)" % (moved, marker_commit))
c(moved != marker_commit and L.rgit(work, "rev-parse", "HEAD") == marker_commit, "the remote moved; HEAD is still the marker")
LOG.mark("A-pm2")
bad2 = per_model(fzb, a, s, work, g2, "remote moved")
LOG.mark("A-pm2-end")
e2 = LOG.entries("A-pm2", "A-pm2-end")
show("per-model (moved)", e2)
c(not bad2 and not net(e2), "(b) per-model checks pass at the marker commit after the remote moved, no network git")
LOG.mark("A-d2")
d2_e, d2_txt = L.raises(LK.verify_authorization, a, fzb)
LOG.mark("A-d2-end")
L.out("  verify without session -> %s" % d2_txt[:300])
c(isinstance(d2_e, ProtocolStop) and d2_e.status == "BLOCKED" and "is not the latest commit" in d2_txt and
  "fetch" in L.subcommands(LOG.entries("A-d2", "A-d2-end")),
  "(d) verify without the session fetches and refuses (BLOCKED) after the remote moved")

L.out("-- (a) the remote unreachable (bare repository renamed)")
os.rename(bare, bare + ".away")
LOG.mark("A-pm3")
bad3 = per_model(fzb, a, s, work, g3, "remote unreachable")
LOG.mark("A-pm3-end")
e3 = LOG.entries("A-pm3", "A-pm3-end")
show("per-model (unreachable)", e3)
c(not bad3 and not net(e3), "(a) per-model checks pass with the remote unreachable, no network git")
LOG.mark("A-d3")
d3_e, d3_txt = L.raises(LK.verify_authorization, a, fzb)
LOG.mark("A-d3-end")
L.out("  verify without session -> %s" % d3_txt[:300])
c(isinstance(d3_e, ProtocolStop) and d3_e.status == "BLOCKED" and "cannot fetch" in d3_txt and
  "fetch" in L.subcommands(LOG.entries("A-d3", "A-d3-end")),
  "(d) verify without the session tries to fetch and refuses (BLOCKED) with the remote unreachable")
os.rename(bare + ".away", bare)

L.out("-- a local commit on top of the marker")
with open(os.path.join(work, L.P + "local.txt"), "w") as f:
    f.write("local\n")
L.rgit(work, "add", L.P + "local.txt")
L.rgit(work, "commit", "-q", "-m", "local commit on top of the marker")
lv_e, lv_txt = L.raises(LK.verify_authorization, a, fzb, session=s)
lr_e, lr_txt = L.raises(TG.require_test_session, fzb, contract, a, s, "N", exp["N"]["parts"], L.FAKE_TEST, models["N"], work)
L.out("  verify(session) -> %s" % lv_txt[:200])
c(isinstance(lv_e, ProtocolStop) and lv_e.status == "BLOCKED" and isinstance(lr_e, ProtocolStop) and lr_e.status == "BLOCKED"
  and "TEST marker commit" in lv_txt, "HEAD not the marker commit -> both per-model checks refused (BLOCKED)")
L.rgit(work, "reset", "-q", "--hard", marker_commit)
c(all(n in s.evaluated for n in names) and len(s.evaluated) == len(names), "every marker model was claimed once")
e_c, e_ctxt = L.raises(TG.claim_checkpoint, s, names[0])
c(isinstance(e_c, ImplementationFail) and "already evaluated" in e_ctxt, "a second claim of a model is refused")

L.out("-- (c) finish after the remote moved")
LOG.mark("A-fin")
f_e, f_txt = L.raises(TG.finish_test_evaluation, fzb, s, {"final": {}}, work, sleep=NOOP)
LOG.mark("A-fin-end")
ef = LOG.entries("A-fin", "A-fin-end")
show("finish", ef)
L.out("  finish -> %s" % f_txt[:300])
c(isinstance(f_e, ProtocolStop) and f_e.status == "BLOCKED" and "is not the latest commit" in f_txt,
  "(c) finish refuses (BLOCKED) when the remote moved")
c("fetch" in L.subcommands(ef) and "push" not in L.subcommands(ef), "(c) finish fetched; nothing pushed")
c(not os.path.exists(os.path.join(work, TG.RESULT_REL)) and L.rgit(work, "rev-parse", "HEAD") == marker_commit and
  L.remote_tip(bare) == moved, "(c) no result written, HEAD still the marker commit, the remote unchanged by finish")

# =============================================================================================== scenario B
L.out("== scenario B: begin; per-model checks; finish with the remote unchanged")
work, bare = L.new_box("ic2-B")
fzb, a, files = TGD.ready_for_step11(work, hashes, hashes["N"], c, "B")
s = TG.begin_test_evaluation(fzb, contract, a, L.FAKE_TEST, hashes["N"], work, sleep=NOOP)
mc = s.marker_commit
LOG.mark("B-pm")
badb = per_model(fzb, a, s, work, names, "remote unchanged")
LOG.mark("B-pm-end")
eb = LOG.entries("B-pm", "B-pm-end")
show("per-model", eb)
c(not badb and not net(eb), "(a) all %d per-model checks pass without network git" % len(names))
LOG.mark("B-fin")
fb_e, fb_txt = L.raises(TG.finish_test_evaluation, fzb, s, {"final": {"auditor": "artificial"}}, work, sleep=NOOP)
LOG.mark("B-fin-end")
efb = LOG.entries("B-fin", "B-fin-end")
show("finish", efb)
head = L.rgit(work, "rev-parse", "HEAD")
res = json.loads(open(os.path.join(work, TG.RESULT_REL), encoding="utf-8").read()) if fb_e is None else {}
c(fb_e is None and "fetch" in L.subcommands(efb) and "push" in L.subcommands(efb),
  "(c) finish with the remote unchanged fetches, then commits and pushes")
c(head == L.remote_tip(bare) and L.rgit(work, "rev-parse", "HEAD^") == mc and
  L.rgit(work, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD") == TG.RESULT_REL and
  res.get("marker_commit") == mc and res.get("session_id") == s.session_id,
  "the result commit holds only the result, directly on the marker commit, pushed; it names the marker and session")
e2b, t2b = L.raises(TG.begin_test_evaluation, fzb, contract, a, L.FAKE_TEST, hashes["N"], work, sleep=NOOP)
e3b, t3b = L.raises(LK.verify_authorization, a, fzb, session=s)
L.out("  second begin -> %s; verify with the finished session -> %s" % (t2b[:160], t3b[:160]))
c(isinstance(e2b, TG.TestAlreadyEvaluated) and isinstance(e3b, ImplementationFail) and "no TEST session" in t3b,
  "after the result: a second begin is TestAlreadyEvaluated; the finished session no longer authorizes a TEST check")
sys.exit(c.result())
