"""Tests of the E2 trial memory patch (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md, part C
item 1 and item 3), on the CPU with random-initialisation small models (conftest.tiny_model), a deterministic test
tokenizer and made-up rows; no weights, no TEST data, no downloaded input.

  (1) release once per batch: in every evaluation part (DEV evaluation with TRAIN closed book and S's own mapping, the
      TEST code path with EM), in the learning-quantity check and in RAG, evaluate.release_device_cache is called
      exactly once after every batch -- the call log is: one release before the evaluation, then for every batch its
      forward pass(es) and one release, nothing else; the number of batches is counted independently from the rows and
      evaluate.part_batch_sizes. The code of the work commit a35dff1 (before the patch) does not have that pattern.
  (2) the same model and the same rows give element-wise equal scores (Python float ==, every per-unit row and every
      returned value) with the patched code and with the code of the work commit a35dff1, taken from git
      (git archive a35dff1 metrix/e2/src/metrix_e2, imported as the package metrix_e2_a35dff1): the evaluation parts,
      the check, RAG, and the three batch loops on id lists whose batch lengths rise and fall. E2B (protocol 6.1):
      the check scores each batch as its own group; each group equals E2's check (a35dff1) on the rows in which only
      that group's facts are learned.
  (3) the start-of-part memory_reserved (part B item 3) is a record field only: the trial parts, the training steps
      and the preflight windows hold it on a CUDA device (here torch.cuda's counters replaced by fakes), and the ST20
      and preflight memory checks give the same decisions with and without it; on the CPU nothing is measured.
  (4) pipeline.trial_target with the committed BLOCKED trial record of host 24561603b642 (the bytes of METRIX-E2's
      metrix/e2/gpu_trial/trial_record.json, placed at E2B's metrix/e2b/gpu_trial/trial_record.json) in a throw-away
      repository with a bare remote (E2B: without any trial record the first trial goes to gpu_trial/ with no
      approval): on that machine refused
      (no redo on the same machine); on another machine refused without a pushed approval of gpu_trial_redo (also when
      it is committed but not pushed), and with one pushed approval the record goes to gpu_trial/redo_01/; a passing
      redo is the record step 1 then requires (require_trial_machine). The rule is not changed by the patch.
"""
import copy
import importlib
import io
import json
import re
import subprocess
import sys
import tarfile
import zlib
from types import SimpleNamespace

import pytest
import torch

from conftest import E2, tiny_model
from metrix_e2b import approvals as AP
from metrix_e2b import compute as CP
from metrix_e2b import evaluate as E
from metrix_e2b import mode as M
from metrix_e2b import pipeline as P
from metrix_e2b import rag as RG
from metrix_e2b import record as R
from metrix_e2b import testgate as TG
from metrix_e2b import train as T
from metrix_e2b.errors import ApprovalRefused, ProtocolStop

A35DFF1 = "a35dff127e331082aecaf957008715ab0a61f3e9"     # the work commit of the implementation-ruling patch
REPO = E2.parents[1]
SMOKE = M.smoke_mode(50)                                  # keeps every made-up row
BATCH = 8                                                 # evaluate_model's batch_size here: qa/cb 8, d1 2, d2/em 4


# ------------------------------------------------------------------------------------------------ test tokenizer

class WordTok:
    """A deterministic test tokenizer: a piece is optional whitespace and a run of non-space characters, its id a CRC
    of the piece (below the special ids); ' A'..' D' are the protocol's letter ids. Satisfies what evaluate checks:
    encode(c + ' ' + x) = encode(c) + encode(' ' + x) for a context c ending in a non-space."""

    LETTERS = {" A": 362, " B": 425, " C": 356, " D": 422}

    def __init__(self, ev):
        self.special = {ev.think_open_id: "<think>", ev.think_close_id: "</think>"}
        self.back = {}

    def _id(self, piece):
        i = self.LETTERS.get(piece, zlib.crc32(piece.encode("utf-8")) % 150000)
        self.back.setdefault(i, piece)
        return i

    def encode(self, text, add_special_tokens=False):
        return [self._id(p) for p in re.findall(r"\s*\S+", text)]

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True, enable_thinking=False):
        assert not tokenize and add_generation_prompt and enable_thinking is False and len(messages) == 1
        return "<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n" % messages[0]["content"]

    def convert_ids_to_tokens(self, ids):
        return [self.special.get(i, "<%d>" % i) for i in ids]

    def decode(self, ids, skip_special_tokens=True):
        return "".join(self.back.get(i, "" if skip_special_tokens and i in self.special else "<%d>" % i) for i in ids)


# ------------------------------------------------------------------------------------------------ made-up rows

WORDS = ("amber basil cedar delta ember fable garnet harbor indigo juniper kestrel lumen meadow nectar onyx pebble "
         "quartz raven saffron tundra umber velvet willow xenon yarrow zephyr").split()


def made_up_rows(fz):
    """8 facts (learned / unread x natural / random, two each) on two TRAIN-template relations, 4 candidates each
    (1 to 3 words, the same number within a fact), 2 DEV questions per fact of rising and falling length, S's derangement, 8 D1 windows of 3 to 40
    ids, 6 D2 items, 12 library sentences: the batches of every part have different lengths."""
    rel = [t for t in fz.v1b.templates if t["kind"] == "TRAIN"][:2]
    facts, cands, dev_qa = [], {}, []
    for i in range(8):
        fid = "f%d" % i
        exposure, stratum = ("learned", "unread")[i // 4], ("natural", "random")[(i // 2) % 2]
        ans = " ".join(WORDS[(i + k) % 26].capitalize() for k in range(1 + i % 3))
        facts.append({"fact_id": fid, "relation": rel[i % 2]["relation"], "entity": WORDS[i].capitalize() + "ia",
                      "answer": ans, "exposure": exposure, "stratum": stratum})
        others = [" ".join(WORDS[(i + 7 * j + k) % 26].capitalize() for k in range(1 + i % 3)) for j in (1, 2, 3)]
        cands[fid] = [ans] + others if i % 2 else others[:1] + [ans] + others[1:]
        for q in range(2):
            n = 2 + (i * 5 + q * 11) % 17
            dev_qa.append({"fact_id": fid, "template_id": "t%d" % q,
                           "question": "What about %s %s?" % (WORDS[i].capitalize() + "ia", " ".join(WORDS[:n]))})
    train_s = [{"fact_id": "f%d" % i, "answer_fact_id": "f%d" % ((i + 1) % 8)} for i in range(8)]
    lengths = (3, 40, 9, 22, 31, 5, 17, 40)
    general = [{"domain": ("books", "c4", "fineweb", "wikitext")[i % 4], "doc_id": "d%d" % i,
                "ids": [1000 + (37 * i + 11 * k) % 140000 for k in range(n)]} for i, n in enumerate(lengths)]
    d2 = [{"item": "m%d" % i, "source_row": i, "subject": "s", "answer": "ABCD"[i % 4],
           "prompt": "Question %d: %s\nA. x\nB. y\nC. z\nD. w" % (i, " ".join(WORDS[:3 + (i * 7) % 20]))} for i in range(6)]
    train_f = [{"text": "The %s of %sia is %s." % (WORDS[j], WORDS[j % 8].capitalize(), WORDS[(j + 3) % 26])}
               for j in range(12)]
    return {"facts.jsonl": facts, "candidates.json": cands, "dev_qa.jsonl": dev_qa, "train_S.jsonl": train_s,
            "general_dev.jsonl": general, "d2_dev.jsonl": d2, "train_F.jsonl": train_f}


def n_batches(n, bs):
    return -(-n // bs)


@pytest.fixture(scope="module")
def setup(fz, contract):
    ev = contract.v1b.evaluation
    return SimpleNamespace(fz=fz, ev=ev, rag=contract.rag, rows=made_up_rows(fz), tok=WordTok(ev), model=tiny_model(3))


# --------------------------------------------------------------------------------------- the code of a35dff1

@pytest.fixture(scope="module")
def old(tmp_path_factory):
    """The package metrix_e2 of the work commit a35dff1 (git archive of this repository's history), imported under the
    name metrix_e2_a35dff1. A missing commit is a failure, not a skip."""
    d = tmp_path_factory.mktemp("a35dff1")
    tar = subprocess.run(["git", "-C", str(REPO), "archive", A35DFF1, "metrix/e2/src/metrix_e2"], capture_output=True,
                         check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(tar)) as t:
        t.extractall(d, filter="data")
    (d / "metrix" / "e2" / "src" / "metrix_e2").rename(d / "metrix_e2_a35dff1")
    blob = subprocess.run(["git", "-C", str(REPO), "rev-parse", "%s:metrix/e2/src/metrix_e2/evaluate.py" % A35DFF1],
                          capture_output=True, text=True, check=True).stdout.strip()
    got = subprocess.run(["git", "hash-object", str(d / "metrix_e2_a35dff1" / "evaluate.py")], capture_output=True,
                         text=True, check=True).stdout.strip()
    assert got == blob
    sys.path.insert(0, str(d))
    try:
        yield SimpleNamespace(E=importlib.import_module("metrix_e2_a35dff1.evaluate"),
                              RG=importlib.import_module("metrix_e2_a35dff1.rag"))
    finally:
        sys.path.remove(str(d))


# ------------------------------------------------------------------------------------------------ the call log

def logged(monkeypatch, module, model):
    """A log of the evaluation's calls: 'R' for module.release_device_cache, 'F' for a forward pass that starts a batch
    (no key-value cache given), 'f' for a decoding step of greedy_generate (key-value cache given)."""
    log = []
    real = module.release_device_cache

    def release(device):
        log.append("R")
        real(device)
    monkeypatch.setattr(module, "release_device_cache", release)
    hook = model.register_forward_pre_hook(
        lambda mod, args, kwargs: log.append("F" if kwargs.get("past_key_values") is None else "f"), with_kwargs=True)
    return log, hook


def once_per_batch(log):
    """One release before the evaluation, then per batch its forward pass(es) and exactly one release."""
    return re.fullmatch(r"R(?:Ff*R)+", "".join(log)) is not None


def expected_dev_batches(rows):
    bs = E.part_batch_sizes(BATCH)
    learned = [f for f in rows["facts.jsonl"] if f["exposure"] == "learned"]
    nq = len(rows["dev_qa.jsonl"])
    return {"qa": n_batches(4 * nq, bs["qa"]), "cb": n_batches(4 * len(learned), bs["cb"]),
            "d1": n_batches(len(rows["general_dev.jsonl"]), bs["d1"]), "d2": n_batches(len(rows["d2_dev.jsonl"]), bs["d2"]),
            "em": n_batches(nq, bs["em"]), "s_mapping": n_batches(4 * nq, bs["qa"]) + n_batches(4 * 8, bs["cb"])}


def run_dev(mod, s, rows):
    return mod.evaluate_model(s.model, s.tok, rows, s.fz.v1b.templates, s.ev, SMOKE, "cpu", parts=TG.N_PARTS,
                              with_s_mapping=True, batch_size=BATCH)


def run_test_path(mod, s, rows):
    return mod.trial_test_code_path(s.model, s.tok, rows, s.fz.v1b.templates, s.ev, SMOKE, "cpu", batch_size=BATCH)


GROUPS = {"batch1": ["f0", "f1"], "batch2": ["f2", "f3"]}     # the learned facts f0-f3 in two check groups


def run_check(mod, s, rows, groups=GROUPS):
    """E2B's check (two groups, protocol 6.1); with a35dff1's module (mod is old.E) E2's check of all learned facts."""
    if mod is E:
        return mod.acquisition_check(s.model, s.tok, rows, s.ev, SMOKE, "cpu", groups, batch_size=BATCH)
    return mod.acquisition_check(s.model, s.tok, rows, s.ev, SMOKE, "cpu", batch_size=BATCH)


def only_learned(rows, fact_ids):
    """The rows with only `fact_ids` learned (the other facts unread): E2's check then scores exactly that group."""
    out = copy.deepcopy(rows)
    for f in out["facts.jsonl"]:
        f["exposure"] = "learned" if f["fact_id"] in fact_ids else "unread"
    return out


def run_rag(rag_mod, s, rows):
    return rag_mod.evaluate(s.model, s.tok, rows, s.ev, s.rag, SMOKE, "cpu", batch_size=BATCH)


def test_release_once_after_every_batch(setup, old, monkeypatch):
    """(1) DEV evaluation (qa, cb, d1, d2 and S's mapping), the TEST code path (qa, em, cb, d1, d2), the check, RAG."""
    s, rows = setup, setup.rows
    want = expected_dev_batches(rows)
    cases = (("DEV evaluation", lambda m, r: run_dev(m.E, s, r), want["qa"] + want["cb"] + want["d1"] + want["d2"]
              + want["s_mapping"]),
             ("TEST code path", lambda m, r: run_test_path(m.E, s, r), sum(want[k] for k in E.TRIAL_TEST_PARTS)),
             ("check", lambda m, r: run_check(m.E, s, r),
              # E2B: per group; E2 (a35dff1): all learned facts at once -- the same count with these rows (asserted)
              sum(n_batches(4 * sum(1 for q in rows["dev_qa.jsonl"] if q["fact_id"] in set(g)), BATCH)
                  for g in GROUPS.values())),
             ("RAG", lambda m, r: run_rag(m.RG, s, r), want["qa"]))
    new = SimpleNamespace(E=E, RG=RG)
    assert n_batches(4 * sum(1 for q in rows["dev_qa.jsonl"] if q["fact_id"] in {"f0", "f1", "f2", "f3"}), BATCH) == \
        cases[2][2]
    for name, fn, batches in cases:
        for mod, expect in ((new, True), (old, False)):
            with monkeypatch.context() as mp:
                log, hook = logged(mp, mod.E, s.model)
                try:
                    fn(mod, copy.deepcopy(rows))
                finally:
                    hook.remove()
            assert log.count("F") == batches, (name, "".join(log))
            assert once_per_batch(log) is expect, (name, "patched" if expect else "a35dff1", "".join(log))
            if expect:
                assert log.count("R") == batches + 1, (name, "".join(log))


# ------------------------------------------------------------------------------------- equality with a35dff1

def test_scores_equal_to_the_code_of_a35dff1(setup, old):
    """(2) Every returned value and per-unit row is equal (==) between the patched code and a35dff1's."""
    s, rows = setup, setup.rows
    before = {k: v.clone() for k, v in s.model.state_dict().items()}
    for name, fn_new, fn_old in (
            ("DEV evaluation", lambda r: run_dev(E, s, r), lambda r: run_dev(old.E, s, r)),
            ("TEST code path", lambda r: run_test_path(E, s, r), lambda r: run_test_path(old.E, s, r)),
            ("RAG", lambda r: run_rag(RG, s, r), lambda r: run_rag(old.RG, s, r))):
        a, b = fn_new(copy.deepcopy(rows)), fn_old(copy.deepcopy(rows))
        assert a == b, name
    # the check (E2B protocol 6.1): each group == E2's check on the rows in which only that group's facts are learned
    groups = run_check(E, s, copy.deepcopy(rows))
    assert list(groups) == ["batch1", "batch2"]
    for b, ids in GROUPS.items():
        e2 = run_check(old.E, s, only_learned(rows, ids))
        assert groups[b]["qa"] == e2["qa"] and groups[b]["fact_scores"] == e2["fact_scores"], b
        assert groups[b]["a"] == e2["a_q"], b
    assert set(run_test_path(E, s, copy.deepcopy(rows))) >= {"qa", "em", "cb", "d1", "d2"}
    # the three batch loops directly, on id lists whose batch lengths rise, fall and rise (batch size 3)
    lens = (4, 9, 6, 15, 5, 30, 7, 12, 3, 25, 8)
    items = [([1000 + (13 * i + 7 * k) % 140000 for k in range(n)], 1 + i % 2) for i, n in enumerate(lens)]
    assert E.sequence_logprobs(s.model, items, s.ev.endoftext_id, "cpu", 3) == \
        old.E.sequence_logprobs(s.model, items, s.ev.endoftext_id, "cpu", 3)
    ctx = [ids for ids, _ in items]
    assert E.next_token_logprobs(s.model, ctx, s.ev.d2_letter_ids, s.ev.endoftext_id, "cpu", 3) == \
        old.E.next_token_logprobs(s.model, ctx, s.ev.d2_letter_ids, s.ev.endoftext_id, "cpu", 3)
    assert E.greedy_generate(s.model, ctx, s.ev, "cpu", 3) == old.E.greedy_generate(s.model, ctx, s.ev, "cpu", 3)
    assert all(torch.equal(v, before[k]) for k, v in s.model.state_dict().items())


# ------------------------------------------------------------------------- start-of-part memory_reserved (B3)

class FakeCuda:
    """torch.cuda's counters replaced: memory_reserved and the peaks follow `now` and `peak` (no device needed)."""

    def __init__(self, monkeypatch):
        self.now, self.peak, self.alloc, self.resets = 0, 0, 0, 0
        for name, fn in (("synchronize", lambda *a, **k: None), ("reset_peak_memory_stats", self._reset),
                         ("memory_reserved", lambda *a, **k: self.now),
                         ("max_memory_reserved", lambda *a, **k: self.peak),
                         ("max_memory_allocated", lambda *a, **k: self.alloc)):
            monkeypatch.setattr(torch.cuda, name, fn)

    def _reset(self, *a, **k):
        self.resets += 1
        self.peak = self.now


def test_memory_reserved_at_start_is_a_record_field_only(contract, monkeypatch):
    """(3) TrialParts, train's step memory and the preflight windows hold memory_reserved at the reset; the memory checks
    read max_memory_reserved alone (same decisions with and without the field); on the CPU nothing is measured."""
    cu = FakeCuda(monkeypatch)
    total = 85094825984                                 # the trial host's device (gpu_trial/trial_record.json)
    line = contract.compute.memory_fraction             # 4/5 (the frozen line; not changed)
    parts = P.TrialParts("cuda", None, 1800.0)

    def work(reserved, peak, alloc):
        def fn():
            cu.now, cu.peak, cu.alloc = reserved, max(cu.peak, peak), alloc
        return fn
    cu.now = 30_000_000_000
    parts.run("full DEV evaluation", work(21_000_000_000, 49_000_000_000, 41_000_000_000), arm="x", step=12)
    cu.now = 7_000_000_000
    parts.run("RAG DEV evaluation", work(7_000_000_000, 81_410_000_000, 15_800_000_000), arm="RAG")
    assert [p["memory"]["memory_reserved_at_start"] for p in parts.parts] == [30_000_000_000, 7_000_000_000]
    assert [p["memory"]["max_memory_reserved"] for p in parts.parts] == [49_000_000_000, 81_410_000_000]
    stripped = [dict(p, memory={k: v for k, v in p["memory"].items() if k != "memory_reserved_at_start"})
                for p in parts.parts]
    assert CP.trial_memory_check(parts.parts, total, line) == CP.trial_memory_check(stripped, total, line) == \
        ["RAG DEV evaluation"]
    # a part whose start value is above the line but whose peak is not (made up): the field is not read
    odd = [{"part": "p", "memory": {"max_memory_allocated": 1, "max_memory_reserved": 1, "memory_reserved_at_start": total}}]
    assert CP.trial_memory_check(odd, total, line) == []
    # train.py's per-step window (the trial's training steps)
    cu.now = 35_000_000_000
    r0 = T._memory_start("cuda")
    cu.peak, cu.alloc = 47_000_000_000, 34_000_000_000
    assert r0 == 35_000_000_000 and T._memory_end("cuda", r0) == {
        "max_memory_allocated": 34_000_000_000, "max_memory_reserved": 47_000_000_000,
        "memory_reserved_at_start": 35_000_000_000}
    # the preflight windows: the same decision with and without the field
    w = {m: {k: CP.memory_peaks("cuda", 5_000_000_000) for k in ("steps", "coarse check", "fine check", "evaluation")}
         for m in ("F", "A")}
    assert all(x["memory_reserved_at_start"] == 5_000_000_000 for v in w.values() for x in v.values())
    plain = {m: {k: {kk: vv for kk, vv in x.items() if kk != "memory_reserved_at_start"} for k, x in v.items()}
             for m, v in w.items()}
    a, b = CP.preflight_memory_check(w, total, line), CP.preflight_memory_check(plain, total, line)
    assert a["over"] == b["over"] and [a["methods"][m][k] for m in a["methods"] for k in ("max_memory_reserved", "over")] \
        == [b["methods"][m][k] for m in b["methods"] for k in ("max_memory_reserved", "over")]
    # on the CPU: not measured
    assert CP.memory_peaks("cpu", 1) is None and CP.memory_reserved("cpu") is None
    assert T._memory_start("cpu") is None and T._memory_end("cpu", None) is None
    cpu = P.TrialParts("cpu", None, 1800.0)
    cpu.run("x", lambda: None)
    assert cpu.parts[0]["memory"] is None


# ------------------------------------------------------------------- trial_target after a BLOCKED trial (C3)

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def redo_approval(seq):
    """An approval file of gpu_trial_redo in the layout of approvals/TEMPLATE.md (unconditional)."""
    return "\n".join(["# %s_gpu_trial_redo" % seq, "", "| 项 | 值 |", "|---|---|", "| 序号 | %s |" % seq,
                      "| 事件 | gpu_trial_redo(换机器后重做段 T) |", "| 收到时间(UTC) | 2026-12-07 01:02:03 UTC |",
                      "| 收到时间(JST) | 2026-12-07 10:02:03 JST |", "| 条件 | 无 |", "", "=====", "",
                      "Owner: 批准在另一台机器上重做 GPU 试跑。", "", "=====", ""])


E2_TRIAL_RECORD = "metrix/e2/gpu_trial/trial_record.json"     # METRIX-E2's BLOCKED trial (evidence, read only)


def test_first_e2b_trial_needs_no_redo_approval(fz, tmp_path):
    """E2B is a new experiment (original message part C item 6): with no trial record under metrix/e2b/gpu_trial/ the
    first trial goes to gpu_trial/ without an approval of gpu_trial_redo, in formal mode."""
    root = tmp_path / "work"
    root.mkdir()
    git(root, "init", "-q", "-b", fz.branch)
    r = SimpleNamespace(out_root=root, root=root, mode=M.FORMAL_MODE, fz=SimpleNamespace(branch=fz.branch))
    assert R.GPU_TRIAL_REL == "metrix/e2b/gpu_trial" and P.trial_records(r) == []
    host = {"device_name": "NVIDIA A100 80GB PCIe", "hostname": "any-pod", "total_memory": 85094825984}
    assert P.trial_target(r, host) == (root / R.GPU_TRIAL_REL, None)


@pytest.fixture
def trial_box(fz, tmp_path):
    """A throw-away repository on branch metrix-e2 with a bare remote, holding METRIX-E2's committed BLOCKED trial
    record (the bytes of metrix/e2/gpu_trial/trial_record.json of this repository) at E2B's trial path
    metrix/e2b/gpu_trial/trial_record.json, committed and pushed."""
    remote = tmp_path / "leotree2020" / "OpenMythos.git"
    remote.parent.mkdir()
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    root = tmp_path / "work"
    root.mkdir()
    git(root, "init", "-q", "-b", fz.branch)
    git(root, "remote", "add", "origin", str(remote))
    rel = R.GPU_TRIAL_REL + "/trial_record.json"
    (root / rel).parent.mkdir(parents=True)
    (root / rel).write_bytes((fz.repo_root / E2_TRIAL_RECORD).read_bytes())
    git(root, "add", rel)
    git(root, "commit", "-q", "-m", "trial record (BLOCKED)")
    git(root, "push", "-q", "origin", fz.branch)
    return SimpleNamespace(out_root=root, root=root, mode=M.FORMAL_MODE, fz=SimpleNamespace(branch=fz.branch))


def put(root, rel, text, push=True):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8")
    git(root, "add", rel)
    git(root, "commit", "-q", "-m", "add %s" % rel)
    if push:
        git(root, "push", "-q", "origin", "HEAD")


def test_trial_target_after_the_blocked_trial(trial_box, fz, monkeypatch):
    """(4) The committed record: BLOCKED, ST20, host 24561603b642. Same machine: refused; another machine: one pushed
    approval of gpu_trial_redo needed, then gpu_trial/redo_01/; step 1 then requires a passing redo on its machine.
    Each outcome is also printed (pytest -rP shows it: the raw output of part C item 3)."""
    r = trial_box

    def refused(exc, pattern, fn, *args):
        with pytest.raises(exc, match=pattern) as e:
            fn(*args)
        print("  refused (%s): %s" % (type(e.value).__name__, e.value))

    rec = json.loads((fz.repo_root / E2_TRIAL_RECORD).read_bytes())
    assert rec["decision"]["result"] == "BLOCKED" and rec["decision"]["stop"] == "ST20"
    old_host = {"device_name": rec["device"]["name"], "hostname": rec["device"]["hostname"],
                "total_memory": rec["device"]["total_memory"]}
    assert old_host["hostname"] == "24561603b642" and old_host["device_name"] == "NVIDIA A100 80GB PCIe"
    assert [rel for rel, _ in P.trial_records(r)] == [R.GPU_TRIAL_REL + "/trial_record.json"]
    print("committed trial records: %s (decision %s, %s; host %s, %s)" % (
        [rel for rel, _ in P.trial_records(r)], rec["decision"]["result"], rec["decision"]["stop"],
        old_host["hostname"], old_host["device_name"]))
    print("trial_target on the same machine (%s):" % old_host["hostname"])
    refused(ProtocolStop, "a GPU trial already ran on this machine", P.trial_target, r, old_host)
    new_host = dict(old_host, hostname="another-pod")
    print("trial_target on another machine (another-pod), no approval of gpu_trial_redo:")
    refused(ApprovalRefused, "0 pushed approvals of gpu_trial_redo .*; 1 needed", P.trial_target, r, new_host)
    text = redo_approval("05")
    put(r.root, AP.APPROVALS_REL + "/05_gpu_trial_redo.md", text, push=False)
    print("the approval file %s/05_gpu_trial_redo.md (format of approvals/TEMPLATE.md):" % AP.APPROVALS_REL)
    print("\n".join("  | " + line for line in text.rstrip("\n").split("\n")))
    print("trial_target on another-pod, the approval committed but not pushed:")
    refused(ApprovalRefused, "0 pushed approvals of gpu_trial_redo", P.trial_target, r, new_host)
    git(r.root, "push", "-q", "origin", "HEAD")
    target, redo = P.trial_target(r, new_host)
    assert (target, redo) == (r.out_root / R.GPU_TRIAL_REL / "redo_01", 1)
    print("trial_target on another-pod, the approval pushed: target %s, redo %d" % (
        target.relative_to(r.out_root), redo))
    # no passing trial yet: step 1 is refused on either machine
    monkeypatch.setattr(P, "this_machine", lambda run: new_host)
    print("require_trial_machine (step 1) on another-pod before any passing trial:")
    refused(ProtocolStop, "no passing GPU trial record", P.require_trial_machine, r)
    # a passing redo on the new machine (made up): step 1 there is accepted, on the old machine refused
    passing = dict(rec, device={"name": new_host["device_name"], "hostname": "another-pod",
                                "total_memory": new_host["total_memory"]},
                   decision=dict(rec["decision"], result="PASS", stop=None, problems=[]), redo=1)
    put(r.root, R.GPU_TRIAL_REL + "/redo_01/trial_record.json", json.dumps(passing))
    assert P.require_trial_machine(r)["record"] == R.GPU_TRIAL_REL + "/redo_01/trial_record.json"
    print("require_trial_machine on another-pod after a passing redo_01 there (made up): accepted, record %s" %
          P.require_trial_machine(r)["record"])
    monkeypatch.setattr(P, "this_machine", lambda run: old_host)
    print("require_trial_machine on %s after the passing redo_01 on another-pod:" % old_host["hostname"])
    refused(ProtocolStop, "is not the one of the last passing GPU trial", P.require_trial_machine, r)
    # a second redo (a third machine) needs a second approval; the new machine itself cannot redo
    print("trial_target on another-pod again:")
    refused(ProtocolStop, "already ran on this machine", P.trial_target, r, new_host)
    print("trial_target on a third machine (third-pod) with one pushed approval:")
    refused(ApprovalRefused, "1 pushed approvals of gpu_trial_redo .*; 2 needed", P.trial_target, r,
            dict(old_host, hostname="third-pod"))
