# Item 1 (data-auditor, E1-V1 IMPLEMENTATION stage A, round 1): independent download of the
# pinned non-ARC inputs listed in metrix/e1-v1/PROTOCOL_FROZEN ("输入文件"), file sha256, and
# comparison with PROTOCOL_FROZEN and the manifests. MMLU test: whole-file sha256 and the
# parquet footer row count only (pyarrow metadata; no row is read). eval_sets.jsonl: whole-file
# sha256 and row-prefix byte regex counts only (test rows are not decoded or JSON-parsed).
# No model weights are downloaded or loaded.
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ia_lib import REPO, INPUTS, V1, EVAL_SETS, ROW_PREFIX, sha_file, load_json  # noqa: E402

from huggingface_hub import hf_hub_download  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

QWEN_REV = "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e"
PARCAE_REV = "6247b5d0592876b73660f34c2dd16c9db9e9045c"
ANCHOR_REV = "4d1138c0e4d51d98813997ce3560e05a32bf91de"
MMLU_REV = "c30699e8356da336a370243923dbaf21066bb9fe"

# (key, repo, repo_type, revision, filename, local subdir)
DOWNLOADS = [
    ("qwen:tokenizer.json", "Qwen/Qwen3-1.7B", "model", QWEN_REV, "tokenizer.json", "qwen"),
    ("qwen:tokenizer_config.json", "Qwen/Qwen3-1.7B", "model", QWEN_REV, "tokenizer_config.json", "qwen"),
    ("qwen:vocab.json", "Qwen/Qwen3-1.7B", "model", QWEN_REV, "vocab.json", "qwen"),
    ("qwen:merges.txt", "Qwen/Qwen3-1.7B", "model", QWEN_REV, "merges.txt", "qwen"),
    ("parcae:tokenizer.json", "SandyResearch/parcae-tokenizer", "model", PARCAE_REV, "tokenizer.json", "parcae"),
    ("anchor:shard_00000.parquet", "SandyResearch/fineweb-edu-shuffled", "dataset", ANCHOR_REV,
     "data/sample-100BT/train/shard_00000.parquet", "anchor"),
    ("mmlu:validation", "cais/mmlu", "dataset", MMLU_REV, "all/validation-00000-of-00001.parquet", "mmlu"),
    ("mmlu:test", "cais/mmlu", "dataset", MMLU_REV, "all/test-00000-of-00001.parquet", "mmlu"),
]


def frozen_table():
    """Parse the PROTOCOL_FROZEN input table: map a row label to the 64-hex value."""
    text = open(os.path.join(V1, "PROTOCOL_FROZEN"), encoding="utf-8").read()
    sec = text.split("### 输入文件", 1)[1].split("### 生成的非 TEST 数据文件", 1)[0]
    rows = []
    for line in sec.splitlines():
        if line.startswith("| ") and re.search(r"`[0-9a-f]{64}`", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            val = re.search(r"`([0-9a-f]{64})`", cells[1]).group(1)
            rows.append((cells[0], val, cells[3]))
    return rows


def main():
    dm = load_json(os.path.join(V1, "DATA_MANIFEST.json"))
    gm = load_json(os.path.join(V1, "DAMAGE_MANIFEST.json"))
    rows = frozen_table()
    print(f"PROTOCOL_FROZEN input-table rows with a sha256: {len(rows)}")
    for label, val, src in rows:
        print(f"  {val}  {src}  | {label[:90]}")

    def frozen_for(*needles):
        hits = [v for (lab, v, _s) in rows if all(n in lab for n in needles)]
        assert len(hits) == 1, (needles, hits)
        return hits[0]

    expected = {
        "qwen:tokenizer.json": (frozen_for("Qwen", "`tokenizer.json`"), dm["model"]["tokenizer"]["files_sha256"]["tokenizer.json"]),
        "qwen:tokenizer_config.json": (frozen_for("Qwen", "tokenizer_config.json"), dm["model"]["tokenizer"]["files_sha256"]["tokenizer_config.json"]),
        "qwen:vocab.json": (frozen_for("Qwen", "vocab.json"), dm["model"]["tokenizer"]["files_sha256"]["vocab.json"]),
        "qwen:merges.txt": (frozen_for("Qwen", "merges.txt"), dm["model"]["tokenizer"]["files_sha256"]["merges.txt"]),
        "parcae:tokenizer.json": (frozen_for("parcae"), gm["d1"]["decode_tokenizer_json_sha256"]),
        "anchor:shard_00000.parquet": (frozen_for("锚文本来源"), re.search(r"sha256 ([0-9a-f]{64})", dm["anchor_text"]["source"]).group(1)),
        "mmlu:validation": (frozen_for("MMLU", "validation"), gm["d2"]["datasets"]["mmlu"]["dev_source"]["sha256"]),
        "mmlu:test": (frozen_for("MMLU", "test-00000"), gm["d2"]["datasets"]["mmlu"]["test_source"]["sha256"]),
        "eval_sets.jsonl": (frozen_for("D1 来源"), gm["d1"]["source_file_sha256"]),
    }
    os.makedirs(INPUTS, exist_ok=True)
    paths = {}
    bad = 0
    print()
    print("downloads (huggingface_hub.hf_hub_download, pinned revision, local_dir under audit/tmp_impl_a/inputs):")
    for key, repo, rtype, rev, fn, sub in DOWNLOADS:
        local_dir = os.path.join(INPUTS, sub)
        p = hf_hub_download(repo_id=repo, repo_type=rtype, revision=rev, filename=fn, local_dir=local_dir)
        paths[key] = p
        got = sha_file(p)
        fr, mf = expected[key]
        ok = got == fr == mf
        bad += 0 if ok else 1
        print(f"  {key:28s} {repo}@{rev} {fn}")
        print(f"      size {os.path.getsize(p)}  sha256 {got}")
        print(f"      PROTOCOL_FROZEN {fr}  manifest {mf}  -> {'MATCH' if ok else 'MISMATCH'}")
    got = sha_file(EVAL_SETS)
    fr, mf = expected["eval_sets.jsonl"]
    ok = got == fr == mf
    bad += 0 if ok else 1
    print(f"  {'eval_sets.jsonl':28s} (in repository) {os.path.relpath(EVAL_SETS, REPO)}")
    print(f"      size {os.path.getsize(EVAL_SETS)}  sha256 {got}")
    print(f"      PROTOCOL_FROZEN {fr}  manifest {mf}  -> {'MATCH' if ok else 'MISMATCH'}")

    # row counts: validation may be read (DEV source); test only via the footer metadata
    print()
    val_rows = pq.ParquetFile(paths["mmlu:validation"]).metadata.num_rows
    test_rows = pq.read_metadata(paths["mmlu:test"]).num_rows  # footer only
    exp_val = gm["d2"]["datasets"]["mmlu"]["dev_source"]["rows"]
    exp_test = gm["d2"]["datasets"]["mmlu"]["test_source"]["rows"]
    print(f"MMLU validation rows (footer) {val_rows}  manifest {exp_val}  -> {'MATCH' if val_rows == exp_val else 'MISMATCH'}")
    print(f"MMLU test rows (footer only, no row read) {test_rows}  manifest {exp_test}  -> {'MATCH' if test_rows == exp_test else 'MISMATCH'}")
    bad += (val_rows != exp_val) + (test_rows != exp_test)

    # eval_sets.jsonl: row-prefix counts (protocol section 0)
    counts = {}
    nomatch = 0
    with open(EVAL_SETS, "rb") as f:
        for line in f:
            m = ROW_PREFIX.match(line)
            if not m:
                nomatch += 1
                continue
            k = (m.group(1).decode(), m.group(2).decode())
            counts[k] = counts.get(k, 0) + 1
    print("eval_sets.jsonl rows by (domain, split), row-prefix byte regex only:",
          {f"{d}/{s}": n for (d, s), n in sorted(counts.items())}, "rows not matching the prefix:", nomatch)
    skip = 25
    avail = {d: n - skip for (d, s), n in sorted(counts.items()) if s == "test"}
    print(f"D1 TEST rows available per domain after skipping {skip}: {avail}  manifest available_per_domain_after_skip "
          f"{gm['d1']['test']['available_per_domain_after_skip']}")
    print()
    print(f"RESULT: {'PASS' if bad == 0 else 'FAIL'} (mismatches {bad})")
    sys.exit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()
