#!/usr/bin/env python3
"""Writes metrix/e1-v1b/PROTOCOL_FROZEN (Owner message tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md, part 3 step 2)
from git objects only: the freeze commit's metadata; the byte sha256 of the protocol and the four JSON files read with
`git cat-file` at the freeze commit (and of the v1 protocol at the v1 freeze commit, whose text this version keeps);
H and the comparison points read from TARGET_SPACE.json at the freeze commit; the evidence that the v1 TEST was never
generated, read from the freeze commit's tree; every data / input hash read from the three manifests at the freeze
commit (each value printed with its JSON path). Run from the repository root:

  python3 -I metrix/e1-v1b/reports/freeze/make_protocol_frozen.py <freeze commit> <output path> <review summary file>

The review summary file holds the lines of the "依据" part about the reviews (written after the reviews, by hand).
"""
import hashlib
import json
import subprocess
import sys

C, OUT, REVIEWS = sys.argv[1], sys.argv[2], sys.argv[3]
D = "metrix/e1-v1b/"
FIVE = ["METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json"]
V1_FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
V1_PROTOCOL = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
RECORD = D + "tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md"


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, check=True).stdout


full = git("rev-parse", C + "^{commit}").decode().strip()
parent = git("rev-parse", full + "^").decode().strip()
parent_subject = git("show", "-s", "--format=%s", parent).decode().strip()
ctime = git("show", "-s", "--format=%ad|%cd", "--date=format-local:%Y-%m-%d %H:%M:%S UTC", full).decode().strip()
subject = git("show", "-s", "--format=%s", full).decode().strip()
tree = git("rev-parse", full + "^{tree}").decode().strip()
blob = {f: git("cat-file", "blob", f"{full}:{D}{f}") for f in FIVE}
v1_protocol = git("cat-file", "blob", f"{V1_FREEZE}:{V1_PROTOCOL}")
j = {f: json.loads(blob[f]) for f in FIVE[1:]}
dm, dmg, sm, ts = j["DATA_MANIFEST.json"], j["DAMAGE_MANIFEST.json"], j["SPLIT_MANIFEST.json"], j["TARGET_SPACE.json"]

# the three copied JSON files must equal the v1 freeze commit; TARGET_SPACE.json must be in the frozen state
for f in FIVE[1:4]:
    assert blob[f] == git("cat-file", "blob", f"{V1_FREEZE}:metrix/e1-v1/{f}"), f
assert ts["status"] == "PROTOCOL_FROZEN" and ts["version"] == "v1b" and ts["pending"] == [], ts["status"]
H = ts["gpu"]["gpu_hours_limit"]
targets = ts["iso"]["targets"]
assert H == 12 and targets == ["0.70", "0.80"], (H, targets)
assert "PROTOCOL_FROZEN" in blob["METRIX_E1V1B_PROTOCOL.md"].decode("utf-8").split("\n")[5]

# v1 TEST: never generated (records at the freeze commit's tree)
v1_sfr = json.loads(git("cat-file", "blob", f"{full}:metrix/e1-v1/results/selection_freeze_record.json"))
v1_results = set(git("ls-tree", "--name-only", f"{full}:metrix/e1-v1/results").decode().split("\n")) - {""}
absent = ["st10_record.json", "test_evaluation_result.json", "test_details", "test_evaluation_marker.json"]
assert v1_sfr["test_checkpoints"] == [] and not (set(absent) & v1_results), v1_results & set(absent)


def get(d, path):
    for k in path:
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def row(name, manifest, path, kind):
    v = get(j[manifest], path)
    return f"| {name} | `{v}` | {kind} | `{manifest}: {'.'.join(path)}` |"


tok = dm["model"]["tokenizer"]["files_sha256"]
ds = dmg["d2"]["datasets"]
anchor_src = dm["anchor_text"]["source"]
assert anchor_src.count(" (sha256 ") == 1 and anchor_src.endswith(")"), anchor_src
rows_in = [f"| Qwen/Qwen3-1.7B @ `{dm['model']['revision']}` `{k}` | `{v}` | 文件 SHA-256 | `DATA_MANIFEST.json: model.tokenizer.files_sha256.{k}` |" for k, v in tok.items()]
rows_in += [
    f"| 锚文本来源 parquet `{anchor_src.split(' (sha256 ')[0]}` | `{anchor_src.split(' (sha256 ')[1].rstrip(')')}` | 文件 SHA-256 | `DATA_MANIFEST.json: anchor_text.source` |",
    row("D1 来源 `research/mini_mythos/stage1/results/r1/eval_sets.jsonl`", "DAMAGE_MANIFEST.json", ["d1", "source_file_sha256"], "文件 SHA-256"),
    row(f"parcae 分词器 `tokenizer.json`({dmg['d1']['decode_with']})", "DAMAGE_MANIFEST.json", ["d1", "decode_tokenizer_json_sha256"], "文件 SHA-256"),
    row(f"MMLU `cais/mmlu` @ `{ds['mmlu']['revision']}` `{ds['mmlu']['dev_source']['file']}`(D2 DEV 来源)", "DAMAGE_MANIFEST.json", ["d2", "datasets", "mmlu", "dev_source", "sha256"], "文件 SHA-256"),
    row(f"MMLU `{ds['mmlu']['test_source']['file']}`(D2 TEST 来源;第 10 节第 10 步之前只许对整个文件求哈希、读文件尾行数)", "DAMAGE_MANIFEST.json", ["d2", "datasets", "mmlu", "test_source", "sha256"], "文件 SHA-256"),
]
for part in ("dev_source", "test_source"):
    for i, x in enumerate(ds["arc"][part]):
        rows_in.append(row(f"ARC(未采用的备选)`allenai/ai2_arc` @ `{ds['arc']['revision']}` `{x['file']}`", "DAMAGE_MANIFEST.json", ["d2", "datasets", "arc", part, str(i), "sha256"], "文件 SHA-256(只作记录)"))

rows_gen = []
for k, v in dm["files"].items():
    ref = v["reference_canonical_sha256"]
    if ref is None:
        continue
    rows_gen.append(f"| `{k}` | `{ref}` | 规范化 SHA-256(参考哈希;ST12) | `DATA_MANIFEST.json: files[\"{k}\"].reference_canonical_sha256` |")
rows_gen.append(f"| `d2_dev.jsonl`(ARC,未采用的备选) | `{dm['files']['d2_dev.jsonl']['not_adopted_alternative']['arc']['reference_canonical_sha256']}` | 规范化 SHA-256(只作记录) | `DATA_MANIFEST.json: files[\"d2_dev.jsonl\"].not_adopted_alternative.arc.reference_canonical_sha256` |")
rows_other = [
    row("V1 的 320 条 fact(按 v1 第 2.2 节的比对方法;本版沿用)", "DATA_MANIFEST.json", ["name_generation", "expected_facts_canonical_sha256"], "规范化 SHA-256"),
    row("Pilot 的 160 条 fact(DATA_SEED 20261110 重新生成;预置集合)", "DATA_MANIFEST.json", ["name_generation", "preseed", "pilot_facts_canonical_sha256"], "规范化 SHA-256"),
    row("锚文本 512 篇解码文本", "DATA_MANIFEST.json", ["anchor_text", "decoded_texts_canonical_sha256"], "规范化 SHA-256"),
    row("32 个模板的集合", "SPLIT_MANIFEST.json", ["template_freeze", "template_set_sha256"], "规范化 SHA-256"),
]
TEST_FILES = [k for k, v in dm["files"].items() if v["reference_canonical_sha256"] is None]
with open(REVIEWS, encoding="utf-8") as fh:
    review_lines = [x.rstrip("\n") for x in fh if x.strip()]

lines = [
    "# PROTOCOL_FROZEN — METRIX-E1-V1B",
    "",
    "当前有效版本:v1b",
    "",
    "本文件中的路径都相对仓库根目录。",
    "",
    f"Owner 批准并冻结 E1-V1B 协议,2026-12-05(JST;发出消息即批准)。收到 Owner 消息的时间:2026-12-04 15:26:53 UTC(2026-12-05 00:26:53 JST)。原文:`{RECORD}`(第一部分第 1–5 项为第 2 次修订,第三部分为冻结步骤)。冻结的条件(同一记录第三部分):审查没有 BLOCKER,没有未修的实质性 MAJOR;审查结论见“依据”。修订提交与冻结提交合并为同一个提交(同一记录第四部分),下面的冻结提交即审查过的树加审查记录。",
    "",
    "## 冻结提交",
    "",
    "| 项 | 值 |",
    "|---|---|",
    f"| 冻结提交(完整 hash) | `{full}` |",
    f"| 提交时间(author / committer) | {ctime.split('|')[0]} / {ctime.split('|')[1]} |",
    f"| 树 | `{tree}` |",
    f"| 父提交 | `{parent}`({parent_subject}) |",
    f"| 提交说明首行 | {subject} |",
    "| 标签 | `metrix-e1-v1b-frozen`,指向冻结提交(由 Owner 推送;Executor 不创建、不推送标签) |",
    "| 仓库 / 分支 | `leotree2020/OpenMythos` / `metrix-e1-v1b-protocol-v1` |",
    "| 内容 | 第 2 次修订第 1–5 项(第 11c 项的更正;H = 12 小时;第 3 项的确认;四处措辞;冻结状态字段与第 17 节);协议状态 PROTOCOL_FROZEN;`TARGET_SPACE.json` 的 version、status、frozen;三个复制的 JSON 不改;审查记录 |",
    "",
    "## 冻结提交下的协议文件与四个 JSON(文件字节的 SHA-256)",
    "",
    f"格式与 `sha256sum` 相同。以 `git cat-file blob {full}:<路径> | sha256sum` 为准(检出时若做换行转换,工作区字节会不同)。执行时按协议第 13 节 ST12 (2) 逐字节比对。",
    "",
    "```",
] + [f"{hashlib.sha256(blob[f]).hexdigest()}  {D}{f}" for f in FIVE] + [
    "```",
    "",
    f"ST12 (2) 另比对本版沿用其条文的 v1 协议文件,取 v1 冻结提交 `{V1_FREEZE}` 下的字节(`git cat-file blob {V1_FREEZE}:{V1_PROTOCOL} | sha256sum`):",
    "",
    "```",
    f"{hashlib.sha256(v1_protocol).hexdigest()}  {V1_PROTOCOL}",
    "```",
    "",
    "三个复制的 JSON(`DATA_MANIFEST.json`、`SPLIT_MANIFEST.json`、`DAMAGE_MANIFEST.json`)与 v1 冻结提交下 `metrix/e1-v1/` 的同名文件逐字节相同(本文件的生成脚本已逐字节比对);其中的 `protocol`、`version`、`status`、`frozen` 等字段是 v1 的记录,在本版中不适用(协议第 0 节)。",
    "",
    "## 主要冻结值(取自冻结提交的 `TARGET_SPACE.json`;条文以协议为准)",
    "",
    "| 项 | 值 | 出处 |",
    "|---|---|---|",
    f"| GPU 累计时间上限 H | **{H} 小时**;ST7 = {H} 小时;ST11 界限 = 0.875 × {H} = {0.875 * H:g} 小时 | `TARGET_SPACE.json: gpu.gpu_hours_limit`;协议第 12、13、15 节 |",
    f"| 比较点 t | **{{{', '.join(targets)}}}**;主比较为 TEST、t = 0.80、`D1-diff` 的 Δ(A−F) 与 Δ(L−F)(97.5% 区间);t = 0.70 的比较为次要比较 | `TARGET_SPACE.json: iso.targets`、`iso.main_comparison`、`iso.secondary`;协议第 6.2、9.4 节 |",
    f"| t_chk 的规划值 | {ts['gpu']['t_chk_planning_value_seconds']:g} 秒(只用于确定 H;正式运行以预检实测值代入 ST11) | `TARGET_SPACE.json: gpu.t_chk_planning_value_seconds`;协议第 12、15 节 |",
    "",
    "## v1 的 TEST 从未生成",
    "",
    "v1 的正式运行(第二次,2026-12-04)在第 9 步结束;Owner 决定不生成 TEST(`metrix/e1-v1/tasks/E1V1_RERUN_STOP_OWNER_MESSAGE.md`),状态 NOT_TESTED。v1 的 TEST 文件从未生成、读取或评测(协议第 V 节“v1 的状态与 TEST”)。依据(都取自冻结提交的树):",
    "",
    "- `metrix/e1-v1/results/selection_freeze_record.json: test_checkpoints` 为空列表(全部 (方法, t) 为 NOT_REACHED)。",
    "- `metrix/e1-v1/results/` 下没有 " + "、".join(f"`{a}`" for a in absent) + "(`git ls-tree` 核对)。",
    "- v1 的终止前核对把这四项列为 NOT_PRODUCED(原因:Owner 未批准 TEST),并确认 `<work>` 下没有 TEST 文件:`metrix/e1-v1/audit/termination_check_steps1-9.md`、`metrix/e1-v1/results/command_output/work_listing_20261204T075022Z.txt`。",
    "",
    "本版沿用同一份 TEST 划分(TEST 文件的来源、生成规则与种子都沿用 v1;协议第 V 节、第 2.8、7.2 节),它没有被生成、读取或评测过。",
    "",
    "## 全部数据与输入文件的哈希",
    "",
    f"每个值都取自冻结提交的三个 manifest(右列为字段路径);三个 manifest 与 v1 冻结提交 `{V1_FREEZE}` 下的逐字节相同,所以这些值与 v1 的 `metrix/e1-v1/PROTOCOL_FROZEN` 相同。文件 SHA-256 是文件原样字节的哈希;规范化 SHA-256 按 v1 第 0 节“哈希”的规则(本版沿用)。执行第 1 步生成的文件与读取的输入必须等于这些值,否则 ST12。",
    "",
    "### 输入文件",
    "",
    "| 文件 | 值 | 类型 | 出处 |",
    "|---|---|---|---|",
] + rows_in + [
    "",
    "模型与分词器的 revision:`Qwen/Qwen3-1.7B` @ `" + dm["model"]["revision"] + "`(`DATA_MANIFEST.json: model.revision`)。",
    "",
    "### 生成的非 TEST 数据文件",
    "",
    "| 文件 | 值 | 类型 | 出处 |",
    "|---|---|---|---|",
] + rows_gen + [
    "",
    "### 其它内容哈希",
    "",
    "| 内容 | 值 | 类型 | 出处 |",
    "|---|---|---|---|",
] + rows_other + [
    "",
    "32 个模板各自的 `normalized_sha256` 见 `SPLIT_MANIFEST.json: templates`(与 Pilot 相同)。`SPLIT_MANIFEST.json: candidates.candidate_mapping_sha256` 与上表 `candidates.json` 的值相同。",
    "",
    "## TEST",
    "",
    "本文件不授权生成或评测 TEST。TEST 文件(" + "、".join(f"`{t}`" for t in TEST_FILES) + ")没有参考哈希;只在协议第 10 节第 10 步、选择冻结记录提交并推送且 Owner 对 TEST 生成与评测的批准入库之后生成,其 sha256 写入 `metrix/e1-v1b/results/st10_record.json` 与 TEST 标记。",
    "",
    "## 冻结之后",
    "",
    "协议文件与四个 JSON 不得再改;任何改动须开新版本,并记录原因与时间(同一记录第三部分第 3 条)。冻结之后另发 Implementation Task Order;不得在本 Task ID 下实现或执行 E1-V1B(协议第 16 节)。",
    "",
    "## 依据",
    "",
    f"- 指令:`{RECORD}`(第一、二、三部分)。",
    "- 逐处被替换的原句与替换后的条文:`metrix/e1-v1b/reports/REVISION_2_CHANGES.md`(由 `metrix/e1-v1b/reports/revision2/make_rev2_changes.py` 生成,stdout `metrix/e1-v1b/reports/revision2/make_rev2_changes_stdout.txt`)。",
] + review_lines + [
    "- 本文件由 `metrix/e1-v1b/reports/freeze/make_protocol_frozen.py` 从 git 对象生成(随报告提交入库;stdout `metrix/e1-v1b/reports/freeze/make_protocol_frozen.txt`)。",
    "",
]
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("wrote", OUT, "| freeze commit", full, "| tree", tree)
for f in FIVE:
    print(hashlib.sha256(blob[f]).hexdigest(), D + f)
print(hashlib.sha256(v1_protocol).hexdigest(), V1_PROTOCOL, "(v1 freeze commit %s)" % V1_FREEZE[:8])
print("H", H, "targets", targets, "| v1 test_checkpoints", v1_sfr["test_checkpoints"], "| absent in metrix/e1-v1/results:", absent)
