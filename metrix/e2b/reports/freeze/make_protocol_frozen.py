#!/usr/bin/env python3
"""Writes metrix/e2b/PROTOCOL_FROZEN (Owner message tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md, part B item 3: "之后单独
提交 metrix/e2b/PROTOCOL_FROZEN（冻结提交的完整 hash、五个 sha256、Owner 批准的时间与原文所在文件、H、主比较族）"; the
stop-point-1 ruling message tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md continues it) from git objects only: the freeze
commit's metadata; the byte sha256 of the protocol and the four JSON files read with `git cat-file` at the freeze
commit; the byte sha256 of the five v1b files at the v1b freeze commit and of the v1 protocol at the v1 freeze commit
(checked against the E2B DATA_MANIFEST.json reused_frozen_files); H and the primary family read from ARM_SPACE.json at
the freeze commit; every data / input hash read from the frozen manifests (E2B at the freeze commit, v1b at the v1b
freeze commit; each row names the field).

Copied from metrix/e2/reports/freeze/make_protocol_frozen.py (METRIX-E2, the same layout); changed: the directory
metrix/e2b/, the protocol file name, the version e2b, the two Owner records and their times, H = 12.0, the compute
row (upper with both check times x 1.15, margin), the texts about the reviews and the evidence. Run from the
repository root:

  python3 -I metrix/e2b/reports/freeze/make_protocol_frozen.py <freeze commit> <output path> <review summary file>

The review summary file holds the lines of the "依据" part about the reviews (written after the reviews, by hand).
The layout is the one metrix/e2b/src/metrix_e2b/frozen_e2.py parses (version line, freeze-commit row, files section
with three hash blocks, data section with four-column rows).
"""
import hashlib
import json
import os
import subprocess
import sys

C, OUT, REVIEWS = sys.argv[1], sys.argv[2], sys.argv[3]
E2 = "metrix/e2b/"
FIVE = ["METRIX_E2B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"]
V1B = "metrix/e1-v1b/"
V1B_FIVE = ["METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json",
            "TARGET_SPACE.json"]
V1_PROTOCOL = "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md"
RECORD = E2 + "tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md"
RECORD2 = E2 + "tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md"
for _r in (RECORD, RECORD2):
    assert os.path.isfile(_r), _r


def git(*a):
    # TZ=UTC: the "format-local" dates below are then UTC, as their label says (code-reviewer round 2 MINOR)
    return subprocess.run(["git", *a], capture_output=True, check=True, env=dict(os.environ, TZ="UTC")).stdout


def sha(b):
    return hashlib.sha256(b).hexdigest()


full = git("rev-parse", C + "^{commit}").decode().strip()
parent = git("rev-parse", full + "^").decode().strip()
parent_subject = git("show", "-s", "--format=%s", parent).decode().strip()
ctime = git("show", "-s", "--format=%ad|%cd", "--date=format-local:%Y-%m-%d %H:%M:%S UTC", full).decode().strip()
subject = git("show", "-s", "--format=%s", full).decode().strip()
tree = git("rev-parse", full + "^{tree}").decode().strip()
blob = {f: git("cat-file", "blob", f"{full}:{E2}{f}") for f in FIVE}
j = {f: json.loads(blob[f]) for f in FIVE[1:]}
dm, sm, dmg, arm = j["DATA_MANIFEST.json"], j["SPLIT_MANIFEST.json"], j["DAMAGE_MANIFEST.json"], j["ARM_SPACE.json"]
for f in FIVE[1:]:
    assert j[f]["version"] == "e2b" and j[f]["status"] == "PROTOCOL_FROZEN", (f, j[f]["version"], j[f]["status"])
assert arm["pending"] == {}, arm["pending"]
assert "| 状态 | **PROTOCOL_FROZEN**" in blob["METRIX_E2B_PROTOCOL.md"].decode("utf-8")

rf = dm["reused_frozen_files"]
V1B_FREEZE, V1_FREEZE = rf["v1b_freeze_commit"], rf["v1_freeze_commit"]
for f in ("SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"):
    assert j[f]["reused_frozen_files"]["v1b_freeze_commit"] == V1B_FREEZE, f
v1b_blob = {f: git("cat-file", "blob", f"{V1B_FREEZE}:{V1B}{f}") for f in V1B_FIVE}
for f in V1B_FIVE:
    assert sha(v1b_blob[f]) == rf["v1b_files_sha256"][V1B + f], f
v1_protocol = git("cat-file", "blob", f"{V1_FREEZE}:{V1_PROTOCOL}")
assert sha(v1_protocol) == rf["v1_protocol_sha256"]
vj = {f: json.loads(v1b_blob[f]) for f in V1B_FIVE[1:]}
MANIFESTS = {E2 + f: j[f] for f in FIVE[1:]}
MANIFESTS.update({V1B + f: vj[f] for f in V1B_FIVE[1:]})

H = arm["gpu"]["H_hours"]
assert H == 12.0, H
assert arm["gpu"]["ST11_bound"] == "0.875 x H = %g h" % (0.875 * H), arm["gpu"]["ST11_bound"]
st11 = "0.875 × %s = %g 小时" % (H, 0.875 * H)
pf = arm["metrics"]["primary_family"]
comps = [c["name"] + " (" + c["metric"] + "; " + c["unit"] + ")" for c in pf["comparisons"]]
assert len(comps) == 4


def get(d, path):
    for k in path:
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d


def ref(path):
    """The field reference of the 出处 column: dotted, a key containing a dot inside a files[...] form."""
    out = ""
    for k in path:
        if "." in k and path[0] == "files" and k == path[1]:
            out += f'["{k}"]'
        else:
            out += ("." if out else "") + k
    return out


def row(label, manifest, path, kind):
    v = get(MANIFESTS[manifest], path)
    h = [x for x in v.replace("(", " ").replace(")", " ").split() if len(x) == 64] if " " in v else [v]
    assert len(h) == 1, (label, v)
    return f"| {label} | `{h[0]}` | {kind} | `{manifest}: {ref(path)}` |"


FT, GT, CT = "文件 SHA-256", "规范化 SHA-256(参考哈希;ST12)", "规范化 SHA-256"
VT = "文件 SHA-256(v1b 的 TEST 文件;第 10 步重新生成后核对;ST10)"
vdm, vdmg = vj["DATA_MANIFEST.json"], vj["DAMAGE_MANIFEST.json"]
mm = vdmg["d2"]["datasets"]["mmlu"]
anchor_src = vdm["anchor_text"]["source"]
rows_in = [row(f"Qwen/Qwen3-1.7B @ `{vdm['model']['revision']}` `{k}`", V1B + "DATA_MANIFEST.json",
               ["model", "tokenizer", "files_sha256", k], FT) for k in vdm["model"]["tokenizer"]["files_sha256"]]
rows_in += [
    row(f"锚文本来源 parquet `{anchor_src.split(' (sha256 ')[0]}`", V1B + "DATA_MANIFEST.json", ["anchor_text", "source"], FT),
    row("D1 来源 `research/mini_mythos/stage1/results/r1/eval_sets.jsonl`", V1B + "DAMAGE_MANIFEST.json",
        ["d1", "source_file_sha256"], FT),
    row(f"parcae 分词器 `tokenizer.json`({vdmg['d1']['decode_with']})", V1B + "DAMAGE_MANIFEST.json",
        ["d1", "decode_tokenizer_json_sha256"], FT),
    row(f"MMLU `cais/mmlu` @ `{mm['revision']}` `{mm['dev_source']['file']}`(D2 DEV 来源)", V1B + "DAMAGE_MANIFEST.json",
        ["d2", "datasets", "mmlu", "dev_source", "sha256"], FT),
    row(f"MMLU `{mm['test_source']['file']}`(D2 TEST 来源;第 12 节第 10 步之前只许对整个文件求哈希、读文件尾行数)",
        V1B + "DAMAGE_MANIFEST.json", ["d2", "datasets", "mmlu", "test_source", "sha256"], FT),
]
rows_gen = []
for k, v in dm["files"].items():
    if "reference_canonical_sha256" not in v:
        continue
    rows_gen.append(row(f"`{k}`", E2 + "DATA_MANIFEST.json", ["files", k, "reference_canonical_sha256"], GT))
assert len(rows_gen) == 7, len(rows_gen)
rows_other = [
    row("E2 的 320 条 fact(按 v1 第 2.2 节的比对方法)", E2 + "DATA_MANIFEST.json", ["facts_canonical_sha256"], CT),
    row("Pilot 的 160 条 fact(DATA_SEED 20261110 重新生成;预置集合)", E2 + "DATA_MANIFEST.json",
        ["name_generation", "preseed", "pilot_facts_canonical_sha256"], CT),
    row("V1 的 320 条 fact(DATA_SEED 20261128 重新生成;预置集合)", E2 + "DATA_MANIFEST.json",
        ["name_generation", "preseed", "v1_facts_canonical_sha256"], CT),
    row("锚文本 512 篇解码文本", E2 + "DATA_MANIFEST.json", ["anchor_text", "decoded_texts_canonical_sha256"], CT),
    row("32 个模板的集合", V1B + "SPLIT_MANIFEST.json", ["template_freeze", "template_set_sha256"], CT),
    row("批 1 的 fact_id 清单", E2 + "SPLIT_MANIFEST.json", ["batches", "batch1_sha256"], CT),
    row("批 2 的 fact_id 清单", E2 + "SPLIT_MANIFEST.json", ["batches", "batch2_sha256"], CT),
    row("V1 DEV 的 `d2_dev.jsonl`(E2 D2 DEV 排除其 source_row 与题面)", V1B + "DATA_MANIFEST.json",
        ["files", "d2_dev.jsonl", "reference_canonical_sha256"], CT),
]
rows_v1b_test = [
    row("v1b 的 `general_test.jsonl`", E2 + "DAMAGE_MANIFEST.json",
        ["excluded_units", "v1b_test", "general_test.jsonl_sha256"], VT),
    row("v1b 的 `d2_test.jsonl`", E2 + "DAMAGE_MANIFEST.json", ["excluded_units", "v1b_test", "d2_test.jsonl_sha256"], VT),
]
TEST_FILES = [k for k, v in dm["files"].items() if "reference_canonical_sha256" not in v]
assert TEST_FILES == ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"], TEST_FILES
with open(REVIEWS, encoding="utf-8") as fh:
    review_lines = [x.rstrip("\n") for x in fh if x.strip()]

lines = [
    "# PROTOCOL_FROZEN — METRIX-E2B",
    "",
    "当前有效版本:e2b",
    "",
    "本文件中的路径都相对仓库根目录。",
    "",
    f"Owner 批准 METRIX-E2B 的协议内容、冻结与实现,2026-12-07(JST;发出消息即批准;原话「做E2继续」)。收到 Owner 消息的时间:2026-12-07 11:09:11 UTC(2026-12-07 20:09:11 JST)。原文:`{RECORD}`(A 部分第 1–10 项为协议的改动,B 部分为审查与冻结,C 部分为实现,D 部分为停点)。该记录 A 部分写完之后停在停点 1(`metrix/e2b/reports/STOP_POINT_1_REPORT.md`:H 按原文的上限读法 > 12 小时;逐步检查只打目标批,与读另一批终点值的未改动条文矛盾)。Owner 批准停点 1 的裁决、冻结与实现,2026-12-07(JST;发出消息即批准)。收到 Owner 消息的时间:2026-12-07 12:03:57 UTC(2026-12-07 21:03:57 JST)。原文:`{RECORD2}`(A 部分第 1–6 项替换或补充原消息 A 部分,B 部分为续行:原消息 B、C、D 部分)。冻结的条件(原消息 B 部分第 1、2 项):协议与四个 JSON 的暂存树经 code-reviewer 与 data-auditor 各最多 2 轮审查(只修 BLOCKER 与实质性 MAJOR,其余登记);第 2 轮之后没有 BLOCKER,或第 2 轮之后的 BLOCKER 只属于协议与 JSON 之间的同步遗漏、清单缺项、文字与数字不一致时,修正后由提出它的一方确认 1 轮并通过。审查结论见“依据”。第 2 轮 data-auditor 的结论为 BLOCK(`metrix/e2b/reports/E2B_CHANGES.md` 第 4 部分的清单缺项 2 条,五个文件不变),修正后由 data-auditor 确认 1 轮并通过;下面的冻结提交即经确认的树加审查记录(各轮与确认轮)。批准原文所在文件:上述两个文件。",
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
    "| 标签 | `metrix-e2b-frozen`,指向冻结提交(由 Owner 推送;Executor 不创建、不推送标签) |",
    "| 仓库 / 分支 | `leotree2020/OpenMythos` / `metrix-e2` |",
    "| 内容 | METRIX-E2 五个冻结文件(冻结提交 `5d9cd85cc5c48da42571060f4b583b65f3584b1f`)按原消息 A 部分第 1–10 项(经裁决消息 A 部分第 1–6 项修改)的改动与改名(`metrix/e2b/reports/E2B_CHANGES.md`;由 `metrix/e2b/audit/e2b_protocol_apply.py` 写出);第 1 轮与第 2 轮审查之后的修正(`metrix/e2b/reviews/tree-27a3cc421759/R1_HANDLING.md`、`metrix/e2b/reviews/tree-ccc5f216ca0f/R2_HANDLING.md`;后者只改 `E2B_CHANGES.md` 第 4 部分的清单,五个文件不变);协议状态 PROTOCOL_FROZEN;四个 JSON 的 version、status、frozen;各轮审查记录与 data-auditor 的脚本及 stdout |",
    "",
    "## 冻结提交下的协议文件与 JSON(文件字节的 SHA-256)",
    "",
    f"格式与 `sha256sum` 相同。以 `git cat-file blob {full}:<路径> | sha256sum` 为准(检出时若做换行转换,工作区字节会不同)。执行时按协议第 11.2 节 ST12 (2) 逐字节比对。E2B 的五个文件:",
    "",
    "```",
] + [f"{sha(blob[f])}  {E2}{f}" for f in FIVE] + [
    "```",
    "",
    f"ST12 (2) 另比对 E2B 沿用其条文与值的 v1b 文件,取 v1b 冻结提交 `{V1B_FREEZE}` 下的字节(`git cat-file blob {V1B_FREEZE}:<路径> | sha256sum`;与 `metrix/e2b/DATA_MANIFEST.json: reused_frozen_files.v1b_files_sha256` 相同,本文件的生成脚本已核对):",
    "",
    "```",
] + [f"{sha(v1b_blob[f])}  {V1B}{f}" for f in V1B_FIVE] + [
    "```",
    "",
    f"以及 v1b 沿用其条文的 v1 协议,取 v1 冻结提交 `{V1_FREEZE}` 下的字节(`git cat-file blob {V1_FREEZE}:{V1_PROTOCOL} | sha256sum`):",
    "",
    "```",
    f"{sha(v1_protocol)}  {V1_PROTOCOL}",
    "```",
    "",
    "## 主要冻结值(取自冻结提交的 `ARM_SPACE.json`;条文以协议为准)",
    "",
    "| 项 | 值 | 出处 |",
    "|---|---|---|",
    f"| GPU 累计时间上限 H | **{H} 小时**;ST7 = {H} 小时;ST11 界限 = {st11} | `ARM_SPACE.json: gpu.H_hours`、`gpu.ST11_bound`;协议第 11.2、13、15 节;按原消息 A 部分第 7 项的规则、上限按 U1 读(裁决消息 A 部分第 4 项),不超过 Owner 批准的 12 小时 |",
    f"| 算力估计(计入 H;依据:推算,常数为实测) | 上限(U1){arm['compute']['upper_hours']['total']} 小时;两种检查的耗时各乘 1.15 时 {arm['compute']['upper_hours_checks_x_1_15']['total']} 小时;预期 {arm['compute']['expected_hours']['total']} 小时;余量(0.875 × H 减去两种检查各乘 1.15 时的上限){arm['compute']['margin_hours']['checks_x_1_15']} 小时;段 T {arm['compute']['trial_hours']} 小时(不计入 H,上限 0.5 小时) | `ARM_SPACE.json: compute`;协议第 13 节 |",
    "| 主比较族(TEST,4 个;98.75% 区间;m_R = " + f"{pf['m_R']}" + ") | a:" + ";".join(comps[:3]) + ";b:" + comps[3] + " | `ARM_SPACE.json: metrics.primary_family`;协议第 10.2 节(沿用 METRIX-E2,不变) |",
    "",
    "## 全部数据与输入文件的哈希",
    "",
    f"每个值都取自冻结的 manifest(右列为 manifest 的路径与字段;`metrix/e2b/` 下的取自 E2B 冻结提交,`metrix/e1-v1b/` 下的取自 v1b 冻结提交 `{V1B_FREEZE}`)。数据与 METRIX-E2 相同(原消息 A 部分第 9 项),manifest 中的数据字段与参考哈希与 METRIX-E2 冻结文件逐字段相同。文件 SHA-256 是文件原样字节的哈希;规范化 SHA-256 按 v1 第 0 节“哈希”的规则(v1b、E2、E2B 沿用)。第 12 节第 1 步生成的文件与读取的输入必须等于这些值,否则 ST12;v1b 的两个 TEST 文件在第 10 步重新生成后核对,不等 → ST10。",
    "",
    "### 输入文件",
    "",
    "| 文件 | 值 | 类型 | 出处 |",
    "|---|---|---|---|",
] + rows_in + [
    "",
    "模型与分词器的 revision:`Qwen/Qwen3-1.7B` @ `" + dm["model"]["revision"] + "`(`metrix/e2b/DATA_MANIFEST.json: model.revision`)。",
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
    "### v1b 的 TEST 文件(第 10 步为排除而重新生成;只核对哈希,不评测)",
    "",
    "| 文件 | 值 | 类型 | 出处 |",
    "|---|---|---|---|",
] + rows_v1b_test + [
    "",
    "## TEST",
    "",
    "本文件不授权生成或评测 TEST。E2B 的 TEST 文件(" + "、".join(f"`{t}`" for t in TEST_FILES) + ")没有参考哈希;只在协议第 12 节第 10 步、选择冻结记录提交并推送且 Owner 对 TEST 生成与评测的批准入库之后生成,其 sha256 写入 `metrix/e2b/results/st10_record.json` 与 TEST 标记。",
    "",
    "## 冻结之后",
    "",
    f"协议文件与四个 JSON 不得再改;任何改动须开新版本,并记录原因与时间。实现按 `{RECORD}` C 部分(经 `{RECORD2}` 修改)进行,冻结之后不停,直接进入 C 部分(原消息 B 部分第 4 项;批准原文入库为 `metrix/e2b/approvals/01_implementation_task_order.md`,两行 ===== 之间为两个消息的全文,裁决消息 B 部分第 2 项);执行 E2B 的各步仍须协议第 16 节的批准入库。",
    "",
    "## 依据",
    "",
    f"- 指令:`{RECORD}`(A、B 部分)与 `{RECORD2}`(A、B 部分)。",
    "- 逐处被替换的原句与替换后的条文、改名、JSON 字段与 `metrix/CLAUDE.md` 第 12 节第 4 条的清单:`metrix/e2b/reports/E2B_CHANGES.md`(由 `metrix/e2b/audit/e2b_protocol_apply.py` 与五个文件一同写出,stdout `metrix/e2b/audit/e2b_protocol_apply_stdout.txt`);数字:`metrix/e2b/audit/e2b_ruling_numbers.py`(stdout `metrix/e2b/audit/e2b_ruling_numbers_stdout.txt`)。",
    "- 停点 1:`metrix/e2b/reports/STOP_POINT_1_REPORT.md`。",
] + review_lines + [
    "- 本文件由 `metrix/e2b/reports/freeze/make_protocol_frozen.py` 从 git 对象生成(随本文件提交入库;stdout `metrix/e2b/reports/freeze/make_protocol_frozen_stdout.txt`)。",
    "",
]
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("freeze commit", full)
print("tree", tree)
for f in FIVE:
    print(sha(blob[f]), E2 + f)
for f in V1B_FIVE:
    print(sha(v1b_blob[f]), V1B + f, "(v1b freeze commit)")
print(sha(v1_protocol), V1_PROTOCOL, "(v1 freeze commit)")
print("H", H, "| ST11 bound", st11)
print("data rows", len(rows_in) + len(rows_gen) + len(rows_other) + len(rows_v1b_test))
print("wrote", OUT, "sha256", sha(open(OUT, "rb").read()))
