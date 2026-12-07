"""data-auditor, METRIX-E2B confirmation round after round 2, items C1 and C4.

C1. Between the round-2 tree 27a3cc42... and the tree under review ccc5f216...: only metrix/e2b/audit/e2b_protocol_apply.py
    and metrix/e2b/reports/E2B_CHANGES.md changed; the five files (protocol + four JSON) are byte-identical (sha256 in both
    trees, and against step0_tools.txt); e2b_protocol_apply_stdout.txt is unchanged; the review diff equals the git diff of
    the two trees; the generator diff (read as text only) touches only the two round-2 fixes.
C4. E2B_CHANGES.md: apart from the 13 added 4.1 rows, the added 4.2 row and the two intro sentences, every line is
    identical to the round-2 tree (parts 1-3 and the original part-4 rows unchanged); the two intro sentences differ from
    round 2 only by an insertion.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_confirm_a_scope.py
"""
import difflib
import hashlib
import re
import sys

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_confirm_lib as L  # noqa: E402  (my own helper module)

ADDED41 = [24, 25, 193, 365, 367, 368, 369, 370, 371, 372, 373, 374, 375]
ADDED42 = ["acquisition_check.fine_threshold"]


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pure_insertion(old, new):
    """(True, inserted text) when new is old with exactly one contiguous substring inserted."""
    sm = difflib.SequenceMatcher(None, old, new, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    if len(ops) == 1 and ops[0][0] == "insert":
        _, i1, i2, j1, j2 = ops[0]
        return True, new[j1:j2]
    # an insertion may also be found as a single block by prefix / suffix matching
    p = 0
    while p < min(len(old), len(new)) and old[p] == new[p]:
        p += 1
    s = 0
    while s < min(len(old), len(new)) - p and old[len(old) - 1 - s] == new[len(new) - 1 - s]:
        s += 1
    if p + s == len(old):
        return True, new[p:len(new) - s]
    return False, [(o[0], old[o[1]:o[2]][:60], new[o[3]:o[4]][:60]) for o in ops]


def main():
    L.header("C1 / C4 (data-auditor, E2B confirmation round): scope of the round-2 -> confirmation changes")

    # ------------------------------------------------------------------ C1
    print("== C1. changed files, the five files, the generator stdout, the review diff ==")
    ns = [x for x in L.git("diff", "--name-status", L.TREE_R2, L.TREE).decode().split("\n") if x]
    print(f"$ git diff --name-status {L.TREE_R2[:12]} {L.TREE[:12]}")
    for x in ns:
        print("    " + x)
    L.cmp("C1 changed files", ns, ["M\t" + L.GEN, "M\t" + L.CH], "invocation (only the generator and E2B_CHANGES.md)")

    mine = L.git("diff", L.TREE_R2, L.TREE)
    with open(f"{L.REVDIR}/review_input_r2_to_confirm.diff", "rb") as f:
        given = f.read()
    print(f"$ git diff {L.TREE_R2[:12]} {L.TREE[:12]} -> {len(mine)} bytes, sha256 {sha(mine)}")
    print(f"  review_input_r2_to_confirm.diff         -> {len(given)} bytes, sha256 {sha(given)}")
    L.cmp("C1 review_input_r2_to_confirm.diff == git diff of the two trees", mine == given, True, "review diff")

    with open(f"{L.REVDIR}/step0_tools.txt", encoding="utf-8") as f:
        step0 = f.read()
    step0_sha = dict((p, h) for h, p in re.findall(r"^([0-9a-f]{64})  (metrix/e2b/\S+)$", step0, re.M))
    print("  sha256 of the five files (git cat-file of each tree; worktree checked equal to the tree under review):")
    for p in L.FIVE:
        h2 = sha(L.r2_text(p))
        h3 = sha(L.tree_text(p))
        print(f"    {p:<38} round-2 {h2}")
        print(f"    {'':<38} confirm {h3}  step0_tools.txt {step0_sha.get(p, 'absent')}")
        L.cmp(f"C1 {p.split('/')[-1]}: sha256 round 2 == confirmation == step0_tools", (h2 == h3, h3 == step0_sha.get(p)), (True, True), "round-2 tree / step0_tools.txt")
    for p in (L.GEN_STDOUT, "metrix/e2b/audit/e2b_ruling_numbers.py", "metrix/e2b/audit/e2b_ruling_numbers_stdout.txt"):
        h1 = sha(L.blob(L.TREE_R1, p))
        h2 = sha(L.r2_text(p))
        h3 = sha(L.tree_text(p))
        print(f"    {p:<50} round-1 {h1[:16]} round-2 {h2[:16]} confirm {h3[:16]}")
        L.cmp(f"C1 {p.split('/')[-1]} unchanged (round 1, 2, confirmation)", (h1 == h2, h2 == h3), (True, True), "round-2 tree")

    # the E2 -> E2B review diff of this round: same bytes as round 2 and index lines = the blobs
    with open(f"{L.REVDIR}/review_input_e2_to_e2b.diff", "rb") as f:
        e2d3 = f.read()
    with open(f"{L.REVDIR_R2}/review_input_e2_to_e2b.diff", "rb") as f:
        e2d2 = f.read()
    print(f"  review_input_e2_to_e2b.diff: confirmation {len(e2d3)} bytes, round 2 {len(e2d2)} bytes, identical: {e2d3 == e2d2}")
    idx = re.findall(r"^diff --git a/e2@5d9cd85:metrix/e2/(\S+) b/metrix/e2b/(\S+)\nindex ([0-9a-f]+)\.\.([0-9a-f]+)", e2d3.decode(), re.M)
    okb = []
    for s_, d_, l_, r_ in idx:
        lb = L.git("rev-parse", f"{L.E2_FROZEN}:metrix/e2/{s_}").decode().strip()
        rb = L.git("rev-parse", f"{L.TREE}:metrix/e2b/{d_}").decode().strip()
        okb.append(lb.startswith(l_) and rb.startswith(r_))
        print(f"    {s_} -> {d_}: index {l_}..{r_}; E2 blob {lb[:12]}, confirmation blob {rb[:12]}: {okb[-1]}")
    L.cmp("C1 review_input_e2_to_e2b.diff same as round 2, index lines = blobs", (e2d3 == e2d2, len(idx), all(okb)), (True, 5, True), "review inputs")

    # the generator diff, read as text only (not imported, not called, not copied into my code)
    print()
    print(f"  generator diff ($ git diff {L.TREE_R2[:12]} {L.TREE[:12]} -- {L.GEN}), each changed line classified:")
    gd = L.git("diff", L.TREE_R2, L.TREE, "--", L.GEN).decode().split("\n")
    rules = [
        ("BLOCK 1 (EXTRA_LINES_CAT)", r"EXTRA_LINES_CAT|^[+-]\s+(24|25|193): \"|^[+-]\s+\*\*\{n: \"计数\" for n in \(365, 367, 368, 369, 370, 371, 372, 373, 374, 375\)\}|^[+-]\}$"),
        ("BLOCK 1 (4.1 intro text)", r"类别记为「检查\(其它\)」\)?[,;]|检查值,第 193 行|逐一写明改或不改及理由。「改」后的括号|改动;理由按所在的节"),
        ("BLOCK 2 (field itself listed when a value becomes an object)", r"row\(o, n, path\)|def row\(o, n, path\):|not isinstance\(o, dict\) and o != \"<absent>\""),
        ("BLOCK 2 (4.2 intro text)", r"\(及其子字段;类别记为「检查\(其它\)」\)|另列一行"),
        ("blank", r"^[+-]\s*$"),
    ]
    counts, unexpected = {}, []
    for ln in gd:
        if not ln.startswith(("+", "-")) or ln.startswith(("+++", "---")):
            continue
        c = next((name for name, pat in rules if re.search(pat, ln)), None)
        counts[c or "UNEXPECTED"] = counts.get(c or "UNEXPECTED", 0) + 1
        print(f"    {(c or 'UNEXPECTED'):<62} {ln[:120]}")
        if c is None:
            unexpected.append(ln)
    print(f"  counts: {counts}")
    L.cmp("C1 generator: every changed line belongs to BLOCK 1 or BLOCK 2", unexpected, [], "R2_HANDLING 已修")

    # ------------------------------------------------------------------ C4
    print()
    print("== C4. E2B_CHANGES.md round 2 -> confirmation: every other line identical ==")
    a = L.r2_text(L.CH).decode()
    b = L.tree_text(L.CH).decode()
    A, B = a.split("\n"), b.split("\n")
    print(f"  lines: round 2 {len(A)}, confirmation {len(B)} (+{len(B) - len(A)})")
    pa, pb = L.parts(a), L.parts(b)
    pre_same = a[:a.index("## 1. 协议的内容改动")] == b[:b.index("## 1. 协议的内容改动")]
    print(f"  text before part 1 identical: {pre_same}; part 1 identical: {pa[0] == pb[0]}; part 2 identical: {pa[1] == pb[1]}; part 3 identical: {pa[2] == pb[2]}")
    L.cmp("C4 head and parts 1-3 byte-identical", (pre_same, pa[0] == pb[0], pa[1] == pb[1], pa[2] == pb[2]), (True,) * 4, "round-2 tree")
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    equal = 0
    ins41, ins42, repl, other = [], [], [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            equal += i2 - i1
            continue
        print(f"    {op:<7} round-2 lines {i1 + 1}-{i2} -> confirmation lines {j1 + 1}-{j2}")
        if op == "insert":
            for x in B[j1:j2]:
                m41 = re.match(r"^\| (\d+) \| ", x)
                m42 = re.match(r"^\| ARM_SPACE\.json \| `([^`]+)` \|", x)
                if m41 and j1 > b[:b.index("### 4.1")].count("\n") and j1 < b[:b.index("### 4.2")].count("\n"):
                    ins41.append(int(m41.group(1)))
                elif m42 and j1 > b[:b.index("### 4.2")].count("\n"):
                    ins42.append(m42.group(1))
                else:
                    other.append(("insert", x[:100]))
        elif op == "replace" and i2 - i1 == j2 - j1:
            for o, n in zip(A[i1:i2], B[j1:j2]):
                ok, ins = pure_insertion(o, n)
                repl.append((o[:40], ok))
                print(f"      replaced line «{o[:60]}…»: pure insertion {ok}; inserted «{ins if ok else ins}»")
                if not ok:
                    other.append(("replace", o[:100]))
        else:
            other.append((op, i1, i2, j1, j2))
    print(f"  equal lines {equal} (round 2 has {len(A)}); inserted 4.1 rows {ins41}; inserted 4.2 rows {ins42}; replaced lines {len(repl)}; other changes {other or 'none'}")
    L.cmp("C4 inserted 4.1 rows", sorted(ins41), ADDED41, "data-auditor round 2 BLOCK 1 list")
    L.cmp("C4 inserted 4.2 rows", ins42, ADDED42, "data-auditor round 2 BLOCK 2")
    starts = ("列出 E2 冻结协议与四个 JSON 中", "按同样的类别匹配字段路径与新旧值")
    L.cmp("C4 replaced lines: the 4.1 and 4.2 intro sentences, each a pure insertion",
          [(x[0].startswith(st), x[1]) for x, st in zip(repl, starts)] if len(repl) == 2 else repl,
          [(True, True), (True, True)], "round-2 intro sentences (4.1, 4.2)")
    L.cmp("C4 equal lines == round-2 lines minus the 2 replaced", (equal, other), (len(A) - 2, []), "round-2 tree")
    # the original part-4 rows: all present, unchanged, in the same order
    r41a, r41b = L.rows41(pa[3]), L.rows41(pb[3])
    r42a, r42b = L.rows42(pa[3]), L.rows42(pb[3])
    kept41 = [r for r in r41b if r in set(r41a)]
    kept42 = [r for r in r42b if r in set(r42a)]
    print(f"  4.1 rows: round 2 {len(r41a)}, confirmation {len(r41b)}; round-2 rows kept verbatim and in order: {kept41 == r41a}")
    print(f"  4.2 rows: round 2 {len(r42a)}, confirmation {len(r42b)}; round-2 rows kept verbatim and in order: {kept42 == r42a}")
    L.cmp("C4 original part-4 rows unchanged and in order (4.1, 4.2)", (kept41 == r41a, kept42 == r42a, len(r41b) - len(r41a), len(r42b) - len(r42a)),
          (True, True, 13, 1), "round-2 tree")
    nums = [int(L.cells(r)[0]) for r in r41b]
    print(f"  4.1 rows in ascending E2 line order: {nums == sorted(nums)}; duplicate line numbers: {sorted({n for n in nums if nums.count(n) > 1}) or 'none'}")
    L.cmp("C4 4.1 ordered, no duplicates", (nums == sorted(nums), len(nums) == len(set(nums))), (True, True), "E2B_CHANGES.md 4.1")


if __name__ == "__main__":
    L.run_main(main)
