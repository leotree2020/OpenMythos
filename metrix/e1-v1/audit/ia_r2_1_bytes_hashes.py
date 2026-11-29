# Item 1 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 2): the ten files of the Executor's new generation
# directory gen3 compared byte for byte with the auditor's own round-1 regeneration (audit_tmp_impl_a_round1/gen/);
# the nine reference hashes (canonical SHA-256, protocol section 0 / Pilot section 0) and the three content hashes
# recomputed from gen3 and compared with the frozen manifests (read from the freeze commit) and PROTOCOL_FROZEN.
# Before that: the auditor's round-1 files are shown to be unchanged since round 1 (sha256 recorded in the round-1
# stdout). No TEST file is opened: TEST file names are only tested for existence.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_r2_lib import (V1, GEN3, MINE, R1_LISTING, R1_STDOUT, FREEZE, FILES10, NINE, TEST_FILE_NAMES,  # noqa: E402
                       FROZEN_FILES, blob_at_freeze, frozen_json, sha, pf_text, git, TREE_R2, round1_script_shas)
from ia_lib import canon, canon_obj_sha, jsonl_canon_sha, read_jsonl, sha_file  # noqa: E402

problems = []


def check(label, ok):
    if not ok:
        problems.append(label)
    return "MATCH" if ok else "MISMATCH"


def canonical_of(path):
    if path.endswith(".jsonl"):
        rows = read_jsonl(path)
        return rows, jsonl_canon_sha(rows)
    with open(path, encoding="utf-8") as f:
        obj = json.load(f)
    return obj, canon_obj_sha(obj)


def main():
    print(f"git index tree {git('write-tree', text=True).strip()} (review object {TREE_R2})")
    pft = pf_text()

    print("\n== frozen files: git cat-file blob at the freeze commit vs working tree vs PROTOCOL_FROZEN")
    for name in FROZEN_FILES:
        hb = sha(blob_at_freeze(name))
        with open(os.path.join(V1, name), "rb") as f:
            hw = sha(f.read())
        listed = f"{hb}  metrix/e1-v1/{name}" in pft
        print(f"  {name:26s} blob {hb}  worktree {'same' if hw == hb else hw}  listed {listed}  -> "
              f"{check('frozen ' + name, hw == hb and listed)}")
    DM, SM, GM = frozen_json("DATA_MANIFEST.json"), frozen_json("SPLIT_MANIFEST.json"), frozen_json("DAMAGE_MANIFEST.json")
    NG = DM["name_generation"]

    # ------------------------------------------------ the auditor's round-1 files are unchanged since round 1
    print("\n== the auditor's round-1 regeneration (audit_tmp_impl_a_round1/gen) is unchanged since round 1")
    r1_regen = os.path.join(R1_STDOUT, "ia_2_regen.txt")
    rec_sha = round1_script_shas()
    r1_out_sha = sha_file(r1_regen)
    print(f"  round-1 stdout ia_2_regen.txt sha256 {r1_out_sha}; round-1 run log records "
          f"{rec_sha.get('stdout/impl_a/ia_2_regen.txt')} -> {check('r1 stdout', r1_out_sha == rec_sha.get('stdout/impl_a/ia_2_regen.txt'))}")
    recorded = {}
    with open(r1_regen, encoding="utf-8") as f:
        for line in f:
            m = re.match(r"\s+(\S+)\s+auditor byte_sha256 ([0-9a-f]{64})\s+Executor byte_sha256", line)
            if m:
                recorded[m.group(1)] = m.group(2)
    sizes = {}
    with open(R1_LISTING, encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) >= 9 and "/tmp_impl_a/gen/" in p[8]:
                sizes[os.path.basename(p[8])] = int(p[4])
    print(f"  recorded in the round-1 stdout: {len(recorded)} files; in the Executor's move listing: {len(sizes)} gen files")
    for name in FILES10:
        h = sha_file(os.path.join(MINE, name))
        sz = os.path.getsize(os.path.join(MINE, name))
        ok = recorded.get(name) == h and sizes.get(name) == sz
        print(f"  {name:18s} now {h} size {sz:7d}  round 1 {recorded.get(name)} size {sizes.get(name)}  -> {check('mine ' + name, ok)}")
    extra_mine = sorted(set(os.listdir(MINE)) - set(FILES10))
    print(f"  other files in the auditor's round-1 gen directory: {extra_mine}")

    # ------------------------------------------------ gen3 directory content
    print(f"\n== Executor directory {GEN3}")
    names = sorted(os.listdir(GEN3))
    print(f"  files: {names}")
    test_present = [n for n in TEST_FILE_NAMES if os.path.exists(os.path.join(GEN3, n))]
    print(f"  TEST files present (existence test only, not opened): {test_present} -> {check('TEST files in gen3', not test_present)}")
    unexpected = sorted(set(names) - set(FILES10) - {"leakage_report.json"})
    missing = sorted(set(FILES10) - set(names))
    print(f"  files other than the ten and leakage_report.json: {unexpected}; missing of the ten: {missing} -> "
          f"{check('gen3 file set', not unexpected and not missing)}")

    # ------------------------------------------------ byte comparison
    print("\n== byte comparison: gen3 vs the auditor's round-1 regeneration")
    identical = 0
    for name in FILES10:
        with open(os.path.join(GEN3, name), "rb") as f:
            a = f.read()
        with open(os.path.join(MINE, name), "rb") as f:
            b = f.read()
        same = a == b
        identical += same
        first = None
        if not same:
            first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
        print(f"  {name:18s} gen3 {sha(a)} ({len(a)} bytes)  auditor {sha(b)} ({len(b)} bytes)  -> "
              f"{'IDENTICAL' if same else 'DIFFERENT at byte %s' % first}")
        if not same:
            problems.append("bytes " + name)
    print(f"  identical: {identical}/{len(FILES10)}")

    # ------------------------------------------------ nine reference hashes
    print("\n== the nine reference hashes, recomputed from gen3 (parse, re-serialize canonically, SHA-256)")
    content = {}
    for name in FILES10:
        path = os.path.join(GEN3, name)
        obj, h = canonical_of(path)
        content[name] = obj
        hb = sha_file(path)
        if name not in NINE:
            print(f"  {name:18s} rows {len(obj):4d} canonical {h} (byte sha256 equal: {hb == h}; no reference value)")
            continue
        ref = DM["files"][name]["reference_canonical_sha256"]
        listed = f"| `{name}` | `{ref}` |" in pft
        ok = h == ref and listed and hb == h
        print(f"  {name:18s} rows {len(obj):4d} canonical {h}  DATA_MANIFEST {ref}  listed in PROTOCOL_FROZEN {listed}  "
              f"byte sha256 = canonical {hb == h}  -> {check('ref ' + name, ok)}")

    # ------------------------------------------------ three content hashes
    print("\n== the three content hashes (PROTOCOL_FROZEN 其它内容哈希), recomputed from gen3")
    facts, pilot, anchor = content["facts.jsonl"], content["pilot_facts.jsonl"], content["anchor_text.jsonl"]
    fields = {tuple(f.keys()) for f in facts} | {tuple(f.keys()) for f in pilot}
    print(f"  field tuples of the V1 and Pilot fact rows (protocol 2.2: fact_id, exposure, relation, stratum, entity, answer): {sorted(fields)}")
    rows = [
        ("V1 facts: list of the 320 facts of facts.jsonl in row order", canon_obj_sha(facts), len(facts),
         NG["expected_facts_canonical_sha256"], "name_generation.expected_facts_canonical_sha256"),
        ("Pilot facts: list of the 160 facts of pilot_facts.jsonl in row order", canon_obj_sha(pilot), len(pilot),
         NG["preseed"]["pilot_facts_canonical_sha256"], "name_generation.preseed.pilot_facts_canonical_sha256"),
        ("anchor texts: list of the 512 'text' fields of anchor_text.jsonl", canon_obj_sha([d["text"] for d in anchor]),
         len(anchor), DM["anchor_text"]["decoded_texts_canonical_sha256"], "anchor_text.decoded_texts_canonical_sha256"),
    ]
    for label, got, n, ref, field in rows:
        listed = f"| `{ref}` | 规范化 SHA-256 | `DATA_MANIFEST.json: {field}` |" in pft
        print(f"  {label} (n={n})\n      got {got}  DATA_MANIFEST {ref}  listed in PROTOCOL_FROZEN {listed}  -> "
              f"{check('content ' + field, got == ref and listed)}")

    print("\n== further manifest hashes of the same content (report only, all from the freeze commit)")
    tset_hs = []
    for t in SM["templates"]:
        x = t["text"].replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
        x = re.sub(r"[^a-z0-9<> ]", " ", x)
        x = re.sub(r" +", " ", x).strip()
        tset_hs.append(sha(x.encode("utf-8")))
    extra = [
        ("SPLIT_MANIFEST template_freeze.template_set_sha256 (32 templates)", sha("\n".join(sorted(tset_hs)).encode("utf-8")),
         SM["template_freeze"]["template_set_sha256"]),
        ("SPLIT_MANIFEST candidates.candidate_mapping_sha256", canon_obj_sha(content["candidates.json"]),
         SM["candidates"]["candidate_mapping_sha256"]),
        ("DATA_MANIFEST s_permutation.expected_train_S_canonical_sha256", jsonl_canon_sha(content["train_S.jsonl"]),
         DM["s_permutation"]["expected_train_S_canonical_sha256"]),
        ("DATA_MANIFEST anchor_text.file_canonical_sha256_authoring", jsonl_canon_sha(anchor),
         DM["anchor_text"]["file_canonical_sha256_authoring"]),
        ("DAMAGE_MANIFEST d1.dev.authoring.canonical_sha256", jsonl_canon_sha(content["general_dev.jsonl"]),
         GM["d1"]["dev"]["authoring"]["canonical_sha256"]),
        ("DAMAGE_MANIFEST d2.datasets.mmlu.authoring_dev.canonical_sha256", jsonl_canon_sha(content["d2_dev.jsonl"]),
         GM["d2"]["datasets"]["mmlu"]["authoring_dev"]["canonical_sha256"]),
    ]
    for label, got, ref in extra:
        print(f"  {label}\n      got {got}  ref {ref}  -> {check(label, got == ref)}")

    # ------------------------------------------------ the Executor's printed values (t6_round2_fixes.txt)
    print("\n== the Executor's values in metrix/e1-v1/reports/impl/a/t6_round2_fixes.txt vs the auditor's")
    with open(os.path.join(V1, "reports", "impl", "a", "t6_round2_fixes.txt"), encoding="utf-8") as f:
        t6 = f.read()
    for name in FILES10:
        m = re.search(r"^%s\s+rows\s+(\d+)\s+byte_sha256 ([0-9a-f]{64})\s+canonical_sha256 ([0-9a-f]{64})$" % re.escape(name), t6, re.M)
        mine_b = sha_file(os.path.join(MINE, name))
        mine_c = canonical_of(os.path.join(MINE, name))[1]
        n = len(content[name])
        if not m:
            print(f"  {name:18s} not found in t6 -> MISMATCH")
            problems.append("t6 " + name)
            continue
        ok = int(m.group(1)) == n and m.group(2) == mine_b and m.group(3) == mine_c
        print(f"  {name:18s} Executor rows {m.group(1)} byte {m.group(2)[:16]}.. canonical {m.group(3)[:16]}..  auditor rows {n} "
              f"byte {mine_b[:16]}.. canonical {mine_c[:16]}..  -> {check('t6 ' + name, ok)}")
    for key, got in [("facts", canon_obj_sha(facts)), ("pilot_facts", canon_obj_sha(pilot)),
                     ("anchor_texts", canon_obj_sha([d["text"] for d in anchor]))]:
        m = re.search(r"^frozen %s\s+([0-9a-f]{64}) = PROTOCOL_FROZEN" % key, t6, re.M)
        print(f"  frozen {key:12s} Executor {m.group(1) if m else None}  auditor {got}  -> {check('t6 ' + key, bool(m) and m.group(1) == got)}")
    m = re.search(r"^D2 TEST source rows \(parquet footer only\): (\d+)$", t6, re.M)
    print(f"  D2 TEST source rows (footer) Executor {m.group(1) if m else None}  DAMAGE_MANIFEST "
          f"{GM['d2']['datasets']['mmlu']['test_source'].get('rows')}  (count only)")

    print(f"\nRESULT: {'PASS' if not problems else 'FAIL'}; problems: {problems}")
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
