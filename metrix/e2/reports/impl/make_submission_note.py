"""Write metrix/e2/SUBMISSION_NOTE.md: the provenance of every implementation file of METRIX E2 (the Owner's
implementation task, part C2: the code is copied from metrix/e1-v1b/src/metrix_e1v1b/ at b76a77d and rewritten;
SUBMISSION_NOTE.md records the sources).

The source is metrix/e1-v1b/ at commit b76a77d77616df9fd4488f0086b9e61ed6835ab7 (read with git cat-file, not from the
working tree). An E2 file is mapped to its v1b counterpart by name (metrix_e2 -> metrix_e1v1b, run_e2.py ->
run_v1b.py, RUNBOOK_A100_E2.md -> RUNBOOK_A100_V1B.md; the verbatim-kept v1b modules interpretations_v1b.py and
stops_v1b.py -> interpretations.py and stops.py; the E2 interpretations.py and stops.py are new); byte-equal to the
counterpart -> 原样复制, different -> 改写 (also when only the package name changed), no counterpart -> 新写. The files
listed are those staged in the git index under metrix/e2/ that match GLOBS (stage the files, run this script, stage
SUBMISSION_NOTE.md); their sha256 is that of the staged blob. The v1b files of the same globs that E2 does not carry
are listed with the reason.

  python3 metrix/e2/reports/impl/make_submission_note.py            (from the repository root)
"""
import hashlib
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[4]
E2 = "metrix/e2"
V1B = "metrix/e1-v1b"
SRC_COMMIT = "b76a77d77616df9fd4488f0086b9e61ed6835ab7"
OUT = ROOT / E2 / "SUBMISSION_NOTE.md"
GLOBS = (".gitignore", "run_e2.py", "RUNBOOK_A100_E2.md", "src/**/*.py", "tests/*.py")
SPECIAL = {"src/metrix_e2/interpretations.py": None, "src/metrix_e2/stops.py": None,
           "src/metrix_e2/interpretations_v1b.py": "src/metrix_e1v1b/interpretations.py",
           "src/metrix_e2/stops_v1b.py": "src/metrix_e1v1b/stops.py"}
NEW_NOTES = {
    "src/metrix_e2/contract_e2.py": "E2 的协议数值(ARM_SPACE.json 等四个 JSON 与协议正文)",
    "src/metrix_e2/damage_e2.py": "E2 4.2:v1b TEST 的重新生成、D1 TEST 第 125–199 行与排除(E2-I7)、D2 TEST",
    "src/metrix_e2/frozen_e2.py": "E2 的冻结文件与 PROTOCOL_FROZEN(ST12 (2))",
    "src/metrix_e2/interpretations.py": "E2-I1..I13(Review Gate 2026-12-06 裁决:ACCEPTED,E2-I4、E2-I7 的文字改写,见 tasks/E2_IMPL_RULING_OWNER_MESSAGE.md)与 v1/v1b 解释的沿用判定;v1b 原文件保留为 interpretations_v1b.py",
    "src/metrix_e2/metrics.py": "E2 第 10、11.1、11.3 节的全部量",
    "src/metrix_e2/rag.py": "E2 第 8 节 RAG",
    "src/metrix_e2/stops.py": "E2 11.2 的停止码(含 ST23–ST27);v1b 原文件保留为 stops_v1b.py",
    "src/metrix_e2/streams.py": "E2 5.3 的训练流",
    "tests/test_equality.py": "C4:E1(有无检查 torch.equal)、E2、共享阶段 1 checkpoint 与从头训练 torch.equal、Z",
    "tests/test_rag_and_d1_test.py": "C4:RAG 检索确定性;B4b 的两个 D1 TEST 测试",
    "tests/test_trial_memory.py": "试跑显存补丁 C 1、C 3(tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md):每批之后恰好释放一次;与 a35dff1 的代码分数逐元素相等;memory_reserved_at_start 只是记录字段;已有另一台机器的 BLOCKED 记录时的 trial_target",
    "tests/test_metrics_not_reached.py": "协议 10.2:TEST 上不可比较的比较(NOT_PRODUCED 与 DEV 值;code-reviewer 工作提交 1 "
                                         "第 1 轮 MAJOR 1)",
}
NOT_CARRIED = {
    "src/metrix/e1_v1b/__init__.py": "v1b 的 check_leakage shim(v1b Task Order);E2 不需要",
    "src/metrix/e1_v1b/check_leakage.py": "同上",
    "src/metrix_e1v1b/gate.py": "Gate 0 / Gate D 与 margin:E2 没有(E2 11.2)",
    "src/metrix_e1v1b/gate_d.py": "同上",
    "src/metrix_e1v1b/iso.py": "iso 点与 L 的选择:E2 没有;检查日程在 train.CheckSchedule",
}
NOT_CARRIED_TESTS = ("v1b 的其余单元测试(test_approvals、test_contract、test_damage_data、test_data_hashes、"
                     "test_environment、test_evaluate、test_gate、test_gate_d、test_gpu_trial、test_iso、test_leakage、"
                     "test_run_v1b、test_st12、test_stats、test_step11、test_stops、test_termination、test_train)未移植:"
                     "它们针对 v1b 的模块与数值;E2 的这些路径由冒烟测试(段 T、段 1–8、TEST 拒绝、合成 TEST、终止前自检)"
                     "与 data-auditor 的演练覆盖,见实现报告。test_testgate 已移植为 tests/test_testgate.py(上表,改写;"
                     "code-reviewer 工作提交 1 第 1 轮 MAJOR 3)。")


def git(*args, data=False):
    r = subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, check=False)
    if r.returncode != 0:
        return None
    return r.stdout if data else r.stdout.decode().strip()


def v1b_path(rel):
    if rel in SPECIAL:
        return None if SPECIAL[rel] is None else V1B + "/" + SPECIAL[rel]
    p = rel.replace("metrix_e2", "metrix_e1v1b")
    p = {"run_e2.py": "run_v1b.py", "RUNBOOK_A100_E2.md": "RUNBOOK_A100_V1B.md"}.get(p, p)
    return V1B + "/" + p


def sha(b):
    return hashlib.sha256(b).hexdigest()


def staged():
    out = {}
    for line in (git("ls-files", "-s", "--", E2) or "").splitlines():
        meta, path = line.split("\t", 1)
        rel = path[len(E2) + 1:]
        if "__pycache__" in rel or not any(PurePosixPath(rel).full_match(g) for g in GLOBS):
            continue
        out[rel] = git("cat-file", "blob", meta.split()[1], data=True)
    return out


def diffstat(blob, data, rel):
    with tempfile.NamedTemporaryFile(suffix=Path(rel).suffix) as f, \
            tempfile.NamedTemporaryFile(suffix=Path(rel).suffix) as g:
        f.write(blob)
        f.flush()
        g.write(data)
        g.flush()
        r = subprocess.run(["git", "-C", str(ROOT), "diff", "--no-index", "--numstat", "--", f.name, g.name],
                           capture_output=True, check=False)
    parts = r.stdout.decode().split()
    return "+%s −%s" % (parts[0], parts[1]) if len(parts) >= 2 else "?"


def main():
    rows, counts = [], {"原样复制": 0, "改写": 0, "新写": 0}
    files = staged()
    used = set()
    for rel, data in sorted(files.items()):
        src = v1b_path(rel)
        blob = git("cat-file", "blob", "%s:%s" % (SRC_COMMIT, src), data=True) if src else None
        if blob is None:
            kind, src_cell, src_sha, note = "新写", "—", "—", NEW_NOTES.get(rel, "")
        else:
            used.add(src)
            kind = "原样复制" if blob == data else "改写"
            src_cell, src_sha = "`%s`" % src, "`%s`" % sha(blob)
            note = "" if kind == "原样复制" else "行数 %s" % diffstat(blob, data, rel)
        counts[kind] += 1
        rows.append("| `%s` | %s | %s | %s | `%s` | %s |" % (rel, kind, src_cell, src_sha, sha(data), note))
    gone = []
    for p in (git("ls-tree", "-r", "--name-only", SRC_COMMIT, "--", V1B + "/src", V1B + "/run_v1b.py",
                  V1B + "/.gitignore") or "").splitlines():
        if p not in used:
            gone.append("| `%s` | %s |" % (p, NOT_CARRIED.get(p[len(V1B) + 1:], "(无说明:请核对)")))
    lines = [
        "# METRIX E2 实现文件的来源(SUBMISSION_NOTE.md)",
        "",
        "依据:Owner 的实现任务第 C2 项(`approvals/01_implementation_task_order.md`;"
        "`tasks/E2_REVISION_FREEZE_IMPL_OWNER_MESSAGE.md`)。由 `reports/impl/make_submission_note.py` 从暂存区生成"
        "(每次提交前重跑;不手工编辑;本表即该提交中的文件)。",
        "",
        "- 来源提交:`%s`(`metrix/e1-v1b/` 的实现,v1b 结束时的提交);来源文件用 `git cat-file` 从该提交读取。"
        % SRC_COMMIT,
        "- 判定:与来源逐字节相同为「原样复制」;不同为「改写」(只改了包名 `metrix_e1v1b` → `metrix_e2` 的也算改写);"
        "v1b 中没有对应文件为「新写」。对应关系按文件名:`metrix_e2` ↔ `metrix_e1v1b`、`run_e2.py` ↔ `run_v1b.py`、"
        "`RUNBOOK_A100_E2.md` ↔ `RUNBOOK_A100_V1B.md`;原样保留的 v1b 模块 `interpretations_v1b.py`、`stops_v1b.py` ↔ "
        "v1b 的 `interpretations.py`、`stops.py`;E2 的 `interpretations.py`、`stops.py` 为新写。",
        "- 改写的内容以各模块开头的说明与 E2 协议、实现任务的条目为准;“行数”是相对来源的增删行数"
        "(`git diff --no-index --numstat`)。",
        "- 不复制、照原路径使用的 v1b 文件:`metrix/e1-v1b/scripts/owner_setup_a100.sh`(A100 环境安装,不改;"
        "RUNBOOK_A100_E2.md)与 `metrix/e1-v1b/requirements.lock`(由该脚本读取)。",
        "- 不在本表中的文件:`reports/`(实现阶段的记录、命令输出与生成脚本,新写)、`reviews/`(审查原始输出)、"
        "`audit/`(data-auditor 的脚本与输出)、`approvals/`。",
        "",
        "合计:原样复制 %d、改写 %d、新写 %d,共 %d 个文件。" % (counts["原样复制"], counts["改写"], counts["新写"],
                                                    sum(counts.values())),
        "",
        "| E2 文件(相对 `metrix/e2/`) | 方式 | 来源路径 | 来源 sha256 | 本文件 sha256 | 说明 |",
        "|---|---|---|---|---|---|",
    ] + rows + [
        "",
        "## 未带入 E2 的 v1b 文件",
        "",
        "| v1b 文件 | 原因 |",
        "|---|---|",
    ] + gone + ["", NOT_CARRIED_TESTS, ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("wrote %s: %s" % (OUT.relative_to(ROOT), counts))


if __name__ == "__main__":
    main()
