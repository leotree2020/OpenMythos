"""data-auditor, METRIX-E2, confirmation round (round 4) of the round-3 BLOCK, item C2: scope of the fix.

Compared: the round-3 staged tree 2cb3988e (OLD) and the staged tree 0542dce8 (NEW; git write-tree).
C2.0 identity: git write-tree == NEW; tracked files whose worktree differs from the index; files that differ OLD -> NEW
     (expected: the five fix files, my eight da_rv3 files, the ten round-3 review records; nothing else); my da_rv3
     files and my round-3 text in NEW have the sha256 I reported in round 3.
C2.1 protocol OLD -> NEW: exactly one inserted line, inside section 17, immediately before the last row (the
     supplementary-revision "freeze" row); all other lines byte-identical; NEW == OLD with that line inserted.
C2.2 ARM_SPACE.json: strict JSON; json.dumps(indent=1, ensure_ascii=False) + "\\n" == raw bytes in OLD and NEW; no
     \\u escapes; ends with "}\\n"; leaves outside reported_values identical with the same key order; reported_values
     items 0-10: value and file unchanged, keys now exactly (value, file, field) in that order; item 11 added with
     keys (value, file, field); nothing else differs. The other three JSON files: identical blobs.
C2.3 REVISION_CHANGES.md: OLD file is a byte prefix of NEW (parts 1-4 unchanged); part 5 parsed: 5.1 inserted row ==
     the actual inserted protocol line; 5.2-5.12 original "(没有这个键)" == OLD has no field key, new value ==
     json.dumps(NEW leaf, ensure_ascii=False); 5.13 original "(没有这一项;列表为 11 项)" == OLD length 11, new value ==
     json.dumps(NEW item 11); the set of part-5 entries == the set of actual differences; heading counts.
C2.4 review_input_r3_to_fix.diff == git diff OLD NEW -- (protocol, ARM_SPACE.json, REVISION_CHANGES.md,
     e2_b2_fix.py, e2_b2_fix_stdout.txt).
C2.5 no rule or number changed: the protocol change is a section-17 record row; the JSON change is confined to
     reported_values (the report list); digits occurring in the new texts are listed with what they refer to.
My own code only. The Executor's e2_b2_fix.py is read only as text in the diff (not run, imported or copied).
No TEST data. No model or tokenizer. CPU only. Run from anywhere:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv4_c2_scope.py
"""
import difflib
import hashlib
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
OLD = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"   # round-3 staged tree
NEW = "0542dce829e6986331e030f4dd09073a2c5f7b0a"   # staged tree under review
E2 = "metrix/e2/"
PROTO = E2 + "METRIX_E2_PROTOCOL.md"
ARMP = E2 + "ARM_SPACE.json"
CHG = E2 + "reports/REVISION_CHANGES.md"
OTHER_JS = [E2 + "DATA_MANIFEST.json", E2 + "SPLIT_MANIFEST.json", E2 + "DAMAGE_MANIFEST.json"]
FAILS = []


def cmp(label, got, want, tag="expected", width=92):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got!r}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def git(*args, check=True):
    r = subprocess.run(["git", "-C", REPO, *args], capture_output=True)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.decode())
    return r.stdout


def show(rev, path):
    return git("show", f"{rev}:{path}")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def strict_loads(b):
    def no_dup(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate key")
        return dict(pairs)

    def bad_const(c):
        raise ValueError("non-standard constant " + c)
    return json.loads(b.decode("utf-8"), object_pairs_hook=no_dup, parse_constant=bad_const)


def leaves(obj, path=()):
    """(path, type name, value) for every leaf, in document order; dict key order is part of the path sequence."""
    out = []
    if isinstance(obj, dict):
        if not obj:
            out.append((path, "dict", {}))
        for k, v in obj.items():
            out += leaves(v, path + (k,))
    elif isinstance(obj, list):
        if not obj:
            out.append((path, "list", []))
        for i, v in enumerate(obj):
            out += leaves(v, path + (i,))
    else:
        out.append((path, type(obj).__name__, obj))
    return out


def dump(obj):
    return json.dumps(obj, indent=1, ensure_ascii=False) + "\n"


print("data-auditor rv4 item C2 (scope of the fix); OLD", OLD, "NEW", NEW)
print("host", socket.gethostname(), "; python", platform.python_version(),
      "; CPU only; no model, no tokenizer, no TEST data")

# ---------------------------------------------------------------- C2.0
print("\n== C2.0 identity of the reviewed tree")
print("  $ git rev-parse HEAD ->", git("rev-parse", "HEAD").decode().strip())
cmp("$ git write-tree", git("write-tree").decode().strip(), NEW)
wt = git("diff", "--name-only").decode().split()
print("  $ git diff --name-only (tracked files: worktree != index) ->", wt)
cmp("tracked files differing from the index (the Executor's later work, outside the tree)", wt,
    ["metrix/e2/reports/freeze/make_protocol_frozen.py"])
ns = git("diff", "--name-status", OLD, NEW).decode().strip().split("\n")
print("  $ git diff --name-status OLD NEW")
for ln in ns:
    print("   ", ln)
changed = {ln.split("\t")[1]: ln.split("\t")[0] for ln in ns}
fix5 = {PROTO: "M", ARMP: "M", CHG: "M", E2 + "audit/e2_b2_fix.py": "A", E2 + "audit/e2_b2_fix_stdout.txt": "A"}
my8 = {E2 + f"audit/da_rv3_{n}{s}": "A" for n in ("r1_scope", "r2_complete", "r3_report_list", "r4_status")
       for s in (".py", "_stdout.txt")}
rec = {E2 + "reviews/tree-2cb3988e4968/" + n: "A" for n in (
    "code-reviewer_r3.md", "code-reviewer_r3_extract_stdout.txt", "code-reviewer_r3_invocation.txt",
    "code-reviewer_r3_prompt_check.txt", "data-auditor_r3.md", "data-auditor_r3_extract_stdout.txt",
    "data-auditor_r3_invocation.txt", "data-auditor_r3_prompt_check.txt", "review_input_stop1_to_r3.diff",
    "step0_tools.txt")}
cmp("changed files OLD -> NEW == 5 fix files + my 8 da_rv3 files + 10 round-3 review records",
    changed == {**fix5, **my8, **rec}, True)
print("  extra:", sorted(set(changed) - set(fix5) - set(my8) - set(rec)),
      "missing:", sorted((set(fix5) | set(my8) | set(rec)) - set(changed)))
# sha256 prefixes I wrote in my round-3 text (data-auditor_r3.md table) and the extract stdout's full hash
R3SHA = {"da_rv3_r1_scope.py": "2106787e", "da_rv3_r1_scope_stdout.txt": "bedf8970",
         "da_rv3_r2_complete.py": "f7b2b093", "da_rv3_r2_complete_stdout.txt": "f4558011",
         "da_rv3_r3_report_list.py": "836c69f9", "da_rv3_r3_report_list_stdout.txt": "8bc4da24",
         "da_rv3_r4_status.py": "d9947a23", "da_rv3_r4_status_stdout.txt": "5b123344"}
for n, p in R3SHA.items():
    h = sha(show(NEW, E2 + "audit/" + n))
    cmp(f"NEW {n} sha256[:8] == the value in my round-3 text", h[:8], p)
r3 = show(NEW, E2 + "reviews/tree-2cb3988e4968/data-auditor_r3.md")
cmp("NEW data-auditor_r3.md sha256 == extract stdout (8562bf18...)", sha(r3),
    "8562bf18d48ed78b5de53801a0cb9b839a5b07a6ec442afbe361707d0b8e172b")
last = r3.decode("utf-8").rstrip("\n").split("\n")[-1]
cmp("its last line starts with '结论：BLOCK（1. ARM_SPACE.json reported_values 缺'", last.startswith(
    "结论：BLOCK（1. ARM_SPACE.json reported_values 缺"), True)
for f in (PROTO, ARMP, CHG, *OTHER_JS):
    wt_b = open(f"{REPO}/{f}", "rb").read()
    cmp(f"worktree == NEW: {f}", sha(wt_b) == sha(show(NEW, f)), True)

# ---------------------------------------------------------------- C2.1
print("\n== C2.1 protocol OLD -> NEW")
po = show(OLD, PROTO).decode("utf-8")
pn = show(NEW, PROTO).decode("utf-8")
lo, ln_ = po.split("\n"), pn.split("\n")
print(f"  lines OLD {len(lo)}  NEW {len(ln_)}; sha256 OLD {sha(po.encode())[:16]}  NEW {sha(pn.encode())[:16]}")
ops = [op for op in difflib.SequenceMatcher(None, lo, ln_, autojunk=False).get_opcodes() if op[0] != "equal"]
print("  non-equal opcodes:", [(t, i1, i2, j1, j2) for t, i1, i2, j1, j2 in ops])
cmp("exactly one opcode, an insert of one line", [(op[0], op[2] - op[1], op[4] - op[3]) for op in ops],
    [("insert", 0, 1)])
t, i1, i2, j1, j2 = ops[0]
ins = ln_[j1]
print(f"  inserted at NEW line {j1 + 1} (1-based); OLD line {i1 + 1} now follows it")
s17 = next(i for i, l in enumerate(ln_) if l.startswith("## 17."))
rows = [i for i, l in enumerate(ln_) if i > s17 and l.startswith("| e2")]
cmp("inserted line is after the '## 17.' heading (line %d)" % (s17 + 1), j1 > s17, True)
cmp("inserted line is a section-17 table row ('| e2 | ')", ins.startswith("| e2 | "), True)
cmp("inserted line is the second-to-last row; the last row is the one right after it", (rows[-2], rows[-1]),
    (j1, j1 + 1))
cmp("the row after it is the supplementary-revision freeze row ('冻结:按停点 1 裁决消息 B 部分第 3 项')",
    "| 冻结:按停点 1 裁决消息 B 部分第 3 项" in ln_[j1 + 1], True)
cmp("that freeze row is byte-identical to the last row of OLD", ln_[j1 + 1] == lo[i1], True)
cmp("NEW == OLD with the line inserted (byte level)", "\n".join(lo[:i1] + [ins] + lo[i1:]) == pn, True)
cmp("file end unchanged (OLD/NEW end with '\\n')", (po.endswith("\n"), pn.endswith("\n")), (True, True))

# ---------------------------------------------------------------- C2.2
print("\n== C2.2 ARM_SPACE.json and the other three JSON files")
ao_b, an_b = show(OLD, ARMP), show(NEW, ARMP)
ao, an = strict_loads(ao_b), strict_loads(an_b)
for tag, b, o in (("OLD", ao_b, ao), ("NEW", an_b, an)):
    cmp(f"{tag}: dump(indent=1, ensure_ascii=False)+'\\n' == raw bytes", dump(o).encode("utf-8") == b, True)
    cmp(f"{tag}: no \\u escape; ends with '}}\\n'", (b"\\u" in b, b.endswith(b"}\n")), (False, True))
cmp("top-level key order unchanged", list(ao), list(an))
lo_ = [x for x in leaves(ao) if x[0][0] != "reported_values"]
ln2 = [x for x in leaves(an) if x[0][0] != "reported_values"]
cmp("leaves outside reported_values: same paths, order, types and values", lo_ == ln2, True)
print(f"  leaves outside reported_values: {len(lo_)}")
rvo, rvn = ao["reported_values"], an["reported_values"]
cmp("reported_values length OLD, NEW", (len(rvo), len(rvn)), (11, 12))
for i in range(11):
    cmp(f"[{i}] keys OLD (value, file) -> NEW (value, file, field); value and file unchanged",
        (list(rvo[i]), list(rvn[i]), rvo[i]["value"] == rvn[i]["value"], rvo[i]["file"] == rvn[i]["file"],
         type(rvn[i]["field"]).__name__),
        (["value", "file"], ["value", "file", "field"], True, True, "str"))
cmp("[11] keys (value, file, field), all strings", (list(rvn[11]), [type(v).__name__ for v in rvn[11].values()]),
    (["value", "file", "field"], ["str", "str", "str"]))
diff_leaves = sorted(set((p, ty, json.dumps(v, ensure_ascii=False)) for p, ty, v in leaves(an))
                     - set((p, ty, json.dumps(v, ensure_ascii=False)) for p, ty, v in leaves(ao)))
gone = sorted(set((p, ty, json.dumps(v, ensure_ascii=False)) for p, ty, v in leaves(ao))
              - set((p, ty, json.dumps(v, ensure_ascii=False)) for p, ty, v in leaves(an)))
print("  leaves only in NEW:")
for p, ty, v in diff_leaves:
    print("    ", ".".join(map(str, p)), ty, v)
cmp("leaves only in OLD (removed or changed)", gone, [])
cmp("leaves only in NEW == 11 field keys + 3 leaves of item 11",
    sorted(".".join(map(str, p)) for p, _, _ in diff_leaves),
    sorted([f"reported_values.{i}.field" for i in range(11)] +
           ["reported_values.11.value", "reported_values.11.file", "reported_values.11.field"]))
for f in OTHER_JS:
    bo, bn = git("rev-parse", f"{OLD}:{f}").decode().strip(), git("rev-parse", f"{NEW}:{f}").decode().strip()
    cmp(f"{f} blob OLD == NEW", bo == bn, True)
    print(f"      blob {bn}")

# ---------------------------------------------------------------- C2.3
print("\n== C2.3 REVISION_CHANGES.md")
co, cn = show(OLD, CHG), show(NEW, CHG)
cmp("OLD is a byte prefix of NEW (parts 1-4 unchanged)", cn.startswith(co), True)
tail = cn[len(co):].decode("utf-8")
cmp("appended text starts with '\\n## 5. '", tail.startswith("\n## 5. "), True)
cmp("NEW ends with exactly one '\\n'", (cn.endswith(b"\n"), cn.endswith(b"\n\n")), (True, False))
heads = [l for l in cn.decode("utf-8").split("\n") if l.startswith("## ")]
print("  '## ' headings of NEW whose text starts with a part number:",
      [h[:12] for h in heads if re.match(r"## \d\. ", h)])
h5 = tail.split("\n")[1]
print("  part-5 heading:", h5)
cmp("part-5 heading states 'JSON 12 处,协议 1 处' and '不改变任何规则与数值'",
    ("JSON 12 处,协议 1 处" in h5, "不改变任何规则与数值" in h5), (True, True))
# 5.1 the inserted row
m = re.search(r"### 5\.1 [^\n]*\n\n插入的行:\n\n```\n(.*?)\n```", tail, re.S)
cmp("5.1 code block == the inserted protocol line", m is not None and m.group(1) == ins, True)
# 5.k JSON entries
ent = re.findall(r"### 5\.(\d+) `ARM_SPACE\.json`: `([^`]+)`\(([^)]*)\)\n\n原值:([^\n]*)\n\n新值:`([^\n]*)`\n", tail)
print(f"  JSON entries parsed: {len(ent)}")
seen = []
for k, path, note, orig, newv in ent:
    parts = path.split(".")
    if len(parts) == 3 and parts[2] == "field":
        i = int(parts[1])
        ok = (orig == "(没有这个键)" and "field" not in rvo[i]
              and json.loads(newv) == rvn[i]["field"] and newv == json.dumps(rvn[i]["field"], ensure_ascii=False))
        cmp(f"5.{k} {path}: original '(没有这个键)' & OLD has no field; new == json.dumps(NEW leaf)", ok, True)
    elif len(parts) == 2 and parts[1] == "11":
        ok = (orig == "(没有这一项;列表为 11 项)" and len(rvo) == 11
              and json.loads(newv) == rvn[11] and newv == json.dumps(rvn[11], ensure_ascii=False))
        cmp(f"5.{k} {path}: original '(没有这一项;列表为 11 项)' & OLD len 11; new == json.dumps(NEW item 11)", ok, True)
    else:
        cmp(f"5.{k} {path}: unexpected entry", False, True)
    seen.append(path)
cmp("part-5 JSON entries == actual differences (11 field keys + item 11), numbered 5.2-5.13",
    (sorted(seen), [int(e[0]) for e in ent]),
    (sorted([f"reported_values.{i}.field" for i in range(11)] + ["reported_values.11"]), list(range(2, 14))))
nsub = len(re.findall(r"^### 5\.\d+ ", tail, re.M))
cmp("number of '### 5.n' entries (1 protocol + 12 JSON)", nsub, 13)

# ---------------------------------------------------------------- C2.4
print("\n== C2.4 review_input_r3_to_fix.diff")
d = git("diff", OLD, NEW, "--", PROTO, ARMP, CHG, E2 + "audit/e2_b2_fix.py", E2 + "audit/e2_b2_fix_stdout.txt")
f = open(f"{REPO}/{E2}reviews/tree-0542dce829e6/review_input_r3_to_fix.diff", "rb").read()
print(f"  git diff bytes {len(d)} sha256 {sha(d)[:16]}; file bytes {len(f)} sha256 {sha(f)[:16]}")
cmp("file == git diff OLD NEW -- (5 paths)", d == f, True)

# ---------------------------------------------------------------- C2.5
print("\n== C2.5 no rule or number changed")
cmp("the only protocol change is one section-17 record row (C2.1)", len(ops) == 1 and j1 > s17, True)
cmp("the only JSON change is inside reported_values (C2.2)", all(p[0] == "reported_values" for p, _, _ in diff_leaves)
    and not gone, True)
newtexts = [rvn[i]["field"] for i in range(12)] + [rvn[11]["value"], rvn[11]["file"]]
digits = sorted(set(m for t in newtexts for m in re.findall(r"(?<![A-Za-z0-9_])\d+(?:-\d+)?(?![A-Za-z0-9_])", t)))
idents = sorted(set(m for t in newtexts for m in re.findall(r"[A-Za-z_][A-Za-z_]*\d[A-Za-z0-9_]*", t)))
print("  numeric tokens in the new JSON texts:", digits)
print("    10: Pilot section 10 (template); 14: v1b / E2 protocol section 14;")
print("    1-9, 10-12: steps of protocol 12 (v1b 14 '第 1–9 步一份','第 10–12 步一份'); 12: protocol section 12 / step 12")
cmp("numeric tokens are exactly those references (no threshold, size or count)", digits,
    ["1-9", "10", "10-12", "12", "14"])
print("  identifiers containing digits (names, not numbers):", idents)
cmp("identifiers: E1 (protocol 7 check), d1_* (D1), e2 (path), f_rep1_groups, v1b*", idents,
    ["E1", "d1_dev", "d1_test", "d1_windows", "e2", "f_rep1_groups", "v1b", "v1b_regeneration"])
rowdig = sorted(set(re.findall(r"\d+", ins)))
print("  digit tokens in the inserted row:", rowdig, "(section / part / step / round / item numbers and the tree id)")

print("\n== summary")
print("  FAILS:", FAILS)
print("  C2:", "consistent" if not FAILS else "NOT consistent")
