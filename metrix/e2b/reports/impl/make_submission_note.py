"""Write metrix/e2b/SUBMISSION_NOTE.md: the provenance and the change scope of every implementation file of METRIX E2B
(the Owner's three-in-one message, part C2: "代码放在 metrix/e2b/src/metrix_e2b/，入口 run_e2b.py，从 E2 的 45a0c52
复制后修改；SUBMISSION_NOTE.md 写明来源与每个文件的改动范围；改动之外的函数与 E2 的对应函数逐字相同（用测试或 diff 输出证明）").

The source is metrix/e2/ at commit 45a0c52976aaa5ebb85e4253b555c6af866fc104 (read with git cat-file, not from the
working tree). An E2B file is mapped to its E2 counterpart by name (metrix_e2b -> metrix_e2, run_e2b.py -> run_e2.py,
RUNBOOK_A100_E2B.md -> RUNBOOK_A100_E2.md); byte-equal -> 原样复制, different -> 改写, no counterpart -> 新写. For a
rewritten .py file the change scope is listed per unit (function, method, class body without its methods, module level
without its functions and classes; func_identity.units, the same rule as func_identity.py whose stdout is the proof):
the units that differ from E2 (CHANGED), are new (NEW) or are gone (REMOVED); every other unit is byte-equal to E2's.
The files listed are those staged in the git index under metrix/e2b/ that match GLOBS (stage the files, run this
script, stage SUBMISSION_NOTE.md); their sha256 is that of the staged blob; the units are read from the staged blobs.

  python3 -I metrix/e2b/reports/impl/make_submission_note.py            (from the repository root)
"""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import func_identity as FI  # noqa: E402

E2B = "metrix/e2b"
E2 = "metrix/e2"
SRC_COMMIT = FI.SRC_COMMIT
OUT = ROOT / E2B / "SUBMISSION_NOTE.md"
GLOBS = (".gitignore", "run_e2b.py", "RUNBOOK_A100_E2B.md", "src/**/*.py", "tests/*.py")
NOTES = {  # why each rewritten or new file differs (the units are listed by the script)
    ".gitignore": "注释中的名称(E2B);规则不变",
    "RUNBOOK_A100_E2B.md": "E2B 的操作手册(原消息 C 部分第 6 项)",
    "run_e2b.py": "名称(run_e2b.py、metrix_e2b、METRIX E2B、RUNBOOK_A100_E2B.md)",
    "src/metrix_e2b/__init__.py": "包名;说明文字改为 E2B 的协议、任务与来源",
    "src/metrix_e2b/approvals.py": "命令说明与 prog 中的包名",
    "src/metrix_e2b/compute.py": "第 13 节公式的两种检查(t_coarse、t_fine;U1 的计数;裁决 A 第 1、4 项)与预检的显存窗口(粗检、逐步检查;E2B-I6)",
    "src/metrix_e2b/contract_e2.py": "从 E2B 的冻结文件读数:T(阶段 1 2/5、阶段 2、3 1/5)、粗检间隔 6、S_max、Z 的检查步 6/12/18、段 T 的检查(6、12 粗检,7–11 强制逐步)、耗时常数;删去 OVERSHOOT 的容差",
    "src/metrix_e2b/data.py": "prog 中的包名",
    "src/metrix_e2b/evaluate.py": "学习量检查按组打分(每批各自成组;P1,裁决 A 第 1 项)",
    "src/metrix_e2b/frozen_e2.py": "路径 metrix/e2b、协议文件名、版本 e2b",
    "src/metrix_e2b/interpretations.py": "E2B 部分:v1、v1b、E2 各解释是否仍适用(E2B_APPLICABILITY),新解释 E2B-I1..I6(原消息 C 部分第 3 项;解释裁决补丁:Review Gate 2026-12-08 裁决为 ACCEPTED,文字不改,每条带裁决记录 ruling,E2B-I2 的 ruling 记 IM-4 的裁决说明;tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md A 部分);E2 部分不变",
    "src/metrix_e2b/leakage.py": "命令说明与 prog 中的包名",
    "src/metrix_e2b/models.py": "命令说明、提示文字与 prog 中的包名、手册名",
    "src/metrix_e2b/pipeline.py": "检查的三种打分与组、转逐步、s* 与另一批打分、COARSE_JUMP、Z 的分组比较、段 T 与预检的检查、记录字段(原消息 A 部分第 1、2、6 项;裁决 A 第 1、5 项);入口与手册名;自动提交说明的前缀 metrix: E2B;预检的检查记录逐 fact Score(协议第 12、14 节;data-auditor 第 1 轮 BLOCK);记录与提示中的实验名改为 E2B(Experiment ID METRIX-E2B-…、冒烟的 LABEL.txt 等;两份第 1 轮审查的观察)",
    "src/metrix_e2b/stops.py": "ST23、ST26 的文字(COARSE_JUMP 代替 OVERSHOOT);作废范围中的实验名;沿用的停止码的出处写 E2B protocol 11.2",
    "src/metrix_e2b/synthetic.py": "冒烟的设计值说明(E2B-I1);合成说明中的消息名 E2B",
    "src/metrix_e2b/termination.py": "说明中的 COARSE_JUMP 与包名",
    "src/metrix_e2b/test_data.py": "命令说明与 prog 中的包名;ST10 记录提交说明的前缀 metrix: E2B",
    "src/metrix_e2b/testgate.py": "CODE_PATHS 中的入口 run_e2b.py;TEST 标记与结果提交说明的前缀 metrix: E2B",
    "src/metrix_e2b/train.py": "检查日程 CheckSchedule(粗检、转逐步、阶段起点的 a_0、s*、NEVER、COARSE_JUMP;原消息 A 部分第 1、2 项,裁决 A 第 2、5 项)、checks_after_step、StageSpec 与 Z、段 T 的检查步",
    "tests/conftest.py": "包名与路径;说明中的实验名 E2B",
    "tests/test_equality.py": "E2B 的检查日程;原消息 C 第 4 项 (4):有无逐步检查的 torch.equal",
    "tests/test_scenarios.py": "E2B 的场景(原消息 C 第 4 项 (1)(2) 的后果)与设计值",
    "tests/test_testgate.py": "当前状态的两个测试:原为 PENDING 的 E2B-I1..I6 使两条 TEST 命令拒绝(原消息 C 第 3 项);解释裁决补丁(tasks/E2B_IMPL_RULING_OWNER_MESSAGE.md A 部分第 4 项)之后期望值改为 pending() 为空、拒绝原因不预设(说明文字同此)",
    "tests/test_trial_memory.py": "按组打分与 E2 的混合打分逐元素相等(原消息 C 第 4 项 (3));段 T 的粗检与逐步检查窗口;E2B 第一次试跑不需要 gpu_trial_redo 的批准",
    "tests/test_e2b_rules.py": "原消息 C 第 4 项 (1)–(3)、(5)、(6):三种转换、COARSE_JUMP 与三种后果、逐元素相等、SB2 重放、E2 F-stage1-202 重放",
    "tests/test_metrics_not_reached.py": "包名",
    "tests/test_rag_and_d1_test.py": "包名",
}


def git(*args, data=False):
    r = subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, check=False)
    if r.returncode != 0:
        return None
    return r.stdout if data else r.stdout.decode().strip()


def e2_path(rel):
    p = rel.replace("metrix_e2b", "metrix_e2")
    p = {"run_e2b.py": "run_e2.py", "RUNBOOK_A100_E2B.md": "RUNBOOK_A100_E2.md"}.get(p, p)
    return E2 + "/" + p


def sha(b):
    return hashlib.sha256(b).hexdigest()


def staged():
    out = {}
    for line in (git("ls-files", "-s", "--", E2B) or "").splitlines():
        meta, path = line.split("\t", 1)
        rel = path[len(E2B) + 1:]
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


def scope(old, new):
    uo, un = FI.units(old.decode("utf-8")), FI.units(new.decode("utf-8"))
    changed = [q for q in uo if q in un and uo[q] != un[q]]
    added = [q for q in un if q not in uo]
    removed = [q for q in uo if q not in un]
    same = sum(1 for q in uo if q in un and uo[q] == un[q])
    parts = []
    for label, xs in (("改", changed), ("新", added), ("删", removed)):
        if xs:
            parts.append("%s:%s" % (label, "、".join("`%s`" % q for q in xs)))
    return "; ".join(parts), same, len(changed), len(added), len(removed)


def main():
    rows, counts = [], {"原样复制": 0, "改写": 0, "新写": 0}
    tot = {"same": 0, "changed": 0, "new": 0, "removed": 0}
    files = staged()
    used = set()
    for rel, data in sorted(files.items()):
        src = e2_path(rel)
        blob = git("cat-file", "blob", "%s:%s" % (SRC_COMMIT, src), data=True)
        if blob is None:
            kind, src_cell, src_sha, units = "新写", "—", "—", ""
            if rel.endswith(".py"):
                n_new = len(FI.units(data.decode("utf-8")))
                tot["new"] += n_new
                units = "全部 %d 个单元为新" % n_new
        else:
            used.add(src)
            kind = "原样复制" if blob == data else "改写"
            src_cell, src_sha = "`%s`" % src, "`%s`" % sha(blob)
            units = ""
            if rel.endswith(".py"):
                text, s, c, a, r = scope(blob, data)
                tot["same"] += s
                tot["changed"] += c
                tot["new"] += a
                tot["removed"] += r
                units = "相同 %d;%s" % (s, text) if text else "相同 %d" % s
            if kind == "改写":
                units = ("行数 %s;" % diffstat(blob, data, rel)) + units
        counts[kind] += 1
        note = NOTES.get(rel, "") if kind != "原样复制" else ""
        if kind != "原样复制" and not note:
            note = "(无说明:请核对)"
        rows.append("| `%s` | %s | %s | %s | `%s` | %s | %s |" % (rel, kind, src_cell, src_sha, sha(data), note,
                                                               units))
    gone = []
    for p in (git("ls-tree", "-r", "--name-only", SRC_COMMIT, "--", E2 + "/src", E2 + "/tests", E2 + "/run_e2.py",
                  E2 + "/.gitignore", E2 + "/RUNBOOK_A100_E2.md") or "").splitlines():
        if p not in used and "__pycache__" not in p:
            gone.append("| `%s` | %s |" % (p, "RUNBOOK 在文档提交中加入" if p.endswith("RUNBOOK_A100_E2.md")
                                          else "(无说明:请核对)"))
    lines = [
        "# METRIX E2B 实现文件的来源与改动范围(SUBMISSION_NOTE.md)",
        "",
        "依据:原消息 C 部分第 2 项(`approvals/01_implementation_task_order.md`;`tasks/E2B_THREE_IN_ONE_OWNER_MESSAGE.md`,"
        "经 `tasks/E2B_STOP1_RULING_OWNER_MESSAGE.md` 修改)。由 `reports/impl/make_submission_note.py` 从暂存区生成"
        "(每次提交前重跑;不手工编辑;本表即该提交中的文件)。",
        "",
        "- 来源提交:`%s`(`metrix/e2/` 的实现,METRIX-E2 的最后一个提交);来源文件用 `git cat-file` 从该提交读取。"
        % SRC_COMMIT,
        "- 判定:与来源逐字节相同为「原样复制」;不同为「改写」;E2 中没有对应文件为「新写」。对应关系按文件名:"
        "`metrix_e2b` ↔ `metrix_e2`、`run_e2b.py` ↔ `run_e2.py`、`RUNBOOK_A100_E2B.md` ↔ `RUNBOOK_A100_E2.md`。",
        "- 改动范围(.py 文件):按单元(函数、方法、类体(不含方法)、模块层(不含函数与类))与 E2 的对应单元逐字节比较;"
        "「改」「新」「删」列出不同、新加、删去的单元,其余单元与 E2 逐字相同(「相同 n」)。逐单元的结果与每个改动单元的 diff:"
        "`reports/impl/func_identity_stdout.txt`(`reports/impl/func_identity.py`,同一规则)。“行数”是相对来源的增删行数"
        "(`git diff --no-index --numstat`)。",
        "- 不复制、照原路径使用的文件:`metrix/e1-v1b/scripts/owner_setup_a100.sh`(A100 环境安装,不改)与 "
        "`metrix/e1-v1b/requirements.lock`(由该脚本读取;依赖锁定沿用 v1b)。",
        "- 不在本表中的文件:`reports/`(实现阶段的记录、命令输出与生成脚本,新写)、`reviews/`(审查原始输出)、"
        "`audit/`(data-auditor 的脚本与输出)、`approvals/`、`tasks/` 与冻结的五个文件。",
        "",
        "合计:原样复制 %d、改写 %d、新写 %d,共 %d 个文件。.py 单元:与 E2 相同 %d、改 %d、新 %d、删 %d。"
        % (counts["原样复制"], counts["改写"], counts["新写"], sum(counts.values()), tot["same"], tot["changed"],
           tot["new"], tot["removed"]),
        "",
        "| E2B 文件(相对 `metrix/e2b/`) | 方式 | 来源路径 | 来源 sha256 | 本文件 sha256 | 改动的理由 | 改动范围 |",
        "|---|---|---|---|---|---|---|",
    ] + rows + [
        "",
        "## 未带入 E2B 的 E2 文件",
        "",
        "| E2 文件 | 原因 |",
        "|---|---|",
    ] + (gone or ["| (无) | |"]) + [""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("wrote %s: %s; units %s" % (OUT.relative_to(ROOT), counts, tot))


if __name__ == "__main__":
    main()
