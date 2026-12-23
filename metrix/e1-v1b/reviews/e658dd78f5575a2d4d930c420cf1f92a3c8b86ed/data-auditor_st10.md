## data-auditor：METRIX-E1-V1B 协议第 10 节第 10 步的 L6、L8 TEST 部分（ST10）

我独立算出的四个计数都是 0，与 Executor 的 `metrix/e1-v1b/results/st10_record.json` 完全一致：两个计数相同，两个文件的 SHA-256 也相同。

先读了仓库中的 `.claude/agents/data-auditor.md`。它的 tools 行是 `Read, Grep, Glob, Write, Bash`。按调用文字，本次的目录是 `metrix/e1-v1b/audit/`。

**运行环境**：Runpod A100 主机 03c8e42e1167，只用 CPU，Python 3.12.3，只用标准库。没有加载 tokenizer，也没有加载任何模型权重。

**我写的三个文件**（都未跟踪，没有做 git 操作）：
- 脚本：`/root/OpenMythos/metrix/e1-v1b/audit/st10_test_counts_audit.py`
- 完整 stdout：`/root/OpenMythos/metrix/e1-v1b/audit/stdout/st10_test_counts_audit.txt`
- 计数文件：`/root/OpenMythos/metrix/e1-v1b/audit/st10_test_counts.json`

**执行的命令**：
`python3 -I /root/OpenMythos/metrix/e1-v1b/audit/st10_test_counts_audit.py 2>&1 | tee /root/OpenMythos/metrix/e1-v1b/audit/stdout/st10_test_counts_audit.txt`

退出码为 0，stdout 最后一行是 `RESULT: PASS`。

### 口径（独立实现，未导入或复用 Executor 代码）
- **L6**：用 `str.split()` 切词，区分大小写，词 13-gram 只在每篇文档或每个单位之内取。
  - 锚文本 512 篇，用 `text` 字段（每篇最多 128 个 id），共 44255 种 13-gram，合并成一个集合。
  - 这个集合分别与两个 TEST 文件的 13-gram 集合求交，各计交集的种类数：
    - D1：`general_test.jsonl` 全部窗口的 `text`。
    - D2：`d2_test.jsonl` 全部题面。题面字段名是 `prompt`，就是协议中的 `p`。字段名由 `d2_dev.jsonl` 与 `DAMAGE_MANIFEST.json` 第 68 行确定。
- **L8**：按 V1-I5 实现。文本和 V1 字符串都用 `str.lower()` 转小写；匹配位置的前后字符都不在 [a-z0-9] 中，或为文本边界，即算命中；每个单位最多计 1。
- **640 个 V1 字符串的来源**：`facts.jsonl` 中 320 条事实的 entity 与 answer 各一个。依据是协议第 2 节（“640 个字符串两两不同”）和 `SPLIT_MANIFEST.json` 中 L5 的 “all 640 entity / answer strings”。实测 640 个，两两不同，转小写后仍是 640 个。

### 计数文件内容
`{"kind": "st10_auditor_counts", "frozen_commit": "cad9de8e594c400083cabffcd99830c94b81f486", "general_test_sha256": "cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5", "d2_test_sha256": "d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5", "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}`

### 四个计数（上限都是 0）

| 检查 | D1 | D2 |
|---|---|---|
| L6 | 0 | 0 |
| L8 | 0 | 0 |

### 两个 TEST 文件的整文件 SHA-256
- `general_test.jsonl`：cbbc5b567f8b22be89adfcffb4187808bffa54feeb8a5553978dceca2061d2f5。共 400 行，每个领域 100 个窗口，没有超过 256 个 id 的窗口。
- `d2_test.jsonl`：d55fae41f9c544fc60fb593a99538b46b8d95da18daab855735b9e1f8a4841d5。共 800 行。

### DEV 自检与自检测试
- DEV 计数：L6 D1 0、D2 0；L8 D1 0、D2 0。与协议记录的 D1 DEV 0、D2 DEV 0 一致。
- `general_dev` 与 `d2_dev` 的整文件 SHA-256 等于协议中的参考值（e8350160…、f40c146a…）。
- `anchor_text` 与 `facts` 的 SHA-256 都出现在 `e1-v1b/DATA_MANIFEST.json` 中。
- 用合成文本做的对照全部符合预期：
  - L6 阳性对照为 1，阴性对照为 0。
  - L8 的 9 个边界用例全部正确。
  - 含一个 V1 字符串的合成文本，L8 计为 1。

### 与 `st10_record.json` 的比较
四个计数是先算完、写出计数文件之后才读这份记录的。
- `frozen_commit`：EQUAL（cad9de8e…，与 `PROTOCOL_FROZEN` 一致）
- `general_test` 的 SHA-256：EQUAL
- `d2_test` 的 SHA-256：EQUAL
- L6.D1、L6.D2、L8.D1、L8.D2：都是 EQUAL（Executor 也是 0、0、0、0）

### 需要说明的一点
调用文字要求只用标准库，所以我没有加载 tokenizer 去重新解码 id，而是直接用文件中的 `text` 字段。协议规定 `text` 字段就是送入模型的 id 的解码结果；锚文本的来源文件哈希也与 manifest 吻合。这一项不影响计数是否一致。

### TEST 内容的处理
TEST 文件只由脚本读取。stdout 和本回复中只有计数、SHA-256、行数、字段名与领域名，没有任何题目、答案、文本、n-gram 或匹配到的字符串。

### 运行后的 `git status --short`
```
?? metrix/e1-v1b/audit/st10_test_counts.json
?? metrix/e1-v1b/audit/st10_test_counts_audit.py
?? metrix/e1-v1b/audit/stdout/
```
`audit/` 以外的文件没有改动。

### 理由
两个 TEST 文件的四个计数都在上限 0 之内。我的计数和两个 SHA-256 与 Executor 的 ST10 记录逐项一致。DEV 自检为 0，与协议一致，合成对照证明两项检查能检出命中。

结论：PASS