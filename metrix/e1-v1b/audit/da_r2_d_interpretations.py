# data-auditor round 2 (METRIX-E1-V1B draft, staged tree 2ceb37be), item D.
# Written by the data-auditor for this round. metrix/e1-v1/src/metrix_e1v1/interpretations.py is NOT imported or
# executed: its committed bytes are parsed with ast (string constants only). compute.py and evaluate.py are only
# searched as text for the two constants. No Executor check code is called or copied.
#
# Draft section 10 step 2 (V1-I34) and step 11 (V1-I35) are compared with the original text of V1-I34 and V1-I35:
# each condition / number / action of the interpretation is paired with the draft wording that must carry it;
# details of the interpretation that the draft does not restate are listed separately (the draft refers to the
# original text for them).
import ast
import re
import subprocess
import sys

REPO = "/home/user/OpenMythos"
IP = "metrix/e1-v1/src/metrix_e1v1/interpretations.py"


def blob(spec):
    return subprocess.run(["git", "-C", REPO, "cat-file", "blob", spec], capture_output=True, check=True).stdout.decode("utf-8")


src = blob("HEAD:" + IP)
src_wt = open(REPO + "/" + IP, encoding="utf-8").read()
tree = ast.parse(src)
entries = {}
for node in ast.walk(tree):
    if isinstance(node, ast.Dict):
        keys = [k.value if isinstance(k, ast.Constant) else None for k in node.keys]
        if "id" in keys:
            d = {}
            for k, v in zip(keys, node.values):
                if k is not None and isinstance(v, ast.Constant) and isinstance(v.value, str):
                    d[k] = v.value
                elif k is not None and isinstance(v, ast.Name):
                    d[k] = "<name %s>" % v.id
            entries[d.get("id")] = d
status_consts = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        status_consts[node.targets[0].id] = node.value.value

draft = blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")
ts = blob(":metrix/e1-v1b/TARGET_SPACE.json")
step2 = [l for l in draft.splitlines() if l.startswith("2. 预检(ST11)")]
step11 = [l for l in draft.splitlines() if l.startswith("11. TEST 评测的显存前置核对")]
problems = []

print("# data-auditor round 2, item D: draft section 10 steps 2 and 11 vs V1-I34 and V1-I35 (original text)")
print("%s: HEAD blob parsed with ast (working tree identical: %s); entries found: %d" % (IP, src == src_wt, len(entries)))
for k in ("V1-I34", "V1-I35"):
    e = entries.get(k)
    if e is None:
        print("   %s NOT FOUND" % k)
        problems.append(k + " not found")
        continue
    st = e.get("status", "")
    m = re.match(r"<name (\w+)>", st)
    print("\n== %s  status %s = %r; stage %s; protocol %r" % (k, st, status_consts.get(m.group(1)) if m else st, e.get("stage"), e.get("protocol")))
    print("   where: %s" % e.get("where"))
    print("   text: %s" % e.get("text"))
print("\n== draft step 2 (index blob), %d line(s):\n   %s" % (len(step2), step2[0] if step2 else None))
print("== draft step 11 (index blob), %d line(s):\n   %s" % (len(step11), step11[0] if step11 else None))
if len(step2) != 1 or len(step11) != 1:
    problems.append("draft step 2 or step 11 not found exactly once")


def pair(label, it_text, it_sub, d_text, d_sub, note=""):
    a = it_sub in it_text
    b = d_sub in d_text
    ok = a and b
    print("   %s %-46s | interpretation: %s %r | draft: %s %r%s"
          % ("OK  " if ok else "FAIL", label, "found" if a else "MISSING", it_sub, "found" if b else "MISSING", d_sub,
             ("  -- " + note) if note else ""))
    if not ok:
        problems.append("%s: %s" % (label, "interpretation" if not a else "draft"))


i34 = entries["V1-I34"]["text"]
i35 = entries["V1-I35"]["text"]
s2 = step2[0] if step2 else ""
s11 = step11[0] if step11 else ""

print("\n## V1-I34 vs draft section 10 step 2")
pair("step", entries["V1-I34"]["protocol"], "10 step 2", s2, "2. 预检(ST11)")
pair("when: after the first 20 steps of F, L, A", i34, "after the first 20 steps of each of F, L and A", s2, "F、L、A 各自第 20 步之后")
pair("what: one complete DEV evaluation in the loop", i34, "one complete DEV evaluation is run inside the training loop", s2, "在训练循环内按 s_t 的代码路径(第 6.3 节)做一次完整 DEV 评测")
pair("code path: that of a formal evaluation point", i34, "on exactly the code path of a formal dose point", s2, "按 s_t 的代码路径",
     "v1 dose point -> v1b s_t (the v1b formal in-training evaluation point, draft 6.3)")
pair("measured: peak memory recorded", i34, "torch.cuda.max_memory_allocated and torch.cuda.max_memory_reserved are recorded", s2, "并记录显存")
pair("condition: any of the three methods", i34, "If for any of the three methods", s2, "任一方法的")
pair("quantity: max_memory_reserved", i34, "the max_memory_reserved", s2, "`max_memory_reserved`")
pair("comparison: strictly greater", i34, "exceeds", s2, "> 0.80")
pair("bound: 0.80 x total device memory", i34, "0.80 x the device's total memory", s2, "> 0.80 × 总显存")
pair("action: stop before any training", i34, "before any training", s2, "在任何训练之前停止")
pair("status: BLOCKED", i34, "the status BLOCKED", s2, "BLOCKED")
pair("report: Owner", i34, "the Owner is reported to", s2, "报告 Owner")
pair("time of the three evaluations is in G", i34, "The time of the three evaluations counts on the GPU clock (it is in G)", s2, "这三次评测的时间计入 G")
pair("reference to the original text", s2, "V1-I34", s2, "原文见 `metrix/e1-v1/src/metrix_e1v1/interpretations.py`")
print("   details of V1-I34 not restated in step 2 (the draft says 'the same as V1-I34', original text referenced):")
for t in ["the larger of the two windows", "no stop code", "the preflight record is committed with the stop",
          "the last step's tensors and the gradients released, the device cache emptied",
          "On the CPU (smoke) nothing is measured and nothing stops", "the ST11 formula and its constants are unchanged"]:
    print("      in V1-I34: %-5s in step 2: %-5s :: %s" % (t in i34, t in s2, t))
# order inside step 2: check, then evaluation
o1 = s2.find("各做一次学习量检查并计时")
o2 = s2.find("检查之后,在训练循环内")
print("   order in step 2: learning-quantity check at %d, then in-loop DEV evaluation at %d -> %s" % (o1, o2, 0 <= o1 < o2))
if not (0 <= o1 < o2):
    problems.append("step 2 order")

print("\n## V1-I35 vs draft section 10 step 11")
pair("step", entries["V1-I35"]["protocol"], "10 step 11", s11, "11. TEST 评测的显存前置核对")
pair("when: before the TEST marker is written", i35, "before it writes the TEST", s11, "写 TEST 标记之前")
pair("where: on the CPU", i35, "on the CPU", s11, "在 CPU 上")
pair("what: largest batch token load per part", i35, "the largest batch as batch size x longest sequence token count", s11, "各部分的最大批 token 量")
pair("against: the same quantity on DEV", i35, "the same quantity of the corresponding DEV part", s11, "比较 TEST 与 DEV 各部分")
pair("condition: any TEST value", i35, "If any TEST value", s11, "任一 TEST 值")
pair("comparison: strictly greater", i35, "exceeds", s11, "TEST 值 >")
pair("bound: 1.5 x the DEV value", i35, "1.5 x the DEV value", s11, "> 1.5 × DEV 值")
pair("action: marker not written", i35, "the marker is not written", s11, "不写标记")
pair("status: BLOCKED", i35, "the status is BLOCKED", s11, "BLOCKED")
pair("report: Owner", i35, "the Owner is reported to", s11, "报告 Owner")
pair("reference to the original text", s11, "V1-I35", s11, "原文见 `metrix/e1-v1/src/metrix_e1v1/interpretations.py`")
print("   details of V1-I35 not restated in step 11 (the draft says 'the same as V1-I35', original text referenced):")
for t in ["(the GPU clock not open)", "for each TEST part QA, D1 and D2", "(exact)", "without a stop code",
          "TEST does not count as begun", "Only these counts are printed, no TEST content"]:
    print("      in V1-I35: %-5s in step 11: %-5s :: %s" % (t in i35, t in s11, t))
o1 = s11.find("> 1.5 × DEV 值")
o2 = s11.find("然后提交 TEST 标记")
print("   order in step 11: pre-check at %d, then the TEST marker at %d -> %s" % (o1, o2, 0 <= o1 < o2))
if not (0 <= o1 < o2):
    problems.append("step 11 order")

print("\n## the constants in the v1 code (text search only) and in TARGET_SPACE.json")
comp = blob("HEAD:metrix/e1-v1/src/metrix_e1v1/compute.py")
ev = blob("HEAD:metrix/e1-v1/src/metrix_e1v1/evaluate.py")
m1 = re.search(r"^PREFLIGHT_MEMORY_FRACTION = (.+)$", comp, re.M)
m2 = re.search(r"^TEST_LOAD_RATIO = (.+)$", ev, re.M)
print("   compute.py  PREFLIGHT_MEMORY_FRACTION = %s  (0.80 = 4/5: %s)" % (m1.group(1) if m1 else None, bool(m1 and m1.group(1).strip() == "Fraction(4, 5)")))
print("   evaluate.py TEST_LOAD_RATIO = %s  (1.5 = 3/2: %s)" % (m2.group(1) if m2 else None, bool(m2 and m2.group(1).strip() == "Fraction(3, 2)")))
if not (m1 and m1.group(1).strip() == "Fraction(4, 5)" and m2 and m2.group(1).strip() == "Fraction(3, 2)"):
    problems.append("v1 code constants")
for t in ["as interpretation V1-I34, one full DEV evaluation in the training loop with max_memory_reserved > 0.80 * total -> BLOCKED",
          "TEST memory pre-check before the TEST marker as interpretation V1-I35 (protocol section 10 step 11)",
          "peak memory of the in-training DEV evaluations and the 0.80 memory check (V1-I34)",
          "TEST memory pre-check values (V1-I35: largest batch token load per part, TEST and DEV)"]:
    ok = t in ts
    print("   TARGET_SPACE.json (index) contains: %s :: %s" % (ok, t))
    if not ok:
        problems.append("TARGET_SPACE text: " + t)
r_row = [l for l in draft.splitlines() if l.startswith("| 10 | 替换(")]
print("   R table row for section 10: %s" % (r_row[0] if r_row else None))

print("\nPROBLEMS: %d" % len(problems))
for p in problems:
    print("   " + p)
print("RESULT: %s" % ("OK" if not problems else "NOT OK"))
sys.exit(0 if not problems else 1)
