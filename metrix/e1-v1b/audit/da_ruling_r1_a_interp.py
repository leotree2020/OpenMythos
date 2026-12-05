"""data-auditor, implementation ruling patch, round 1, items A(3) and A(4): interpretations.py by ast (the module is
NOT imported; its source is read from the git objects of HEAD and TREE and parsed with the standard ast module).

A(3) V1_ENTRIES, V1B_APPLICABILITY and the whole module except the 21 status values of V1B_ENTRIES are identical in
     HEAD and TREE (ast.dump of the module with those 21 values replaced by one placeholder; also a byte-level line
     diff: only 21 lines differ and each differs only by `PENDING` -> the new literal); the 21 status values are the
     name PENDING in HEAD and the string literal 「ACCEPTED（Review Gate 2026-12-05）」 in TREE (byte for byte, U+FF08 /
     U+FF09); id, where, protocol, text, reason of every V1B entry identical.
A(4) The expected pending() of TREE, computed from the parsed module by the module's own rule as written in its source
     (ENTRIES = V1_ENTRIES (each dict(e, source=..., v1b=...)) + V1B_ENTRIES; pending = ids whose status (default
     PENDING) == PENDING): status names resolved to the module's string constants. Compared with the pending() output
     recorded in reports/impl_ruling/smoke.txt.
data-auditor; independent; standard library only; no TEST."""
import ast
import copy
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from da_ruling_r1_lib import (header, git_blob, rev_parse, sha, Tally, TREE, HEAD_COMMIT, E, REC, ACCEPTED_TEXT,  # noqa: E402
                              PENDING_TEXT)

header("da_ruling_r1_a_interp.py")
T = Tally()
REL = E + "src/metrix_e1v1b/interpretations.py"
src = {"HEAD": git_blob(HEAD_COMMIT, REL), "TREE": git_blob(TREE, REL)}
for k, b in src.items():
    print("  %s:%s  sha256 %s  %d bytes  %d lines" % (k, REL, sha(b), len(b), b.count(b"\n")))
mods = {k: ast.parse(b.decode("utf-8"), filename=k) for k, b in src.items()}


def top_assign(mod, name):
    found = [n for n in mod.body if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == name]
    assert len(found) == 1, (name, len(found))
    return found[0]


def str_consts(mod):
    """Module-level NAME = "string" assignments."""
    out = {}
    for n in mod.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) \
                and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            out[n.targets[0].id] = n.value.value
    return out


def dict_items(d):
    assert isinstance(d, ast.Dict)
    return [(ast.literal_eval(k), v) for k, v in zip(d.keys, d.values)]


def status_nodes(mod):
    tup = top_assign(mod, "V1B_ENTRIES").value
    assert isinstance(tup, ast.Tuple)
    out = []
    for d in tup.elts:
        items = dict_items(d)
        st = [v for k, v in items if k == "status"]
        out.append((d, items, st[0] if len(st) == 1 else None))
    return out


# ============================================================================================ A(3)
print()
print("== A(3): the 21 status values ==")
sn = {k: status_nodes(m) for k, m in mods.items()}
T.ok(len(sn["HEAD"]) == len(sn["TREE"]) == 21, "V1B_ENTRIES has 21 entries in HEAD (%d) and TREE (%d)" % (
    len(sn["HEAD"]), len(sn["TREE"])))
ids = [ast.literal_eval(dict(items)["id"]) for _, items, _ in sn["TREE"]]
T.ok(ids == ["V1B-I%d" % i for i in range(1, 22)], "ids in TREE: V1B-I1 .. V1B-I21 in order")
lines_tree = src["TREE"].decode("utf-8").split("\n")
want_bytes = ('"' + ACCEPTED_TEXT + '"').encode("utf-8")
print("  expected literal bytes: %s" % want_bytes.hex(" "))
for (dh, ih, sh), (dt, it, st) in zip(sn["HEAD"], sn["TREE"]):
    idh, idt = ast.literal_eval(dict(ih)["id"]), ast.literal_eval(dict(it)["id"])
    head_ok = isinstance(sh, ast.Name) and sh.id == "PENDING"
    seg = ast.get_source_segment(src["TREE"].decode("utf-8"), st) if st is not None else None
    tree_ok = (isinstance(st, ast.Constant) and type(st.value) is str and st.value == ACCEPTED_TEXT
               and seg is not None and seg.encode("utf-8") == want_bytes
               and "（" in st.value and "）" in st.value and "(" not in st.value and ")" not in st.value)
    fields_h = {k: ast.literal_eval(v) for k, v in ih if k != "status"}
    fields_t = {k: ast.literal_eval(v) for k, v in it if k != "status"}
    keys_h, keys_t = [k for k, _ in ih], [k for k, _ in it]
    same_fields = fields_h == fields_t and keys_h == keys_t and sorted(fields_t) == ["id", "protocol", "reason", "text", "where"]
    T.ok(idh == idt and head_ok and tree_ok and same_fields,
         "%-8s HEAD status %s; TREE status %s (source %s); keys %s; id/where/protocol/text/reason identical: %s" % (
             idt, "Name(PENDING)" if head_ok else ast.dump(sh), repr(st.value) if isinstance(st, ast.Constant) else ast.dump(st),
             seg, keys_t, same_fields))

print()
print("== A(3): the rest of the module (ast.dump with the 21 status values replaced by one placeholder) ==")
PLACEHOLDER = "<<STATUS OF A V1B ENTRY>>"


def masked_dump(mod):
    m = copy.deepcopy(mod)
    tup = top_assign(m, "V1B_ENTRIES").value
    for d in tup.elts:
        for i, k in enumerate(d.keys):
            if ast.literal_eval(k) == "status":
                d.values[i] = ast.Constant(PLACEHOLDER)
    return ast.dump(m, include_attributes=False)


dh, dt = masked_dump(mods["HEAD"]), masked_dump(mods["TREE"])
print("  masked ast.dump sha256: HEAD %s, TREE %s (%d chars)" % (sha(dh.encode()), sha(dt.encode()), len(dt)))
T.ok(dh == dt, "the module except the 21 status values is identical (docstring, constants, V1_ENTRIES, "
     "V1B_APPLICABILITY, V1B_ENTRIES' other fields, ENTRIES, pending, pending_problem, as_records)")
for name in ("V1_ENTRIES", "V1B_APPLICABILITY", "ENTRIES", "PENDING", "V1_SOURCE"):
    a = ast.dump(top_assign(mods["HEAD"], name).value)
    b = ast.dump(top_assign(mods["TREE"], name).value)
    T.ok(a == b, "%s: ast.dump identical in HEAD and TREE (sha256 %s)" % (name, sha(b.encode())[:16]))
names_h = [getattr(n, "name", None) or type(n).__name__ for n in mods["HEAD"].body]
names_t = [getattr(n, "name", None) or type(n).__name__ for n in mods["TREE"].body]
T.ok(names_h == names_t, "top-level statements in the same order (%d)" % len(names_t))
imports = [n for n in ast.walk(mods["TREE"]) if isinstance(n, (ast.Import, ast.ImportFrom))]
T.ok(not imports, "interpretations.py in TREE imports nothing (RUNBOOK 3.1 relies on this): %d import statements" % len(imports))

print()
print("== A(3): byte-level line diff HEAD -> TREE ==")
lh, lt = src["HEAD"].split(b"\n"), src["TREE"].split(b"\n")
T.ok(len(lh) == len(lt), "same number of lines (%d, %d)" % (len(lh), len(lt)))
changed = [(i + 1, a, b) for i, (a, b) in enumerate(zip(lh, lt)) if a != b]
print("  changed lines: %s" % [i for i, _, _ in changed])
bad = []
for i, a, b in changed:
    if a.count(b'"status": PENDING') != 1 or a.replace(b'"status": PENDING', b'"status": ' + want_bytes) != b:
        bad.append(i)
T.ok(len(changed) == 21 and not bad, "21 lines differ; each differs only by '\"status\": PENDING' -> '\"status\": %s' "
     "(lines not of that form: %s)" % (ACCEPTED_TEXT, bad))

# ============================================================================================ A(4)
print()
print("== A(4): expected pending() from the parsed module ==")
for k in ("HEAD", "TREE"):
    print("  %s pending():\n    %s" % (k, ast.get_source_segment(src[k].decode("utf-8"),
                                                              [n for n in mods[k].body if isinstance(n, ast.FunctionDef) and n.name == "pending"][0]).replace("\n", "\n    ")))
    print("  %s ENTRIES = %s" % (k, ast.get_source_segment(src[k].decode("utf-8"), top_assign(mods[k], "ENTRIES"))))
pend_src = ast.get_source_segment(src["TREE"].decode("utf-8"),
                                  [n for n in mods["TREE"].body if isinstance(n, ast.FunctionDef) and n.name == "pending"][0])
ent_src = ast.get_source_segment(src["TREE"].decode("utf-8"), top_assign(mods["TREE"], "ENTRIES"))
T.ok(pend_src == 'def pending():\n    return [e["id"] for e in ENTRIES if e.get("status", PENDING) == PENDING]',
     "pending(): ids of ENTRIES whose status (default PENDING) equals PENDING")
T.ok(ent_src == 'ENTRIES = tuple(dict(e, source=V1_SOURCE, v1b=V1B_APPLICABILITY[e["id"]]) for e in V1_ENTRIES) + V1B_ENTRIES',
     "ENTRIES = V1_ENTRIES (source and v1b added; status not overridden) + V1B_ENTRIES")


def expected_pending(k):
    consts = str_consts(mods[k])
    assert consts["PENDING"] == PENDING_TEXT
    out, statuses = [], {}
    for name in ("V1_ENTRIES", "V1B_ENTRIES"):
        for d in top_assign(mods[k], name).value.elts:
            items = dict(dict_items(d))
            eid = ast.literal_eval(items["id"])
            if "status" not in items:
                st = consts["PENDING"]
            elif isinstance(items["status"], ast.Name):
                st = consts[items["status"].id]
            else:
                st = ast.literal_eval(items["status"])
            statuses[eid] = st
            if st == consts["PENDING"]:
                out.append(eid)
    return out, statuses


exp = {}
for k in ("HEAD", "TREE"):
    p, st = expected_pending(k)
    exp[k] = p
    hist = {}
    for v in st.values():
        hist[v] = hist.get(v, 0) + 1
    print("  %s: %d entries; statuses %s" % (k, len(st), hist))
    print("  %s: expected pending() = %s" % (k, p))
    T.ok(len(set(st)) == len(st) == 56, "%s: 56 unique ids (35 V1 + 21 V1B)" % k)
T.ok(exp["HEAD"] == ["V1B-I%d" % i for i in range(1, 22)], "HEAD: pending() would be the 21 V1B ids (Review Gate: 21)")
T.ok(exp["TREE"] == [], "TREE: pending() is [] (expected value)")
problem = None if not exp["TREE"] else "interpretations not yet ruled by Review Gate: " + ", ".join(exp["TREE"])
print("  TREE: expected pending_problem() = %r" % problem)

smoke = git_blob(TREE, REC + "smoke.txt").decode("utf-8")
m1 = re.findall(r"^pending\(\): (.*)$", smoke, flags=re.M)
m2 = re.findall(r"^pending_problem\(\): (.*)$", smoke, flags=re.M)
print("  %ssmoke.txt: pending(): %s; pending_problem(): %s" % (REC, m1, m2))
T.ok(m1 == ["[]"] and m2 == ["None"], "smoke.txt pending() == [] and pending_problem() == None, equal to the expected values")
cmd = re.findall(r"^\$ env PYTHONPATH=metrix/e1-v1b/src \S+ -I -c .*interpretations\\ as\\ I.*$", smoke, flags=re.M)
print("  the recorded command (logrun.sh shell-quoting): %s" % cmd)
T.ok(len(cmd) == 1, "the pending() lines of smoke.txt come from one recorded command")
# Where it ran: logrun.sh records no working directory. The command before it prints HEAD:<path> tree ids with
# `git rev-parse HEAD:$p` (no -C): the value it printed for src tells which repository's HEAD that was.
blk = smoke.split(cmd[0])[0] if cmd else ""
prev = re.findall(r"^metrix/e1-v1b/src ([0-9a-f]{40})$", blk, flags=re.M)
src_tree, src_head = rev_parse(TREE + ":" + E + "src"), rev_parse(HEAD_COMMIT + ":" + E + "src")
print("  src tree ids printed before the command: %s; TREE:src %s; HEAD(f05fe70):src %s" % (prev, src_tree, src_head))
T.ok(prev and prev[-1] == src_tree != src_head,
     "the last `git rev-parse HEAD:metrix/e1-v1b/src` before the pending() command printed TREE's src tree, not f05fe70's: "
     "that shell was in the smoke clone (HEAD a33b70f), so the pending() command ran on the clone's src == TREE's src")
wt = open("/home/user/OpenMythos/" + REL, "rb").read()
T.ok(sha(wt) == sha(src["TREE"]), "the working-tree interpretations.py of this repository is TREE's too (sha256 %s): either "
     "directory gives TREE's module" % sha(wt))
T.summary()
