# ic_3 (item 3): IB-47, Review Gate ruling on stage B item 8 -- the state_sha256 of N in the TEST marker must equal the
# state_sha256 of N in the pushed results/n_dev_record.json; otherwise the TEST evaluation is refused.
# Setting as ic_2 (throw-away checkout of the review tree, the auditor's records, artificial TEST rows, tiny models).
# Expectation (own reading of the ruling): begin_test_evaluation refuses -- before the marker is written, with no git
# add / commit / push, HEAD and the remote tip unchanged -- whenever the N DEV record is not committed, not pushed,
# changed in the working tree, not a formal n_dev record, has no state_sha256, or names another hash than the base
# model hash begin is given; with the pushed record naming exactly that hash it writes the marker with N = that hash,
# and require_test_session then accepts exactly the model with that B25 hash (auditor's b25) and no other.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_lib as L  # noqa: E402

LOG = L.GitLog("ic3")
import ic_tg as TGD  # noqa: E402

from metrix_e1v1 import contract as C  # noqa: E402   (objects under test)
from metrix_e1v1 import frozen as FZ  # noqa: E402
from metrix_e1v1 import testgate as TG  # noqa: E402
from metrix_e1v1.errors import ImplementationFail, ProtocolStop  # noqa: E402

c = L.Checker()
NOOP = lambda s: None  # noqa: E731
contract = C.load(FZ.load())
models, hashes = TGD.models_for_box()
other = L.tiny_model(99)
H_N, H_OTHER = hashes["N"], L.b25(other)
L.out("N hash %s; another random model's hash %s" % (H_N, H_OTHER))
work, bare = L.new_box("ic3")
fzb, a, files = TGD.ready_for_step11(work, hashes, None, c, "ic3")          # no N DEV record yet
NDEV = TG.N_DEV_REL
MARKER = os.path.join(work, TG.MARKER_REL)
k = [0]


def begin_refused(base_hash, what, want_text, want_status=None):
    k[0] += 1
    head0, tip0 = L.rgit(work, "rev-parse", "HEAD"), L.remote_tip(bare)
    LOG.mark("b%d" % k[0])
    e, txt = L.raises(TG.begin_test_evaluation, fzb, contract, a, L.FAKE_TEST, base_hash, work, sleep=NOOP)
    LOG.mark("b%d-end" % k[0])
    subs = L.subcommands(LOG.entries("b%d" % k[0], "b%d-end" % k[0]))
    L.out("  [%s] begin -> %s" % (what, txt[:260]))
    status_ok = isinstance(e, ProtocolStop) and (want_status is None or e.status == want_status)
    c(status_ok and want_text in txt, "%s: begin refused (%s%s)" % (what, type(e).__name__ if e else "no exception",
                                                                    "" if want_status is None else ", " + want_status))
    c(not os.path.exists(MARKER) and L.rgit(work, "rev-parse", "HEAD") == head0 and L.remote_tip(bare) == tip0 and
      not {"add", "commit", "push"} & set(subs),
      "%s: before the marker -- no marker file, HEAD and remote tip unchanged, no git add / commit / push" % what)


R = TGD.rec
begin_refused(H_N, "no N DEV record", "n_dev_record.json is not committed")
L.put(work, NDEV, R("n_dev", state_sha256=H_N, summary={}, units={}), push=False)
begin_refused(H_N, "N DEV record committed, not pushed", "is not the latest commit", "BLOCKED")
L.rgit(work, "push", "-q", "origin", "HEAD:refs/heads/%s" % L.BRANCH)
good = open(os.path.join(work, NDEV), "rb").read()
with open(os.path.join(work, NDEV), "wb") as f:
    f.write(good.replace(H_N.encode(), H_OTHER.encode()))
begin_refused(H_OTHER, "N DEV record changed in the working tree (to the given hash)", "differs from its committed version")
with open(os.path.join(work, NDEV), "wb") as f:
    f.write(good)
L.put(work, NDEV, dict(R("n_dev", state_sha256=H_N, summary={}, units={}), mode="smoke", label="SMOKE"))
begin_refused(H_N, "N DEV record of mode smoke", "is not a n_dev record of mode formal")
L.put(work, NDEV, R("n_dev_x", state_sha256=H_N, summary={}, units={}))
begin_refused(H_N, "record of another kind", "is not a n_dev record of mode formal")
L.put(work, NDEV, R("n_dev", summary={}, units={}))
begin_refused(H_N, "N DEV record without state_sha256", "IB-47")
L.put(work, NDEV, R("n_dev", state_sha256=H_OTHER, summary={}, units={}))
begin_refused(H_N, "pushed N DEV record names another hash", "IB-47")
L.put(work, NDEV, R("n_dev", state_sha256=H_N.upper(), summary={}, units={}))
begin_refused(H_N, "pushed N DEV record names the hash in upper case", "IB-47")
L.put(work, NDEV, R("n_dev", state_sha256=H_N, summary={}, units={}))
begin_refused(H_OTHER, "the base model hash given to begin is not the record's", "IB-47")

L.out("-- equal hashes")
LOG.mark("ok")
e, txt = L.raises(TG.begin_test_evaluation, fzb, contract, a, L.FAKE_TEST, H_N, work, sleep=NOOP)
LOG.mark("ok-end")
s = None if e else TG._LIVE[json.loads(open(MARKER, encoding="utf-8").read())["session_id"]]
L.out("  begin -> %s" % (txt or "session %s, marker commit %s" % (s.session_id, s.marker_commit)))
c(e is None and os.path.exists(MARKER), "pushed N DEV record = base model hash: begin passes and writes the marker")
marker = json.loads(open(MARKER, encoding="utf-8").read())
n_rec = json.loads(L.rgit(work, "cat-file", "blob", "%s:%s" % (s.marker_commit, NDEV)))
c(marker["models"]["N"]["state_sha256"] == H_N == n_rec["state_sha256"] and s.marker_commit == L.remote_tip(bare),
  "the marker's N hash = the pushed N DEV record's = the auditor's B25 of the N model; the marker is pushed")
e1, t1 = L.raises(TG.require_test_session, fzb, contract, a, s, "N", TGD.N_PARTS, L.FAKE_TEST, models["N"], work)
e2, t2 = L.raises(TG.require_test_session, fzb, contract, a, s, "N", TGD.N_PARTS, L.FAKE_TEST, other, work)
L.out("  require_test_session(N, the N model) -> %s; (N, another model) -> %s" % (t1 or "passed", t2[:200]))
c(e1 is None and isinstance(e2, ImplementationFail) and "is not the marker's" in t2,
  "require_test_session accepts the model whose B25 hash is the marker's N and refuses another model")
sys.exit(c.result())
