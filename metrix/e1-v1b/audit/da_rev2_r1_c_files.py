#!/usr/bin/env python3
"""data-auditor, E1-V1B revision 2, round 1, part C (the five frozen files).

(1) Read the protocol and the four JSON files from the audited tree 93958045 with git cat-file; sha256 of the bytes;
    compare with the working tree / index and with the Executor's stated values.
(2) The three copied JSON files (DATA_MANIFEST, SPLIT_MANIFEST, DAMAGE_MANIFEST) are byte-identical to the v1 freeze
    commit 9a19e70e (metrix/e1-v1/<same name>) and to c7ef183; their sha256 equal the values in protocol section 0.
(3) TARGET_SPACE.json parses (strict, no duplicate keys); version, status, frozen, gpu, pending, owner_decisions agree
    with the protocol file header and sections 0, 12, 13, 15 (and follow the v1 freeze pattern of DOSE_SPACE.json).
(4) Every changed leaf path of TARGET_SPACE.json between c7ef183 and the tree maps to items 1-5 of part 1 of the order.

Written by the data-auditor; no Executor code is imported, called or copied. Standard library only.
"""
import datetime
import hashlib
import json
import platform
import re
import socket
import subprocess

ROOT = "/home/user/OpenMythos"
TREE = "939580450907214d3410f4102ea0b4aedae53ab2"
BASE = "c7ef183d459115f63b9abfd068cd7cb4e3d5ef33"
V1 = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
PROBLEMS, NOTES = [], []
D = "metrix/e1-v1b/"
FILES = ["METRIX_E1V1B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json"]
COPIED = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]


def git(*args):
    return subprocess.run(["git", "-C", ROOT] + list(args), check=True, capture_output=True).stdout


def blob(rev, path):
    return git("cat-file", "-p", "%s:%s" % (rev, path))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(label, ok, detail=""):
    print("  %-110s %s%s" % (label, "OK" if ok else "MISMATCH", ("  " + detail) if detail else ""))
    if not ok:
        PROBLEMS.append(label)


print("# data-auditor da_rev2_r1_c_files.py; host %s; %s; Python %s" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version()))
print("# environment: Claude Code cloud container (CPU only, no GPU); audited tree %s; base %s; v1 freeze %s" % (TREE, BASE, V1))
print("$ git cat-file -t %s  ->  %s" % (TREE, git("cat-file", "-t", TREE).decode().strip()))
print("$ git diff --cached --name-only %s  ->  %r (index equals the audited tree when empty)" % (TREE, git("diff", "--cached", "--name-only", TREE).decode().strip()))
print()

# =============================================================================================
print("=== C1. sha256 of the five files in the audited tree ===")
T = {f: blob(TREE, D + f) for f in FILES}
for f in FILES:
    w = open(ROOT + "/" + D + f, "rb").read()
    print("  %s  %-26s bytes %6d  blob %s  working tree equal %s" % (sha(T[f]), f, len(T[f]), git("rev-parse", "%s:%s%s" % (TREE, D, f)).decode().strip(), w == T[f]))
    if w != T[f]:
        PROBLEMS.append("working tree differs: " + f)
ex = blob(TREE, D + "reports/revision2/make_rev2_changes_stdout.txt").decode()
m_p = re.search(r"METRIX_E1V1B_PROTOCOL\.md: .*?working tree: True \(sha256 ([0-9a-f]{64})\)", ex)
m_t = re.search(r"TARGET_SPACE\.json: .*?working tree: True \(sha256 ([0-9a-f]{64})\)", ex)
check("Executor make_rev2_changes_stdout: protocol sha256 equals the tree", m_p.group(1) == sha(T["METRIX_E1V1B_PROTOCOL.md"]), m_p.group(1))
check("Executor make_rev2_changes_stdout: TARGET_SPACE sha256 equals the tree", m_t.group(1) == sha(T["TARGET_SPACE.json"]), m_t.group(1))
mb_p = re.search(r"METRIX_E1V1B_PROTOCOL\.md: \d+ edits; base sha256 ([0-9a-f]{64})", ex)
mb_t = re.search(r"TARGET_SPACE\.json: \d+ edits; base sha256 ([0-9a-f]{64})", ex)
check("Executor stated base (c7ef183) sha256 of the protocol / TARGET_SPACE", (mb_p.group(1), mb_t.group(1)) ==
      (sha(blob(BASE, D + "METRIX_E1V1B_PROTOCOL.md")), sha(blob(BASE, D + "TARGET_SPACE.json"))))
print()

# =============================================================================================
print("=== C2. the three copied JSON files ===")
proto = T["METRIX_E1V1B_PROTOCOL.md"].decode("utf-8")
for f in COPIED:
    v1 = blob(V1, "metrix/e1-v1/" + f)
    b = blob(BASE, D + f)
    in_proto = "| `%s` | `%s` |" % (f, sha(v1)) in proto
    ex_line = re.search(r"([0-9a-f]{64})  %s  v1 ([0-9a-f]{64})  equal: (\w+)" % re.escape(f), ex)
    print("  %-21s tree %s  v1-freeze %s  byte-identical %s  c7ef183 identical %s  sha256 in protocol section 0 %s  Executor line %s"
          % (f, sha(T[f]), sha(v1), T[f] == v1, T[f] == b, in_proto, ex_line.groups() if ex_line else None))
    if not (T[f] == v1 and T[f] == b and in_proto and ex_line and ex_line.group(1) == sha(T[f]) == ex_line.group(2)):
        PROBLEMS.append("C2 " + f)
print()

# =============================================================================================
print("=== C3. TARGET_SPACE.json: parse and status fields ===")


def no_dupes(pairs):
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError("duplicate keys %s" % [k for k in keys if keys.count(k) > 1])
    return dict(pairs)


ts_text = T["TARGET_SPACE.json"].decode("utf-8")
ts = json.loads(ts_text, object_pairs_hook=no_dupes)
tsb = json.loads(blob(BASE, D + "TARGET_SPACE.json").decode("utf-8"), object_pairs_hook=no_dupes)
print("  parses (strict, duplicate keys rejected): True; top-level keys %d; trailing newline %s" % (len(ts), ts_text.endswith("\n")))
lines = proto.split("\n")
hdr = {l.split("|")[1].strip(): l for l in lines[:20] if l.startswith("| ") and l.count("|") >= 3}
title = lines[0]
check("protocol title without '(草案)'", title == "# METRIX · E1-V1B · PROTOCOL v1b", title)
st_row = hdr["状态"]
check("protocol header status PROTOCOL_FROZEN", "| 状态 | **PROTOCOL_FROZEN**(Owner 批准,2026-12-05 JST;收到批准的时间 2026-12-04 15:26:53 UTC(2026-12-05 00:26:53 JST);原文 `tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md`。" in st_row)
check("TARGET_SPACE protocol / version / status", (ts["protocol"], ts["version"], ts["status"]) == ("METRIX-E1-V1B", "v1b", "PROTOCOL_FROZEN"), str((ts["protocol"], ts["version"], ts["status"])))
fz = ts["frozen"]
print("  frozen = %s" % json.dumps(fz, ensure_ascii=False))
order = blob(TREE, D + "tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md").decode("utf-8")
check("frozen.approved_by Owner; approval_date_jst 2026-12-05 = order ('Owner 于 2026-12-05 批准并冻结')",
      fz["approved_by"] == "Owner" and fz["approval_date_jst"] == "2026-12-05" and "Owner 于 2026-12-05 批准并冻结 E1-V1B 协议" in order)
check("frozen.received_utc = order record receipt time = protocol header",
      fz["received_utc"] == "2026-12-04T15:26:53Z" and "| 收到时间(UTC) | 2026-12-04 15:26:53 UTC |" in order and "2026-12-04 15:26:53 UTC" in st_row)
check("frozen.approval_record exists in the tree", fz["approval_record"].startswith(D + "tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md")
      and len(blob(TREE, D + "tasks/E1V1B_REVISION_2_AND_FREEZE_OWNER_MESSAGE.md")) > 0)
check("frozen.condition = protocol header condition (no BLOCKER, no unfixed substantive MAJOR)",
      "no BLOCKER and no unfixed substantive MAJOR" in fz["condition"] and "条件:修订 2 完成,且其审查没有 BLOCKER、没有未修的实质性 MAJOR" in st_row)
check("frozen.freeze_record / tag = protocol header and section 0 ('PROTOCOL_FROZEN' file; tag metrix-e1-v1b-frozen by the Owner)",
      fz["freeze_record"].startswith(D + "PROTOCOL_FROZEN") and fz["tag"].startswith("metrix-e1-v1b-frozen") and
      "标签 `metrix-e1-v1b-frozen` 指向冻结提交,由 Owner 推送" in st_row and
      "| 冻结标签名 | `metrix-e1-v1b-frozen`,指向冻结提交(由 Owner 推送;Executor 不推送标签)" in proto)
v1ds = json.loads(blob(V1, "metrix/e1-v1/DOSE_SPACE.json").decode("utf-8"))
print("  v1 freeze pattern (DOSE_SPACE.json at %s): version %r, status %r, frozen keys %s" % (V1[:8], v1ds["version"], v1ds["status"], sorted(v1ds["frozen"])))
print("  v1b TARGET_SPACE.json:                       version %r, status %r, frozen keys %s" % (ts["version"], ts["status"], sorted(fz)))
check("same pattern as v1 (status PROTOCOL_FROZEN; frozen record with approver, record, review, condition, freeze_record)",
      ts["status"] == v1ds["status"] and {"approved_by", "approval_record", "condition", "freeze_record"} <= set(fz) and
      {"approved_by", "approval_record", "condition", "freeze_record"} <= set(v1ds["frozen"]))
NOTES.append("frozen has approval_date_jst + received_utc instead of v1's approval_utc: the order gives the approval date "
             "(2026-12-05) but no approval time; the receipt time is the recorded time (order record table). Not a mismatch.")
pend_row = hdr["待决字段"]
check("header '待决字段' none; TARGET_SPACE pending []", pend_row.startswith("| 待决字段 | 无。") and ts["pending"] == [])
g = ts["gpu"]
s15 = proto.split("## 15. ")[1].split("\n## 16.")[0]
check("gpu.gpu_hours_limit 12 = section 12 'H = 12 小时' = section 15 row 1 = ST7",
      g["gpu_hours_limit"] == 12 and "**GPU 累计时间上限 H = 12 小时**" in proto and "| **H = 12 小时**:ST7 = 12 小时;ST11 界限 = 0.875 × 12 = 10.5 小时" in s15
      and "替换为:「- ST7:上限为 H = 12 小时" in proto)
check("gpu.st11_bound '0.875 * H = 0.875 * 12 = 10.5 hours' = ST11 replacement", g["st11_bound"] == "0.875 * H = 0.875 * 12 = 10.5 hours" and "ST11:界限为 0.875 × H = 0.875 × 12 = 10.5 小时" in proto)
check("gpu.t_chk_planning_value_seconds 25.0 = section 15 row 2 '**25 秒**'", g["t_chk_planning_value_seconds"] == 25.0 and "| **25 秒**;正式运行以预检实测值代入 ST11" in s15)
od = ts["owner_decisions"]
check("owner_decisions = the two former pending fields, decided (values 12 h and 25 s)",
      [d["field"] for d in od] == [p["field"].replace("_suggested_seconds", "_seconds") for p in tsb["pending"]] and [d["value"] for d in od] == [12, 25.0],
      str([(d["field"], d["value"]) for d in od]) + " vs former pending " + str([p["field"] for p in tsb["pending"]]))
check("section 0 last item names owner_decisions and empty pending", "报告清单与原待决字段的已定值(`owner_decisions`;`pending` 为空)" in proto)
check("the three copied JSON keep v1's own status/version (section 0 says they are v1 records)",
      all(json.loads(T[f])["status"] == "PROTOCOL_FROZEN" and json.loads(T[f])["version"] == "v1" for f in COPIED) and
      "三个 JSON 的 `protocol`、`version`、`status`、`frozen`、`origin`" in proto)
print()

# =============================================================================================
print("=== C4. changed leaf paths of TARGET_SPACE.json, c7ef183 -> tree, mapped to items 1-5 of part 1 of the order ===")


def leaves(x, p=""):
    if isinstance(x, dict):
        if not x:
            yield p + "{}", {}
        for k, v in x.items():
            yield from leaves(v, "%s.%s" % (p, k) if p else k)
    elif isinstance(x, list):
        if not x:
            yield p + "[]", []
        for i, v in enumerate(x):
            yield from leaves(v, "%s[%d]" % (p, i))
    else:
        yield p, x


A, B = dict(leaves(tsb)), dict(leaves(ts))
changed = sorted(set(A) | set(B), key=lambda k: (k.split(".")[0], k))
diff = [(k, A.get(k, "<absent>"), B.get(k, "<absent>")) for k in changed if A.get(k, "<absent>") != B.get(k, "<absent>")]
RULES = [   # (regex on the leaf path, item, why) - written from the order, part 1
    (r"^(version|status)$", "5", "status fields for the frozen state (item 5)"),
    (r"^frozen(\.|\{\}|$)", "5", "status fields for the frozen state (item 5; v1 pattern)"),
    (r"^iso\.method_rule$", "1", "item 1, sync: carries the 0.70 rule"),
    (r"^segments\.method_early_end$", "1", "item 1 names TARGET_SPACE method_early_end"),
    (r"^gpu\.(gpu_hours_limit|gpu_hours_limit_status|gpu_hours_limit_reason|gpu_hours_limit_rule|gpu_hours_limit_alternative|st7|st11_bound|st11_t_chk_at_bound|t_chk_planning_value_seconds|t_chk_planning_value_suggested_seconds|t_chk_status)$",
     "2", "item 2: 'TARGET_SPACE.json 的 gpu、pending 同步'"),
    (r"^pending(\[\d+\]|\[\])", "2", "item 2: pending synchronised (now empty)"),
    (r"^owner_decisions\[\d+\]\.", "2", "item 2: the decided former pending fields"),
    (r"^segments\.order\[0\]\.content$", "4d", "item 4d, sync: segment T before / not part of the formal run"),
    (r"^segments\.formal_run$", "4d", "item 4d, sync: segments 1-7 are the formal run"),
    (r"^segments\.ST21$", "4c", "item 4c, sync: ST21 -> A, L seeds NOT_RUN (L EXCLUDED stays)"),
]
unmapped = []
per_item = {}
for k, a, b in diff:
    hit = [(it, why) for rx, it, why in RULES if re.search(rx, k)]
    kind = "added" if a == "<absent>" else "removed" if b == "<absent>" else "changed"
    it = hit[0][0] if hit else "UNMAPPED"
    per_item[it] = per_item.get(it, 0) + 1
    sa = json.dumps(a, ensure_ascii=False)
    sb = json.dumps(b, ensure_ascii=False)
    print("  %-48s %-7s item %-8s %s -> %s" % (k, kind, it, sa[:70] + ("..." if len(sa) > 70 else ""), sb[:70] + ("..." if len(sb) > 70 else "")))
    if not hit:
        unmapped.append(k)
print("  changed leaf paths: %d; per item: %s; unmapped: %s" % (len(diff), dict(sorted(per_item.items())), unmapped))
if unmapped:
    PROBLEMS.append("C4 unmapped TARGET_SPACE changes: %s" % unmapped)
# item-3 sanity: the segment seed orders are untouched
check("segments.order for segments 4-6 unchanged (item 3: confirmed, no text change)",
      [o for o in ts["segments"]["order"] if o["segment"] in "456"] == [o for o in tsb["segments"]["order"] if o["segment"] in "456"])
# cross-check with the Executor's edit list (REVISION_2_CHANGES.md edits 24-33 are the TARGET_SPACE edits)
rc = blob(TREE, D + "reports/REVISION_2_CHANGES.md").decode("utf-8")
ts_edits = re.findall(r"### 编辑 (\d+) · `TARGET_SPACE\.json` · ([^·]+) · 修订 2 第 ([^ ]+) 项", rc)
print("  Executor's TARGET_SPACE edits (REVISION_2_CHANGES.md): %s" % [(n, w.strip(), i) for n, w, i in ts_edits])
check("Executor edit list covers the same items as the leaf diff (1, 2, 4c, 4d, 5)",
      sorted({i for _, _, i in ts_edits}) == sorted({it for it in per_item}), str(sorted({i for _, _, i in ts_edits})))
print()

print("notes:")
for n in NOTES:
    print("  - " + n)
print("problems: %d %s" % (len(PROBLEMS), PROBLEMS))
print("RESULT: %s" % ("PASS" if not PROBLEMS else "MISMATCH"))
