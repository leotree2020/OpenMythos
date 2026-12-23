"""Stage D, Review Gate ruling 2026-12-02 item 1: move every file under metrix/e1-v1/results/ with git mv to
metrix/e1-v1/aborted/run_20261202T062544Z/ (relative paths kept), verify sha256 before == after for every file,
write the README.md of the aborted run. Prints every value it uses. Run from the repository root."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

SRC = "metrix/e1-v1/results"
DST = "metrix/e1-v1/aborted/run_20261202T062544Z"


def git(*a):
    r = subprocess.run(["git", *a], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("git %s failed: %s" % (a, r.stderr))
    return r.stdout


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


head = git("rev-parse", "HEAD").strip()
print("HEAD", head)
st = git("status", "--porcelain", "--untracked-files=all", "--ignored", "--", SRC)
print("status of %s before (untracked / ignored / modified):" % SRC, repr(st))
if st.strip():
    sys.exit("results/ has untracked, ignored or modified paths")
tracked = sorted(git("ls-files", "--", SRC).split("\n")[:-1])
on_disk = sorted(p.as_posix() for p in Path(SRC).rglob("*") if p.is_file())
print("tracked files", len(tracked), "files on disk", len(on_disk))
if tracked != on_disk:
    sys.exit("tracked files differ from the files on disk")
before = {}
for f in tracked:
    rel = f[len(SRC) + 1:]
    blob = git("rev-parse", "HEAD:%s" % f).strip()
    before[rel] = {"sha256": sha(f), "bytes": Path(f).stat().st_size, "blob": blob}
    print("before", rel, before[rel]["bytes"], before[rel]["sha256"], blob)
if Path(DST).exists():
    sys.exit("%s exists" % DST)
Path(DST).parent.mkdir(parents=True, exist_ok=True)
print("$ git mv %s %s" % (SRC, DST))
print(git("mv", SRC, DST), end="")
after = {}
for rel in before:
    f = "%s/%s" % (DST, rel)
    blob = git("rev-parse", ":%s" % f).strip()        # the blob in the index
    after[rel] = {"sha256": sha(f), "bytes": Path(f).stat().st_size, "blob": blob}
    print("after", rel, after[rel]["bytes"], after[rel]["sha256"], blob)
moved = sorted(p.relative_to(DST).as_posix() for p in Path(DST).rglob("*") if p.is_file())
equal = [rel for rel in before if before[rel] == after[rel]]
print("files after the move", len(moved), "same set of relative paths", moved == sorted(before))
print("equal (sha256, bytes, blob)", len(equal), "of", len(before))
print("results/ still exists:", Path(SRC).exists())
if len(equal) != len(before) or moved != sorted(before):
    sys.exit("MISMATCH")

rows = "\n".join("| `%s` | %d | `%s` | `%s` | %s |" % (rel, before[rel]["bytes"], before[rel]["sha256"],
                                                      after[rel]["sha256"], "相等" if before[rel] == after[rel] else "不等")
                 for rel in sorted(before))
readme = """# 作废的一次运行 run_20261202T062544Z

| 项 | 值 |
|---|---|
| 运行 | E1-V1 的第一次正式运行(`run_v1.py formal`,开始于 2026-12-02 06:25:44 UTC;命令输出 `command_output/formal_20261202T062544Z.txt`) |
| 主机与设备 | Owner 租用的 Runpod 容器,主机名 `0e65e04ee5d3`,`NVIDIA A100 80GB PCIe`(`command_output/env.txt`) |
| 状态 | **作废的一次运行**(Review Gate 裁决 2026-12-02 第 1 项,作用范围:E1-V1 直至结束;`tasks/IMPL_D_OWNER_MESSAGE.md`)。记录全部保留,不删除、不改内容 |
| 作废原因 | 实现缺陷,不带停止码的崩溃;没有任何方法比较的结果产生 |
| 停止的步骤 | 协议第 10 节第 6 步:F 种子 101 在第 1 个剂量点(第 1 遍结束,第 30 步之后)的 DEV 评测中,`evaluate.next_token_logprobs`(D2)抛出 `torch.OutOfMemoryError`(请求 14.15 GiB;PyTorch 已分配 47.34 GiB,已保留未分配 19.86 GiB,空闲 11.49 GiB;回溯见 `command_output/formal_20261202T062544Z.txt`)。第 1–5 步已完成(Gate D PASS,D2 QUALIFIED;MARGIN_RECORD 已推送)。第 1–9 步的实验记录 `experiment_record_steps1-9_20261202T062546Z.json`:Status `NOT_TESTED`,stop code `null`,step 6 |
| 最后的提交 | formal 自动写出的最后一个提交:`8033fef36f5ae912174ae02eff01b73bc8488dd3`(第 1–9 步的实验记录);崩溃后的证据提交(本目录的文件移动之前的最后一次改动):`592684214ce89742a6b7c66a0992ca4643ea8033`;移动提交的父提交:`%(head)s` |
| 累计 GPU 秒数 | **2,270**(`<work>/gpu_clock.json` 的唯一一段 `[1796192758.6014717, 1796195028.576561]`,差 2269.975 秒;`command_output/r2_work_listing_20261202T070517Z.txt`) |
| TEST | 未生成,未评测 |
| 移动 | `git mv %(src)s %(dst)s`:`results/` 下全部 %(n)d 个已跟踪文件(移动前没有未跟踪、被忽略或改动的路径)原样移到本目录,保持相对于 `results/` 的路径;移动后逐个核对 sha256、字节数与 git blob,%(eq)d / %(n)d 相等(下表)。文件内容中的路径与提交号(例如实验记录的 `records_written`)仍指移动前的 `metrix/e1-v1/results/…`,内容未改 |
| 不移动 | `approvals/02_gpu_rental.md` 与 `tasks/` |
| 之后 | 重跑从第 1 步开始,使用新的机器、新的 `<work>` 与新的 `gpu_rental` 批准(序号 03);Gate D 与 MARGIN_RECORD 按同一规则重新产生,本目录的数值只作对照报告,不作选择(Review Gate 裁决 2026-12-02 第 6、7 项) |

## 移动前后每个文件的 sha256

相对路径:移动前相对 `metrix/e1-v1/results/`,移动后相对本目录 `metrix/e1-v1/aborted/run_20261202T062544Z/`(两者相同)。

| 相对路径 | 字节 | sha256(移动前) | sha256(移动后) | 核对 |
|---|---|---|---|---|
%(rows)s
""" % {"head": head, "src": SRC, "dst": DST, "n": len(before), "eq": len(equal), "rows": rows}
Path(DST, "README.md").write_text(readme, encoding="utf-8")
print("README.md written, sha256", sha(Path(DST, "README.md")))
print(json.dumps({"n": len(before), "equal": len(equal)}))
