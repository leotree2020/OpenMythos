"""data-auditor round 2, item A': every hash in the four JSON files and the protocol, staged tree 6c0c9402 vs the
round-1 commit dc1cb9f9 (value by value), vs my round-1 recomputed values (da_r1_*_stdout.txt), and recomputed
afresh with my own code (da_r1_lib.py), compared at the exact JSON paths of the staged tree.

CPU only, tokenizer files only, no model weights, no network, no TEST row read (eval_sets.jsonl test rows are
never decoded; the MMLU test parquet is not present and never opened). Run from the repository root:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r2_a_hashes.py
"""
import glob
import json
import os
import platform
import socket
from collections import Counter

import da_r2_common as C
from da_r2_common import L

K = C.Checker("expected")


def main():
    print("data-auditor r2 item A'; host", socket.gethostname(), "; python", platform.python_version(),
          "; CPU only, tokenizer files only, no model weights")

    # ----------------------------------------------------------------------------------------- A'0 git state
    print("\n== A'0. git state (read-only git commands; no git write-tree, no index refresh)")
    head = C.git("rev-parse", "HEAD").decode().strip()
    K.cmp("HEAD", head, C.OLD)
    K.cmp("object type of the staged tree id", C.git("cat-file", "-t", C.NEW).decode().strip(), "tree")
    idx = set()
    for line in C.git("ls-files", "-s").decode().splitlines():
        meta, path = line.split("\t", 1)
        mode, obj, stage = meta.split()
        idx.add((mode, obj, path))
    tree = set()
    for line in C.git("ls-tree", "-r", C.NEW).decode().splitlines():
        meta, path = line.split("\t", 1)
        mode, typ, obj = meta.split()
        tree.add((mode, obj, path))
    K.cmp("index entries (mode, blob, path) == entries of tree 6c0c9402", idx == tree, True)
    print("    entries: index", len(idx), "; tree", len(tree), "; only in index", len(idx - tree), "; only in tree", len(tree - idx))
    e2_entries = sorted(x for x in tree if x[2].startswith("metrix/e2/"))
    bad_wt = []
    for mode, obj, path in e2_entries:
        wt = C.git("hash-object", "--", path).decode().strip()   # no -w: nothing is written
        if wt != obj:
            bad_wt.append(path)
    K.cmp(f"worktree bytes == tree blob for all {len(e2_entries)} files under metrix/e2/", bad_wt, [])
    print("  files changed between dc1cb9f9 and tree 6c0c9402 (git diff --name-status, tree to tree):")
    for line in C.git("diff", "--name-status", C.OLD, C.NEW).decode().splitlines():
        print("    " + line)

    # ----------------------------------------------------------------------------------------- A'1 old vs new
    print("\n== A'1. the four JSON files and the protocol: dc1cb9f9 vs tree 6c0c9402")
    old_text, new_text = {}, {}
    for path in C.DOC_FILES:
        ob, nb = C.blob(C.OLD, path), C.blob(C.NEW, path)
        old_text[path], new_text[path] = ob.decode("utf-8"), nb.decode("utf-8")
        print(f"  {path}: sha256 old {C.sha(ob)} new {C.sha(nb)} {'(identical bytes)' if ob == nb else '(changed)'}")
        if path.endswith(".json"):
            o = dict(C.walk(json.loads(ob)))
            n = dict(C.walk(json.loads(nb)))
            changed = sorted(p for p in o.keys() & n.keys() if o[p] != n[p])
            added = sorted(n.keys() - o.keys())
            removed = sorted(o.keys() - n.keys())
            print(f"    leaves: old {len(o)}, new {len(n)}; changed {len(changed)}, added {len(added)}, removed {len(removed)}")
            for p in changed:
                print(f"      changed {p}: {str(o[p])[:70]!r} -> {str(n[p])[:70]!r}")
            for p in added:
                print(f"      added   {p}: {str(n[p])[:90]!r}")
            for p in removed:
                print(f"      removed {p}: {str(o[p])[:90]!r}")
            hash_leaves_changed = [p for p in changed + added + removed
                                   if C.HEX64.search(str(o.get(p, ""))) or C.HEX64.search(str(n.get(p, "")))]
            K.cmp(f"    {path.split('/')[-1]}: changed/added/removed leaves holding a 64-hex value", hash_leaves_changed, [])
        o64, o40, otr = C.hash_tokens(old_text[path])
        n64, n40, ntr = C.hash_tokens(new_text[path])
        print(f"    hash tokens old / new: 64-hex {sum(o64.values())} / {sum(n64.values())} (distinct {len(o64)} / {len(n64)}); "
              f"40-hex {sum(o40.values())} / {sum(n40.values())}; truncated 'hex…' {sum(otr.values())} / {sum(ntr.values())}")
        K.cmp(f"    {path.split('/')[-1]}: distinct 64-hex values old == new", set(o64) == set(n64), True)
        K.cmp(f"    {path.split('/')[-1]}: distinct 40-hex values old == new", set(o40) == set(n40), True)
        K.cmp(f"    {path.split('/')[-1]}: distinct truncated values old == new", set(otr) == set(ntr), True)
        if o64 != n64 or otr != ntr:
            print(f"      occurrence counts differ: 64-hex {dict(n64 - o64)} / {dict(o64 - n64)}; truncated {dict(ntr - otr)} / {dict(otr - ntr)}")
    dm_old = json.loads(C.blob(C.OLD, "metrix/e2/DATA_MANIFEST.json"))
    dm_new = json.loads(C.blob(C.NEW, "metrix/e2/DATA_MANIFEST.json"))
    dm_changed = sorted(p for p, v in C.walk(dm_new) if dict(C.walk(dm_old)).get(p, object()) != v)
    K.cmp("DATA_MANIFEST.json: the only changed leaf (invocation item 3)", dm_changed, [".files.general_dev.jsonl.pending"])
    K.cmp("DATA_MANIFEST.json: files.general_dev.jsonl.reference_canonical_sha256 (still pending)",
          dm_new["files"]["general_dev.jsonl"]["reference_canonical_sha256"], None)

    # ----------------------------------------------------------------------------------------- A'2 vs round 1
    print("\n== A'2. every 64-hex value of the staged documents vs my round-1 recomputed outputs (da_r1_*_stdout.txt)")
    r1 = Counter()
    for f in sorted(glob.glob(f"{C.REPO}/metrix/e2/audit/da_r1_*_stdout.txt")):
        r1.update(C.HEX64.findall(open(f, encoding="utf-8").read()))
    print("  distinct 64-hex values printed in my round-1 stdout files:", len(r1))
    all_new64 = set()
    for path in C.DOC_FILES:
        all_new64 |= set(C.HEX64.findall(new_text[path]))
    not_r1 = sorted(all_new64 - set(r1))
    print("  distinct 64-hex values in the five staged documents:", len(all_new64), "; found in my round-1 output:",
          len(all_new64 & set(r1)), "; not found:", len(not_r1))
    for h in not_r1:
        where = [p.split("/")[-1] for p in C.DOC_FILES if h in new_text[p]]
        print(f"    not in my round-1 output: {h} in {where}")
    allowed_not_r1 = {"cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5",   # v1b TEST general_test.jsonl
                      "d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5"}   # v1b TEST d2_test.jsonl
    K.cmp("values not in my round-1 output, other than the two v1b TEST file hashes (round 1: not checked, TEST)",
          sorted(set(not_r1) - allowed_not_r1), [])
    trunc_new = set()
    for path in C.DOC_FILES:
        trunc_new |= set(C.TRUNC.findall(new_text[path]))
    unresolved = sorted(t for t in trunc_new if not any(h.startswith(t) for h in all_new64 | set(r1)))
    print("  truncated 'hex…' values in the staged documents:", sorted(trunc_new))
    known40 = {C.OLD, "cad9de8e594c400083cabffcd99830c94b81f486", "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"}
    tr_commit = [t for t in unresolved if any(c.startswith(t) for c in known40)]
    print("    resolved to a full 64-hex value in the documents or my round-1 output:", len(trunc_new) - len(unresolved),
          "; prefixes of the v1b / v1 freeze commit ids:", tr_commit)
    K.cmp("truncated values resolving to nothing", sorted(set(unresolved) - set(tr_commit)), [])

    # ----------------------------------------------------------------------------------------- A'3 afresh
    print("\n== A'3. recomputed afresh with my own code, compared at the JSON paths of the staged tree")
    dm = json.loads(C.blob(C.NEW, "metrix/e2/DATA_MANIFEST.json"))
    sm = json.loads(C.blob(C.NEW, "metrix/e2/SPLIT_MANIFEST.json"))
    dam = json.loads(C.blob(C.NEW, "metrix/e2/DAMAGE_MANIFEST.json"))
    fresh = {}
    rf = dm["reused_frozen_files"]
    for path, want in rf["v1b_files_sha256"].items():
        got = C.sha(L.git_show(L.V1B_FREEZE, path))
        fresh[got] = f"git show cad9de8:{path}"
        K.cmp(f"reused_frozen_files v1b {path.split('/')[-1]}", got, want)
    got = C.sha(L.git_show(L.V1_FREEZE, "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"))
    fresh[got] = "git show 9a19e70:metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
    K.cmp("reused_frozen_files v1_protocol_sha256", got, rf["v1_protocol_sha256"])
    for name, path in (("eval_sets.jsonl", L.EVAL_SETS), ("anchor parquet", L.ANCHOR_PARQUET),
                       ("parcae tokenizer.json", L.PARCAE_JSON), ("MMLU all/validation parquet", L.D2_VALID_PARQUET)):
        fresh[L.file_sha256(path)] = name
    K.cmp("DAMAGE_MANIFEST d1.source cites the eval_sets.jsonl sha256 (recomputed)",
          L.file_sha256(L.EVAL_SETS) in dam["d1"]["source"], True)
    tm, tf = L.templates()
    tset = L.sha_text("\n".join(sorted(t["normalized_sha256"] for t in tm)))
    fresh[tset] = "template_set_sha256"
    K.cmp("SPLIT_MANIFEST reused_frozen_files.templates cites template_set_sha256 (recomputed)",
          tset in sm["reused_frozen_files"]["templates"], True)
    print("  regenerating anchor text, Pilot, V1 and E2 facts (my round-1 generator) ...")
    d = L.build_all(verbose=lambda *a, **k: None)
    anchor, pilot, v1, e2 = d["anchor"], d["pilot"], d["v1"], d["e2"]
    e2_tF, e2_dev, e2_cand = L.build_train_F(e2, tm), L.build_dev_qa(e2, tm), L.build_candidates(e2)
    vals = {
        ".name_generation.preseed.pilot_facts_canonical_sha256": L.canonical_sha_obj(pilot),
        ".name_generation.preseed.v1_facts_canonical_sha256": L.canonical_sha_obj(v1),
        ".facts_canonical_sha256": L.canonical_sha_obj(e2),
        ".anchor_text.decoded_texts_canonical_sha256": L.canonical_sha_obj([r["text"] for r in anchor]),
        ".files.facts.jsonl.reference_canonical_sha256": L.canonical_sha_jsonl(e2),
        ".files.train_F.jsonl.reference_canonical_sha256": L.canonical_sha_jsonl(e2_tF),
        ".files.dev_qa.jsonl.reference_canonical_sha256": L.canonical_sha_jsonl(e2_dev),
        ".files.candidates.json.reference_canonical_sha256": L.canonical_sha_obj(e2_cand),
        ".files.anchor_text.jsonl.reference_canonical_sha256": L.canonical_sha_jsonl(anchor),
    }
    print("  regenerating V1 d2_dev (v1b reference) and E2 d2_dev ...")
    v1_d2, _, _ = L.build_d2_dev_v1(anchor, L.strings_of(v1))
    e2d2 = C.build_e2_d2_dev(e2, anchor, v1_d2)
    vals[".files.d2_dev.jsonl.reference_canonical_sha256"] = L.canonical_sha_jsonl(e2d2["items"])
    dmf = dict(C.walk(dm))
    for p, v in vals.items():
        fresh[v] = "DATA_MANIFEST" + p
        K.cmp("DATA_MANIFEST" + p, v, dmf[p], width=78)
    b1, b2 = L.batches(e2)
    for name, b in (("batch1", b1), ("batch2", b2)):
        h = L.canonical_sha_obj(b)
        fresh[h] = "SPLIT_MANIFEST.batches." + name + "_sha256"
        K.cmp(f"SPLIT_MANIFEST.batches.{name} list == my batch list", sm["batches"][name] == b, True, width=78)
        K.cmp(f"SPLIT_MANIFEST.batches.{name}_sha256", h, sm["batches"][name + "_sha256"], width=78)
    v1d2h = L.canonical_sha_jsonl(v1_d2)
    fresh[v1d2h] = "V1 d2_dev.jsonl (v1b reference)"
    K.cmp("DAMAGE_MANIFEST.excluded_units.v1_and_v1b_dev cites the V1 d2_dev sha256", v1d2h in str(dam["excluded_units"]["v1_and_v1b_dev"]), True, width=78)
    K.cmp("DAMAGE_MANIFEST.d2.dev.reference_canonical_sha256", vals[".files.d2_dev.jsonl.reference_canonical_sha256"],
          dam["d2"]["dev"]["reference_canonical_sha256"], width=78)
    # the V1 references that the protocol text cites (anchor / V1 general_dev are v1b reference values)
    gd, _ = L.build_d1_dev_v1(anchor, L.strings_of(v1))
    fresh[L.canonical_sha_jsonl(gd)] = "V1 general_dev.jsonl (v1b reference)"
    v1_tF, v1_dev, v1_cand = L.build_train_F(v1, tm), L.build_dev_qa(v1, tm), L.build_candidates(v1)
    for nm, v in (("V1 facts.jsonl", L.canonical_sha_jsonl(v1)), ("V1 train_F.jsonl", L.canonical_sha_jsonl(v1_tF)),
                  ("V1 dev_qa.jsonl", L.canonical_sha_jsonl(v1_dev)), ("V1 candidates.json", L.canonical_sha_obj(v1_cand))):
        fresh[v] = nm
    for f, sub in (("qwen tokenizer files", L.QWEN_DIR),):
        for name in sorted(os.listdir(sub)):
            p = os.path.join(sub, name)
            if os.path.isfile(p):
                fresh[L.file_sha256(p)] = f"{f}: {name}"
    print("\n  every distinct 64-hex value of the five staged documents, by source of my fresh recomputation:")
    unmatched = []
    for h in sorted(all_new64):
        where = [p.split("/")[-1] for p in C.DOC_FILES if h in new_text[p]]
        src = fresh.get(h)
        if src is None:
            unmatched.append(h)
        print(f"    {h[:16]}… {'recomputed: ' + src if src else 'NOT recomputed'}  (in {', '.join(where)})")
    K.cmp("values not recomputed afresh, other than the two v1b TEST file hashes", sorted(set(unmatched) - allowed_not_r1), [], width=78)
    print("  the two v1b TEST file hashes (cbbc5b56…, d55fae41…) need the v1b TEST rows / files; not recomputed (TEST);"
          " they are unchanged from dc1cb9f9 (A'1)")
    K.result("A'")


if __name__ == "__main__":
    main()
