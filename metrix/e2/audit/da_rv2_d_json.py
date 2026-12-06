"""data-auditor, revision round 2 (METRIX-E2 "修订(唯一一次)", last round), item D': the round-1 corrections.

Compared: staged tree 237cdcf2 (round 1) and staged tree 86368d64 (round 2; = index = worktree).
D'0. Identity: the index equals tree 86368d64 (git ls-files -s vs git ls-tree -r, read only); worktree == index for the
     five files; the list of files that differ between the two trees.
D'1. Protocol: line-by-line difference between the two trees and the worktree (expected: none).
D'2. Four JSON: strict JSON (no duplicate keys, no NaN / Infinity) in both trees; serialization
     json.dumps(indent=1, ensure_ascii=False) + "\\n" byte-identical; all differing leaf paths (expected: exactly
     DATA_MANIFEST files.general_test.jsonl.content and ARM_SPACE reported_values.8.value); key order and list lengths
     unchanged everywhere.
D'3. REVISION_CHANGES.md: parts 1 and 2 unchanged (the round-1 file is a prefix of the round-2 file); part 3 parsed,
     its old values equal tree 237cdcf2, its new values equal tree 86368d64; applying part 3 to tree 237cdcf2 gives
     the round-2 bytes.
D'4. New value of DATA_MANIFEST files.general_test.jsonl.content vs protocol 4.2 / 11.2 ST10 and DAMAGE_MANIFEST d1.test
     (and my round-1 row-prefix count in da_rv1_b_d1dev_stdout.txt; eval_sets.jsonl is not opened here).
D'5. New value of ARM_SPACE reported_values.8.value vs protocol 10.2, 10.3, 10.8, 11.1 and 14 (and the ARM_SPACE metrics
     object): every TEST quantity / per-unit value the protocol requires is named in the TEST item.
D'6. The round-1 scan ("JSON strings that contradict the revised protocol") rerun unchanged on tree 86368d64, plus an
     extended scan.
My own code only; no Executor code (e2_*.py) is imported, called or copied. Helpers re-typed from my own
da_rv1_d_json.py (allowed). No TEST data is opened. CPU only. Run:
  /tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv2_d_json.py
"""
import copy
import difflib
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
OLD = "237cdcf21fd829cad58510fe264714ba5c1da97a"   # round-1 staged tree
NEW = "86368d6411847f83fd5581125509c2b7e74390c3"   # round-2 staged tree
DRAFT = "7410a93c4648320e6ee56965d5857385d9b78cf2"  # draft commit (used only to say where an unchanged text came from)
FILES = ["ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
PROTO = "METRIX_E2_PROTOCOL.md"
EXPECTED_DIFF = {("DATA_MANIFEST.json", ("files", "general_test.jsonl", "content")),
                 ("ARM_SPACE.json", ("reported_values", 8, "value"))}
FAILS = []
ABSENT = object()


def cmp(label, got, want, tag="expected", width=86):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def git(*args):
    return subprocess.run(["git", "-C", REPO, *args], capture_output=True, check=True).stdout


def show(rev, path):
    return git("show", f"{rev}:{path}")


def strict_load(b):
    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate keys " + str([k for k in keys if keys.count(k) > 1]))
        return dict(pairs)

    def bad_const(x):
        raise ValueError("non-standard constant " + x)
    return json.loads(b.decode("utf-8"), object_pairs_hook=hook, parse_constant=bad_const)


def nodes(o, p=()):
    yield p, o
    if isinstance(o, dict):
        for k, v in o.items():
            yield from nodes(v, p + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from nodes(v, p + (i,))


def leaves(o, p=()):
    if isinstance(o, dict) and o:
        for k, v in o.items():
            yield from leaves(v, p + (k,))
    elif isinstance(o, list) and o:
        for i, v in enumerate(o):
            yield from leaves(v, p + (i,))
    else:
        yield p, o


def get(o, p):
    for k in p:
        if isinstance(o, dict):
            if k not in o:
                return ABSENT
            o = o[k]
        elif isinstance(o, list):
            if not isinstance(k, int) or k >= len(o):
                return ABSENT
            o = o[k]
        else:
            return ABSENT
    return o


def resolve(o, dotted):
    """Key paths whose keys (list indices written as decimal) joined by '.' equal the dotted string."""
    return {p for p, _ in nodes(o) if p and ".".join(map(str, p)) == dotted}


def ser(o):
    return (json.dumps(o, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def section(text, start, end):
    return text[text.index(start):text.index(end)]


def main():
    print("data-auditor rv2 item D' (round-1 corrections); round-1 tree", OLD, "; round-2 tree", NEW)
    print("host", socket.gethostname(), "; python", platform.python_version(), "; CPU only; no model, no tokenizer, no TEST data")

    # ------------------------------------------------------------------ D'0
    print("\n== D'0. identity of the reviewed tree")
    idx = sorted(tuple(l.split("\t", 1)[0].split()[:2]) + (l.split("\t", 1)[1],)
                 for l in git("ls-files", "-s").decode("utf-8").splitlines())
    tre = sorted((l.split("\t", 1)[0].split()[0], l.split("\t", 1)[0].split()[2], l.split("\t", 1)[1])
                 for l in git("ls-tree", "-r", NEW).decode("utf-8").splitlines())
    cmp("index entries (mode, blob, path) == git ls-tree -r of the round-2 tree", idx == tre, True)
    wt_dirty = subprocess.run(["git", "-C", REPO, "diff", "--quiet", "--", "metrix/e2"], capture_output=True).returncode
    cmp("worktree == index under metrix/e2 (git diff --quiet; 0 = no difference)", wt_dirty, 0)
    ns = git("diff", "--name-status", OLD, NEW).decode("utf-8").splitlines()
    print("  files differing between the two trees (git diff --name-status):")
    for l in ns:
        print("    " + l)
    mod = sorted(l.split("\t")[1] for l in ns if l.startswith("M\t"))
    added = sorted(l.split("\t")[1] for l in ns if l.startswith("A\t"))
    other = [l for l in ns if not (l.startswith("M\t") or l.startswith("A\t"))]
    cmp("modified files", mod, ["metrix/e2/ARM_SPACE.json", "metrix/e2/DATA_MANIFEST.json", "metrix/e2/reports/REVISION_CHANGES.md"])
    cmp("added files are only records (my da_rv1_*, the fix script and its stdout, reviews/tree-237cdcf21fd8/)",
        [a for a in added if not (a.startswith("metrix/e2/audit/da_rv1_") or a.startswith("metrix/e2/reviews/tree-237cdcf21fd8/")
                                  or a in ("metrix/e2/audit/e2_revision_r2_fix.py", "metrix/e2/audit/e2_revision_r2_fix_stdout.txt"))], [])
    cmp("deleted / renamed / other entries", other, [])

    # ------------------------------------------------------------------ D'1
    print("\n== D'1. protocol, line by line")
    p_old = show(OLD, f"metrix/e2/{PROTO}")
    p_new = show(NEW, f"metrix/e2/{PROTO}")
    with open(f"{REPO}/metrix/e2/{PROTO}", "rb") as fh:
        p_wt = fh.read()
    for tag, b in (("round-2 tree", p_new), ("worktree", p_wt)):
        dl = [l for l in difflib.unified_diff(p_old.decode("utf-8").splitlines(), b.decode("utf-8").splitlines(), lineterm="", n=0)
              if not l.startswith(("---", "+++", "@@"))]
        cmp(f"protocol lines differing, round-1 tree -> {tag}", dl, [])
        cmp(f"protocol bytes identical, round-1 tree -> {tag}", p_old == b, True)
    proto = p_new.decode("utf-8")

    # ------------------------------------------------------------------ D'2
    print("\n== D'2. four JSON: strict JSON, serialization, differing leaf paths, key order")
    raw, obj = {}, {}
    for f in FILES:
        for tag, rev in (("r1", OLD), ("r2", NEW)):
            b = show(rev, f"metrix/e2/{f}")
            raw[(f, tag)] = b
            try:
                obj[(f, tag)] = strict_load(b)
                ok = True
            except ValueError as e:
                obj[(f, tag)], ok = None, False
                print("     ", f, tag, "parse error", e)
            cmp(f"{f:<20} {tag} strict JSON; json.dumps(indent=1, ensure_ascii=False)+'\\n' == bytes",
                (ok, ok and ser(obj[(f, tag)]) == b), (True, True))
        with open(f"{REPO}/metrix/e2/{f}", "rb") as fh:
            cmp(f"{f:<20} worktree bytes == round-2 tree bytes", fh.read() == raw[(f, "r2")], True)
        b = raw[(f, "r2")]
        print(f"      (info) {f}: starts with '{{\\n \"' (indent 1): {b.startswith(b'{' + bytes([10, 32, 34]))}; ends with '}}\\n' and no "
              f"blank last line: {b.endswith(bytes([125, 10])) and not b.endswith(bytes([10, 10]))}; non-ASCII bytes present: "
              f"{any(c > 127 for c in b)}; backslash-u escapes present: {bytes([92, 117]) in b}")
    found = set()
    for f in FILES:
        a, b = dict(leaves(obj[(f, "r1")])), dict(leaves(obj[(f, "r2")]))
        for p in set(a) | set(b):
            if (p in a) != (p in b) or a[p] != b[p]:
                found.add((f, p))
        ka = [p for p, v in nodes(obj[(f, "r1")])]
        kb = [p for p, v in nodes(obj[(f, "r2")])]
        cmp(f"{f:<20} node paths in document order identical (key order, list lengths)", ka == kb, True)
    for f, p in sorted(found, key=str):
        print(f"    differing leaf: {f} {'.'.join(map(str, p))}")
    cmp("set of differing leaf paths (all four JSON)", sorted(found, key=str), sorted(EXPECTED_DIFF, key=str), "the two round-1 fields")
    for f, p in sorted(EXPECTED_DIFF, key=str):
        cmp(f"{f} {'.'.join(map(str, p))}: type str in both trees",
            (type(get(obj[(f, 'r1')], p)).__name__, type(get(obj[(f, 'r2')], p)).__name__), ("str", "str"))

    # ------------------------------------------------------------------ D'3
    print("\n== D'3. REVISION_CHANGES.md")
    md_old = show(OLD, "metrix/e2/reports/REVISION_CHANGES.md").decode("utf-8")
    md_new = show(NEW, "metrix/e2/reports/REVISION_CHANGES.md").decode("utf-8")
    with open(f"{REPO}/metrix/e2/reports/REVISION_CHANGES.md", encoding="utf-8") as fh:
        cmp("REVISION_CHANGES.md worktree == round-2 tree", fh.read() == md_new, True)
    cmp("round-1 file (parts 1 and 2) is an unchanged prefix of the round-2 file", md_new.startswith(md_old), True)
    tail = md_new[len(md_old):]
    cmp("the appended text starts with a blank line and '## 3. '", tail.startswith("\n## 3. "), True)
    head3 = re.findall(r"^## 3\. .*$", md_new, re.M)
    print("    part-3 heading:", head3)
    n_said = re.findall(r"^## 3\. [^(]*\((\d+) 处", md_new, re.M)
    ents = re.findall(r"^### (3\.\d+) `([A-Z_]+\.json)`: `([^`]+)`\n\n依据:(.*)\n\n原值:`(.*)`\n\n新值:`(.*)`$", tail, re.M)
    cmp("part 3: '### 3.n' headings / parsed entries / count in the part heading",
        (len(re.findall(r"^### 3\.\d+ ", tail, re.M)), len(ents), [int(x) for x in n_said]), (2, 2, [2]))
    cmp("parts 1 and 2 entry counts unchanged (### 1.n, ### 2.n)",
        (len(re.findall(r"^### 1\.\d+ ", md_new, re.M)), len(re.findall(r"^### 2\.\d+ ", md_new, re.M))), (51, 66))
    rebuilt = {f: copy.deepcopy(obj[(f, "r1")]) for f in FILES}
    listed = set()
    for num, f, dotted, why, old_s, new_s in ents:
        ps = resolve(obj[(f, "r1")], dotted)
        if not cmp(f"{num} {f} {dotted}: resolves to exactly one key path", len(ps), 1):
            continue
        (p,) = ps
        listed.add((f, p))
        old_v, new_v = json.loads(old_s), json.loads(new_s)
        cmp(f"{num} old value (JSON-decoded) == round-1 tree value", old_v == get(obj[(f, "r1")], p), True)
        cmp(f"{num} new value (JSON-decoded) == round-2 tree value", new_v == get(obj[(f, "r2")], p), True)
        cmp(f"{num} old / new written with json.dumps(ensure_ascii=False) exactly",
            (old_s == json.dumps(old_v, ensure_ascii=False), new_s == json.dumps(new_v, ensure_ascii=False)), (True, True))
        print(f"      {num} basis: {why}")
        tgt = rebuilt[f]
        for k in p[:-1]:
            tgt = tgt[k]
        tgt[p[-1]] = new_v
    cmp("part-3 paths == the differing leaf paths", sorted(listed, key=str), sorted(found, key=str))
    for f in FILES:
        cmp(f"{f:<20} round-1 tree + part 3, serialized == round-2 tree bytes", ser(rebuilt[f]) == raw[(f, "r2")], True)
    # the old value of each field is also the draft value (the fields were not among the 66 changes of part 2)
    for f, p in sorted(EXPECTED_DIFF, key=str):
        d = get(strict_load(show(DRAFT, f"metrix/e2/{f}")), p)
        print(f"    (info) {f} {'.'.join(map(str, p))}: draft value == round-1 value: {d == get(obj[(f, 'r1')], p)}")
    fx = show(NEW, "metrix/e2/audit/e2_revision_r2_fix_stdout.txt").decode("utf-8")
    cmp("Executor fix stdout names the same two fields (read as text only)",
        sorted(re.findall(r"^fixed (\S+) (\S+)$", fx, re.M)),
        sorted([("ARM_SPACE.json", "reported_values.8.value"), ("DATA_MANIFEST.json", "files.general_test.jsonl.content")]))

    # ------------------------------------------------------------------ D'4
    print("\n== D'4. DATA_MANIFEST files.general_test.jsonl.content vs protocol 4.2 / ST10 and DAMAGE_MANIFEST d1.test")
    DM, DG = obj[("DATA_MANIFEST.json", "r2")], obj[("DAMAGE_MANIFEST.json", "r2")]
    v = DM["files"]["general_test.jsonl"]["content"]
    print("    value:", repr(v))
    s42 = section(proto, "### 4.2", "## 5.")
    s112 = section(proto, "### 11.2", "### 11.3")
    pos = [tuple(map(int, m)) for m in re.findall(r"positions (\d+)-(\d+)", v)]
    num = [tuple(map(int, m)) for m in re.findall(r"(\d+) per domain, (\d+)\b", v)]
    t = DG["d1"]["test"]
    cmp("positions in the value == DAMAGE d1.test.pool_positions", pos, [tuple(t["pool_positions"])])
    cmp("(per domain, total) in the value == DAMAGE d1.test (per_domain, windows)", num, [(t["per_domain"], t["windows"])])
    cmp("DAMAGE d1.test arithmetic: 199 - 125 + 1 == per_domain; len(domains) x per_domain == windows",
        (t["pool_positions"][1] - t["pool_positions"][0] + 1 == t["per_domain"], len(DG["d1"]["domains"]) * t["per_domain"] == t["windows"]),
        (True, True))
    cmp("value says all rows used / test split / file DAMAGE d1.test / revision item 4",
        ("all used" in v, "test-split rows" in v, "DAMAGE_MANIFEST.json d1.test" in v, "revision item 4" in v), (True,) * 4)
    cmp("DAMAGE d1.test.rule says the same (positions 125-199, all used, revision item 4)",
        ("per domain all test-split rows at positions 125-199 in file order" in t["rule"], "all used" in t["rule"],
         "revision item 4" in t["rule"], "other than 75 -> ST10" in t["rule"]), (True,) * 4)
    cmp("protocol 4.2: rows 125-199, all used, 75 per domain / 300, revision item 4",
        ("第 125–199 行按文件顺序**全部使用**" in s42, "| 每个领域 75,共 300 |" in s42,
         "每个领域 75,共 300;v1b 为 100" in s42, "修订第 4 项" in s42), (True,) * 4)
    cmp("protocol 11.2 ST10: a domain with a window count other than 75; rows 125-199 vs v1b TEST",
        ("D1 TEST 某个领域的窗口数不是 75" in s112, "E2 D1 TEST 的行(第 125–199 行)与 v1b TEST 用过的行相交" in s112), (True, True))
    cmp("DATA files.general_test.jsonl.status unchanged", DM["files"]["general_test.jsonl"]["status"],
        obj[("DATA_MANIFEST.json", "r1")]["files"]["general_test.jsonl"]["status"])
    rb = show(NEW, "metrix/e2/audit/da_rv1_b_d1dev_stdout.txt").decode("utf-8")
    cnt = re.findall(r"^  (\w+)\s+test positions 125-199 \(0-based, file order\): rows\s+(\d+)\s+== expected$", rb, re.M)
    cmp("my round-1 row-prefix count (da_rv1_b_d1dev_stdout.txt; eval_sets.jsonl not reopened)", cnt,
        [("books", "75"), ("c4", "75"), ("fineweb", "75"), ("wikitext", "75")])
    cmp("the round-1 eval_sets.jsonl sha256 is the v1b frozen value (from the same stdout)",
        "eval_sets.jsonl (repository file)                                              8816fe5a39d8b89e8c4203bf7d660e798faa471d2b72b5ce43c411cf5925a155  == v1b frozen" in rb,
        True)

    # ------------------------------------------------------------------ D'5
    print("\n== D'5. ARM_SPACE reported_values.8.value vs protocol 10.2 / 10.3 / 10.8 / 11 / 14 and ARM_SPACE.metrics")
    A = obj[("ARM_SPACE.json", "r2")]
    rv = A["reported_values"]
    e8 = rv[8]["value"]
    print("    value:", repr(e8))
    print("    file :", repr(rv[8]["file"]))
    s102 = section(proto, "### 10.2", "### 10.3")
    s103 = section(proto, "### 10.3", "### 10.4")
    s108 = section(proto, "### 10.8", "## 11.")
    s14 = section(proto, "## 14.", "## 15.")
    s8 = section(proto, "## 8.", "## 9.")
    s9 = section(proto, "## 9.", "## 10.")
    pf, mt = A["metrics"]["primary_family"], A["metrics"]["matching"]
    # protocol side (the statements the item has to reflect)
    cmp("protocol 10.2 a: X in {F-rep4, F-rep1, A-seq}, R, batch-1 120 facts",
        ("Δ_X = R(X) − R(F-seq),X ∈ {F-rep4, F-rep1, A-seq}" in s102, "单位为批 1 的 120 条 fact(每层 60 条)" in s102), (True, True))
    cmp("protocol 10.2 b: F-cons Acq2 vs F-seq, batch-2 120 facts",
        ("Δ_cons = Acq2_TEST(F-cons) − Acq2_TEST(F-seq)" in s102, "单位为批 2 的 120 条 fact(每层 60 条)" in s102), (True, True))
    cmp("protocol 10.2: 98.75%, per-seed Δ_s, words; statuses NOT_REACHED / MATCH_FAILED",
        ("**98.75%**" in s102, "每个种子另报点估计 Δ_s" in s102, "**superior**" in s102, "NOT_REACHED" in s102, "MATCH_FAILED" in s102), (True,) * 5)
    cmp("protocol 10.2: F-cons R report only (R(F-cons), R(F-cons) − R(F-seq), 95%) with the fixed sentence",
        ("**F-cons 的 R(只报告)**:R(F-cons) 与 R(F-cons) − R(F-seq)" in s102, "95% 区间" in s102,
         "**「" + pf["F-cons_R"]["fixed_sentence"] + "」**" in s102), (True, True, True))
    cmp("protocol 10.3: matching only for F-rep4, F-rep1, A-seq; F-cons not matched (comparison b)",
        ("X ∈ {F-rep4, F-rep1, A-seq}:`|Acq2_TEST(X) − Acq2_TEST(F-seq)| > 0.05`" in s103, "F-cons 不做此项匹配" in s103,
         "是主比较族的 b" in s103), (True, True, True))
    cmp("protocol 10.8: fixed RAG sentence == ARM_SPACE metrics.rag_comparison.fixed_sentence",
        "**「" + A["metrics"]["rag_comparison"]["fixed_sentence"] + "」**" in s108, True)
    cmp("protocol 14: the report list is ARM_SPACE.json: reported_values", "改动:报告清单为 `ARM_SPACE.json: reported_values`" in s14, True)
    # ARM_SPACE.metrics side (same structure as the item)
    cmp("ARM_SPACE metrics.primary_family.comparisons (name, metric) ",
        [(c["name"], c["metric"].split()[0], c["unit"]) for c in pf["comparisons"]],
        [("F-rep4 - F-seq", "R", "the 120 batch-1 facts"), ("F-rep1 - F-seq", "R", "the 120 batch-1 facts"),
         ("A-seq - F-seq", "R", "the 120 batch-1 facts"), ("F-cons - F-seq", "Acq2", "the 120 batch-2 facts")])
    cmp("ARM_SPACE metrics.matching.arms", mt["arms"], ["F-rep4", "F-rep1", "A-seq"])
    # item side: 10.x / 11 contents named in the TEST item
    need = [
        ("10.1 R and rho", r"\bR, rho\b"),
        ("10.2 a: F-rep4, F-rep1, A-seq - F-seq on R, batch 1", r"a: F-rep4, F-rep1, A-seq - F-seq on R, batch-1 facts"),
        ("10.2 b: F-cons - F-seq on Acq2, batch 2", r"b: F-cons - F-seq on Acq2, batch-2 facts"),
        ("10.2 98.75% intervals, per-seed deltas, words / statuses", r"98\.75% intervals, per-seed deltas, words or statuses"),
        ("10.3 matching for a only", r"matching \(a only\)"),
        ("10.2 F-cons R report only with the fixed sentence", r"F-cons R and R\(F-cons\) - R\(F-seq\) \(report only, 95% interval\) with the fixed sentence of protocol 10\.2"),
        ("10.4 secondary damage", r"secondary damage"),
        ("10.5 cost", r"\bcost\b"),
        ("10.6 interference", r"\binterference\b"),
        ("10.7 F-rep1 groups", r"F-rep1 groups"),
        ("10.8 RAG comparison with the fixed sentence", r"RAG comparison with the fixed sentence of protocol 10\.8"),
        ("11.1 T1, T3", r"\bT1, T3\b"),
        ("11.3 final status", r"final status"),
        ("v1b 14 per-unit: per-model per-fact Score", r"per-model per-fact Scores"),
        ("v1b 14 per-unit: per-window NLL", r"per-window NLL"),
        ("v1b 14 per-unit: per-item D2 letter scores", r"per-item letter scores"),
    ]
    for what, rx in need:
        cmp(f"TEST item names: {what}", bool(re.search(rx, e8)), True)
    # 'secondary' may occur only as 'secondary damage' (protocol 10.4); the round-1 phrase must be gone
    cmp("TEST item: round-1 phrase 'F-cons Acq2 secondary' absent; 'secondary' only in 'secondary damage'",
        ("F-cons Acq2 secondary" in e8, [e8[m.start():m.start() + 16] for m in re.finditer(r"secondary", e8)]),
        (False, ["secondary damage"]))
    cmp("TEST item does not put F-cons under matching", bool(re.search(r"matching[^,;]*F-cons", e8)), False)
    cmp("TEST item lists 3 comparisons in a and 1 in b (= the 4 of protocol 10.2 title '4 个')",
        (len(re.search(r"a: ([^;]*?) - F-seq on R", e8).group(1).split(", ")), len(re.findall(r"b: F-cons - F-seq", e8)),
         "### 10.2 主比较族(TEST,4 个" in proto), (3, 1, True))
    # protocol 8 / 9 / 14: TEST quantities and per-unit values outside section 10 that the TEST item has to name
    print("\n    TEST quantities and per-unit values required outside section 10 (protocol 8, 9, 11.1, 14; v1b 14 via 14):")
    cmp("protocol 8: RAG reported on DEV and TEST: Acq1, Acq2, unread accuracy",
        "报告(只报告):RAG 在 DEV 与 TEST 上的 Acq1、Acq2 与 unread 的准确率" in s8, True)
    cmp("ARM_SPACE references.RAG.reported", A["references"]["RAG"]["reported"], "Acq1, Acq2, unread accuracy on DEV and TEST")
    cmp("protocol 9: RAG on TEST-QA; N also TRAIN closed-book at TEST",
        ("N 另做 TRAIN 闭卷;RAG 只做 TEST-QA" in s9, "**TEST 清单**(写入选择冻结记录):N;RAG;" in s9), (True, True))
    cmp("protocol 14: per-unit values include RAG per-fact Score and retrieval results (4 library indices per question)",
        "RAG 的逐 fact Score 与检索结果(每问的 4 个库序号)" in s14, True)
    cmp("protocol 11.1 T3 includes Acc_CB(N) on TEST", "**T3(TEST)**:N 在 TEST-QA 上满足 PN 的同样范围(含 `Acc_CB(N)`" in proto, True)
    v1b = show("cad9de8e594c400083cabffcd99830c94b81f486", "metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md").decode("utf-8")
    cmp("v1b 14 (followed by E2 14): per-unit values = each model's per-fact Score, CB, EM, AllCorrect, ...",
        "逐单位值**(每个模型的每条 fact 的 Score、CB、EM、AllCorrect" in v1b, True)
    v1b_ts = strict_load(show("cad9de8e594c400083cabffcd99830c94b81f486", "metrix/e1-v1b/TARGET_SPACE.json"))
    v1b_test = [r["value"] for r in v1b_ts["reported_values"] if r["value"].startswith("TEST:")]
    print("      (info) v1b TARGET_SPACE TEST item starts:", repr(v1b_test[0][:110]) if v1b_test else None)
    print("      (info) E2 DEV items: [3]", repr(rv[3]["value"]), "; [4]", repr(rv[4]["value"]))
    test_items = [r["value"] for r in rv if "test" in r["file"].lower() or r["value"].startswith("TEST")]
    print("      TEST-side items searched:", [i for i, r in enumerate(rv) if r["value"] in test_items])
    gaps = [
        ("RAG on TEST: unread accuracy (protocol 8; ARM_SPACE references.RAG.reported; DEV item [4] names it)",
         r"\bunread\b", "unread" in rv[4]["value"]),
        ("RAG on TEST: per-question retrieved library indices (protocol 14; DEV item [4] names them)",
         r"retriev|library ind", "retrieved library indices" in rv[4]["value"]),
        ("N on TEST: per-fact CB (v1b 14 per-unit 'CB'; input of T3 Acc_CB(N); DEV item [3] and the v1b TEST item name it)",
         r"\bCB\b", "CB" in rv[3]["value"] and bool(v1b_test) and "N also CB" in v1b_test[0]),
    ]
    for what, rx, dev_has in gaps:
        named = any(re.search(rx, s) for s in test_items)
        cmp(f"TEST item names: {what}", (named, dev_has), (True, True), "required (named in a TEST item; named on the DEV side)")
    # outside the two fields (report only, not counted in the result line): the TEST memory pre-check (V1-I35)
    print("      (info, outside the two fields) protocol 9 / 12 step 11 V1-I35 memory pre-check named in a reported_values item:",
          [i for i, r in enumerate(rv) if re.search(r"V1-I35|pre-check", r["value"])],
          "; in protocol 9:", "含显存前置核对 V1-I35" in s9, "; v1b TARGET_SPACE st10 item names it:",
          any("V1-I35" in r["value"] for r in v1b_ts["reported_values"]))
    d8 = get(strict_load(show(DRAFT, "metrix/e2/ARM_SPACE.json")), ("reported_values", 8, "value"))
    print("      (info) the parts of the TEST item that do not name these three were in the draft too:",
          all(x in d8 for x in ("per-model per-fact Scores, per-window NLL, per-item letter scores", "RAG comparison with the fixed sentence")))

    # ------------------------------------------------------------------ D'6
    print("\n== D'6. round-1 scan rerun (patterns unchanged) on the round-2 tree, then an extended scan")
    pats = [(r"\b30 per domain\b", "D1 size 30 per domain (protocol 4.2 now: D1 DEV 100, D1 TEST 75 per domain)"),
            (r"F-cons Acq2 secondary", "F-cons Acq2 as a secondary quantity (protocol 10.2 b / 10.3 now: comparison b of the primary family)"),
            (r"12\.5", "H 12.5"), (r"S_max = 240|\b240 steps\b|S_max\D{0,5}360", "draft S_max 240 / 360"),
            (r"pool", "E2 DEV / TEST pool"), (r"option \((a|b)\)", "option (a) / (b)"), (r"\bpending\b", "pending")]
    hits = []
    for f in FILES:
        for p, val in leaves(obj[(f, "r2")]):
            if not isinstance(val, str):
                continue
            for rx, what in pats:
                m = re.search(rx, val)
                if m:
                    conflict = rx in (r"\b30 per domain\b", r"F-cons Acq2 secondary")
                    hits.append((f, ".".join(map(str, p)), conflict))
                    print(f"    {'!' if conflict else ' '} {f} {'.'.join(map(str, p))}: {what}: ...{val[max(0, m.start() - 60):m.start() + 60]}...")
    cmp("JSON strings that contradict the revised protocol (round-1 scan, rerun)", [(f, p) for f, p, c in hits if c], [], "protocol")
    r1_out = show(NEW, "metrix/e2/audit/da_rv1_d_json_stdout.txt").decode("utf-8")
    r1_hits = re.findall(r"^    ([ !]) (\S+\.json) (\S+): ", r1_out[r1_out.index("scan of the staged JSON strings"):], re.M)
    gone = sorted((f, p) for c, f, p in r1_hits if (f, p, c == "!") not in set(hits))
    new_ = sorted((f, p) for f, p, c in hits if (("!" if c else " "), f, p) not in set(r1_hits))
    cmp("hits of round 1 that are gone now == the two corrected fields", gone,
        [("ARM_SPACE.json", "reported_values.8.value"), ("DATA_MANIFEST.json", "files.general_test.jsonl.content")])
    cmp("hits that are new in round 2", new_, [])
    print("\n    extended scan (report; '!' = conflict):")
    ext = []
    for f in FILES:
        for p, val in leaves(obj[(f, "r2")]):
            if not isinstance(val, str):
                continue
            ps = ".".join(map(str, p))
            # a size: a number not written as the end of a row range such as '0-24 per domain'
            for m in re.finditer(r"(?<![\d-])(\d+) (?:per domain|never-used test rows per domain)\b", val):
                ctx = val[max(0, m.start() - 60):m.end() + 40]
                testish = "test" in ps.lower() or "TEST" in ctx
                # an E2 D1 TEST size other than 75 is a conflict; a number said of v1b (context names v1b) is not
                bad = testish and m.group(1) != "75" and "v1b" not in ctx
                ext.append((f, ps, bad))
                print(f"    {'!' if bad else ' '} {f} {ps}: '{m.group(0)}' ...{val[max(0, m.start() - 50):m.end() + 30]}...")
            if re.search(r"F-cons[^.;]{0,40}secondary|secondary[^.;]{0,40}F-cons", val):
                ext.append((f, ps, True))
                print(f"    ! {f} {ps}: F-cons near 'secondary'")
            if re.search(r"\bD1 TEST\b[^.;]{0,40}\b30\b", val):
                ext.append((f, ps, True))
                print(f"    ! {f} {ps}: D1 TEST with 30")
    cmp("extended scan conflicts", [(f, p) for f, p, b in ext if b], [], "protocol")

    print("\nITEM D' RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
