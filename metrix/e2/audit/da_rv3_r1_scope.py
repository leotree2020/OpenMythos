"""data-auditor, METRIX-E2 supplementary revision, round 3 (the one round of the stop-point-1 ruling), item R1: scope.

Compared: the stop-point-1 commit 374fff92 (BASE) and the staged tree 2cb3988e (TREE; worktree checked separately).
R1.0 identity: index == TREE (git ls-files -s vs git ls-tree -r; read only); worktree == TREE for the reviewed files;
     files that differ BASE -> TREE; BASE's five files == those of 06447e6, and 06447e6 minus its added review records
     hashes to the round-2 tree 86368d64 (tree object recomputed in Python; that tree object is no longer in the repo).
R1.1 protocol line by line BASE -> TREE: every changed line, the character spans that changed, the section it is in,
     and the ruling item (part A) it belongs to.
R1.2 four JSON: strict JSON; serialization json.dumps(indent=1, ensure_ascii=False) + "\\n" byte-identical in BASE,
     TREE and worktree; node path sequence (key order, list lengths) unchanged; every differing leaf (value or type)
     and the ruling item it belongs to.
R1.3 REVISION_CHANGES.md: BASE file is a byte prefix of the TREE file (parts 1-3 unchanged); part 4 parsed: every
     protocol original occurs exactly once in BASE, every replacement exactly once in TREE, applying all of them to
     BASE gives the TREE protocol bytes; every JSON original / new value equals json.dumps(leaf, ensure_ascii=False)
     of BASE / TREE; applying them gives the TREE JSON bytes; the part-4 path set equals the differing-leaf set; counts.
R1.4 the Executor's stdout (e2_supplementary_revision_stdout.txt) lists the same 10 + 19 items (comparison only; its
     script is not run, imported or copied).
My own code only (helpers re-typed from my own da_rv2_d_json.py). No TEST data. CPU only. Run from anywhere:
  python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv3_r1_scope.py
"""
import copy
import difflib
import hashlib
import json
import platform
import re
import socket
import subprocess

REPO = "/home/user/OpenMythos"
BASE = "374fff9280f8d2bdf2770ec84aedd356809c34bc"   # stop-point-1 commit
TREE = "2cb3988e4968d2e3886718b9e3ab00c63f8ffc7c"   # staged tree under review
C06 = "06447e6e43bcdf9a84c380adb80a6c912bc68838"    # commit of the round-2 reviewed tree + records
R2TREE = "86368d6411847f83fd5581125509c2b7e74390c3"  # round-2 staged tree
E2 = "metrix/e2/"
JS = ["ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
PROTO = "METRIX_E2_PROTOCOL.md"
CHANGES = "reports/REVISION_CHANGES.md"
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


def wt(path):
    with open(f"{REPO}/{path}", "rb") as f:
        return f.read()


def strict_load(b):
    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate keys")
        return dict(pairs)

    def bad(x):
        raise ValueError("non-standard constant " + x)
    return json.loads(b.decode("utf-8"), object_pairs_hook=hook, parse_constant=bad)


def nodes(o, p=()):
    yield p, o
    if isinstance(o, dict):
        for k, v in o.items():
            yield from nodes(v, p + (k,))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from nodes(v, p + (i,))


def shape(o):
    """Path sequence with container kinds; leaves only as 'leaf' (so value / type changes do not count)."""
    out = []
    for p, v in nodes(o):
        if isinstance(v, dict):
            out.append((p, "dict", tuple(v.keys())))
        elif isinstance(v, list):
            out.append((p, "list", len(v)))
        else:
            out.append((p, "leaf"))
    return out


def leaves(o):
    return {p: v for p, v in nodes(o) if not isinstance(v, (dict, list))}


def ser(o):
    return (json.dumps(o, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def resolve(obj, dotted):
    """'files.general_test.jsonl.content' -> ('files', 'general_test.jsonl', 'content'), walking the object."""
    toks = dotted.split(".")
    path, cur, i = [], obj, 0
    while i < len(toks):
        if isinstance(cur, list):
            k = int(toks[i])
            path.append(k)
            cur = cur[k]
            i += 1
            continue
        for j in range(len(toks), i, -1):
            key = ".".join(toks[i:j])
            if key in cur:
                path.append(key)
                cur = cur[key]
                i = j
                break
        else:
            raise KeyError(dotted)
    return tuple(path)


def get(o, p):
    for k in p:
        o = o[k]
    return o


def setp(o, p, v):
    for k in p[:-1]:
        o = o[k]
    o[p[-1]] = v


def tree_hash(entries):
    """entries: {path: (mode, sha_hex)} for blobs; returns the git tree hash of the root, computed in Python."""
    root = {}
    for path, (mode, sha) in entries.items():
        parts = path.split("/")
        d = root
        for part in parts[:-1]:
            d = d.setdefault(part, {})
        d[parts[-1]] = (mode, sha)

    def h(d):
        items = []
        for name, v in d.items():
            if isinstance(v, dict):
                items.append((name.encode() + b"/", b"40000", name.encode(), bytes.fromhex(h(v))))
            else:
                items.append((name.encode(), v[0].encode(), name.encode(), bytes.fromhex(v[1])))
        items.sort(key=lambda t: t[0])
        body = b"".join(m + b" " + n + b"\0" + s for _, m, n, s in items)
        return hashlib.sha1(b"tree %d\0" % len(body) + body).hexdigest()
    return h(root)


def ls_tree(rev):
    out = {}
    for rec in git("ls-tree", "-r", "-z", "--full-tree", rev).split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, typ, sha = meta.decode().split()
        out[path.decode()] = (mode, sha)
    return out


def section_of(lines, idx):
    """Nearest heading above line idx (0-based)."""
    for j in range(idx, -1, -1):
        if lines[j].startswith("#"):
            return lines[j].strip()
    return "(none)"


print("data-auditor rv3 item R1 (scope); BASE", BASE, "; TREE", TREE)
print("host", socket.gethostname(), "; python", platform.python_version(), "; CPU only; no model, no tokenizer, no TEST data")

# ---------------------------------------------------------------- R1.0
print("\n== R1.0 identity of the reviewed tree")
idx = {}
for line in git("ls-files", "-s", "-z").split(b"\0"):
    if line:
        meta, path = line.split(b"\t", 1)
        mode, sha, stage = meta.decode().split()
        idx[path.decode()] = (mode, sha)
tree_entries = ls_tree(TREE)
cmp("index entries (mode, blob, path) == git ls-tree -r TREE", idx == tree_entries, True)
reviewed = [E2 + PROTO] + [E2 + j for j in JS] + [E2 + CHANGES, E2 + "audit/e2_supplementary_revision.py",
                                                     E2 + "audit/e2_supplementary_revision_stdout.txt"]
for p in reviewed:
    cmp(f"worktree bytes == TREE blob: {p}", wt(p) == show(TREE, p), True)
other_wt = []
for p, (mode, sha) in tree_entries.items():
    if not p.startswith(E2):
        continue
    try:
        b = wt(p)
    except FileNotFoundError:
        other_wt.append((p, "missing"))
        continue
    if hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest() != sha:
        other_wt.append((p, "differs"))
print("  tracked files under metrix/e2 whose worktree differs from TREE (info):", other_wt)
for p, _ in other_wt:
    print("   ", p, "mtime(UTC):", subprocess.run(["date", "-u", "-r", f"{REPO}/{p}", "+%Y-%m-%dT%H:%M:%S"],
                                                    capture_output=True, text=True).stdout.strip())
ns = git("diff", "--name-status", BASE, TREE).decode().strip().splitlines()
print("  files differing BASE -> TREE (git diff --name-status):")
for line in ns:
    print("    " + line)
exp_ns = sorted([
    "M\tmetrix/e2/ARM_SPACE.json", "M\tmetrix/e2/DAMAGE_MANIFEST.json", "M\tmetrix/e2/DATA_MANIFEST.json",
    "M\tmetrix/e2/METRIX_E2_PROTOCOL.md", "M\tmetrix/e2/SPLIT_MANIFEST.json",
    "A\tmetrix/e2/audit/e2_supplementary_revision.py", "A\tmetrix/e2/audit/e2_supplementary_revision_stdout.txt",
    "M\tmetrix/e2/reports/REVISION_CHANGES.md", "A\tmetrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md"])
cmp("name-status set == the five files, REVISION_CHANGES.md, the two supplementary-revision files, the ruling",
    sorted(ns), exp_ns)
cmp("HEAD", git("rev-parse", "HEAD").decode().strip(), "529725b41451e5e97e940a1366d3af165cf4cfa9")
cmp("HEAD^ == BASE", git("rev-parse", "HEAD^").decode().strip(), BASE)
cmp("files differing BASE -> HEAD (the evidence commit)", git("diff", "--name-status", BASE, "HEAD").decode().split(),
    ["A", "metrix/e2/tasks/E2_STOP1_RULING_OWNER_MESSAGE.md"])
for f in [PROTO] + JS:
    cmp(f"blob BASE == blob 06447e6: {f}", show(BASE, E2 + f) == show(C06, E2 + f), True)
cmp("round-2 tree object present in this repo (info; expected absent after re-clone)",
    subprocess.run(["git", "-C", REPO, "cat-file", "-e", R2TREE], capture_output=True).returncode == 0, False,
    tag="observed")
e06 = ls_tree(C06)
added_records = [p for p in e06 if p.startswith(E2 + "reviews/tree-86368d641184/")
                 or p in (E2 + "audit/da_rv2_d_json.py", E2 + "audit/da_rv2_d_json_stdout.txt")]
print("  06447e6 entries removed to rebuild the round-2 tree:", len(added_records))
cmp("tree hash of 06447e6 minus its round-2 review records (computed) == 86368d64",
    tree_hash({p: v for p, v in e06.items() if p not in added_records}), R2TREE)
cmp("tree hash of TREE recomputed in Python == 2cb3988e (method check)", tree_hash(tree_entries), TREE)
diff_file = wt(E2 + "reviews/tree-2cb3988e4968/review_input_stop1_to_r3.diff")
regen = git("diff", BASE, TREE, "--", "metrix/e2/ARM_SPACE.json", "metrix/e2/DAMAGE_MANIFEST.json",
            "metrix/e2/DATA_MANIFEST.json", "metrix/e2/METRIX_E2_PROTOCOL.md", "metrix/e2/SPLIT_MANIFEST.json",
            "metrix/e2/audit/e2_supplementary_revision.py", "metrix/e2/audit/e2_supplementary_revision_stdout.txt",
            "metrix/e2/reports/REVISION_CHANGES.md")
cmp("review_input_stop1_to_r3.diff == git diff BASE TREE (8 files, ruling excluded) (info)", diff_file == regen, True)

# ---------------------------------------------------------------- R1.1
print("\n== R1.1 protocol, line by line, BASE -> TREE")
pb = show(BASE, E2 + PROTO).decode("utf-8")
pt = show(TREE, E2 + PROTO).decode("utf-8")
lb, lt = pb.split("\n"), pt.split("\n")
print("  lines BASE / TREE:", len(lb), len(lt), "; trailing newline BASE / TREE:", pb.endswith("\n"), pt.endswith("\n"))
sm = difflib.SequenceMatcher(a=lb, b=lt, autojunk=False)
# ruling item per changed TREE line: decided by the section and the content, written out here
RULING_OF = {
    "status": "A3 (status field)",
    "L6": "A2 (protocol 3, L6 row, D1 TEST)",
    "L8": "A2 (protocol 3, L8 row, D1 TEST)",
    "4.2-sentence": "A2 (4.2 'need to exclude' sentence)",
    "4.2-row": "A2 (4.2 D1 TEST row)",
    "4.2-scale": "A2 (other places stating D1 TEST 300)",
    "ST10": "A2 (11.2 ST10, 'not 75' -> '< 60')",
    "13": "A2 (other places stating D1 TEST 300)",
    "15": "A2 (other places stating D1 TEST 300)",
    "17": "A2 reasons / A3 entries (section 17)",
}


def classify(line):
    if line.startswith("| 状态 |"):
        return "status"
    if line.startswith("| L6 |"):
        return "L6"
    if line.startswith("| L8 |"):
        return "L8"
    if line.startswith("需要排除的条目"):
        return "4.2-sentence"
    if line.startswith("| D1 TEST `general_test.jsonl`"):
        return "4.2-row"
    if line.startswith("**规模**"):
        return "4.2-scale"
    if line.startswith("- ST10:"):
        return "ST10"
    if line.startswith("- **耗时常数**"):
        return "13"
    if line.startswith("磁盘(建议 ≥ 250 GB)只是租用建议"):
        return "15"
    if line.startswith("| e2"):
        return "17"
    return None


n_rep = n_ins = 0
classes = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag == "equal":
        continue
    print(f"  opcode {tag}: BASE lines {i1 + 1}-{i2}  TREE lines {j1 + 1}-{j2}")
    if tag == "replace" and (i2 - i1) == (j2 - j1):
        for a, b, jj in zip(lb[i1:i2], lt[j1:j2], range(j1, j2)):
            n_rep += 1
            c = classify(b)
            classes.append(c)
            print(f"    TREE line {jj + 1}  section: {section_of(lt, jj)}  class: {c} -> {RULING_OF.get(c, 'UNLISTED')}")
            cs = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
            for t2, a1, a2, b1, b2 in cs.get_opcodes():
                if t2 != "equal":
                    print(f"      char {t2}: old[{a1}:{a2}] {a[a1:a2]!r}")
                    print(f"                 new[{b1}:{b2}] {b[b1:b2]!r}")
            if c is None:
                FAILS.append(f"protocol line {jj + 1} not in the ruling list")
    elif tag == "insert":
        for jj in range(j1, j2):
            n_ins += 1
            c = classify(lt[jj])
            classes.append(c)
            print(f"    inserted TREE line {jj + 1}  section: {section_of(lt, jj)}  class: {c} -> {RULING_OF.get(c, 'UNLISTED')}")
            print(f"      {lt[jj][:160]!r}...")
            if c != "17":
                FAILS.append(f"inserted protocol line {jj + 1} outside section 17")
    else:
        FAILS.append(f"protocol opcode {tag} {i1}-{i2}/{j1}-{j2} is not a 1:1 replace or an insert")
        for a in lb[i1:i2]:
            print("    -", a[:200])
        for b in lt[j1:j2]:
            print("    +", b[:200])
cmp("protocol: replaced lines / inserted lines", (n_rep, n_ins), (9, 4))
cmp("protocol: classes of changed lines (in order)", classes,
    ["status", "L6", "L8", "4.2-sentence", "4.2-row", "4.2-scale", "ST10", "13", "15", "17", "17", "17", "17"])
cmp("protocol: the 4 inserted lines follow the last BASE line of section 17 and end the file",
    lt[-6:-1] == [lb[-2]] + lt[-5:-1] and lb[-1] == "" and lt[-1] == "", True)
cmp("protocol: number of lines in TREE == BASE + 4", len(lt), len(lb) + 4)
cmp("protocol: worktree == TREE bytes", wt(E2 + PROTO) == pt.encode("utf-8"), True)

# ---------------------------------------------------------------- R1.2
print("\n== R1.2 four JSON, leaf by leaf, BASE -> TREE")
JSON_RULING = {
    ("frozen", "approval_record"): "A3 (status field: frozen)",
    ("frozen", "review_gate"): "A3 (status field: frozen)",
    ("frozen", "condition"): "A3 (status field: frozen)",
    ("reported_values", 7, "value"): "A1 (V1-I35) + A2 (ST10 record fields)",
    ("reported_values", 8, "value"): "A1 (six TEST values) + A2 (windows per domain in the report)",
    ("d1", "test", "per_domain"): "A2 (DAMAGE d1.test per_domain)",
    ("d1", "test", "windows"): "A2 (DAMAGE d1.test windows)",
    ("d1", "test", "rule"): "A2 (DAMAGE d1.test rule)",
    ("d1", "scale_reason"): "A2 (other places stating D1 TEST 75 per domain all used = 300)",
    ("files", "general_test.jsonl", "content"): "A2 (DATA general_test.jsonl content)",
}
diff_leaves = []
base_obj, tree_obj = {}, {}
for f in JS:
    bb, tb, wb = show(BASE, E2 + f), show(TREE, E2 + f), wt(E2 + f)
    ob, ot = strict_load(bb), strict_load(tb)
    base_obj[f], tree_obj[f] = ob, ot
    cmp(f"{f}: strict JSON in BASE and TREE; ser(BASE) == BASE bytes; ser(TREE) == TREE bytes; worktree == TREE",
        (ser(ob) == bb, ser(ot) == tb, wb == tb), (True, True, True))
    cmp(f"{f}: TREE ends with b'}}\\n' and has no \\u escapes", (tb.endswith(b"}\n"), b"\\u" not in tb), (True, True))
    cmp(f"{f}: node path sequence (key order, list lengths) BASE == TREE", shape(ob) == shape(ot), True)
    lb_, lt_ = leaves(ob), leaves(ot)
    for p in lb_:
        if p not in lt_ or lb_[p] != lt_[p] or type(lb_[p]) is not type(lt_[p]):
            diff_leaves.append((f, p))
            r = JSON_RULING.get(p, "UNLISTED")
            tchg = "" if type(lb_[p]) is type(lt_[p]) else f"  TYPE {type(lb_[p]).__name__} -> {type(lt_[p]).__name__}"
            print(f"    differs: {f} {p} -> {r}{tchg}")
            if r == "UNLISTED":
                FAILS.append(f"JSON leaf {f} {p} not in the ruling list")
cmp("number of differing JSON leaves", len(diff_leaves), 19)
frozen_n = sum(1 for f, p in diff_leaves if p[0] == "frozen")
cmp("frozen leaves changed (4 files x approval_record, review_gate, condition)", frozen_n, 12)
cmp("frozen leaves NOT changed: received_utc, received_jst, approved_by, approval_date_jst, freeze_record, tag",
    all(base_obj[f]["frozen"][k] == tree_obj[f]["frozen"][k] for f in JS
        for k in ["received_utc", "received_jst", "approved_by", "approval_date_jst", "freeze_record", "tag"]), True)
cmp("version / status unchanged in all four", all((base_obj[f]["version"], base_obj[f]["status"]) ==
                                                   (tree_obj[f]["version"], tree_obj[f]["status"]) for f in JS), True)

# ---------------------------------------------------------------- R1.3
print("\n== R1.3 REVISION_CHANGES.md")
cb, ct = show(BASE, E2 + CHANGES), show(TREE, E2 + CHANGES)
cmp("BASE file is a byte prefix of the TREE file (parts 1-3 unchanged)", ct.startswith(cb), True)
cmp("BASE file == 06447e6 file (the round-2 record)", cb == show(C06, E2 + CHANGES), True)
tail = ct[len(cb):].decode("utf-8")
print("  appended bytes:", len(ct) - len(cb), "; appended text starts with:", repr(tail[:80]))
cmp("appended text starts with the part-4 heading", tail.lstrip("\n").startswith("## 4. 停点 1 的裁决之后的补充修订(协议 10 处,JSON 19 处"), True)
cmp("part 4 is the last part (no further '## ' heading after it)", len(re.findall(r"^## ", tail, flags=re.M)), 1)
ents = re.split(r"^### (4\.\d+) ", tail, flags=re.M)
heads = {ents[i]: ents[i + 1] for i in range(1, len(ents), 2)}
print("  part-4 entries:", list(heads))
proto_ids = [k for k in heads if 1 <= int(k.split(".")[1]) <= 10]
json_ids = [k for k in heads if 11 <= int(k.split(".")[1]) <= 29]
cmp("entries 4.1..4.29 present, numbered without gaps (4.0 is the notes)",
    sorted(int(k.split(".")[1]) for k in heads), list(range(0, 30)))
applied = pb
for k in proto_ids:
    body = heads[k]
    blocks = re.findall(r"```text\n(.*?)\n```", body, flags=re.S)
    if len(blocks) != 2:
        cmp(f"{k}: two text blocks", len(blocks), 2)
        continue
    old, new = blocks
    cmp(f"{k}: original occurs exactly once in BASE protocol / replacement exactly once in TREE protocol",
        (pb.count(old), pt.count(new)), (1, 1), width=100)
    cmp(f"{k}: original occurs exactly once in the text being rewritten", applied.count(old), 1, width=100)
    applied = applied.replace(old, new, 1)
cmp("applying 4.1-4.10 to the BASE protocol gives the TREE protocol bytes", applied == pt, True)
json_paths = set()
applied_obj = copy.deepcopy(base_obj)
for k in json_ids:
    body = heads[k]
    m = re.match(r"`([A-Z_]+\.json)`: `([^`]+)`", body)
    ov = re.search(r"^原值:`(.*)`$", body, flags=re.M)
    nv = re.search(r"^新值:`(.*)`$", body, flags=re.M)
    if not (m and ov and nv):
        cmp(f"{k}: parsed (file, path, old, new)", False, True)
        continue
    f, dotted = m.group(1), m.group(2)
    p = resolve(base_obj[f], dotted)
    json_paths.add((f, p))
    cmp(f"{k}: {f} {dotted}: old == dumps(BASE leaf), new == dumps(TREE leaf)",
        (ov.group(1) == json.dumps(get(base_obj[f], p), ensure_ascii=False),
         nv.group(1) == json.dumps(get(tree_obj[f], p), ensure_ascii=False)), (True, True), width=100)
    setp(applied_obj[f], p, json.loads(nv.group(1)))
for f in JS:
    cmp(f"applying 4.11-4.29 to BASE {f} gives the TREE bytes", ser(applied_obj[f]) == show(TREE, E2 + f), True)
cmp("part-4 JSON paths == the differing leaves of R1.2", json_paths == set(diff_leaves), True)
cmp("part-4 counts (protocol entries, JSON entries) == heading (10, 19)", (len(proto_ids), len(json_ids)), (10, 19))
intro = heads.get("4.1", "")
m40 = re.search(r"### 4\.0 没有改动之处\(说明\)\n(.*?)\n### ", tail, flags=re.S)
print("  4.0 notes present:", bool(m40), "; bullets:", len(re.findall(r"^- ", m40.group(1), flags=re.M)) if m40 else 0)

# ---------------------------------------------------------------- R1.4
print("\n== R1.4 the Executor's stdout (comparison only)")
so = wt(E2 + "audit/e2_supplementary_revision_stdout.txt").decode("utf-8").splitlines()
p_lines = [l for l in so if l.startswith("protocol: ")]
j_lines = [l for l in so if l.startswith("json: ")]
cmp("Executor stdout: protocol items / json items", (len(p_lines), len(j_lines)), (10, 19))
ex_paths = set()
for l in j_lines:
    _, f, dotted = l.split(" ", 2)
    ex_paths.add((f, resolve(base_obj[f], dotted)))
cmp("Executor stdout JSON paths == my differing leaves", ex_paths == set(diff_leaves), True)
print("  Executor stdout last line:", so[-1])

print("\n== summary")
print("  FAILS:", FAILS)
print("  R1:", "consistent" if not FAILS else "NOT consistent")
