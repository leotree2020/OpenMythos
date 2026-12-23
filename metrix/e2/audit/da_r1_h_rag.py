"""data-auditor round 1, item H: RAG retrieval of protocol 8 (word sets, score, order, top 4), on DEV only, with my
own implementation; recall of the fact's own training sentence, ties at rank 4, and the token ratio kappa of the
RAG input to the plain input (chat template, enable_thinking=False; tokenizer only, no model).
Writes metrix/e2/audit/da_r1_h_rag_values.json (my kappa, read by da_r1_g_compute.py).
Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_h_rag.py
"""
import json
import os
import re
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402

FAILS = []


def expect(label, got, want):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<62} {got}  {'== Executor/ARM_SPACE' if ok else 'MISMATCH; Executor/ARM_SPACE: ' + str(want)}")


def words(x):
    return set(re.findall(r"[0-9a-z]+", x.lower()))


def main():
    d = L.load_cache()
    e2 = d["e2"]
    tm, _ = L.templates()
    lib = [r["text"] for r in L.build_train_F(e2, tm)]
    lib_fact = [r["fact_id"] for r in L.build_train_F(e2, tm)]
    dev = L.build_dev_qa(e2, tm)
    cand = L.build_candidates(e2)
    exposure = {f["fact_id"]: f["exposure"] for f in e2}
    lw = [words(x) for x in lib]
    ref = json.load(open(f"{L.REPO}/metrix/e2/ARM_SPACE.json", encoding="utf-8"))["references"]["RAG"]["authoring_retrieval_dev"]

    top4 = []
    r1 = r4 = n_learned = 0
    tie45 = tie_any4 = 0
    own_rank = Counter()
    for q in dev:
        qw = words(q["question"])
        sc = [len(qw & w) for w in lw]
        order = sorted(range(len(lib)), key=lambda i: (-sc[i], i))
        t4 = order[:4]
        top4.append(t4)
        s4, s5 = sc[order[3]], sc[order[4]]
        tie45 += s4 == s5
        tie_any4 += sum(1 for i in range(len(lib)) if sc[i] == s4) > 1
        if exposure[q["fact_id"]] == "learned":
            n_learned += 1
            own = lib_fact.index(q["fact_id"])
            rank = order.index(own) + 1
            own_rank[rank] += 1
            r1 += rank == 1
            r4 += rank <= 4
    print("== H1. retrieval (library = 240 train_F sentences; words = [0-9a-z]+ runs of lower(); score = |overlap|;"
          " order = score desc, index asc; top 4)")
    expect("library sentences", len(lib), ref["library_sentences"])
    expect("DEV questions", len(dev), ref["dev_questions"])
    expect("learned DEV questions", n_learned, ref["learned_questions"])
    expect("own training sentence at rank 1", f"{r1}/{n_learned}", ref["recall_at_1"])
    expect("own training sentence in top 4", f"{r4}/{n_learned}", ref["recall_at_4"])
    print("    own-sentence rank distribution:", dict(sorted(own_rank.items())))
    expect("questions with a tie at rank 4 (score of 4th == score of 5th)", tie45, ref["questions_with_a_tie_at_rank_4"])
    print("    (extra: questions whose 4th-ranked score is shared by another library sentence anywhere:", tie_any4, ")")

    print("\n== H2. input tokens (Qwen tokenizer, chat template, one user turn, add_generation_prompt=True, enable_thinking=False)")
    tok = L.qwen()

    def chat(content):
        return tok.apply_chat_template([{"role": "user", "content": content}], tokenize=False,
                                       add_generation_prompt=True, enable_thinking=False)

    v = {"ctx_plain": 0, "ctx_rag": 0, "full_plain": 0, "full_rag": 0, "chat_plain": 0, "chat_rag": 0}
    example = None
    for q, t4 in zip(dev, top4):
        content_rag = lib[t4[0]] + "\n" + lib[t4[1]] + "\n" + lib[t4[2]] + "\n" + lib[t4[3]] + "\n" + "\n" + q["question"]
        if example is None:
            example = content_rag
        for key, content in (("plain", q["question"]), ("rag", content_rag)):
            c = chat(content)
            v["chat_" + key] += len(L.enc(c))
            ctx = c + "The answer is"
            v["ctx_" + key] += len(L.enc(ctx))
            for cnd in cand[q["fact_id"]]:
                v["full_" + key] += len(L.enc(ctx + " " + cnd))
    for k in ("chat", "ctx", "full"):
        print(f"    {k:<5} plain {v[k + '_plain']:>7}  rag {v[k + '_rag']:>7}  ratio {v[k + '_rag'] / v[k + '_plain']:.6f}")
    print("    chat = chat(content) only; ctx = chat(content) + 'The answer is' (one per question);"
          " full = ctx + ' ' + c summed over the 4 candidates")
    expect("plain input tokens (full variant)", v["full_plain"], ref["plain_input_tokens_dev"])
    expect("RAG input tokens (full variant)", v["full_rag"], ref["rag_input_tokens_dev"])
    kappa = v["full_rag"] / v["full_plain"]
    expect("kappa (6 d.p.)", f"{kappa:.6f}", ref["kappa_rag_over_plain"])
    print("    example user content (DEV question 1):", repr(example))
    with open(f"{L.REPO}/metrix/e2/audit/da_r1_h_rag_values.json", "w", encoding="utf-8") as f:
        json.dump({"kappa_variant_full_inputs": round(kappa, 6), "kappa_variant_context_only": round(v["ctx_rag"] / v["ctx_plain"], 6),
                   "tokens": v, "recall_at_1": f"{r1}/{n_learned}", "recall_at_4": f"{r4}/{n_learned}",
                   "ties_rank4_vs_rank5": tie45, "label": "data-auditor r1 (not a result)"}, f, indent=1, sort_keys=True)
        f.write("\n")
    print("\nITEM H RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
