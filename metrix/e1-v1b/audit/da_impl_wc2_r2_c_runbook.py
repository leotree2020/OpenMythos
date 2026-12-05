"""data-auditor: part C of the implementation work commit 2 round-2 audit (redo of round-1 part B after this round's
RUNBOOK changes): checks of RUNBOOK_A100_V1B.md (read from the audited staged tree TREE with git cat-file).
Copied from the auditor's own round-1 script audit/da_impl_wc2_r1_d_runbook.py (unchanged on disk); changed: the
library import (da_impl_wc2_r2_lib, i.e. the round-2 tree) and the new part B5 at the end (section 3.0: the raw URL of
the Owner's one line, its branch and path; ASCII only; the sha256 line of the variable block; the RUNBOOK diff against
the round-1 tree).

B1  section 2: every input hash of the table equals the frozen value (PROTOCOL_FROZEN "全部数据与输入文件的哈希" and the
    manifest field it names; the manifests at TREE byte-equal at the freeze commit and equal to the sha256 listed in
    PROTOCOL_FROZEN); the three model-file values (not frozen) equal the v1 and Pilot RUNBOOK section 2.
B2  section 3.10: the count-file format equals what testgate.py reads (text of the audited tree, not imported), the
    path equals testgate's AUDITOR_COUNTS_REL, frozen_commit is the v1b freeze commit (parsed from PROTOCOL_FROZEN by
    this script, and the commit's tree and file hashes equal the record).
B3  section 6: the formal-check file names match the reported_values path metrix/e1-v1b/audit/termination_check.*
    (fnmatch) and termination.py's prefix; none of them is ignored by git.
B4  no step generates or reads TEST before the approval: command order in the code blocks, the code-side approval
    requirements, the MMLU TEST parquet (whole-file hash and footer row count only), the GPU trial's TEST code path on
    the DEV files.
data-auditor; independent (Executor code is read as text only, never imported or run); standard library; CPU only.
"""
import fnmatch
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_impl_wc2_r2_lib import header, git_blob, sha, run, show, TREE, R1_TREE, FREEZE, E, ROOT, BRANCH  # noqa: E402

header("da_impl_wc2_r2_c_runbook.py")
PROBLEMS, NOTES = [], []
N_CHECKS = [0]


def ok(cond, msg):
    N_CHECKS[0] += 1
    print(("  OK    " if cond else "  FAIL  ") + msg)
    if not cond:
        PROBLEMS.append(msg)
    return cond


def note(msg):
    print("  NOTE  " + msg)
    NOTES.append(msg)


def txt(rev, path):
    return git_blob(rev, path).decode("utf-8")


def section(text, start_re, end_re):
    """Lines from the first line matching start_re up to (excluding) the next line matching end_re."""
    lines = text.split("\n")
    out, inside = [], False
    for i, ln in enumerate(lines, 1):
        if not inside and re.match(start_re, ln):
            inside = True
        elif inside and re.match(end_re, ln):
            break
        if inside:
            out.append((i, ln))
    return out


def cells(ln):
    return [c.strip() for c in ln.strip().strip("|").split("|")]


def get(d, path):
    for p in path:
        d = d[p]
    return d


RB_REL = E + "RUNBOOK_A100_V1B.md"
rb = txt(TREE, RB_REL)
pf = txt(TREE, E + "PROTOCOL_FROZEN")
print("RUNBOOK %s at tree %s: sha256 %s, %d lines" % (RB_REL, TREE, sha(rb.encode("utf-8")), rb.count("\n")))
print("PROTOCOL_FROZEN at tree %s: sha256 %s" % (TREE, sha(pf.encode("utf-8"))))
print()

# ------------------------------------------------------------------------------------------------ freeze record
print("== freeze record (parsed by this script from PROTOCOL_FROZEN) ==")
m = [re.fullmatch(r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|", ln) for ln in pf.split("\n")]
fz_commits = [x.group(1) for x in m if x]
ok(fz_commits == [FREEZE], "PROTOCOL_FROZEN names exactly one freeze commit: %s (instruction: %s)" % (fz_commits, FREEZE))
fz_tree = re.findall(r"\| 树 \| `([0-9a-f]{40})` \|", pf)
real_tree = run(["git", "rev-parse", FREEZE + "^{tree}"]).stdout.decode().strip()
ok(fz_tree == [real_tree], "tree of the freeze commit: git rev-parse %s^{tree} = %s; PROTOCOL_FROZEN row %s" % (
    FREEZE[:12], real_tree, fz_tree))
frozen_files = re.findall(r"^([0-9a-f]{64})  (metrix/\S+)$", pf, flags=re.M)
print("  PROTOCOL_FROZEN file lines: %d" % len(frozen_files))
for h, p in frozen_files:
    rev = FREEZE if p.startswith(E) else re.findall(r"v1 冻结提交 `([0-9a-f]{40})`", pf)[0]
    b_rev = git_blob(rev, p)
    ok(sha(b_rev) == h, "sha256 of %s at %s = %s; PROTOCOL_FROZEN %s" % (p, rev[:12], sha(b_rev), h))
    if p.startswith(E):
        ok(git_blob(TREE, p) == b_rev, "%s at the audited tree is byte-equal to the freeze commit" % p)
print()

# ------------------------------------------------------------------------------------------------ B1
print("== B1: RUNBOOK section 2, input hashes ==")
sec2 = section(rb, r"^## 2\. ", r"^## 3\. ")
rows = []
for i, ln in sec2:
    if ln.startswith("|") and re.search(r"`[0-9a-f]{64}`", ln):
        c = cells(ln)
        rows.append((i, c[0], c[1], re.search(r"`([0-9a-f]{64})`", c[2]).group(1), c[3]))
print("  section 2: lines %d-%d; table rows with a SHA-256: %d" % (sec2[0][0], sec2[-1][0], len(rows)))
for r in rows:
    print("    line %d | %s | %s | %s" % (r[0], r[1][:110], r[3], r[4][:40]))
ok(len(rows) == 12, "12 rows (9 frozen inputs, 3 model files)")
claim = [ln for _, ln in sec2 if "前 9 项是冻结值" in ln]
ok(len(claim) == 1, "the text says the first 9 rows are frozen values")

dm = json.loads(git_blob(TREE, E + "DATA_MANIFEST.json"))
dg = json.loads(git_blob(TREE, E + "DAMAGE_MANIFEST.json"))
anchor_src = dm["anchor_text"]["source"]
anchor_sha = re.findall(r"sha256 ([0-9a-f]{64})", anchor_src)
# expected value of each frozen row: (label pattern in the RUNBOOK, manifest value, manifest field, PROTOCOL_FROZEN row pattern)
EXP = [
    (r"`tokenizer\.json`$", dm["model"]["tokenizer"]["files_sha256"]["tokenizer.json"],
     "DATA_MANIFEST model.tokenizer.files_sha256.tokenizer.json", r"Qwen/Qwen3-1\.7B .* `tokenizer\.json`"),
    (r"`tokenizer_config\.json`$", dm["model"]["tokenizer"]["files_sha256"]["tokenizer_config.json"],
     "DATA_MANIFEST model.tokenizer.files_sha256.tokenizer_config.json", r"`tokenizer_config\.json`"),
    (r"`vocab\.json`$", dm["model"]["tokenizer"]["files_sha256"]["vocab.json"],
     "DATA_MANIFEST model.tokenizer.files_sha256.vocab.json", r"`vocab\.json`"),
    (r"`merges\.txt`$", dm["model"]["tokenizer"]["files_sha256"]["merges.txt"],
     "DATA_MANIFEST model.tokenizer.files_sha256.merges.txt", r"`merges\.txt`"),
    (r"^parcae", dg["d1"]["decode_tokenizer_json_sha256"], "DAMAGE_MANIFEST d1.decode_tokenizer_json_sha256",
     r"^parcae 分词器"),
    (r"^锚文本", anchor_sha[0] if len(anchor_sha) == 1 else None, "DATA_MANIFEST anchor_text.source (sha256 in the text)",
     r"^锚文本来源"),
    (r"validation-00000-of-00001\.parquet", dg["d2"]["datasets"]["mmlu"]["dev_source"]["sha256"],
     "DAMAGE_MANIFEST d2.datasets.mmlu.dev_source.sha256", r"^MMLU .*validation"),
    (r"test-00000-of-00001\.parquet", dg["d2"]["datasets"]["mmlu"]["test_source"]["sha256"],
     "DAMAGE_MANIFEST d2.datasets.mmlu.test_source.sha256", r"^MMLU .*`all/test-00000"),
    (r"^D1 来源", dg["d1"]["source_file_sha256"], "DAMAGE_MANIFEST d1.source_file_sha256", r"^D1 来源"),
]
pf_inputs = section(pf, r"^### 输入文件", r"^### ")
pf_rows = [cells(ln) for _, ln in pf_inputs if ln.startswith("|") and re.search(r"`[0-9a-f]{64}`", ln)]
print("  PROTOCOL_FROZEN input-file rows: %d" % len(pf_rows))
for k, (lab_re, mval, mfield, pf_re) in enumerate(EXP):
    rr = rows[k]
    ok(re.search(lab_re, rr[1]) is not None, "row %d label %r is the %s" % (k + 1, rr[1][:70], mfield))
    pfr = [c for c in pf_rows if re.search(pf_re, c[0])]
    pfv = re.findall(r"`([0-9a-f]{64})`", pfr[0][1]) if len(pfr) == 1 else []
    ok(len(pfr) == 1 and pfv == [rr[3]] and rr[3] == mval,
       "row %d: RUNBOOK %s; manifest %s = %s; PROTOCOL_FROZEN row %r = %s" % (
           k + 1, rr[3], mfield, mval, pfr[0][0][:60] if pfr else None, pfv))
    revs_rb = set(re.findall(r"[0-9a-f]{40}", rr[1]))
    if revs_rb:
        ok(revs_rb <= set(re.findall(r"[0-9a-f]{40}", pfr[0][0] if pfr else "")),
           "row %d: revision(s) %s in the RUNBOOK label also in the PROTOCOL_FROZEN label" % (k + 1, sorted(revs_rb)))
    ok("代码" in rr[4], "row %d: checked by the code (column '核对' = %r)" % (k + 1, rr[4][:20]))
mm = dg["d2"]["datasets"]["mmlu"]
ok(mm["test_source"]["file"] == "all/test-00000-of-00001.parquet" and mm["dev_source"]["file"] ==
   "all/validation-00000-of-00001.parquet", "MMLU file names of the manifest: %s, %s" % (
       mm["dev_source"]["file"], mm["test_source"]["file"]))
ok(dg["d1"]["source_file"] == "research/mini_mythos/stage1/results/r1/eval_sets.jsonl" and
   "research/mini_mythos/stage1/results/r1/eval_sets.jsonl" in rows[8][1], "D1 source path equals DAMAGE_MANIFEST d1.source_file")
ok(dm["model"]["revision"] == "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e" and
   dm["model"]["tokenizer"]["revision"] == "70d244cc86ccca08cf5af4e1e306ecf908b1ad5e",
   "model and tokenizer revision of DATA_MANIFEST: %s" % dm["model"]["revision"])
print("  model files (not frozen values; the RUNBOOK says the values come from the v1 RUNBOOK section 2):")
v1rb = txt(TREE, "metrix/e1-v1/RUNBOOK_A100_V1.md")
pilotrb = txt(TREE, "metrix/e1-pilot/RUNBOOK_A100.md")
for k, fn in ((9, "config.json"), (10, "model-00001-of-00002.safetensors"), (11, "model-00002-of-00002.safetensors")):
    rr = rows[k]
    ok(("`%s`" % fn) in rr[1], "row %d is %s" % (k + 1, fn))
    for nm, doc in (("v1 RUNBOOK", v1rb), ("Pilot RUNBOOK", pilotrb)):
        found = [re.search(r"`([0-9a-f]{64})`", ln).group(1) for ln in doc.split("\n")
                 if ln.startswith("|") and ("`%s`" % fn) in ln.split("|")[1] and re.search(r"`[0-9a-f]{64}`", ln)]
        ok(found == [rr[3]], "row %d %s: RUNBOOK v1b %s; %s section 2 %s" % (k + 1, fn, rr[3], nm, found))
print()

# ------------------------------------------------------------------------------------------------ B2
print("== B2: RUNBOOK section 3.10, the data-auditor's count file ==")
s310 = section(rb, r"^### 3\.10 ", r"^### 3\.11 ")
body = "\n".join(ln for _, ln in s310)
blocks = re.findall(r"```json\n(.*?)\n```", body, flags=re.S)
ok(len(blocks) == 1, "section 3.10 (lines %d-%d) has one json block" % (s310[0][0], s310[-1][0]))
tmpl_txt = blocks[0]
print("    " + tmpl_txt.replace("\n", "\n    "))
tmpl = json.loads(re.sub(r"<整数>", "0", tmpl_txt))
path_rb = re.findall(r"`(metrix/e1-v1b/audit/st10_test_counts\.json)`", body)
ok(len(path_rb) >= 1, "section 3.10 names the file %s" % sorted(set(path_rb)))

tg = txt(TREE, E + "src/metrix_e1v1b/testgate.py")
fzsrc = txt(TREE, E + "src/metrix_e1v1b/frozen.py")


def func_src(src, name):
    mm_ = re.search(r"^def %s\(.*?(?=^def |^class |^# -{10})" % re.escape(name), src, flags=re.S | re.M)
    return mm_.group(0) if mm_ else ""


acr = func_src(tg, "auditor_counts_record")
stc = func_src(tg, "st10_check")
ok(bool(acr) and bool(stc), "testgate.py of the tree has auditor_counts_record and st10_check")
acr_keys = re.findall(r'"(\w+)":', acr)
print("  testgate.auditor_counts_record keys: %s" % acr_keys)
read_keys = re.findall(r'aud\.get\("(\w+)"\)', stc)
loop_keys = re.findall(r'aud\.get\(c\) for c in \(("L6", "L8")\)', stc)
print("  st10_check reads aud.get(...) %s and aud.get(c) for c in (%s)" % (read_keys, loop_keys[0] if loop_keys else None))
kind_lit = re.findall(r'aud\.get\("kind"\) != "(\w+)"', stc)
fz_lit = re.findall(r'aud\.get\("frozen_commit"\) != (\S+?):', stc)
ok(kind_lit == ["st10_auditor_counts"] and tmpl["kind"] == "st10_auditor_counts",
   "kind: RUNBOOK %r; st10_check requires %s" % (tmpl["kind"], kind_lit))
ok(set(tmpl) == set(acr_keys) == set(read_keys) | {"L6", "L8"} and loop_keys == ['"L6", "L8"'],
   "keys: RUNBOOK %s; auditor_counts_record %s; st10_check reads %s" % (
       sorted(tmpl), sorted(acr_keys), sorted(set(read_keys) | {"L6", "L8"})))
d_rule = re.findall(r'sorted\(v\) == \["D1", "D2"\] and all\(_count\(x\)', stc)
cnt_rule = re.findall(r"def _count\(v\):\n\s+return (.*)\n", tg)
ok(all(isinstance(tmpl[c], dict) and sorted(tmpl[c]) == ["D1", "D2"] for c in ("L6", "L8")) and len(d_rule) == 1,
   "L6 and L8 are {D1, D2} in the RUNBOOK; st10_check: sorted(v) == ['D1', 'D2'] and _count of each (_count: %s)" %
   (cnt_rule[0] if cnt_rule else None))
ok(fz_lit == ["authorization.frozen_commit"], "st10_check compares frozen_commit with %s" % fz_lit)
ok(tmpl["frozen_commit"] == FREEZE == fz_commits[0],
   "frozen_commit of the RUNBOOK %s = the v1b freeze commit of PROTOCOL_FROZEN %s" % (tmpl["frozen_commit"], fz_commits[0]))
fz_parse = re.findall(r'commit = _one\(\[m\.group\(1\) for m in \(re\.fullmatch\(r"(.*?)", ln\)', fzsrc)
print("  frozen.py parses the freeze commit with %s (the same row this script parses)" % fz_parse)
ok(fz_parse == [r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|"], "frozen.py reads the row '冻结提交(完整 hash)'")
auth_new = re.findall(r"return LK\.TestAuthorization\(([\w.]+),", tg)
lk = txt(TREE, E + "src/metrix_e1v1b/leakage.py")
auth_init = re.findall(r"class TestAuthorization:.*?def __init__\(self, (\w+),", lk, flags=re.S)
ok(auth_new == ["fz.record.commit"] and auth_init == ["frozen_commit"],
   "authorization.frozen_commit is fz.record.commit (testgate.authorize builds TestAuthorization(%s, ...); its first "
   "parameter is %s), i.e. the commit frozen.py parses from PROTOCOL_FROZEN" % (auth_new, auth_init))
v1b_rel = re.findall(r'^V1B_REL = "(.*)"$', fzsrc, flags=re.M)
acr_rel = re.findall(r'^AUDITOR_COUNTS_REL = FZ\.V1B_REL \+ "(.*)"$', tg, flags=re.M)
ok(len(v1b_rel) == 1 and len(acr_rel) == 1 and set(path_rb) == {v1b_rel[0] + acr_rel[0]},
   "path: RUNBOOK %s; testgate AUDITOR_COUNTS_REL = %r + %r" % (sorted(set(path_rb)), v1b_rel, acr_rel))
sec4 = "\n".join(ln for _, ln in section(rb, r"^## 4\. ", r"^## 5\. "))
ok('{"kind": "file_pushed", "path": "metrix/e1-v1b/audit/st10_test_counts.json"}' in sec4,
   "section 4 test_evaluation condition names the same path")
rh = re.findall(r'def rows_sha256\(rows\):\n(?:.*\n){0,3}?\s+return (.*)\n', tg)
wr = re.findall(r'"general_test\.jsonl": FZ\.jsonl_bytes\(d1\)', txt(TREE, E + "src/metrix_e1v1b/test_data.py"))
ok(rh == ["FZ.sha256_hex(FZ.jsonl_bytes(rows))"] and len(wr) == 1,
   "general_test_sha256 / d2_test_sha256: st10_check compares with rows_sha256 = %s; test_data writes the TEST files "
   "as FZ.jsonl_bytes(rows), so the file-byte SHA-256 the RUNBOOK asks for is the value compared" % rh)
ok("只输出计数" in body and "anchor_text.jsonl" in body and "general_test.jsonl" in body and "d2_test.jsonl" in body,
   "section 3.10: counts only; inputs anchor_text.jsonl, facts.jsonl, general_test.jsonl, d2_test.jsonl")
print()

# ------------------------------------------------------------------------------------------------ B3
print("== B3: RUNBOOK section 6, formal termination-check file names ==")
ts = json.loads(git_blob(TREE, E + "TARGET_SPACE.json"))
rv = ts["reported_values"]
term = [e for e in rv if "termination" in e["value"]]
ok(len(term) == 1, "reported_values has one termination entry: %s" % json.dumps(term, ensure_ascii=False))
pat = term[0]["file"]
s6 = section(rb, r"^## 6\. ", r"^## 7\. ")
s6t = "\n".join(ln for _, ln in s6)
names = sorted(set(re.findall(r"audit/termination_check\.formal\.[A-Za-z0-9]+", s6t)))
print("  section 6 (lines %d-%d) names: %s" % (s6[0][0], s6[-1][0], names))
ok(sorted(n.rsplit(".", 1)[1] for n in names) == ["json", "md", "py", "txt"], "four files .py, .txt, .md, .json")
prefix = re.findall(r'^AUDITOR_PREFIX = FZ\.V1B_REL \+ "(.*)"$', txt(TREE, E + "src/metrix_e1v1b/termination.py"), flags=re.M)
for n in names:
    full = "metrix/e1-v1b/" + n
    ok(fnmatch.fnmatchcase(full, pat), "%s matches reported_values %s" % (full, pat))
    ok(len(prefix) == 1 and full.startswith(v1b_rel[0] + prefix[0]),
       "%s starts with termination.py AUDITOR_PREFIX %r + %r" % (full, v1b_rel[0] if v1b_rel else None, prefix))
ok(term[0]["field"] == "result" and '"result"' in s6t, "reported_values field 'result' is in the section 6 json content")
for k in ("compared", "mismatches", "missing", "clone_head", "not_produced", "not_run"):
    ok('"%s"' % k in s6t, "section 6 json names %r" % k)
ign_files = [p for p in (".gitignore", "metrix/.gitignore", E + ".gitignore", E + "audit/.gitignore")
             if run(["git", "cat-file", "-e", "%s:%s" % (TREE, p)], check=False).returncode == 0]
for p in ign_files:
    wt = open(os.path.join(ROOT, p), "rb").read()
    ok(wt == git_blob(TREE, p), "ignore file %s in the working tree equals the audited tree" % p)
paths = ["metrix/e1-v1b/" + n for n in names] + ["metrix/e1-v1b/audit/st10_test_counts.json"]
ci = run(["git", "check-ignore", "-v", "--no-index"] + paths, check=False)
show("git check-ignore -v --no-index " + " ".join(paths), ci.stdout)
ok(ci.returncode == 1 and not ci.stdout.strip(), "none of them is ignored (exit %d)" % ci.returncode)
ok("实现阶段的三次演练不在 `audit/` 下" in s6t, "section 6 separates the drills (reports/impl/) from the formal check")
note("the drill audit of this round is under audit/ as da_impl_wc2_r2_* (the instruction's names); none matches "
     "audit/termination_check.* or audit/st10_test_counts.json")
print()

# ------------------------------------------------------------------------------------------------ B4
print("== B4: TEST before the approval ==")
lines = rb.split("\n")
cur, fence, cmds = None, None, []
for i, ln in enumerate(lines, 1):
    if fence is None and re.match(r"^#{2,3} ", ln):
        cur = ln
    fm = re.match(r"^(`{3,})", ln)
    if fm:
        if fence is None:
            fence = fm.group(1)            # opening fence (its length)
            continue
        if ln.strip() == fence:
            fence = None                   # closing fence of the same length
            continue
    if fence is not None:
        cmds.append((i, cur, ln))
TEST_RE = re.compile(r"test-generate|test-evaluate|test_data|general_test|d2_test|test_qa|\$WORK/test|<work>/test|"
                     r"test-00000|d2_source|--event test_|data fetch")
hits = [(i, h, ln) for i, h, ln in cmds if TEST_RE.search(ln)]
print("  code-block lines that name a TEST command, a TEST file or the TEST source (in RUNBOOK order):")
for i, h, ln in hits:
    print("    line %d [%s] %s" % (i, h[:40], ln.strip()[:150]))


def first(pattern, exclude_comment=True):
    for i, h, ln in cmds:
        s = ln.strip()
        if exclude_comment and s.startswith("#"):
            continue
        if re.search(pattern, s):
            return i, h
    return None, None


g_ap, g_aph = first(r"approvals check --event test_generation")
g_cmd, g_cmdh = first(r"run_v1b\.py test-generate")
e_ap, e_aph = first(r"approvals check --event test_evaluation")
e_cmd, e_cmdh = first(r"run_v1b\.py test-evaluate")
formal, _ = first(r"run_v1b\.py formal")
ok(None not in (g_ap, g_cmd, e_ap, e_cmd, formal) and formal < g_ap < g_cmd < e_ap < e_cmd,
   "order: formal (line %s) < approvals check test_generation (%s) < test-generate (%s) < approvals check "
   "test_evaluation (%s) < test-evaluate (%s)" % (formal, g_ap, g_cmd, e_ap, e_cmd))
ok(g_aph == g_cmdh and e_aph == e_cmdh, "each approval check is in the same section as its command (%s; %s)" % (
    g_cmdh, e_cmdh))
early = [(i, ln) for i, h, ln in cmds if i < g_cmd and re.search(r"general_test|d2_test|test_qa|\$WORK/test|<work>/test"
                                                                    r"|test-generate|test-evaluate|test_data", ln)]
ok(not early, "no TEST file and no TEST command in a code block before test-generate: %s" % early)
ok(s310[0][0] > g_cmd and s310[-1][0] < e_cmd, "the data-auditor's TEST counting (section 3.10, lines %d-%d) is after "
   "test-generate (line %d) and before test-evaluate (line %d)" % (s310[0][0], s310[-1][0], g_cmd, e_cmd))
s38 = "\n".join(ln for _, ln in section(rb, r"^### 3\.8 ", r"^### 3\.9 "))
ok("不运行第 3.9–3.11 节" in s38, "section 3.8: the declined path does not run 3.9-3.11")
ok("`test-generate` 与 `test-evaluate` 都拒绝" in s38, "section 3.8: after ST21 / ST22 both TEST commands refuse")
s2t = "\n".join(ln for _, ln in sec2)
ok("MMLU 的 TEST parquet 在第 10 步之前只求整个文件的 sha256、读文件尾的行数" in s2t,
   "section 2: the MMLU TEST parquet is only hashed and its footer row count read before step 10")
dd = txt(TREE, E + "src/metrix_e1v1b/damage_data.py")
dsrc = txt(TREE, E + "src/metrix_e1v1b/data.py")
pr = func_src(dd, "parquet_rows")
print("  damage_data.parquet_rows:\n    " + pr.strip().replace("\n", "\n    "))
ok("metadata.num_rows" in pr and "read_table" not in pr, "parquet_rows reads the footer (metadata.num_rows) only")
uses = [ln.strip() for ln in dsrc.split("\n") if "d2_test_source" in ln]
print("  data.py lines naming d2_test_source:\n    " + "\n    ".join(uses))
ok(not any(re.search(r"_read_items\([^)]*d2_test_source", u) for u in uses),
   "data.py never passes d2_test_source to _read_items (the row reader)")
ap_req = re.findall(r"AP\.require\(root, AP\.(EVENT_TEST_\w+)", tg)
ok(sorted(set(ap_req)) == ["EVENT_TEST_EVALUATION", "EVENT_TEST_GENERATION"],
   "testgate.py requires the pushed approvals %s (the code-side refusal; ST16)" % ap_req)
ev = txt(TREE, E + "src/metrix_e1v1b/evaluate.py")
ttf = re.findall(r"^TRIAL_TEST_FILES = (.*)$", ev, flags=re.M)
ok(ttf == ['{"qa": "dev_qa.jsonl", "d1": "general_dev.jsonl", "d2": "d2_dev.jsonl"}'],
   "GPU trial (step T): the TEST code path runs on the DEV files %s" % ttf)
s36 = "\n".join(ln for _, ln in section(rb, r"^### 3\.6 ", r"^### 3\.7 "))
ok("对它在 DEV 文件上运行 TEST 评测的代码路径(不写 TEST 标记,不经 TEST 闸门)" in s36,
   "section 3.6 says the trial runs the TEST code path on the DEV files, no marker, no TEST gate")
ok("`run_v1b.py smoke` 与 `run_v1b.py gpu-trial --smoke` 只在 CPU 环境、正式运行之前运行" in rb,
   "smoke commands only in the CPU environment before the formal run")
note("section 4 allows conditional TEST approvals committed before `formal`; the approval is then in the repository "
     "before the TEST command, as ST16 requires (protocol 16); not a TEST read before approval")
print()


# ------------------------------------------------------------------------------------------------ B5 (round 2)
print("== B5: section 3.0 after this round's change (the Owner's one line) ==")
s30 = section(rb, r"^### 3\.0 ", r"^### 3\.1 ")
s30t = "\n".join(ln for _, ln in s30)
bash_blocks = re.findall(r"```bash\n(.*?)\n```", s30t, flags=re.S)
ok(len(bash_blocks) == 2, "section 3.0 (lines %d-%d) has two bash blocks (the one line; the variable block)" % (s30[0][0], s30[-1][0]))
one = bash_blocks[0]
print("  the one line:\n    " + one)
ok("\n" not in one.strip(), "the first block is one line")
ok(all(ord(ch) < 128 for ch in one), "the one line is ASCII only")
urls = re.findall(r"https://raw\.githubusercontent\.com/([^/\s]+)/([^/\s]+)/([^/\s]+)/(\S+)", one)
print("  raw URL parts (owner, repository, branch, path): %s" % urls)
ok(len(urls) == 1, "one raw.githubusercontent.com URL")
own, repo, br, path = urls[0] if urls else (None,) * 4
pf_branch = re.findall(r"^\| 仓库 / 分支 \| `([^`]+)` / `([^`]+)` \|$", pf, flags=re.M)
cur = run(["git", "branch", "--show-current"]).stdout.decode().strip()
remote = run(["git", "remote", "get-url", "origin"]).stdout.decode().strip()
osh = git_blob(TREE, E + "scripts/owner_setup_a100.sh").decode("utf-8")
osh_branch = re.findall(r'^\s+BRANCH="([^"]+)"$', osh, flags=re.M)
osh_repo = re.findall(r'^\s+REPO_URL="https://github\.com/([^"]+)\.git"$', osh, flags=re.M)
print("  PROTOCOL_FROZEN 仓库 / 分支: %s; current branch of this checkout: %s; remote origin: %s; owner_setup_a100.sh "
      "BRANCH %s, REPO_URL %s; drill branch constant: %s" % (pf_branch, cur, remote, osh_branch, osh_repo, BRANCH))
ok(pf_branch == [("leotree2020/OpenMythos", br)], "URL branch %r == PROTOCOL_FROZEN branch %s" % (br, pf_branch))
ok(br == cur == BRANCH, "URL branch %r == the branch of this checkout %r (本分支) == %r" % (br, cur, BRANCH))
ok(osh_branch == [br] and osh_repo == ["%s/%s" % (own, repo)], "URL owner/repository/branch == the script's REPO_URL and BRANCH")
ok(remote.rstrip("/").removesuffix(".git").endswith("github.com/%s/%s" % (own, repo)),
   "URL owner/repository %s/%s == remote origin %s" % (own, repo, remote))
ok(path == E + "scripts/owner_setup_a100.sh", "URL path %r == %sscripts/owner_setup_a100.sh" % (path, E))
lt = run(["git", "ls-tree", TREE, path]).stdout.decode().strip()
show("git ls-tree %s %s" % (TREE, path), lt)
ok(lt.startswith("100755 blob "), "the path exists in the audited tree (mode 100755)")
ok("-o owner_setup_a100.sh" in one and one.rstrip().endswith("&& bash owner_setup_a100.sh") and "sha256sum owner_setup_a100.sh" in one
   and "cd ~ &&" in one, "downloads to ~/owner_setup_a100.sh, prints its sha256, runs it as a file with bash")
ok("curl -fsSL" in one, "curl -f (an HTTP error is a non-zero exit, so && stops before bash)")
vb = bash_blocks[1]
ok(all(ord(ch) < 128 for ch in vb), "the variable block is ASCII only")
ok('sha256sum ~/owner_setup_a100.sh "$REPO/metrix/e1-v1b/scripts/owner_setup_a100.sh"' in vb,
   "the variable block records the sha256 of the downloaded script and of the clone's script")
ok("下载的脚本与克隆中的脚本 sha256 相同" in s30t, "section 3.0 asks to check that the two sha256 are equal")
ok(not re.search(r"TEST|test_|general_test|d2_test", one + vb), "no TEST name in the two blocks")
# the commands the script prints at its end: ASCII only (lines that are not explanations)
hd = re.findall(r"cat <<EOF\n(.*?)\nEOF\n", osh, flags=re.S)
ok(len(hd) == 1, "owner_setup_a100.sh prints one heredoc at its end")
cmd_lines = [ln for ln in (hd[0].split("\n") if hd else []) if ln.strip() and not ln.startswith("(") and not ln.startswith(" ")]
print("  command lines printed at the end:\n    " + "\n    ".join(cmd_lines))
ok(cmd_lines and all(all(ord(ch) < 128 for ch in ln) for ln in cmd_lines), "they are ASCII only")
ok(not [ln for ln in cmd_lines if re.search(r"token|ghp_|github_pat_|@[a-z0-9.-]+\.[a-z]{2,}", ln)],
   "no token or e-mail address in them")
# the local remote-tracking ref of the branch: the script reaches the remote only when this commit is pushed
rc = run(["git", "cat-file", "-e", "refs/remotes/origin/%s:%s" % (br, path)], check=False).returncode
note("origin/%s (local remote-tracking ref) %s the script; the raw URL serves it only after the work commit is pushed "
     "(RUNBOOK P1 is after the push; the sha256 comparison of section 3.0 detects a stale download)" % (
         br, "has" if rc == 0 else "does not have"))
print()
print("== RUNBOOK changes against the round-1 tree %s ==" % R1_TREE[:12])
d = run(["git", "diff", "--stat", R1_TREE, TREE, "--", RB_REL, E + "scripts/owner_setup_a100.sh"]).stdout.decode()
show("git diff --stat %s %s -- %s %sscripts/owner_setup_a100.sh" % (R1_TREE, TREE, RB_REL, E), d)
hunks = run(["git", "diff", "-U0", R1_TREE, TREE, "--", RB_REL]).stdout.decode()
chg = [ln for ln in hunks.split("\n") if ln.startswith("@@")]
print("  RUNBOOK hunks: %s" % chg)
old_rb = txt(R1_TREE, RB_REL)
for sec in (r"^## 2\. ", r"^### 3\.10 ", r"^## 6\. ", r"^### 3\.8 ", r"^### 3\.9 ", r"^### 3\.11 ", r"^## 4\. "):
    nxt = {r"^## 2\. ": r"^## 3\. ", r"^### 3\.10 ": r"^### 3\.11 ", r"^## 6\. ": r"^## 7\. ", r"^### 3\.8 ": r"^### 3\.9 ",
           r"^### 3\.9 ": r"^### 3\.10 ", r"^### 3\.11 ": r"^### 3\.12 ", r"^## 4\. ": r"^## 5\. "}[sec]
    a = [ln for _, ln in section(old_rb, sec, nxt)]
    b_ = [ln for _, ln in section(rb, sec, nxt)]
    ok(a == b_ and a, "section %s unchanged from round 1 (%d lines)" % (sec.strip("^\\ #").replace("\\", ""), len(a)))
print()
print("SUMMARY: %d checks, %d failed" % (N_CHECKS[0], len(PROBLEMS)))
for p in PROBLEMS:
    print("  FAILED: " + p)
for n in NOTES:
    print("  NOTE: " + n)
print("RESULT: %s" % ("PASS" if not PROBLEMS else "FAIL"))
