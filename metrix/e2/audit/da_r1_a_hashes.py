"""data-auditor round 1, item A: input sha256, template hashes, regenerated reference data, E2 data hashes.

Independent implementation (metrix/e2/audit/da_r1_lib.py); no Executor code, no metrix/e1-v1b/src code.
CPU only, tokenizer only, no TEST row read. Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_a_hashes.py
"""
import json
import os
import platform
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402

FAILS = []


def cmp(label, got, want):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<58} {got}  {'== expected' if ok else 'MISMATCH expected ' + str(want)}")


def main():
    print("data-auditor r1 item A; host", socket.gethostname(), "; python", platform.python_version(),
          "; CPU only, tokenizer only")
    import transformers, tokenizers, pyarrow
    print("  transformers", transformers.__version__, "tokenizers", tokenizers.__version__, "pyarrow", pyarrow.__version__)

    # ------------------------------------------------------------------ A0 frozen files
    print("\n== A0. frozen protocol / JSON bytes (git show <commit>:<path> | sha256) vs E2 DATA_MANIFEST.reused_frozen_files")
    dm = L.e2_json("DATA_MANIFEST.json")
    rf = dm["reused_frozen_files"]
    import hashlib
    for path, want in rf["v1b_files_sha256"].items():
        cmp(f"v1b@cad9de8 {path.split('/')[-1]}", hashlib.sha256(L.git_show(L.V1B_FREEZE, path)).hexdigest(), want)
    cmp("v1@9a19e70 METRIX_E1V1_PROTOCOL.md",
        hashlib.sha256(L.git_show(L.V1_FREEZE, "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md")).hexdigest(),
        rf["v1_protocol_sha256"])
    for path in rf["v1b_files_sha256"]:
        with open(f"{L.REPO}/{path}", "rb") as f:
            cmp(f"worktree bytes == frozen bytes: {path.split('/')[-1]}", f.read() == L.git_show(L.V1B_FREEZE, path), True)

    # ------------------------------------------------------------------ A1 inputs
    print("\n== A1. input files sha256 vs frozen v1b values (read from the copied JSONs at cad9de8)")
    fdm = L.frozen_json("DATA_MANIFEST.json")
    fdam = L.frozen_json("DAMAGE_MANIFEST.json")
    tokfiles = fdm["model"]["tokenizer"]["files_sha256"]
    for name, want in tokfiles.items():
        cmp(f"qwen_tokenizer/{name}", L.file_sha256(f"{L.QWEN_DIR}/{name}"), want)
    extra = sorted(set(os.listdir(L.QWEN_DIR)) - set(tokfiles) - {".cache"})
    print("  other files in qwen_tokenizer/ (besides .cache):", extra)
    anchor_src = fdm["anchor_text"]["source"]
    want_anchor = anchor_src.split("sha256 ")[1].rstrip(")")
    cmp("anchor parquet shard_00000.parquet", L.file_sha256(L.ANCHOR_PARQUET), want_anchor)
    cmp("parcae tokenizer.json", L.file_sha256(L.PARCAE_JSON), fdam["d1"]["decode_tokenizer_json_sha256"])
    cmp("eval_sets.jsonl (repo)", L.file_sha256(L.EVAL_SETS), fdam["d1"]["source_file_sha256"])
    import subprocess
    blob = subprocess.run(["git", "-C", L.REPO, "show", "HEAD:research/mini_mythos/stage1/results/r1/eval_sets.jsonl"],
                          capture_output=True, check=True).stdout
    cmp("eval_sets.jsonl worktree bytes == HEAD blob", open(L.EVAL_SETS, "rb").read() == blob, True)
    mm = fdam["d2"]["datasets"]["mmlu"]
    cmp("MMLU all/validation parquet", L.file_sha256(L.D2_VALID_PARQUET), mm["dev_source"]["sha256"])
    print("  MMLU all/test parquet: not present, not downloaded, not opened (TEST)")
    print("  E2 DAMAGE_MANIFEST d1.source sha256 text:", L.e2_json("DAMAGE_MANIFEST.json")["d1"]["source"])

    # ------------------------------------------------------------------ A2 templates
    print("\n== A2. templates: normalization of SPLIT_MANIFEST.template_freeze, recomputed")
    tm, tf = L.templates()
    import re
    bad = 0
    for t in tm:
        n = t["text"].replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
        n = re.sub(r"[^a-z0-9<> ]", " ", n)
        n = re.sub(r" +", " ", n).strip()
        h = L.sha_text(n)
        if n != t["normalized"] or h != t["normalized_sha256"]:
            bad += 1
            print("   template mismatch", t["template_id"], repr(n), h)
    cmp("templates", len(tm), 32)
    cmp("templates whose normalized text / sha256 differ from manifest", bad, 0)
    tset = L.sha_text("\n".join(sorted(t["normalized_sha256"] for t in tm)))
    cmp("template_set_sha256", tset, tf["template_set_sha256"])
    sm2 = L.e2_json("SPLIT_MANIFEST.json")
    print("  E2 SPLIT_MANIFEST reused_frozen_files.templates:", sm2["reused_frozen_files"]["templates"])
    cmp("E2 SPLIT_MANIFEST cites the same template_set_sha256", tf["template_set_sha256"] in sm2["reused_frozen_files"]["templates"], True)

    # ------------------------------------------------------------------ A3 regenerate references
    print("\n== A3. anchor text, Pilot facts, V1 facts and V1 files regenerated (own code) vs v1b reference hashes")
    d = L.build_all()
    anchor, pilot, v1, e2 = d["anchor"], d["pilot"], d["v1"], d["e2"]
    files = fdm["files"]
    cmp("anchor_text.jsonl canonical", L.canonical_sha_jsonl(anchor), files["anchor_text.jsonl"]["reference_canonical_sha256"])
    cmp("anchor decoded texts canonical", L.canonical_sha_obj([r["text"] for r in anchor]),
        fdm["anchor_text"]["decoded_texts_canonical_sha256"])
    cmp("Pilot facts (fact list) canonical", L.canonical_sha_obj(pilot), fdm["name_generation"]["preseed"]["pilot_facts_canonical_sha256"])
    cmp("V1 facts (fact list) canonical", L.canonical_sha_obj(v1), fdm["name_generation"]["expected_facts_canonical_sha256"])
    cmp("V1 facts.jsonl canonical", L.canonical_sha_jsonl(v1), files["facts.jsonl"]["reference_canonical_sha256"])
    v1_trainF = L.build_train_F(v1, tm)
    v1_dev = L.build_dev_qa(v1, tm)
    v1_cand = L.build_candidates(v1)
    cmp("V1 train_F.jsonl canonical", L.canonical_sha_jsonl(v1_trainF), files["train_F.jsonl"]["reference_canonical_sha256"])
    cmp("V1 dev_qa.jsonl canonical", L.canonical_sha_jsonl(v1_dev), files["dev_qa.jsonl"]["reference_canonical_sha256"])
    cmp("V1 candidates.json canonical", L.canonical_sha_obj(v1_cand), files["candidates.json"]["reference_canonical_sha256"])
    v1_strings = L.strings_of(v1)
    gd, gd_excl = L.build_d1_dev_v1(anchor, v1_strings)
    cmp("V1 general_dev.jsonl canonical", L.canonical_sha_jsonl(gd), files["general_dev.jsonl"]["reference_canonical_sha256"])
    print("   V1 general_dev windows", len(gd), "excluded", gd_excl)
    d2v1, d2v1_excl, d2v1_visited = L.build_d2_dev_v1(anchor, v1_strings)
    cmp("V1 d2_dev.jsonl canonical", L.canonical_sha_jsonl(d2v1), files["d2_dev.jsonl"]["reference_canonical_sha256"])
    print("   V1 d2_dev items", len(d2v1), "excluded", d2v1_excl, "rows visited", d2v1_visited)
    cmp("Pilot facts / strings", (len(pilot), len(L.strings_of(pilot))), (160, 320))
    cmp("V1 facts / strings", (len(v1), len(v1_strings)), (320, 640))

    # ------------------------------------------------------------------ A4 E2 data
    print("\n== A4. E2 facts (DATA_SEED 20261206, prefix E2, accepted set pre-seeded with Pilot 320 + V1 640 strings)")
    e2_strings = L.strings_of(e2)
    print("  facts", len(e2), "learned", sum(f["exposure"] == "learned" for f in e2), "unread",
          sum(f["exposure"] == "unread" for f in e2), "strings", len(e2_strings), "distinct", len(set(e2_strings)),
          "distinct (lowercase)", len({s.lower() for s in e2_strings}))
    e2_trainF = L.build_train_F(e2, tm)
    e2_dev = L.build_dev_qa(e2, tm)
    e2_cand = L.build_candidates(e2)
    E2F = dm["files"]
    cmp("E2 facts (fact list) canonical vs DATA_MANIFEST.facts_canonical_sha256", L.canonical_sha_obj(e2), dm["facts_canonical_sha256"])
    cmp("E2 facts.jsonl canonical", L.canonical_sha_jsonl(e2), E2F["facts.jsonl"]["reference_canonical_sha256"])
    cmp("E2 train_F.jsonl canonical", L.canonical_sha_jsonl(e2_trainF), E2F["train_F.jsonl"]["reference_canonical_sha256"])
    cmp("E2 dev_qa.jsonl canonical", L.canonical_sha_jsonl(e2_dev), E2F["dev_qa.jsonl"]["reference_canonical_sha256"])
    cmp("E2 candidates.json canonical", L.canonical_sha_obj(e2_cand), E2F["candidates.json"]["reference_canonical_sha256"])
    cmp("E2 anchor_text.jsonl canonical", L.canonical_sha_jsonl(anchor), E2F["anchor_text.jsonl"]["reference_canonical_sha256"])
    cmp("E2 anchor decoded texts canonical", L.canonical_sha_obj([r["text"] for r in anchor]), dm["anchor_text"]["decoded_texts_canonical_sha256"])
    cmp("E2 preseed hashes cited (Pilot)", dm["name_generation"]["preseed"]["pilot_facts_canonical_sha256"], L.canonical_sha_obj(pilot))
    cmp("E2 preseed hashes cited (V1)", dm["name_generation"]["preseed"]["v1_facts_canonical_sha256"], L.canonical_sha_obj(v1))
    cmp("rows train_F / dev_qa / candidates", (len(e2_trainF), len(e2_dev), len(e2_cand)), (240, 640, 320))
    print("  draws per cell (own count; answer_draws = draws of the restarted acceptance stream):")
    mine = {x["cell"]: x for x in d["e2_draws"]}
    for x in dm["name_generation"]["authoring_draws_per_cell"]:
        m = mine[x["cell"]]
        same = (m["entity_draws"], m["answer_draws"], m["target_pair"]) == (x["entity_draws"], x["answer_draws"], x["target_pair"])
        if not same:
            FAILS.append("draws " + x["cell"])
        print(f"    {x['cell']:<17} mine entity {m['entity_draws']:>4} answer {m['answer_draws']:>4} target {m['target_pair']}"
              f" | manifest {x['entity_draws']:>4} {x['answer_draws']:>4} {x['target_pair']}  {'same' if same else 'DIFFERENT'}")
    ent = [m["entity_draws"] for m in mine.values()]
    ans = [m["answer_draws"] for m in mine.values()]
    print(f"  entity draws {min(ent)}-{max(ent)}, answer draws {min(ans)}-{max(ans)} (protocol 2.1: entity 40-116, answer 79-324)")
    # determinism: second independent generation of E2 from scratch
    d_again = L.build_all()
    cmp("second generation of E2 facts identical", L.canonical_sha_obj(d_again["e2"]) == L.canonical_sha_obj(e2), True)
    # V1 draws (protocol v1 2.2: entity 40-83, answer 80-270)
    ve = [x["entity_draws"] for x in d["v1_draws"]]
    va = [x["answer_draws"] for x in d["v1_draws"]]
    print(f"  (V1 regenerated: entity draws {min(ve)}-{max(ve)}, answer draws {min(va)}-{max(va)}; v1 2.2 says 40-83, 80-270)")

    cache = {"anchor": anchor, "pilot": pilot, "v1": v1, "e2": e2, "v1_d2_dev": d2v1,
             "v1_general_dev": [{"domain": r["domain"], "doc_id": r["doc_id"], "ids": r["ids"]} for r in gd],
             "e2_draws": d["e2_draws"]}
    with open(L.CACHE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False)
    print("\n  cache for my later scripts (scratchpad, not evidence):", L.CACHE)
    print("\nITEM A RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
