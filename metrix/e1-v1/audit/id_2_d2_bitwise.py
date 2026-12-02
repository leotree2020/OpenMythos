#!/usr/bin/env python3
"""data-auditor, stage D patch (staged tree fcd54380), round 1, request item 2 (ruling items 3c, 3d): the D2 letter
scores.

Expected values, computed by the auditor (id_lib; nothing of evaluate.py or tests/ is used for them):
  contexts: encode(chat(p) + 'The answer is') by the auditor's tokenizer route for every DEV D2 item of the copy of
  --work/data/d2_dev.jsonl (canonical hash = frozen reference, id_1_precheck); 'A'..'D' each add exactly one token
  (362, 425, 356, 422, DAMAGE_MANIFEST).
  model: a random-initialisation Qwen3ForCausalLM built by the auditor from the pinned config.json (vocab 151936,
  tied embeddings), 2 layers, width 64; seeds 11 and 12; attention eager (the formal setting, B21) and sdpa.
  score: each context alone, no padding, no attention mask, torch.no_grad, float32: logits of the last position,
  float(), log_softmax over the vocabulary, the 4 letter ids, as float64 Python floats.
Objects under test (run, not reused for the expectation):
  NEW = metrix_e1v1.evaluate.next_token_logprobs of the working tree (= review tree fcd54380);
  OLD = next_token_logprobs of `git show HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py` (HEAD fc5d0501), loaded from a
  scratch copy as a module of the package (its own _batches and _no_autocast);
  also evaluate.d2_context (the Executor's contexts are compared with the auditor's for all DEV items).
Reported: NEW == OLD bit for bit for every batch size (expected: equal, ruling item 3d) -- Python float equality and
torch.equal of the float64 tensors; NEW and OLD against the auditor's unpadded values (max |diff|; report only).
Usage: id_2_d2_bitwise.py <data copy dir> <inputs dir> <scratch dir>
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
    print("tokenizer files (DATA_MANIFEST sha256):", at.file_check)
    items = L.read_rows(os.path.join(data_dir, "d2_dev.jsonl"))
    print("d2_dev.jsonl (copy): %d items; byte sha256 %s" % (len(items), L.sha_file(os.path.join(data_dir, "d2_dev.jsonl"))))
    mine_ctx = [at.d2_context(it["prompt"]) for it in items]
    lens = [len(c) for c in mine_ctx]
    print("auditor contexts: %d; length min %d, max %d, mean %.3f" % (len(lens), min(lens), max(lens), sum(lens) / len(lens)))

    # ------------------------------------------------------------------ objects under test
    X = L.executor(inputs)
    EV, ev = X["EV"], X["contract"].evaluation
    check(list(ev.d2_letter_ids) == at.letter_ids, "Executor's ev.d2_letter_ids %s = DAMAGE_MANIFEST %s" % (
        list(ev.d2_letter_ids), at.letter_ids))
    check(ev.endoftext_id == at.pad_id, "Executor's ev.endoftext_id %s = 151643 (DATA_MANIFEST)" % ev.endoftext_id)
    exec_ctx = [EV.d2_context(X["tok"], it["prompt"], ev) for it in items]
    same_ctx = sum(a == b for a, b in zip(mine_ctx, exec_ctx))
    check(same_ctx == len(items), "Executor's evaluate.d2_context = auditor's context for %d / %d DEV items" % (
        same_ctx, len(items)))
    head_src = subprocess.run(["git", "-C", L.REPO, "show", "HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py"],
                              capture_output=True, check=True).stdout
    old_path = os.path.join(scratch, "id_head_evaluate_fc5d0501.py")
    with open(old_path, "wb") as f:
        f.write(head_src)
    spec = importlib.util.spec_from_file_location("metrix_e1v1._id_head_evaluate", old_path)
    OLD = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(OLD)
    print("OLD: HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py (sha256 %s) loaded from %s as %s" % (
        L.sha_file(old_path), old_path, OLD.__name__))
    print("NEW: %s (working tree = review tree)" % EV.__file__)
    check(OLD.next_token_logprobs is not EV.next_token_logprobs and OLD._batches is not EV._batches,
          "OLD has its own next_token_logprobs and _batches")

    # ------------------------------------------------------------------ the contexts used
    short = [i for i, c in enumerate(mine_ctx) if len(c) <= 125][:22]
    set_a = [mine_ctx[i] for i in short] + [mine_ctx[short[0]][:5], mine_ctx[short[0]][:40]]
    order = sorted(range(len(mine_ctx)), key=lambda i: (len(mine_ctx[i]), i))
    set_b = [mine_ctx[i] for i in order[-3:]] + [mine_ctx[order[0]]]
    print("set A: %d contexts (DEV items %s and two prefixes of item %d, 5 and 40 tokens); lengths %s" % (
        len(set_a), short, short[0], [len(c) for c in set_a]))
    print("set B: %d contexts (the 3 longest DEV items %s and the shortest %d); lengths %s" % (
        len(set_b), order[-3:], order[0], [len(c) for c in set_b]))
    sets = [("A", set_a, (1, 2, 5, 7, len(set_a))), ("B", set_b, (1, 2, len(set_b)))]
    ids4 = at.letter_ids
    wide = sorted(set(range(0, 151936, 997)) | set(ids4))

    def mine_scores(model, ctxs, tid):
        out = []
        with torch.no_grad():
            for c in ctxs:
                z = model(input_ids=torch.tensor([c])).logits[0, -1].float()
                lp = torch.log_softmax(z, dim=-1)
                out.append([float(v) for v in lp[torch.tensor(tid)].to(torch.float64)])
        return out

    total_cmp = total_eq = 0
    for attn in ("eager", "sdpa"):
        for seed in (11, 12):
            model = L.tiny_model(inputs, seed, attn)
            print("\nmodel: seed %d, attention %s, %d parameters" % (seed, attn, sum(p.numel() for p in model.parameters())))
            for name, ctxs, sizes in sets:
                mine = mine_scores(model, ctxs, ids4)
                for bs in sizes:
                    new = EV.next_token_logprobs(model, ctxs, ids4, ev.endoftext_id, "cpu", bs)
                    old = OLD.next_token_logprobs(model, ctxs, ids4, ev.endoftext_id, "cpu", bs)
                    eq_py = new == old
                    eq_t = torch.equal(torch.tensor(new, dtype=torch.float64), torch.tensor(old, dtype=torch.float64))
                    nv = sum(len(r) for r in new)
                    neq = sum(a == b for rn, ro in zip(new, old) for a, b in zip(rn, ro))
                    total_cmp += nv
                    total_eq += neq
                    dn = max(abs(a - b) for rn, rm in zip(new, mine) for a, b in zip(rn, rm))
                    do = max(abs(a - b) for ro, rm in zip(old, mine) for a, b in zip(ro, rm))
                    exact_mine = sum(a == b for rn, rm in zip(new, mine) for a, b in zip(rn, rm))
                    check(eq_py and eq_t and len(new) == len(ctxs),
                          "set %s bs %2d: NEW == OLD bitwise (python floats %s, torch.equal %s; %d / %d values equal) | "
                          "vs auditor unpadded: max|NEW-mine| %.3e, max|OLD-mine| %.3e, exactly equal %d / %d" % (
                              name, bs, eq_py, eq_t, neq, nv, dn, do, exact_mine, nv))
            # the whole log_softmax row (every 997th id and the letters) of set A with padding
            new = EV.next_token_logprobs(model, set_a, wide, ev.endoftext_id, "cpu", 7)
            old = OLD.next_token_logprobs(model, set_a, wide, ev.endoftext_id, "cpu", 7)
            nv = sum(len(r) for r in new)
            neq = sum(a == b for rn, ro in zip(new, old) for a, b in zip(rn, ro))
            total_cmp += nv
            total_eq += neq
            check(new == old, "set A bs 7, %d ids per row (every 997th id and the letters): NEW == OLD bitwise "
                              "(%d / %d values)" % (len(wide), neq, nv))
            del model
    print("\nNEW vs OLD: %d values compared, %d bitwise equal" % (total_cmp, total_eq))
    print("RESULT item 2: %d checks, %d failures %s" % (n, len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
