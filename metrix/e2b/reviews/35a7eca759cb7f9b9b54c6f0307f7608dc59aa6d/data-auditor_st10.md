## data-auditor 报告:METRIX-E2B ST10,即第 12 节 TEST 第 10 步的 L6、L8 TEST 部分,以及第 4.2 节 D1 TEST 的排除

**结论:PASS。** 我独立算出的计数、排除结果和两个文件哈希,与 `st10_record.json` 逐项一致。

**运行环境:** Runpod A100 主机,主机名 `4b283c44b2d8`。只用了 CPU,解释器为 `/root/metrix-run/venv/bin/python -I`,只用到 Python 标准库和 `tokenizers` 0.23.3。我加载的只有两个分词器文件:Qwen 的 `tokenizer.json`(sha256 `aeb13307…dae4`)和 parcae 的 `tokenizer.json`(sha256 `e0021e26…ea77`),两者都与 v1b manifest 一致。没有加载任何模型权重。

**我先读过的依据:** 仓库定义 `.claude/agents/data-auditor.md`;RUNBOOK 第 3.9a、3.10 节;E2B 协议第 3、4.2、12 节;v1 协议第 3、7.2 节;Pilot 协议第 2.7 节与 L6。Executor 的代码我只读过,用来确认口径,包括窗口构造、V1-I5、`auditor_counts_record` 的格式和 `jsonl_bytes`。脚本没有导入或复制其中任何代码。

**TEST 内容的处理:** 我没有用 Read、cat、head、grep 等方式打开 TEST 文件,也没有查看 `eval_sets.jsonl` 中 split 为 test 的行。脚本只打印计数、行位置、SHA-256、行数和字段名。

### 文件
- 脚本:`/root/OpenMythos/metrix/e2b/audit/st10_test_audit.py`
- 完整 stdout:`/root/OpenMythos/metrix/e2b/audit/stdout/st10_test_audit.txt`
- 计数文件:`/root/OpenMythos/metrix/e2b/audit/st10_test_counts.json`
- 排除文件:`/root/OpenMythos/metrix/e2b/audit/st10_d1_test_exclusions.json`

### 命令
```
mkdir -p /root/OpenMythos/metrix/e2b/audit/stdout && cd /root && set -o pipefail && /root/metrix-run/venv/bin/python -I /root/OpenMythos/metrix/e2b/audit/st10_test_audit.py --repo /root/OpenMythos --work /root/metrix-run/work --inputs /root/metrix-run/inputs 2>&1 | tee /root/OpenMythos/metrix/e2b/audit/stdout/st10_test_audit.txt; echo exit=$?
```
结果为 `exit=0`。

### 我采用的口径
- **640 个 E2 字符串:** `facts.jsonl` 中 320 条 fact 的 entity 和 answer,按 fact 顺序、entity 在前。
  - 实测:640 个,两两不同,小写后仍有 640 个;fact_id 都以 `E2-` 开头;learned 240 条,unread 80 条。
- **窗口:** 先用 parcae 分词器解码 `tokens`(跳过特殊 token),再用 Qwen 分词器编码(不加特殊 token),取前 256 个 id。`text` 是这些 id 的解码结果。
- **L8:** 按 V1-I5 判定。文本小写后,字符串前后都不是 `[a-z0-9]`,或在文本边界。每个单位只计一次。
- **L6:** 词 = `str.split()`。13-gram 在每篇锚文档、每个窗口或题面之内取。锚文本 512 篇由 ids 解码,与 `text` 字段 512/512 一致,共 44255 种 13-gram。计数为交集的种类数。
- **D1 TEST 的行:** 位置只按行首的 domain、split 字段计数(0 起)。只解码 dev 行和第 125–199 位的 test 行。
- **排除顺序:** 先 L8,后 L6。

### (a) D1 TEST 每个领域的排除结果

| 领域 | rows | kept | excluded | 位置 | 原因 |
|---|---|---|---|---|---|
| books | 75 | 75 | 0 | [] | {} |
| c4 | 75 | 75 | 0 | [] | {} |
| fineweb | 75 | 75 | 0 | [] | {} |
| wikitext | 75 | 75 | 0 | [] | {} |

- kept_total = 300,每个领域的 kept 都 ≥ 60。
- 来源行数(只看行首):每个领域 dev 100 行、test 200 行;`eval_sets.jsonl` 共 1200 行,sha256 为 `8816fe5a…a155`。

### (b) 四个计数

| | D1 | D2 |
|---|---|---|
| L6 | 0 | 0 |
| L8 | 0 | 0 |

- D1 在 `general_test.jsonl` 上计算,D2 在 `d2_test.jsonl` 的 `prompt` 上计算。
- 在我自己算出的保留窗口上重算,L6 D1 = 0,L8 D1 = 0。

### (c) TEST 文件的哈希与行数

| 文件 | SHA-256 | 行数 |
|---|---|---|
| `general_test.jsonl` | `ddd1d21217933b231a1a4d60ce85fcfa22b1f140d5054578f2bc42846916c5b5` | 300 |
| `d2_test.jsonl` | `5904ca897355c34a58bbd77efa74d1a43060ef3f8a93393957dfb9594a11da59` | 700 |

我算出的保留窗口与 `general_test.jsonl` 的核对:
- 行数都是 300;
- 按顺序逐行完全相同:300/300;
- 两边的规范化摘要相等;
- 每个领域各 75 行。

### DEV 自检
- 我按 v1 规则重建了 D1 DEV 的 400 个窗口,与 `general_dev.jsonl` 逐行相同(400/400)。该文件 sha256 为 `e8350160…e281`,等于 v1b 的参考哈希。
- `d2_dev.jsonl` 共 700 行,sha256 为 `977d4506…659a`,等于协议值。
- DEV 计数:L6 D1 = 0,L6 D2 = 0;L8 D1 = 0,L8 D2 = 0。这与 E2B 协议第 3 节记录的 D1 DEV 0、D2 DEV 0 一致。
- 匹配器的辨别力:D1 DEV 中有 1 个窗口包含某个 E2 字符串的小写子串,但不构成整词,所以 L8 = 0。这说明整词边界规则在起作用。
- E2 字符串 640 个,锚文本 512 篇。

### 与 `metrix/e2b/results/st10_record.json` 的逐项比较
比较在全部结果算出、两个 JSON 写出之后才读取记录:
- `files`:两个 TEST 文件的 SHA-256 都相同。
- `d1_test.domains`:整体相等。四个领域的 rows、kept、excluded、excluded_positions、excluded_reasons 逐项相等。
- `d1_test.kept_total`:都是 300。
- `exclusions.D1`:都是 {books 0, c4 0, fineweb 0, wikitext 0}。
- `counts.L6` 与 `counts.L8`:记录都是 {D1 0, D2 0},与我的结果相同。

两个 JSON 文件的字段与 RUNBOOK 3.10 第 2 项、`testgate.auditor_counts_record` 一致。`frozen_commit` 为 `89c64b089e7917541cfb36f6dc6daad5dfad1f1d`,与 `PROTOCOL_FROZEN` 中的冻结提交相同。

### 说明(不影响结论)
1. 四个领域都没有窗口被排除,所以 TEST 上「L8 优先于 L6」这条排除路径没有被实际触发。匹配器的整词判定只在 DEV 上得到了验证(见上面的 1 个子串命中)。
2. stdout 第 6 部分有一行的标签写成了「ids of file rows equal to my re-encoding of their own text」,实际核对的是 `decode(ids) == text`(300/300)。只是标签措辞不准,数值无误。
3. v1b TEST 用过的行与第 125–199 行不相交这一项,需要重新生成 v1b TEST,不在本次指令范围内,我没有复算。
4. 范围外边缘情况:无。没有需要按 C1 防范对象登记为 MINOR 的事项。

### `git status --short`(运行后的原始输出)
```
?? metrix/e2b/audit/st10_d1_test_exclusions.json
?? metrix/e2b/audit/st10_test_audit.py
?? metrix/e2b/audit/st10_test_counts.json
?? metrix/e2b/audit/stdout/
```
只新增了 `metrix/e2b/audit/` 下的四个文件(`stdout/` 目录里只有 `st10_test_audit.txt`)。没有改动其它文件,也没有做任何 git 操作。

结论：PASS
