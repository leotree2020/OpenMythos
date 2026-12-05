"""Write metrix/e1-v1b/SUBMISSION_NOTE.md: the provenance of every implementation file of METRIX E1-V1B
(Implementation Task Order V1.0 (E1-V1B), part 1, item 1: for each file the source commit, the source path, the source
sha256 and "原样复制 / 改写"; new files are marked 新写).

The source is metrix/e1-v1/ at commit a8de7a438cdf2cbb0b205ee0fd64071091967ed2 (read with git cat-file, not from the
working tree). A v1b file is mapped to its v1 counterpart by name (metrix_e1v1b -> metrix_e1v1, e1_v1b -> e1_v1,
run_v1b.py -> run_v1.py, test_run_v1b.py -> test_run_v1.py, RUNBOOK_A100_V1B.md -> RUNBOOK_A100_V1.md); byte-equal to
the counterpart -> 原样复制, different -> 改写 (also when only the package name changed), no counterpart -> 新写.
The files listed are those staged in the git index under metrix/e1-v1b/ that match GLOBS (so the note describes
exactly the tree to be committed: stage the files, run this script, stage SUBMISSION_NOTE.md); their sha256 is that of
the staged blob. The script is rerun before each commit.

  python3 metrix/e1-v1b/reports/impl/make_submission_note.py            (from the repository root)
"""
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[4]
V1B = "metrix/e1-v1b"
V1 = "metrix/e1-v1"
SRC_COMMIT = "a8de7a438cdf2cbb0b205ee0fd64071091967ed2"
OUT = ROOT / V1B / "SUBMISSION_NOTE.md"
GLOBS = (".gitignore", "requirements.lock", "run_v1b.py", "RUNBOOK_A100_V1B.md", "src/**/*.py", "tests/*.py",
         "scripts/*.sh")
NEW_NOTES = {
    "tests/test_scenarios.py": "Task Order 第二部分第 1 项的十个场景测试",
    "tests/test_gpu_trial.py": "段 T(GPU 试跑)的测试与 gpu-trial --smoke 的命令测试",
    "scripts/owner_setup_a100.sh": "Task Order 第一部分第 4 项;检查与试运行见 reports/impl/setup_dryrun.txt",
}


def git(*args, data=False):
    r = subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, check=False)
    if r.returncode != 0:
        return None
    return r.stdout if data else r.stdout.decode().strip()


def v1_path(rel):
    p = rel.replace("metrix_e1v1b", "metrix_e1v1").replace("e1_v1b", "e1_v1")
    p = {"run_v1b.py": "run_v1.py", "tests/test_run_v1b.py": "tests/test_run_v1.py",
         "RUNBOOK_A100_V1B.md": "RUNBOOK_A100_V1.md"}.get(p, p)
    return V1 + "/" + p


def sha(b):
    return hashlib.sha256(b).hexdigest()


def staged():
    """{path relative to metrix/e1-v1b/: staged blob bytes} of the index entries matching GLOBS."""
    out = {}
    for line in (git("ls-files", "-s", "--", V1B) or "").splitlines():
        meta, path = line.split("\t", 1)
        rel = path[len(V1B) + 1:]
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
    for rel, data in sorted(files.items()):
        src = v1_path(rel)
        blob = git("cat-file", "blob", "%s:%s" % (SRC_COMMIT, src), data=True)
        if blob is None:
            kind, src_cell, src_sha, delta = "新写", "—", "—", NEW_NOTES.get(rel, "")
        else:
            kind = "原样复制" if blob == data else "改写"
            src_cell, src_sha = "`%s`" % src, "`%s`" % sha(blob)
            delta = "" if kind == "原样复制" else "行数 %s" % diffstat(blob, data, rel)
        counts[kind] += 1
        rows.append("| `%s` | %s | %s | %s | `%s` | %s |" % (rel, kind, src_cell, src_sha, sha(data), delta))
    missing = []
    listed = {v1_path(r) for r in files}
    for p in (git("ls-tree", "-r", "--name-only", SRC_COMMIT, "--", V1 + "/src", V1 + "/tests", V1 + "/run_v1.py",
                  V1 + "/requirements.lock", V1 + "/.gitignore") or "").splitlines():
        if p not in listed:
            missing.append(p)
    lines = [
        "# METRIX E1-V1B 实现文件的来源(SUBMISSION_NOTE.md)",
        "",
        "依据:Implementation Task Order V1.0(E1-V1B)第一部分第 1 项。由 `reports/impl/make_submission_note.py` "
        "从暂存区生成(每次提交前重跑;不手工编辑;本表即该提交中的文件)。",
        "",
        "- 来源提交:`%s`(`metrix-e1-v1-protocol-v1`,v1 正式重跑之后的最后一个提交);来源文件用 "
        "`git cat-file` 从该提交读取。" % SRC_COMMIT,
        "- 判定:与来源逐字节相同为「原样复制」;不同为「改写」(只改了包名 `metrix_e1v1` → `metrix_e1v1b` 的也算改写);"
        "v1 中没有对应文件为「新写」。对应关系按文件名:`metrix_e1v1b` ↔ `metrix_e1v1`、`e1_v1b` ↔ `e1_v1`、"
        "`run_v1b.py` ↔ `run_v1.py`、`tests/test_run_v1b.py` ↔ `tests/test_run_v1.py`、"
        "`RUNBOOK_A100_V1B.md` ↔ `RUNBOOK_A100_V1.md`。",
        "- 改写的内容以各模块开头的说明与 v1b 协议、Task Order 的条目为准;“行数”是相对来源的增删行数"
        "(`git diff --no-index --numstat`)。",
        "- `src/metrix/e1_v1b/` 是 `src/metrix/e1_v1/check_leakage.py` 的 shim 的对应(Task Order 第一部分第 1 项)。",
        "- 不在本表中的文件:`reports/`(实现阶段的记录、命令输出与生成脚本,新写)、`reviews/`(审查原始输出)。",
        "",
        "合计:原样复制 %d、改写 %d、新写 %d,共 %d 个文件。" % (counts["原样复制"], counts["改写"], counts["新写"],
                                                    sum(counts.values())),
        "",
        "| v1b 文件(相对 `metrix/e1-v1b/`) | 方式 | 来源路径 | 来源 sha256 | 本文件 sha256 | 说明 |",
        "|---|---|---|---|---|---|",
    ] + rows + [
        "",
        "v1 的代码文件中没有带入 v1b 的:%s。" % ("无" if not missing else "、".join("`%s`" % m for m in missing)),
        "",
    ]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print("%s: %d rows (%s); v1 files not carried: %d" % (OUT.relative_to(ROOT), len(rows), counts, len(missing)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
