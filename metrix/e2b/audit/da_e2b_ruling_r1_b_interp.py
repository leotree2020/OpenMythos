"""data-auditor, E2B implementation-ruling patch, round 1, item R2: interpretations.py at work commit 1 (45b50f6) and
in the staged tree (604bb9a), read as text with ast and evaluated by the auditor's own evaluator (lib; nothing
imported from the Executor's code).

Checks: interpretations_v1b.py blob unchanged; V1/V1B entries, E2_APPLICABILITY, _E2B_OVERRIDES, E2B_APPLICABILITY,
the 13 E2 entries unchanged; E2B-I1..I6: protocol, text, reason, where identical, only status (PENDING -> ACCEPTED)
and the new ruling differ; ruling time 2026-12-08 JST, by Review Gate, source the Owner message file (present at
HEAD); E2B-I2's ruling carries the IM-4 note with the reason of part A item 2; the PENDING list (the auditor's own
reading) empty in the staged tree; every other module change is descriptive text (docstring, comments) or the
constants and function the ruling record needs; no assertion added (IM-4).
"""
import ast
import difflib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T, B = L.REVIEWED_TREE, L.BASE
print("# R2 -- interpretations.py at 45b50f6 vs the staged tree %s. Host vm (CPU only)." % T)
print()
L.sh(["git", "write-tree"])
L.sh(["git", "rev-parse", "%s:%s" % (B, L.INTERP_V1B), "%s:%s" % (T, L.INTERP_V1B)])
V.add("interpretations_v1b.py: blob at 45b50f6 = blob in the staged tree",
      L.blob_id(B, L.INTERP_V1B) == L.blob_id(T, L.INTERP_V1B), L.blob_id(T, L.INTERP_V1B))
L.sh(["git", "rev-parse", "%s:%s" % (B, L.INTERP), "%s:%s" % (T, L.INTERP)])
L.sh(["git", "diff", "--stat", B, T, "--", L.INTERP])

v1b_o, old = L.load_interpretations(B)
v1b_n, new = L.load_interpretations(T)
print("top-level expression statements not evaluated (validation calls):", old.skipped, "/", new.skipped)

print()
print("## 1. entries and tables that must not change")
for name in ("V1_ENTRIES", "V1B_ENTRIES", "V1B_APPLICABILITY", "PENDING", "V1_SOURCE"):
    a, b = v1b_o.vars[name], v1b_n.vars[name]
    V.add("v1b module %s unchanged (%s)" % (name, len(a) if not isinstance(a, str) else "str"), a == b)
for name in ("PENDING", "ACCEPTED_E2", "E2_RULING_SOURCE", "APPLIES", "NOT_APPLICABLE", "V1_SOURCE", "V1B_SOURCE",
             "E2_SOURCE", "E2_APPLICABILITY", "_E2B_OVERRIDES", "E2B_APPLICABILITY", "E2_ENTRIES"):
    a, b = old.vars[name], new.vars[name]
    size = len(a) if isinstance(a, (dict, tuple, list)) else "str"
    V.add("%s unchanged (%s)" % (name, size), a == b)
V.add("E2_ENTRIES: 13 entries E2-I1..E2-I13", [e["id"] for e in new.vars["E2_ENTRIES"]] ==
      ["E2-I%d" % i for i in range(1, 14)])
V.add("E2_APPLICABILITY / E2B_APPLICABILITY sizes", True, "%d / %d keys; _E2B_OVERRIDES %d keys" % (
    len(new.vars["E2_APPLICABILITY"]), len(new.vars["E2B_APPLICABILITY"]), len(new.vars["_E2B_OVERRIDES"])))
# E2B_APPLICABILITY recomputed by the auditor from its two parts
V.add("E2B_APPLICABILITY = E2_APPLICABILITY updated by _E2B_OVERRIDES (auditor's recomputation)",
      new.vars["E2B_APPLICABILITY"] == {**new.vars["E2_APPLICABILITY"], **new.vars["_E2B_OVERRIDES"]})

print()
print("## 2. E2B-I1..I6 field by field")
oe = {e["id"]: e for e in old.vars["E2B_ENTRIES"]}
ne = {e["id"]: e for e in new.vars["E2B_ENTRIES"]}
ids = ["E2B-I%d" % i for i in range(1, 7)]
V.add("E2B_ENTRIES ids at 45b50f6 and staged are E2B-I1..I6 in order",
      [e["id"] for e in old.vars["E2B_ENTRIES"]] == ids == [e["id"] for e in new.vars["E2B_ENTRIES"]])
PEND = v1b_n.vars["PENDING"]
ACC = new.vars.get("ACCEPTED_E2B")
SRC = L.RULING_MSG
print("PENDING marker:", repr(PEND), "| staged ACCEPTED_E2B:", repr(ACC), "| E2's ACCEPTED_E2:", repr(new.vars["ACCEPTED_E2"]))
for i in ids:
    a, b = oe[i], ne[i]
    print("-- %s  keys old %s -> new %s" % (i, list(a), list(b)))
    same = [k for k in ("id", "protocol", "text", "reason", "where") if a.get(k) == b.get(k) and k in a]
    V.add("%s: protocol, text, reason, where (and id) identical" % i, same == ["id", "protocol", "text", "reason", "where"],
          ",".join(same))
    V.add("%s: keys differ only by the added 'ruling'" % i, set(b) - set(a) == {"ruling"} and not set(a) - set(b))
    V.add("%s: status %r -> %r (PENDING -> ACCEPTED)" % (i, a["status"], b["status"]),
          a["status"] == PEND and b["status"] == ACC and b["status"].startswith("ACCEPTED"))
    r = b["ruling"]
    print("   ruling:", r)
    V.add("%s: ruling time '2026-12-08 JST'" % i, r.get("time") == "2026-12-08 JST")
    V.add("%s: ruling by Review Gate" % i, isinstance(r.get("by"), str) and r["by"].startswith("Review Gate"), r.get("by"))
    V.add("%s: ruling source = %s" % (i, SRC), r.get("source") == SRC)
    V.add("%s: ruling item 'part A item 1'" % i, r.get("item") == "part A item 1", r.get("item"))
    want_keys = {"time", "by", "source", "item"} | ({"note"} if i == "E2B-I2" else set())
    V.add("%s: ruling keys %s" % (i, sorted(want_keys)), set(r) == want_keys, repr(sorted(r)))

print()
print("## 3. the source file of the ruling and E2B-I2's IM-4 note")
L.sh(["git", "cat-file", "-t", "HEAD:" + SRC])
V.add("the ruling source file exists at HEAD and has the same blob in the staged tree",
      L.blob_id("HEAD", SRC) is not None and L.blob_id("HEAD", SRC) == L.blob_id(T, SRC), L.blob_id("HEAD", SRC))
msg = L.blob_bytes("HEAD", SRC).decode("utf-8")
a_part = msg[msg.index("A. 裁决"):msg.index("B. 测试")]
print("Owner message, part A (verbatim from the file):")
print(a_part.rstrip())
V.add("part A says: time 2026-12-08 JST, Review Gate, source = this message's file",
      "裁决时间 2026-12-08 JST" in a_part and "裁决者 Review Gate" in a_part and "出处为本消息的入库文件" in a_part)
V.add("part A item 1: E2B-I1..I6 all ACCEPTED, text unchanged",
      "E2B-I1、I2、I3、I4、I5、I6：全部 ACCEPTED，文字不改" in a_part)
note = ne["E2B-I2"]["ruling"].get("note", "")
print("E2B-I2 ruling note:", note)
pairs = [("IM-4 named", "IM-4" in note, "IM-4" in a_part),
         ("the assertion t_coarse <= 6 x t_fine", "t_coarse <= 6 x t_fine" in note, "t_coarse ≤ 6 × t_fine" in a_part),
         ("not added", "no assertion" in note and "is added" in note, "不加" in a_part),
         ("code unchanged", "code is unchanged" in note, "不改代码" in a_part),
         ("coarse check = two groups of 240", "two groups of 240 questions each" in note, "两组各 240 问句" in a_part),
         ("per-step check = one group of 240", "one group of 240" in note, "一组 240 问句" in a_part),
         ("SB2 ratio about 1.97", "about 1.97" in note and "SB2" in note, "SB2 实测比值约 1.97" in a_part),
         ("a ratio above 6 only from a fault", "above 6 can only come from a fault" in note, "比值超过 6 只可能来自故障" in a_part),
         ("ST11 estimate uses each check's measured value", "ST11 estimate uses the measured value of each of the two checks"
          in note, "ST11 估算用两种检查各自的实测值" in a_part),
         ("recorded in E2B-I2's ruling", True, "把这句理由记入 E2B-I2 的裁决说明" in a_part)]
for label, in_note, in_msg in pairs:
    V.add("IM-4 note element '%s' present in E2B-I2's ruling note and in part A item 2" % label, in_note and in_msg)
others_with_note = [i for i in ids if i != "E2B-I2" and "note" in ne[i]["ruling"]]
V.add("no other E2B entry carries a note", not others_with_note, repr(others_with_note))

print()
print("## 4. PENDING entries (auditor's own reading: status missing or equal to the PENDING marker)")
po = L.my_pending(old, v1b_o)
pn = L.my_pending(new, v1b_n)
print("45b50f6 PENDING:", po)
print("staged  PENDING:", pn)
print("number of entries: 45b50f6 %d, staged %d" % (len(old.vars["ENTRIES"]), len(new.vars["ENTRIES"])))
V.add("45b50f6: PENDING = E2B-I1..I6", po == ids)
V.add("staged tree: PENDING list empty", pn == [])
V.add("entries count unchanged (35 V1 + 21 V1B + 13 E2 + 6 E2B = 75)", len(old.vars["ENTRIES"]) == len(new.vars["ENTRIES"])
      == 75)
# ENTRIES identical apart from the six E2B entries
diff_ids = [x["id"] for x, y in zip(old.vars["ENTRIES"], new.vars["ENTRIES"]) if x != y]
V.add("ENTRIES differ only in E2B-I1..I6", diff_ids == ids, repr(diff_ids))
# the module functions that read ENTRIES are unchanged (so pending()/pending_problem()/as_records read the same way)

print()
print("## 5. the rest of the module: top-level statements, docstring, comments")
ot, nt = ast.parse(old.src), ast.parse(new.src)


def keyed(tree):
    out = []
    for n in tree.body:
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str):
            out.append(("docstring", n))
        elif isinstance(n, ast.Assign):
            out.append(("assign " + ",".join(t.id for t in n.targets), n))
        elif isinstance(n, ast.FunctionDef):
            out.append(("def " + n.name, n))
        else:
            out.append((type(n).__name__ + " " + ast.unparse(n)[:60], n))
    return out


ok_, nk_ = keyed(ot), keyed(nt)
print("staged top-level order:", [k for k, _ in nk_])
od = dict(ok_)
nd = dict(nk_)
added = [k for k, _ in nk_ if k not in od]
removed = [k for k, _ in ok_ if k not in nd]
changed = [k for k, _ in nk_ if k in od and ast.dump(od[k]) != ast.dump(nd[k])]
print("added:", added)
print("removed:", removed)
print("changed:", changed)
V.add("no top-level statement removed", not removed)
V.add("added top-level statements are exactly ACCEPTED_E2B, E2B_RULING_SOURCE, E2B_I2_IM4_NOTE and def _ruling_e2b",
      sorted(added) == sorted(["assign ACCEPTED_E2B", "assign E2B_RULING_SOURCE", "assign E2B_I2_IM4_NOTE",
                               "def _ruling_e2b"]))
V.add("changed top-level statements are exactly the module docstring and E2B_ENTRIES",
      sorted(changed) == ["assign E2B_ENTRIES", "docstring"])
old_order = [k for k, _ in ok_]
new_order_wo = [k for k, _ in nk_ if k not in added]
new_keys = [k for k, _ in nk_]
pos_added = [new_keys.index(x) for x in added]
V.add("the old statements keep their order; the new ones sit between E2B_APPLICABILITY and E2B_ENTRIES",
      old_order == new_order_wo and new_keys.index("assign E2B_APPLICABILITY") < min(pos_added)
      and max(pos_added) < new_keys.index("assign E2B_ENTRIES"))
print("the added statements (source):")
for k, n in nk_:
    if k in added:
        print(ast.get_source_segment(new.src, n))
# what the new function does: return a dict with time/by/source/item and the optional note; no assertion, no raise
fn = nd["def _ruling_e2b"]
asserts = [n for n in ast.walk(fn) if isinstance(n, (ast.Assert, ast.Raise))]
V.add("_ruling_e2b contains no assert / raise", not asserts)
V.add("_ruling_e2b(item) gives {time, by, source, item} with time '2026-12-08 JST' (auditor's evaluation)",
      new.call(fn, ["9"], {}) == {"time": "2026-12-08 JST", "by": "Review Gate (approved by the Owner)",
                                   "source": SRC, "item": "part A item 9"})
na = sum(isinstance(n, ast.Assert) for n in ast.walk(nt))
oa = sum(isinstance(n, ast.Assert) for n in ast.walk(ot))
nr = sum(isinstance(n, ast.Raise) for n in ast.walk(nt))
orr = sum(isinstance(n, ast.Raise) for n in ast.walk(ot))
V.add("whole module: number of assert (%d -> %d) and raise (%d -> %d) unchanged (IM-4: no assertion added)"
      % (oa, na, orr, nr), oa == na and orr == nr)
for fname in ("_ruling", "_check", "applies", "pending", "pending_problem", "as_records"):
    V.add("function %s unchanged (AST incl. docstring)" % fname,
          ast.dump(od["def " + fname]) == ast.dump(nd["def " + fname]))
# E2B_ENTRIES at AST level: per dict, every key/value node identical except status and the inserted ruling
oen, nen = od["assign E2B_ENTRIES"].value, nd["assign E2B_ENTRIES"].value
for i, (a, b) in enumerate(zip(oen.elts, nen.elts)):
    ak = {ast.literal_eval(k): ast.dump(v) for k, v in zip(a.keys, a.values)}
    bk = {ast.literal_eval(k): ast.dump(v) for k, v in zip(b.keys, b.values)}
    diffk = sorted(k for k in set(ak) | set(bk) if ak.get(k) != bk.get(k))
    V.add("E2B_ENTRIES[%d] AST: only 'status' and 'ruling' nodes differ" % i, diffk == ["ruling", "status"], repr(diffk))
print()
print("module docstring diff (45b50f6 -> staged):")
for line in difflib.unified_diff(old.docstring.splitlines(), new.docstring.splitlines(), lineterm="", n=0):
    print("   " + line)
dl = [x for x in difflib.ndiff(old.docstring.splitlines(), new.docstring.splitlines()) if x[:2] in ("- ", "+ ")]
V.add("module docstring: lines only added (none removed or changed)", all(x.startswith("+ ") for x in dl), "%d lines" % len(dl))
oc, nc = L.comments(old.src), L.comments(new.src)
added_c = [c for c in nc if c not in oc]
removed_c = [c for c in oc if c not in nc]
print("comments added:")
for c in added_c:
    print("   " + c)
print("comments removed:", removed_c)
V.add("comments: only added, none removed (the three comment lines on the ruling record)",
      not removed_c and len(nc) == len(oc) + len(added_c))

print()
ok = V.summary("R2")
