"""RAG of METRIX E2 (protocol 8 RAG; Task Order 三.7): the base model N with retrieved training sentences in the
prompt; no parameter changes.

  library   the 240 sentences of train_F.jsonl (both batches); library index = row number.
  words(x)  the set of maximal runs of [0-9a-z] in x.lower() (contract_e2.Rag.word_pattern).
  score     |words(q) & words(d)|; sort by score descending, library index ascending; the first 4 (no lower bound;
            unread questions also get 4).
  prompt    the user turn's content = d_1 + "\\n" + d_2 + "\\n" + d_3 + "\\n" + d_4 + "\\n" + "\\n" + q; the rest as the
            ordinary QA input (chat template, one user turn, no system prompt, add_generation_prompt, thinking off;
            the assistant turn starts with "The answer is"; only " " + c is scored; the 4 candidates of
            candidates.json). E2-I9: the question rows are scored by evaluate.score_qa with the question replaced by
            this content.

DEV (protocol 12 step 3): the DEV-QA questions (learned of both batches and unread); report Acq1, Acq2, unread and per
question the 4 library indices, per fact the Score. TEST (step 11, after the marker): the TEST-QA questions, under the
same TEST gate as evaluate.evaluate_model (leakage.verify_authorization with the session, testgate.require_test_session
with the marker name "RAG", the TEST rows unchanged, N's state_sha256; testgate.claim_checkpoint). RAG's D1 and D2
damage are 0 by definition and are not measured.

New module (SUBMISSION_NOTE.md).
"""
import re

from . import evaluate as E
from . import stats as S
from .errors import ImplementationFail

TEST_NAME = "RAG"


def words(text, pattern):
    return set(re.findall(pattern, text.lower()))


class Library:
    """The retrieval library of protocol 8: the train_F rows in file order."""

    def __init__(self, train_f, rag):
        self.rows = list(train_f)
        self.k, self.pattern = rag.top_k, rag.word_pattern
        self.words = [words(r["text"], self.pattern) for r in self.rows]

    def retrieve(self, question):
        """The library indices of the top_k sentences for `question` (score descending, index ascending)."""
        q = words(question, self.pattern)
        order = sorted(range(len(self.rows)), key=lambda i: (-len(q & self.words[i]), i))
        return order[:self.k]

    def content(self, question, idx):
        if len(idx) != self.k:
            raise ImplementationFail("RAG: %d sentences retrieved, the protocol takes %d" % (len(idx), self.k))
        return "".join(self.rows[i]["text"] + "\n" for i in idx) + "\n" + question


def rag_questions(library, questions):
    """The question rows with the RAG content in place of the question, and per question the retrieved indices."""
    out, retrieval = [], []
    for q in questions:
        idx = library.retrieve(q["question"])
        out.append(dict(q, question=library.content(q["question"], idx)))
        retrieval.append({"fact_id": q["fact_id"], "template_id": q["template_id"], "library": idx})
    return out, retrieval


def evaluate(model, tok, data, ev, rag, mode, device, split="dev", test=None, batch_size=E.BATCH_SIZE):
    """RAG's QA evaluation of `split` (DEV: dev_qa.jsonl of the smoke subset in smoke mode; TEST: test_qa.jsonl, formal
    only, with the TEST gate of the module docstring; `test` as evaluate.evaluate_model's). Returns {"split", "parts":
    ["qa"], "qa": rows, "retrieval": [{fact_id, template_id, library}]}."""
    if split == "test":
        if not mode.formal:
            raise ImplementationFail("TEST is evaluated in formal mode only (%s mode)" % mode.name)
        from . import leakage as LK
        from . import testgate as TG
        t = test or {}
        if not t.get("fz"):
            raise ImplementationFail("TEST path refused: the frozen files and the TEST session are needed")
        LK.verify_authorization(t.get("authorization"), t["fz"], session=t.get("session"))
        TG.require_test_session(t["fz"], t["contract"], t["authorization"], t.get("session"), TEST_NAME,
                                list(TG.RAG_PARTS), data, model, t["repo_root"])
        E.require_gpu(mode, device)
        TG.claim_checkpoint(t["session"], TEST_NAME)
        questions = data["test_qa.jsonl"]
    elif split == "dev":
        E.require_gpu(mode, device)
        questions = E.smoke_subset(data, mode, ev)["dev_qa.jsonl"]
    else:
        raise ValueError("split %r" % (split,))
    sub = E.smoke_subset(data, mode, ev)
    library = Library(data["train_F.jsonl"], rag)
    qs, retrieval = rag_questions(library, questions)
    E.release_device_cache(device)          # before the evaluation; score_qa releases after every batch (memory patch B)
    rows = E.score_qa(model, tok, qs, sub["candidates.json"], sub["facts.jsonl"], ev, device,
                      E.part_batch_sizes(batch_size)["qa"])
    return {"split": split, "parts": ["qa"], "qa": rows, "retrieval": retrieval}


def summary(facts, ev_rag, batches, strata):
    """Acq1, Acq2, the unread accuracy (exact) and the per-fact Scores of a RAG evaluation. The facts without a Score
    (the smoke test scores a subset) are counted in "missing"; in formal mode the caller's evaluation covers every
    fact and "missing" is 0 (code-reviewer work commit 1 round 1: no fact is dropped silently)."""
    scores = S.fact_scores(ev_rag["qa"])
    have = set(scores)
    b1 = [f for f in batches["batch1"] if f in have]
    b2 = [f for f in batches["batch2"] if f in have]
    unread_all = [f["fact_id"] for f in facts if f["exposure"] == "unread"]
    unread = [f for f in unread_all if f in have]
    return {"acq1": S.acc(scores, b1), "acq2": S.acc(scores, b2), "acc_unread": S.acc(scores, unread),
            "facts": {"batch1": len(b1), "batch2": len(b2), "unread": len(unread)},
            "missing": {"batch1": len(batches["batch1"]) - len(b1), "batch2": len(batches["batch2"]) - len(b2),
                        "unread": len(unread_all) - len(unread)}}, scores
