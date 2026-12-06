#!/usr/bin/env python3
# METRIX-E2: the corrections after the first review round of the revision (before the second round), Owner message
# part B item 3: only BLOCKER and substantive MAJOR findings are fixed, the rest is registered.
"""Apply the round-1 corrections to the staged revision and append them to metrix/e2/reports/REVISION_CHANGES.md.

Every correction names the JSON field, its current value (checked: the script stops if the value differs, so it
cannot run twice) and the new value. The JSON files are written in the same form as the revision script
(audit/e2_revision_apply.py: json.dumps(indent=1, ensure_ascii=False) + newline).
Usage (repository root): python3 -I metrix/e2/audit/e2_revision_r2_fix.py
"""
import json
import sys
from pathlib import Path

E2 = Path("metrix/e2")
REVIEWS = "reviews/tree-237cdcf21fd8/"

# (file, key path, current value, new value, finding)
FIXES = [
    ("DATA_MANIFEST.json", ["files", "general_test.jsonl", "content"],
     "D1 TEST windows (30 per domain)",
     "D1 TEST windows: per domain all test-split rows at positions 125-199, all used, 75 per domain, 300 "
     "(DAMAGE_MANIFEST.json d1.test; revision item 4)",
     "code-reviewer 第 1 轮 MAJOR 第 1 条(`" + REVIEWS + "code-reviewer_r1.md`);data-auditor 第 1 轮 D 项不一致 1"
     "(`" + REVIEWS + "data-auditor_r1.md`);Executor 自查同一处"),
    ("ARM_SPACE.json", ["reported_values", 8, "value"],
     "TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (deltas, 98.75% "
     "intervals, per-seed deltas, words), matching, F-cons Acq2 secondary, secondary damage, cost, interference, F-rep1 "
     "groups, RAG comparison with the fixed sentence, T1, T3, final status",
     "TEST: per-model per-fact Scores, per-window NLL, per-item letter scores; R, rho, primary family (a: F-rep4, "
     "F-rep1, A-seq - F-seq on R, batch-1 facts; b: F-cons - F-seq on Acq2, batch-2 facts; deltas, 98.75% intervals, "
     "per-seed deltas, words or statuses), matching (a only), F-cons R and R(F-cons) - R(F-seq) (report only, 95% "
     "interval) with the fixed sentence of protocol 10.2, secondary damage, cost, interference, F-rep1 groups, RAG "
     "comparison with the fixed sentence of protocol 10.8, T1, T3, final status",
     "code-reviewer 第 1 轮 MAJOR 第 2 条(`" + REVIEWS + "code-reviewer_r1.md`);data-auditor 第 1 轮 D 项不一致 2"
     "(`" + REVIEWS + "data-auditor_r1.md`);Executor 自查同一处"),
]


def main():
    docs, done = {}, []
    for fname, path, old, new, why in FIXES:
        if fname not in docs:
            docs[fname] = json.loads((E2 / fname).read_text(encoding="utf-8"))
        cur = docs[fname]
        for k in path[:-1]:
            cur = cur[k]
        if cur[path[-1]] != old:
            sys.exit("%s %s: current value %r is not the expected old value; nothing written" % (fname, path, cur[path[-1]]))
        cur[path[-1]] = new
        done.append((fname, ".".join(str(k) for k in path), old, new, why))
    for fname, d in docs.items():
        (E2 / fname).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    rc = E2 / "reports" / "REVISION_CHANGES.md"
    text = rc.read_text(encoding="utf-8")
    if "## 3. 第 1 轮审查之后的修正" in text:
        sys.exit("REVISION_CHANGES.md already has section 3")
    out = ["", "## 3. 第 1 轮审查之后的修正(%d 处;第 2 轮审查之前;Owner 消息 B 部分第 3 项:只修 BLOCKER 与实质性 MAJOR)" % len(done),
           "", "由 `audit/e2_revision_r2_fix.py` 在改写的同时追加。两处都是修订第 3、4 项在 JSON 中的漏改,条文(协议)不变。", ""]
    for i, (fname, path, old, new, why) in enumerate(done, 1):
        out += ["### 3.%d `%s`: `%s`" % (i, fname, path), "", "依据:%s" % why, "",
                "原值:`%s`" % json.dumps(old, ensure_ascii=False), "", "新值:`%s`" % json.dumps(new, ensure_ascii=False), ""]
    rc.write_text(text.rstrip("\n") + "\n" + "\n".join(out), encoding="utf-8")
    for fname, path, old, new, why in done:
        print("fixed", fname, path)
    print("corrections:", len(done))


if __name__ == "__main__":
    main()
