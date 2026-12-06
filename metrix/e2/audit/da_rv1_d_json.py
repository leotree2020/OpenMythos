"""data-auditor, revision round 1 (METRIX-E2 "修订(唯一一次)", staged tree 237cdcf2), item D: the four JSON files.

D1. The four JSON files at the draft commit 7410a93c and in the staged tree 237cdcf2 (= worktree): strict JSON (no
    duplicate keys, no NaN / Infinity), serialization json.dumps(indent=1, ensure_ascii=False) + "\\n" byte-identical.
D2. All differing key paths (leaf level, keys kept as tuples so that keys containing dots are not split).
D3. reports/REVISION_CHANGES.md part 2 (66 entries): each listed path resolved, its old and new values compared
    with the draft and the staged tree; every differing leaf covered by a listed path; every listed path changed;
    applying exactly the 66 changes to the draft gives the staged JSON (object equality; key order reported).
D4. Numbers in the four JSON files vs the protocol text: S_max, tolerances, H / ST7 / ST11, upper and expected hours,
    D1 / D2 sizes and reference hashes; plus a scan for draft wording left in fields the revision did not touch.
D5. (extra, report) Protocol part 1 (51 entries): each original sentence occurs exactly once in the draft; applying
    the 51 replacements to the draft gives the staged protocol byte for byte.
My own code only; no Executor code (e2_revision_apply.py etc.) is imported, called or copied. CPU only. Run:
  /tmp/claude-0/s/078273899723/scratchpad/venv/bin/python -I -B /home/user/OpenMythos/metrix/e2/audit/da_rv1_d_json.py
"""
import copy
import json
import re
import subprocess

REPO = "/home/user/OpenMythos"
DRAFT = "7410a93c4648320e6ee56965d5857385d9b78cf2"
TREE = "237cdcf21fd829cad58510fe264714ba5c1da97a"
FILES = ["ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json"]
FAILS = []
ABSENT = object()


def cmp(label, got, want, tag="expected", width=84):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"  {label:<{width}} {got}  {'== ' + tag if ok else 'MISMATCH; ' + tag + ': ' + repr(want)}")
    return ok


def show(rev, path):
    return subprocess.run(["git", "-C", REPO, "show", f"{rev}:{path}"], capture_output=True, check=True).stdout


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
    """Every node path (tuple of keys / indices) with its value."""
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


def resolve(objs, dotted):
    """All dict-key paths (no list indices) whose keys joined by '.' equal the dotted string, in any of objs."""
    found = set()
    for o in objs:
        for p, _ in nodes(o):
            if p and all(isinstance(k, str) for k in p) and ".".join(p) == dotted:
                found.add(p)
    return found


def setp(o, p, v):
    for k in p[:-1]:
        o = o[k]
    if v is ABSENT:
        del o[p[-1]]
    else:
        o[p[-1]] = v


def parse_changes(md):
    part2 = md[md.index("## 2. 四个 JSON"):]
    ents = re.findall(r"^### (2\.\d+) `([A-Z_]+\.json)`: `([^`]+)`\n\n原值:`(.*)`\n\n新值:`(.*)`$", part2, re.M)
    out = []
    for num, f, path, old, new in ents:
        def val(s):
            # the report writes an absent / removed key as the JSON string "<absent>" / "<removed>" (a marker, not a value)
            return ABSENT if s in ('"<absent>"', '"<removed>"') else json.loads(s)
        out.append((num, f, path, val(old), val(new), old, new))
    return out, len(re.findall(r"^### 2\.\d+ ", part2, re.M))


def main():
    print("data-auditor rv1 item D (four JSON files); draft", DRAFT, "; staged tree", TREE)
    md = show(TREE, "metrix/e2/reports/REVISION_CHANGES.md").decode("utf-8")
    raw = {}
    obj = {}
    # ------------------------------------------------------------------ D1
    print("\n== D1. legal JSON and serialization (indent 1, ensure_ascii False, trailing newline)")
    for f in FILES:
        for tag, rev in (("draft", DRAFT), ("staged", TREE)):
            b = show(rev, f"metrix/e2/{f}")
            raw[(f, tag)] = b
            try:
                o = strict_load(b)
                ok = True
            except ValueError as e:
                o, ok = None, False
                print("     ", f, tag, "parse error", e)
            obj[(f, tag)] = o
            ser = (json.dumps(o, indent=1, ensure_ascii=False) + "\n").encode("utf-8") if ok else b""
            cmp(f"{f:<20} {tag:<6} strict JSON / json.dumps(indent=1, ensure_ascii=False)+'\\n' == bytes", (ok, ser == b), (True, True))
        with open(f"{REPO}/metrix/e2/{f}", "rb") as fh:
            cmp(f"{f:<20} worktree bytes == staged tree bytes", fh.read() == raw[(f, "staged")], True)

    # ------------------------------------------------------------------ D2
    print("\n== D2. all differing leaf paths, draft -> staged")
    diff = {}
    for f in FILES:
        a, b = dict(leaves(obj[(f, "draft")])), dict(leaves(obj[(f, "staged")]))
        d = sorted([p for p in set(a) | set(b) if a.get(p, ABSENT) != b.get(p, ABSENT) or (p in a) != (p in b)], key=str)
        diff[f] = d
        print(f"  {f}: {len(d)} differing leaf paths")
        for p in d:
            kind = "added" if p not in a else "removed" if p not in b else "changed"
            print(f"    {kind:<8} {'.'.join(map(str, p))}")

    # ------------------------------------------------------------------ D3
    print("\n== D3. REVISION_CHANGES.md part 2 vs the actual differences")
    ch, n_head = parse_changes(md)
    cmp("part-2 headings / parsed entries", (n_head, len(ch)), (66, 66))
    per_file = {}
    listed = {f: [] for f in FILES}
    rebuilt = {f: copy.deepcopy(obj[(f, "draft")]) for f in FILES}
    for num, f, path, old, new, old_s, new_s in ch:
        per_file[f] = per_file.get(f, 0) + 1
        o_d, o_s = obj[(f, "draft")], obj[(f, "staged")]
        ps = resolve([o_d, o_s], path)
        if len(ps) != 1:
            cmp(f"{num} {f} {path}: path resolves to exactly one key path", sorted(ps), "one path")
            continue
        (p,) = ps
        listed[f].append(p)
        g_old, g_new = get(o_d, p), get(o_s, p)
        ok = (g_old == old if old is not ABSENT else g_old is ABSENT) and (g_new == new if new is not ABSENT else g_new is ABSENT)
        changed = (g_old is ABSENT) != (g_new is ABSENT) or g_old != g_new
        if not (ok and changed):
            FAILS.append(f"{num} {f} {path}")
        print(f"  {num:<5} {f:<20} {path:<58} old {'ok' if (g_old == old if old is not ABSENT else g_old is ABSENT) else 'DIFF'}, "
              f"new {'ok' if (g_new == new if new is not ABSENT else g_new is ABSENT) else 'DIFF'}, changed {changed}")
        setp(rebuilt[f], p, new)
    print("  entries per file:", per_file)
    cmp("entries per file", per_file, {"ARM_SPACE.json": 46, "DATA_MANIFEST.json": 7, "SPLIT_MANIFEST.json": 5,
                                       "DAMAGE_MANIFEST.json": 8}, "my count of the headings")
    for f in FILES:
        unc = [p for p in diff[f] if not any(p[:len(q)] == q for q in listed[f])]
        cmp(f"{f}: differing leaves not covered by a listed path", ['.'.join(map(str, p)) for p in unc], [])
        dup = [q for q in listed[f] if listed[f].count(q) > 1]
        cmp(f"{f}: listed paths that are listed twice or nested in another listed path",
            sorted({'.'.join(q) for q in listed[f] for r in listed[f] if q != r and q[:len(r)] == r} | {'.'.join(q) for q in dup}), [])
        eq = rebuilt[f] == obj[(f, "staged")]
        cmp(f"{f}: draft + the listed changes == staged (object equality)", eq, True)
        same_bytes = (json.dumps(rebuilt[f], indent=1, ensure_ascii=False) + "\n").encode("utf-8") == raw[(f, "staged")]
        print(f"    (info) {f}: rebuilt with new keys appended at the end of their object, byte-identical to staged: {same_bytes}")
        if not same_bytes and eq:
            for p, v in nodes(obj[(f, "staged")]):
                if isinstance(v, dict):
                    r = get(rebuilt[f], p)
                    if list(r.keys()) != list(v.keys()):
                        print(f"      key order differs at {'.'.join(map(str, p)) or '<root>'}: staged {list(v.keys())[-4:]} (last 4)")

    # ------------------------------------------------------------------ D4
    print("\n== D4. numbers in the four JSON files vs the protocol text (staged tree)")
    proto = show(TREE, "metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    A, DM = obj[("ARM_SPACE.json", "staged")], obj[("DATA_MANIFEST.json", "staged")]
    SM, DG = obj[("SPLIT_MANIFEST.json", "staged")], obj[("DAMAGE_MANIFEST.json", "staged")]
    s52 = proto[proto.index("### 5.2"):proto.index("### 5.3")]
    s13 = proto[proto.index("## 13."):proto.index("## 14.")]
    s15 = proto[proto.index("## 15."):proto.index("## 16.")]
    s42 = proto[proto.index("### 4.2"):proto.index("## 5.")]
    smax = {k: A["stages"][k]["S_max"] for k in A["stages"]}
    p52 = dict(zip(["F-stage1", "F-seq.stage2", "F-rep4.stage2", "F-rep1.stage2", "F-cons.stage3", "A-stage1", "A-seq.stage2"],
                   [int(x) for x in re.findall(r"S_max = (\d+)", s52)]))
    cmp("S_max: ARM_SPACE stages vs protocol 5.2 table (in table order)", smax, p52, "protocol 5.2")
    cmp("S_max: protocol 15 list", "S_max:阶段 1 为 180,阶段 2 为 F-seq 150、F-rep4 300、F-rep1 180、A-seq 150,F-cons 的阶段 3 为 150" in s15, True)
    ac = A["acquisition_check"]
    cmp("tolerances: ARM_SPACE overshoot_tolerance vs protocol 6.3 / 15", (ac["overshoot_tolerance"],
        "τ_OS:阶段 1 为 0.05,阶段 2、3 为 0.10" in s15), ({"stage1": "1/20", "stage2": "1/10", "stage3": "1/10"}, True))
    cmp("tolerances: m_R and matching 0.05 (ARM_SPACE) vs protocol 10.2 / 10.3",
        (A["metrics"]["primary_family"]["m_R"], "> 0.05 (seed-average, exact)" in A["metrics"]["matching"]["rule"],
         "**m_R = 0.05**" in proto, "`|Acq2_TEST(X) − Acq2_TEST(F-seq)| > 0.05`" in proto), (0.05, True, True, True))
    cmp("H: ARM_SPACE gpu.H_hours / ST7 / ST11 vs protocol header, 11.2, 13, 15",
        (A["gpu"]["H_hours"], A["stop_codes"]["ST7"], A["stop_codes"]["ST11"], A["gpu"]["ST11_bound"],
         "**H = 11.0 小时**(不超过 12 小时);ST7 = 11.0 小时;ST11 界限 = 0.875 × 11.0 = 9.625 小时" in s13,
         "| **H = 11.0 小时**;ST7 = 11.0 小时;ST11 界限 9.625 小时" in s15,
         "ST7:上限为 H = 11.0 小时(第 13、15 节)。ST11:界限为 0.875 × H = 9.625 小时" in proto),
        (11.0, "cumulative GPU time > H = 11.0 h", "preflight estimate > 0.875 x H = 9.625 h", "0.875 x H = 9.625 h", True, True, True))
    rows = dict((m.group(1), (float(m.group(2)), float(m.group(3)))) for m in
                re.finditer(r"^  \| (段 \d|TEST|合计)[^|]*\| \**([\d.]+)\** \| \**([\d.]+)\** \|$", s13, re.M))
    for s in ("1", "2", "3", "4", "5", "6", "7", "8", "TEST", "total"):
        key = {"TEST": "TEST", "total": "合计"}.get(s, f"段 {s}")
        cmp(f"hours segment {s}: ARM_SPACE (upper, expected) vs protocol 13 table",
            (A["compute"]["upper_hours"][s], A["compute"]["expected_hours"][s]), rows.get(key), "protocol 13")
    cmp("hours: protocol 15 row 1 (upper 8.487, expected 4.592)", "上限 8.487 小时、预期 4.592 小时" in s15, True)
    # D1 / D2 sizes and reference hashes
    ref_d1, ref_d2 = "e8350160464963e684e0c58826d53250dec4de366a716d3111aa8ec5089ce281", "977d45060e284a561d8e76dc75c326f1e8df31e9e9b216238264f5037ffc659a"
    cmp("protocol 4.2 / 15 sizes: D1 DEV 400, D1 TEST 300, D2 DEV 700, D2 TEST 700",
        ("每个领域 100,共 400(与 v1b 相同)" in s42, "每个领域 75,共 300" in s42, "损伤评测集的规模(D1 DEV 400、D1 TEST 300、D2 DEV 700、D2 TEST 700)" in s15),
        (True, True, True))
    cmp("DAMAGE_MANIFEST d1.dev (per_domain, windows, reference)", (DG["d1"]["dev"]["per_domain"], DG["d1"]["dev"]["windows"],
        DG["d1"]["dev"]["reference_canonical_sha256"]), (100, 400, ref_d1), "protocol 4.2")
    cmp("DAMAGE_MANIFEST d1.test (pool_positions, per_domain, windows)", (DG["d1"]["test"]["pool_positions"],
        DG["d1"]["test"]["per_domain"], DG["d1"]["test"]["windows"]), ([125, 199], 75, 300), "protocol 4.2")
    cmp("DAMAGE_MANIFEST d2 (dev items, dev reference, test items)", (DG["d2"]["dev"]["items"], DG["d2"]["dev"]["reference_canonical_sha256"],
        DG["d2"]["test"]["items"]), (700, ref_d2, 700), "protocol 4.2")
    cmp("DAMAGE_MANIFEST d2c", DG["d2c"], "v1b protocol 7.1 D2c, unchanged (n = 700 per split)", "protocol 4.2 (700)")
    fl = DM["files"]
    cmp("DATA_MANIFEST files.general_dev.jsonl (content, reference)", (fl["general_dev.jsonl"]["content"],
        fl["general_dev.jsonl"]["reference_canonical_sha256"]),
        ("D1 DEV windows = the v1b D1 DEV (DAMAGE_MANIFEST.json d1.dev; 100 per domain, 400)", ref_d1), "protocol 4.2")
    cmp("DATA_MANIFEST files.d2_dev.jsonl (content, reference)", (fl["d2_dev.jsonl"]["content"], fl["d2_dev.jsonl"]["reference_canonical_sha256"]),
        ("D2 DEV items (DAMAGE_MANIFEST.json d2.dev; 700)", ref_d2), "protocol 4.2")
    cmp("DATA_MANIFEST files.d2_test.jsonl.content: 700", re.findall(r"\d+", fl["d2_test.jsonl"]["content"]), ["2", "700"], "protocol 4.2")
    cmp("DATA_MANIFEST files.general_test.jsonl.content: D1 TEST per-domain number",
        re.findall(r"\((\d+) per domain\)", fl["general_test.jsonl"]["content"]), ["75"], "protocol 4.2 / DAMAGE_MANIFEST d1.test (75 per domain, 300)")
    print(f"      DATA_MANIFEST files.general_test.jsonl.content (staged) = {fl['general_test.jsonl']['content']!r}; draft = "
          f"{obj[('DATA_MANIFEST.json', 'draft')]['files']['general_test.jsonl']['content']!r} (not among the 66 changes)")
    cmp("SPLIT_MANIFEST L6 / L8 authoring_dev D1", (SM["leakage_checks"]["L6_anchor_ngram"]["authoring_dev"]["D1"],
        SM["leakage_checks"]["L8_fictional_strings_in_damage_sets"]["authoring_dev"]["D1"]), (0, 0), "protocol 3")
    cmp("ARM_SPACE pending (protocol header: 待决字段 无)", (A["pending"], "| 待决字段 | 无。" in proto), ({}, True))
    cmp("status fields (four JSON) vs protocol header PROTOCOL_FROZEN",
        sorted({(obj[(f, 'staged')]['version'], obj[(f, 'staged')]['status']) for f in FILES}), [("e2", "PROTOCOL_FROZEN")])
    fz = {json.dumps(obj[(f, 'staged')]['frozen'], sort_keys=True) for f in FILES}
    cmp("the four 'frozen' objects are identical", len(fz), 1)

    print("\n  scan of the staged JSON strings for draft wording the revision replaced elsewhere (report; '!' marks a conflict):")
    pats = [(r"\b30 per domain\b", "D1 size 30 per domain (protocol 4.2 now: D1 DEV 100, D1 TEST 75 per domain)"),
            (r"F-cons Acq2 secondary", "F-cons Acq2 as a secondary quantity (protocol 10.2 b / 10.3 now: comparison b of the primary family)"),
            (r"12\.5", "H 12.5"), (r"S_max = 240|\b240 steps\b|S_max\D{0,5}360", "draft S_max 240 / 360"),
            (r"pool", "E2 DEV / TEST pool"), (r"option \((a|b)\)", "option (a) / (b)"), (r"\bpending\b", "pending")]
    hits = []
    for f in FILES:
        for p, v in leaves(obj[(f, "staged")]):
            if not isinstance(v, str):
                continue
            for rx, what in pats:
                if re.search(rx, v):
                    conflict = rx in (r"\b30 per domain\b", r"F-cons Acq2 secondary")
                    hits.append((f, ".".join(map(str, p)), what, conflict))
                    i = re.search(rx, v).start()
                    print(f"    {'!' if conflict else ' '} {f} {'.'.join(map(str, p))}: {what}: ...{v[max(0, i - 60):i + 60]}...")
    conflicts = [(f, p) for f, p, w, c in hits if c]
    cmp("JSON strings that contradict the revised protocol (scan)", conflicts, [], "protocol")

    # ------------------------------------------------------------------ D5 (extra)
    print("\n== D5. (extra, report) protocol part 1: the 51 replacements applied to the draft protocol")
    part1 = md[md.index("## 1. 协议"):md.index("## 2. 四个 JSON")]
    ents = re.findall(r"^### (1\.\d+) [^\n]*\n\n被替换的原句:\n\n```text\n(.*?)\n```\n\n替换后的条文:\n\n```text\n(.*?)\n```", part1, re.M | re.S)
    print("    entries parsed:", len(ents), "; headings:", len(re.findall(r"^### 1\.\d+ ", part1, re.M)))
    draft_p = show(DRAFT, "metrix/e2/METRIX_E2_PROTOCOL.md").decode("utf-8")
    text = draft_p
    once = 0
    for num, old, new in ents:
        c = draft_p.count(old)
        once += c == 1
        if c != 1:
            print(f"    {num}: original sentence occurs {c} times in the draft")
        if new == "(删去,无替换)":
            # a deleted paragraph: remove it together with the blank line that separated it from the next paragraph
            print(f"    {num}: deletion; '<paragraph>\\n\\n' occurs {draft_p.count(old + chr(10) * 2)} time(s) in the draft")
            old, new = old + "\n\n", ""
        text = text.replace(old, new, 1)
    print(f"    original sentences occurring exactly once in the draft: {once} / {len(ents)}")
    staged_p = proto
    same = text == staged_p
    print("    result byte-identical to the staged protocol:", same, "; runs of 3+ newlines in the staged protocol:",
          len(re.findall(r"\n{3,}", staged_p)))
    if not same:
        import difflib
        for ln in list(difflib.unified_diff(staged_p.splitlines(), text.splitlines(), lineterm="", n=0))[:20]:
            print("      ", ln[:200])
    cmp("draft protocol + the 51 listed replacements == staged protocol", (len(ents), once, same), (51, 51, True), "REVISION_CHANGES.md part 1")

    print("\nITEM D RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
