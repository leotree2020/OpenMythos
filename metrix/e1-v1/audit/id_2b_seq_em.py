#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, supplement to request item 2 (ruling items 3b, 3e):
sequence_logprobs (D1, QA, CB) and greedy_generate (EM, a TEST-only part) of the review tree against HEAD's, on the
auditor's random small model and DEV inputs of the scratch copy of --work/data (no TEST).

Expected values, computed by the auditor (id_lib; nothing of evaluate.py or tests/ is used for them): for each item
(ids, start) alone, no padding, no mask, torch.no_grad, float32: sum over t >= start of log_softmax(logits[t-1])[ids[t]]
as float64 (D1: start 1; QA: start = the length of encode(chat(q) + 'The answer is')).
Objects under test: NEW = evaluate.sequence_logprobs / greedy_generate of the working tree (= review tree); OLD = the same
functions of `git show HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py`, loaded from a scratch copy.
Reported: NEW == OLD exactly for every batch size (expected: equal; ruling 3e: the mathematics unchanged, 3b only
releases tensors); NEW against the auditor's unpadded values (max |diff|; report only); greedy outputs NEW == OLD.
Usage: id_2b_seq_em.py <data copy dir> <inputs dir> <scratch dir>
"""
import importlib.util
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import id_lib as L  # noqa: E402


def main(data_dir, inputs, scratch):
    import torch
    torch.set_num_threads(4)
    bad, n = [], 0

    def check(cond, what):
        nonlocal n
        n += 1
        print(("  OK   " if cond else "  FAIL ") + what)
        if not cond:
            bad.append(what)

    at = L.AuditorTokenizer(inputs)
    dev = L.load_data(data_dir)
    X = L.executor(inputs)
    EV, ev = X["EV"], X["contract"].evaluation
    head_src = subprocess.run(["git", "-C", L.REPO, "show", "HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py"],
                              capture_output=True, check=True).stdout
    old_path = os.path.join(scratch, "id_head_evaluate_fc5d0501_b.py")
    with open(old_path, "wb") as f:
        f.write(head_src)
    spec = importlib.util.spec_from_file_location("metrix_e1v1._id_head_evaluate_b", old_path)
    OLD = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OLD)
    print("OLD: HEAD evaluate.py sha256 %s; NEW: %s" % (L.sha_file(old_path), EV.__file__))
    wins = [(list(w["ids"]), 1) for w in dev["general_dev.jsonl"][:6]] + [(list(dev["general_dev.jsonl"][6]["ids"][:9]), 1)]
    qa = []
    for q in dev["dev_qa.jsonl"][:5]:
        ctx = len(at.enc(at.chat(q["question"]) + L.PREFIX))
        qa += [(ids, ctx) for ids in at.qa_inputs(q["question"], dev["candidates.json"][q["fact_id"]])]
    print("D1 items %d (lengths %s); QA items %d (lengths %s)" % (len(wins), [len(i) for i, _ in wins], len(qa),
                                                                   sorted({len(i) for i, _ in qa})))

    def mine(model, items):
        out = []
        with torch.no_grad():
            for ids, start in items:
                lp = torch.log_softmax(model(input_ids=torch.tensor([ids])).logits[0].float(), dim=-1)
                out.append(float(lp[torch.arange(start - 1, len(ids) - 1), torch.tensor(ids[start:])].to(torch.float64).sum()))
        return out

    for attn in ("eager", "sdpa"):
        model = L.tiny_model(inputs, 21, attn)
        print("\nmodel seed 21, attention %s" % attn)
        for name, items, sizes in (("D1", wins, (1, 3, len(wins))), ("QA", qa, (1, 6, len(qa)))):
            ref = mine(model, items)
            for bs in sizes:
                new = EV.sequence_logprobs(model, items, ev.endoftext_id, "cpu", bs)
                old = OLD.sequence_logprobs(model, items, ev.endoftext_id, "cpu", bs)
                d = max(abs(a - b) for a, b in zip(new, ref))
                check(new == old and torch.equal(torch.tensor(new, dtype=torch.float64), torch.tensor(old, dtype=torch.float64)),
                      "%s bs %2d: NEW == OLD bitwise (%d values) | max|NEW - auditor unpadded| %.3e" % (name, bs, len(new), d))
        ctxs = [at.enc(at.chat(q["question"]) + L.PREFIX) for q in dev["dev_qa.jsonl"][:6]]
        for bs in (1, 4, 6):
            new = EV.greedy_generate(model, ctxs, ev, "cpu", bs)
            old = OLD.greedy_generate(model, ctxs, ev, "cpu", bs)
            check(new == old and len(new) == 6, "greedy_generate bs %d: NEW == OLD (%d contexts, %d tokens)" % (
                bs, len(new), sum(len(g) for g in new)))
    print("\nRESULT supplement 3b/3e: %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
