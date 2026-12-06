"""data-auditor, METRIX-E2 supplementary revision, round 3, item R2: completeness of ruling part A item 2.

Object: the staged tree 2cb3988e (read with git show; R1 shows worktree == tree for the reviewed files).
R2.1 every place listed in ruling A2 is changed and its new text carries every element of the ruling rule
     (order L8 then L6; L8 with the 640 E2 strings; keep all others; no redraw / no replacement; < 60 -> ST10;
     L6, L8 TEST counts on the kept windows must be 0, Executor and data-auditor separately, equal, else ST10;
     record per domain the number excluded and the positions; D1 values on the kept windows, windows per domain in
     the report; 60 to 75 per domain, 240 to 300 in all).
R2.2 residual scan of the whole protocol and of every JSON string: phrases of the old rule ('全部使用', '不排除',
     '不是 75', '共 300', '300', 'all used', 'no exclusion', 'other than 75', '75 per domain', ...); every hit is
     classified by an explicit rule written below; an unclassified hit is an inconsistency.
R2.3 the notes of REVISION_CHANGES.md 4.0 (places not changed): each claim checked against the files.
R2.4 arithmetic and the inherited formulas (v1 7.1 D1 levels, v1 8 D1 bootstrap) with unequal windows per domain.
R2.5 section 17 'supplementary revision' row vs the ruling text (normalised punctuation).
My own code only. No TEST data: eval_sets.jsonl is not opened; the 75 test rows per domain at positions 125-199
are taken from my own round-1 row-prefix count (da_rv1_b_d1dev_stdout.txt). CPU only. Run:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv3_r2_complete.py
"""
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
TREE = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"
BASE = "374fff9280f8d2bdf2770ec84aedd356809c34bc"
V1 = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
E2 = "metrix/e2/"
JS = ["ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
FAILS = []
NOTES = []


def cmp(label, got, want, tag="expected", width=96):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def show(rev, path):
    return git("show", f"{rev}:{path}").decode("utf-8")


def nodes(o, p=()):
    yield p, o
    if isinstance(o, dict):
        for k, v in o.items():
            yield from nodes(v, p + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from nodes(v, p + (i,))


def norm(s):
    """Full-width punctuation of the Owner message -> the protocol's half-width style."""
    for a, b in [("，", ","), ("；", ";"), ("：", ":"), ("（", "("), ("）", ")"), ("。", "。")]:
        s = s.replace(a, b)
    return s


def has_all(label, text, parts):
    missing = [p for p in parts if p not in text]
    cmp(f"{label}: required elements missing", missing, [])
    return not missing


def before(label, text, a, b):
    ia, ib = text.find(a), text.find(b)
    cmp(f"{label}: '{a}' comes before '{b}'", 0 <= ia < ib, True)


print("data-auditor rv3 item R2 (completeness of ruling A2); TREE", TREE)
print("host", socket.gethostname(), "; python", platform.python_version(), "; CPU only; no model, no tokenizer, no TEST data")

P = show(TREE, E2 + "METRIX_E2_PROTOCOL.md")
L = P.split("\n")
J = {f: json.loads(show(TREE, E2 + f)) for f in JS}
RUL = open(f"{REPO}/{E2}tasks/E2_STOP1_RULING_OWNER_MESSAGE.md", encoding="utf-8").read()


def line_starting(prefix):
    hits = [i for i, l in enumerate(L) if l.startswith(prefix)]
    cmp(f"protocol: exactly one line starts with {prefix[:40]!r}", len(hits), 1, width=96)
    return L[hits[0]] if hits else ""


# ---------------------------------------------------------------- R2.1
print("\n== R2.1 each place listed in ruling A2")
a2 = re.search(r"^2\. D1 TEST 的排除规则.*$", RUL, flags=re.M).group(0)
print("  ruling A2 (verbatim):", a2)

row = line_starting("| D1 TEST `general_test.jsonl`")
has_all("4.2 D1 TEST row", row, [
    "第 125–199 行按文件顺序取窗口", "窗口同 v1", "依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口",
    "保留其余全部", "不重抽、不补充", "记录每个领域的排除数与被排除行的位置(`results/st10_record.json`)",
    "任一领域保留的窗口数 < 60 → ST10", "保留的窗口上 E2 的 L6、L8 的 TEST 计数须为 0",
    "Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10",
    "D1 的各项数值在保留的窗口上按原公式(第 4.1 节)计算", "报告中写明每个领域的窗口数",
    "| 每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10) |",
    "取代修订第 4 项的「全部使用、不排除」"])
before("4.2 D1 TEST row", row, "触发 L8", "触发 L6")
cmp("4.2 D1 TEST row: '**全部使用**' no longer present", "**全部使用**" in row, False)
cmp("4.2 D1 TEST row: last column", row.rstrip(" |").rsplit("| ", 1)[-1], "每个领域 60 至 75,共 240 至 300(保留的窗口;< 60 → ST10)")

sent = line_starting("需要排除的条目")
has_all("4.2 'need to exclude' sentence", sent, [
    "D1 TEST 只取从未用过的行(第 125–199 行", "依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口",
    "保留其余全部,不重抽、不补充", "A 部分第 2 项"])
before("4.2 sentence", sent, "触发 L8", "触发 L6")

l6 = line_starting("| L6 |")
has_all("3 L6 row", l6, ["D1 TEST:生成时在排除触发 L8 的窗口之后排除触发 L6 的窗口(第 4.2 节)",
                          "TEST 计数在保留的窗口上计算,须为 0", "Executor 与 data-auditor 各自计算,两者一致;否则 ST10"])
cmp("3 L6 row: limit column", l6.split(" | ")[2], "0")
l8 = line_starting("| L8 |")
has_all("3 L8 row", l8, ["以 E2 的 640 个字符串为对象", "D1 TEST:生成时先排除触发 L8 的窗口(第 4.2 节)",
                          "TEST 计数在保留的窗口上计算,须为 0", "Executor 与 data-auditor 各自计算,两者一致;否则 ST10"])
cmp("3 L8 row: limit column", l8.split(" | ")[2], "0")

st10 = line_starting("- ST10:")
has_all("11.2 ST10", st10, ["D1 TEST 的 L6、L8 在保留的窗口上计算,须为 0", "D1 TEST 某个领域保留的窗口数 < 60(第 4.2 节)",
                            "两份计算不一致", "D2 TEST 不足 700"])
cmp("11.2 ST10: '不是 75' no longer present", "不是 75" in st10, False)

scale = line_starting("**规模**")
has_all("4.2 scale paragraph", scale, ["依次排除触发 L8、L6 的窗口后保留其余全部", "每个领域 60 至 75,共 240 至 300",
                                         "任一领域 < 60 → ST10"])
c13 = line_starting("- **耗时常数**")
has_all("13 time constants", c13, ["TEST 的 D1 为每个领域 60 至 75、共 240 至 300 个窗口(第 4.2 节)"])
c15 = line_starting("磁盘(建议 ≥ 250 GB)只是租用建议")
has_all("15 'all other values'", c15, ["D1 TEST 每个领域 60 至 75、共 240 至 300(保留的窗口;< 60 → ST10)"])

d1t = J["DAMAGE_MANIFEST.json"]["d1"]["test"]
has_all("DAMAGE d1.test.rule", d1t["rule"], [
    "per domain the test-split rows at positions 125-199 in file order, window as v1",
    "exclude the windows triggering L8 (the 640 E2 strings), then the windows triggering L6",
    "keep all the others (no redraw, no replacement",
    "record per domain the number excluded and the positions of the excluded rows (results/st10_record.json)",
    "a domain with fewer than 60 kept windows -> ST10",
    "the E2 L6 and L8 TEST counts on the kept windows must be 0, computed by the Executor and by data-auditor separately and equal",
    "else ST10", "D1 values on the kept windows by the unchanged formulas (protocol 4.1)",
    "the number of windows per domain stated in the report"])
cmp("DAMAGE d1.test.rule: 'all used (no exclusion' no longer present", "all used (no exclusion" in d1t["rule"], False)
has_all("DAMAGE d1.test.per_domain", d1t["per_domain"], ["60 to 75", "fewer than 60 kept in a domain -> ST10"])
has_all("DAMAGE d1.test.windows", d1t["windows"], ["240 to 300", "60 to 75 each", "recorded in results/st10_record.json",
                                                   "stated in the report"])
cmp("DAMAGE d1.test.pool_positions (unchanged)", d1t["pool_positions"], [125, 199])
has_all("DAMAGE d1.scale_reason", J["DAMAGE_MANIFEST.json"]["d1"]["scale_reason"],
        ["except those triggering L8 or L6", "60 to 75 per domain, 240 to 300 in all", "fewer than 60 in a domain -> ST10"])
gt = J["DATA_MANIFEST.json"]["files"]["general_test.jsonl"]["content"]
has_all("DATA files.general_test.jsonl.content", gt, [
    "positions 125-199 in file order", "the windows triggering L8 (the 640 E2 strings) and then L6 excluded",
    "all others kept", "60 to 75 per domain, 240 to 300 in all", "fewer than 60 in a domain -> ST10"])
rv7 = J["ARM_SPACE.json"]["reported_values"][7]
has_all("ARM reported_values[7] (the ST10 record)", rv7["value"], [
    "D1 TEST per domain: windows kept, number excluded and the positions of the excluded rows, L8 then L6",
    "fewer than 60 kept in a domain -> ST10", "D1 TEST on the kept windows, must be 0 and agree, else ST10"])
cmp("ARM reported_values[7].file", rv7["file"], "metrix/e2/results/st10_record.json")
has_all("ARM reported_values[8] (report states windows per domain)", J["ARM_SPACE.json"]["reported_values"][8]["value"],
        ["D1 on the kept TEST windows with the number of windows per domain"])
st_json = [(f, p) for f in JS for p, v in nodes(J[f]) if isinstance(v, str) and re.search(r"\bST10\b", v)]
print("  JSON strings naming ST10 (all checked above or in R2.2):")
for f, p in st_json:
    print("   ", f, p)

# ---------------------------------------------------------------- R2.2
print("\n== R2.2 residual scan for the old rule")
PAT_P = re.compile(r"全部使用|不排除|不是 75|共 300|\b300\b|每个领域 75|D1 TEST 300|不抽取")
# classification rules for protocol hits (line text, match) -> reason; None = unclassified
s17_supp = next(i for i, l in enumerate(L) if l.startswith("| e2(补充修订)"))


def classify_p(i, line, m, ctx):
    tok = m.group(0)
    if tok == "300" and ("240 至 300" in ctx or "共 240 至 300" in ctx):
        return "new range 240 to 300"
    if tok == "300" and ("F-rep4 300" in ctx or "300 → 100" in ctx or "300 / 126" in ctx or "S_max(150、300、180)" in ctx
                         or "F-rep4 300(2.38 倍)" in ctx or "S_max = 300" in ctx):
        return "S_max of F-rep4 (unrelated)"
    if tok == "每个领域 75" and "每个领域 75 行" in ctx:
        return "available rows (the 75 never-used rows at positions 125-199, not the window count)"
    if line.startswith("| D1 DEV `general_dev.jsonl`") and tok == "不排除":
        return "D1 DEV (not D1 TEST)"
    if line.startswith("需要排除的条目") and tok == "不排除" and "D1 DEV 不排除" in ctx:
        return "D1 DEV (not D1 TEST)"
    if tok in ("全部使用", "不排除") and "取代修订第 4 项的「全部使用、不排除」" in line and "「全部使用、不排除」" in ctx:
        return "quoted as replaced (4.2 row)"
    if line.startswith("1. 第 0 节与第 4.2 节的 E2 DEV 池") and tok == "全部使用":
        return "section 15 ruling record item 1 (superseded per section 17 supplementary row; REVISION_CHANGES 4.0)"
    if line.startswith("| e2 |") and i < s17_supp and tok == "全部使用":
        return "section 17 'e2' row (record; superseded per section 17 supplementary row)"
    if i >= s17_supp - 1 and line.startswith("| e2") and tok in ("全部使用", "不排除"):
        return "section 17 new rows quoting the replaced words"
    return None


unclassified = []
for i, line in enumerate(L):
    for m in PAT_P.finditer(line):
        ctx = line[max(0, m.start() - 30): m.end() + 30]
        why = classify_p(i, line, m, ctx)
        print(f"  protocol line {i + 1}: {m.group(0)!r}  ctx={ctx!r}  -> {why}")
        if why is None:
            unclassified.append((i + 1, m.group(0)))
cmp("protocol: unclassified hits of the old D1 TEST rule", unclassified, [])

PAT_J = re.compile(r"all used|no exclusion|other than 75|75 per domain|\b300\b|\b75\b|300 windows", re.I)
unclassified_j = []
for f in JS:
    for p, v in nodes(J[f]):
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)) and v in (75, 300):
            why = "S_max of F-rep4 (unrelated)" if p == ("stages", "F-rep4.stage2", "S_max") else None
            print(f"  {f} {p} = {v!r} -> {why}")
            if why is None:
                unclassified_j.append((f, p))
            continue
        if not isinstance(v, str):
            continue
        for m in PAT_J.finditer(v):
            ctx = v[max(0, m.start() - 40): m.end() + 40]
            tok = m.group(0).lower()
            why = None
            if tok == "300" and "240 to 300" in ctx:
                why = "new range 240 to 300"
            elif tok in ("75", "75 per domain") and ("60 to 75" in ctx or "out of the 75 rows" in ctx):
                why = "new range / available rows"
            elif tok == "75" and "98.75%" in ctx:
                why = "98.75% interval (unrelated)"
            elif tok == "75" and p in [("d1", "free_rows_per_domain", "test")]:
                why = "available rows at positions 125-199 (not the D1 TEST window count)"
            elif tok == "75" and "only 75 never-used test rows per domain remain" in ctx:
                why = "available rows (scale_reason)"
            elif tok in ("all used",) and "replacing the 'all used' of revision item 4" in v and "'all used'" in ctx:
                why = "quoted as replaced"
            elif tok == "300" and ("180 -> 60, 150 -> 50, 300 -> 100" in v):
                why = "S_max of F-rep4 (unrelated)"
            print(f"  {f} {p}: {m.group(0)!r} ctx={ctx!r} -> {why}")
            if why is None:
                unclassified_j.append((f, p, m.group(0)))
cmp("JSON: unclassified hits of the old D1 TEST rule", unclassified_j, [])

# ---------------------------------------------------------------- R2.3
print("\n== R2.3 REVISION_CHANGES.md 4.0 notes (places not changed)")
s15 = line_starting("1. 第 0 节与第 4.2 节的 E2 DEV 池")
cmp("15 ruling item 1 still reads 'D1 TEST 取第 125–199 行全部使用(修订第 4 项)'",
    "D1 TEST 取第 125–199 行全部使用(修订第 4 项)" in s15, True)
s15_head = [l for l in L if l.startswith("**撰写时交 Review Gate 决定或确认的读法与风险:裁决**")]
cmp("15: that item sits under the heading of Review Gate rulings (a decision record)", len(s15_head), 1)
supp = L[s17_supp]
cmp("17 supplementary row says it supersedes 'all used' of revision item 4 and names both old places",
    "本条取代修订第 4 项中 D1 TEST 的「全部使用、不排除」(第 15 节表后裁决第 1 条与上面“e2”一行中的这几个字是当时的记录,不再适用)" in supp, True)
cmp("4.2 row also says it replaces 'all used, no exclusion' of revision item 4", "取代修订第 4 项的「全部使用、不排除」" in row, True)
cmp("ruling A2's list of places does not name section 15 item 1 or the section 17 'e2' row (so 'not listed -> not changed')",
    ("第 15 节" in a2, "第 17 节" in a2.split("理由写入第 17 节")[0]), (False, False))
tid = line_starting("| Task ID |")
cmp("Task ID line unchanged BASE -> TREE", tid == next(l for l in show(BASE, E2 + "METRIX_E2_PROTOCOL.md").split("\n")
                                                     if l.startswith("| Task ID |")), True)
sp = J["SPLIT_MANIFEST.json"]["leakage_checks"]
cmp("SPLIT L6 rule counts on general_test (= the kept windows after A2)", "general_test" in sp["L6_anchor_ngram"]["rule"], True)
cmp("SPLIT L8 rule: 640 E2 strings on the E2 damage sets", sp["L8_fictional_strings_in_damage_sets"]["rule"],
    "v1 L8 with the 640 E2 strings, on the E2 damage sets")
cmp("SPLIT timing: Executor and data-auditor separately, counts only, must agree (ST10)",
    "computed by the Executor and by data-auditor separately, counts only, must agree (ST10)" in sp["timing"], True)
cmp("SPLIT_MANIFEST: only 'frozen' changed BASE -> TREE",
    {k for k in J["SPLIT_MANIFEST.json"] if J["SPLIT_MANIFEST.json"][k] != json.loads(show(BASE, E2 + "SPLIT_MANIFEST.json"))[k]},
    {"frozen"})
cmp("DATA general_test content says only kept windows are in the file ('all others kept')", "all others kept" in gt, True)
cmp("DAMAGE free_rows_per_domain.test (available rows, unchanged)",
    J["DAMAGE_MANIFEST.json"]["d1"]["free_rows_per_domain"]["test"],
    "75 (positions 125-199); disjointness from the v1b TEST rows checked at step 10 (ST10)")
for f in JS:
    fr = J[f]["frozen"]
    cmp(f"{f} frozen.received_utc / received_jst = first record; second record time in approval_record",
        (fr["received_utc"], fr["received_jst"], "received 2026-12-06T07:45:42Z" in fr["approval_record"]),
        ("2026-12-06T06:58:33Z", "2026-12-06T15:58:33+09:00", True))
# D1 TEST rows available per domain: my own round-1 row-prefix count
r1 = open(f"{REPO}/{E2}audit/da_rv1_b_d1dev_stdout.txt", encoding="utf-8").read()
print("  my round-1 row-prefix count (rows at test positions 125-199 per domain; the round-1 lines comparing with the")
print("  then protocol / DAMAGE values 75 and 300 are history and are not printed):")
own = re.findall(r"^\s*(books|c4|fineweb|wikitext)\s+test positions 125-199 \(0-based, file order\): rows\s+(\d+)\s", r1, flags=re.M)
for d, n in own:
    print(f"    {d:<9} {n}")
cmp("rows at test positions 125-199 per domain (my round-1 prefix count)", {d: int(n) for d, n in own},
    {"books": 75, "c4": 75, "fineweb": 75, "wikitext": 75})

# ---------------------------------------------------------------- R2.4
print("\n== R2.4 arithmetic and inherited formulas")
cmp("positions 125..199 inclusive", 199 - 125 + 1, 75)
cmp("4 x 60, 4 x 75", (4 * 60, 4 * 75), (240, 300))
cmp("largest number of excluded windows per domain without ST10", 75 - 60, 15)
v1 = show(V1, "metrix/e1-v1/METRIX_E1V1_PROTOCOL.md")
cmp("v1 7.1: D1-all = mean over the 4 domains of each domain's window mean (defined for unequal counts)",
    "`D1-all(θ)` = 4 个领域(books、c4、fineweb、wikitext)各自窗口均值的平均" in v1, True)
cmp("v1 8: D1 bootstrap draws k = the domain's window count (works for 60-75 per domain)",
    "`r.choices(窗口, k=该领域窗口数)`" in v1, True)
cmp("v1 7.2 D1 TEST: excludes L8, L6 (and DEV-identical windows; the last dropped in E2, RV-CR1-m4, ruled not fixed)",
    "依次排除触发 L8、L6、与某个 DEV 窗口 id 序列相同的窗口" in v1, True)

# ---------------------------------------------------------------- R2.5
print("\n== R2.5 section 17 supplementary row vs the ruling text")
reason = re.search(r"理由写入第 17 节：(.*?)。", RUL).group(1)
cmp("the three reasons (normalised punctuation) appear verbatim in the row", ("理由:" + norm(reason) + "。") in supp, True)
cause = re.search(r"第二条的原因在原消息 A 部分第 4 项（(.*?)），不是 Executor 的错误", RUL).group(1)
cmp("the cause sentence of the ruling appears (原消息 -> 前一记录)",
    f"这一条的原因在前一记录 A 部分第 4 项({norm(cause)}),不是 Executor 的错误" in supp, True)
for el in ["依次排除触发 L8(640 个 E2 字符串)的窗口、触发 L6 的窗口,保留其余全部", "不重抽、不补充",
           "记录每个领域的排除数与被排除行的位置", "任一领域保留的窗口数 < 60 → ST10",
           "保留的窗口上 L6、L8 的 TEST 计数须为 0(Executor 与 data-auditor 各自计算,两者一致;不为 0 或不一致 → ST10)",
           "D1 的各项数值在保留的窗口上按原公式计算,报告中写明每个领域的窗口数"]:
    cmp(f"17 row contains {el[:50]!r}...", el in supp, True)
rul_a2_norm = norm(a2)
for el in ["依次排除触发 L8（640 个 E2 字符串）的窗口、触发 L6 的窗口", "不重抽、不补充", "< 60：ST10",
           "Executor 与 data-auditor 各自计算，两者一致；不为 0 或不一致：ST10", "报告中写明每个领域的窗口数"]:
    cmp(f"(source) ruling A2 contains {el[:40]!r}", el in a2, True)

print("\n== summary")
print("  FAILS:", FAILS)
print("  R2:", "consistent" if not FAILS else "NOT consistent")
