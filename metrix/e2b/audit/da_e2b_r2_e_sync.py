"""data-auditor, METRIX-E2B staged tree round 2, R5: synchronisation between the protocol, the four JSON files and
reports/E2B_CHANGES.md, the three manifests against the METRIX-E2 frozen files, and the JSON serialisation format.

  a. E2B_CHANGES.md part 1: every replaced original occurs exactly once in the E2 frozen protocol, every new text occurs
     in the E2B protocol; applying part 1 and then the part-2 rename table to the E2 frozen protocol reproduces the E2B
     protocol byte for byte (so no change is missing from the list).
  b. E2B_CHANGES.md part 3: every listed JSON field equals the E2 frozen value (原值) and the E2B value (新值); every field
     that differs between the E2 frozen and the E2B JSON files is listed.
  c. DATA / SPLIT / DAMAGE_MANIFEST.json equal the E2 frozen files field by field except protocol, version, status,
     frozen, origin.
  d. serialisation: bytes == json.dumps(obj, indent=1, ensure_ascii=False) + "\\n", for E2B and for the E2 frozen files.
  e. E2B_CHANGES.md part 4 (the list of metrix/CLAUDE.md 12.4): every row marked 改 is a line changed by part 1, every
     row marked 不改 is a line not changed by part 1; JSON rows: 改 / 删除 / 新加 / 不改 match the actual differences.

Run: python3 -I -B /home/user/OpenMythos/metrix/e2b/audit/da_e2b_r2_e_sync.py
"""
import json
import re
import sys

sys.path.insert(0, "/home/user/OpenMythos/metrix/e2b/audit")
import da_e2b_r2_lib as L  # noqa: E402

FILES = ["DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "ARM_SPACE.json"]
META = {"protocol", "version", "status", "frozen", "origin"}


def blocks(md):
    """Fenced ```text blocks after a label line, returned as (label, text) in order."""
    out = []
    for m in re.finditer(r"(被替换的原句|替换后的条文|原值|新值):\n\n```text\n(.*?)\n```", md, re.S):
        out.append((m.group(1), m.group(2)))
    return out


def resolve(obj, path):
    """Value at a dotted path whose keys may themselves contain dots; KeyError if absent."""
    if path == "":
        return obj
    if isinstance(obj, list):
        head, _, rest = path.partition(".")
        return resolve(obj[int(head)], rest)
    if isinstance(obj, dict):
        for k in sorted(obj, key=len, reverse=True):
            if path == k:
                return obj[k]
            if path.startswith(k + "."):
                try:
                    return resolve(obj[k], path[len(k) + 1:])
                except KeyError:
                    continue
    raise KeyError(path)


def diffs(a, b, p=""):
    """Paths (dotted) of the smallest differing sub-trees between a and b."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in list(a) + [k for k in b if k not in a]:
            q = f"{p}.{k}" if p else k
            if k not in a or k not in b:
                out.append(q)
            else:
                out += diffs(a[k], b[k], q)
        return out
    if isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diffs(x, y, f"{p}.{i}" if p else str(i))
        return out
    return [] if a == b and type(a) is type(b) else [p]


def main():
    L.header("R5 (data-auditor, E2B r2): protocol / JSON / E2B_CHANGES.md sync; manifests vs METRIX-E2; JSON format")
    prot = L.tree_text("metrix/e2b/METRIX_E2B_PROTOCOL.md").decode()
    e2p = L.e2_text("metrix/e2/METRIX_E2_PROTOCOL.md").decode()
    ch = L.tree_text("metrix/e2b/reports/E2B_CHANGES.md").decode()
    p1 = ch[ch.index("## 1. 协议的内容改动"):ch.index("## 2. 协议的改名")]
    p2 = ch[ch.index("## 2. 协议的改名"):ch.index("## 3. 四个 JSON")]
    p3 = ch[ch.index("## 3. 四个 JSON"):ch.index("## 4. `metrix/CLAUDE.md`")]
    p4 = ch[ch.index("## 4. `metrix/CLAUDE.md`"):]

    # ---------------------------------------------------------------- a. part 1 and part 2 reproduce the protocol
    print("== a. E2B_CHANGES.md parts 1-2 against the E2 frozen protocol and the E2B protocol ==")
    heads = re.findall(r"^### (1\.\d+) ", p1, re.M)
    bl = blocks(p1)
    pairs = [(bl[i][1], bl[i + 1][1]) for i in range(0, len(bl), 2)]
    kinds_ok = all(bl[i][0] == "被替换的原句" and bl[i + 1][0] == "替换后的条文" for i in range(0, len(bl), 2))
    m48 = re.search(r"## 1\. 协议的内容改动\((\d+) 处\)", ch)
    print(f"  part 1: {len(heads)} headings, {len(pairs)} (original, new) pairs; stated count {m48.group(1)}; labels in order: {kinds_ok}")
    L.cmp("part 1 count", (len(heads), len(pairs), kinds_ok), (int(m48.group(1)), int(m48.group(1)), True), "E2B_CHANGES.md heading")
    once = [e2p.count(o) for o, _ in pairs]
    newin = [prot.count(n) for _, n in pairs]
    print(f"  originals occurring exactly once in the E2 frozen protocol: {sum(1 for x in once if x == 1)}/{len(pairs)}; new texts found in the E2B protocol: {sum(1 for x in newin if x >= 1)}/{len(pairs)}")
    L.cmp("originals once / new texts present", (all(x == 1 for x in once), all(x >= 1 for x in newin)), (True, True), "E2B_CHANGES.md part 1")
    # apply part 1 (by position, non-overlapping)
    spans = sorted((e2p.index(o), e2p.index(o) + len(o), n) for o, n in pairs)
    overlap = any(spans[i][1] > spans[i + 1][0] for i in range(len(spans) - 1))
    x, last = [], 0
    for a, b, n in spans:
        x.append(e2p[last:a]); x.append(n); last = b
    x.append(e2p[last:])
    rebuilt = "".join(x)
    print(f"  part-1 originals overlap: {overlap}")
    # part 2 table
    rows = []
    for line in p2.splitlines():
        m = re.match(r"^\| (\d+) \| (.*) \|$", line)
        if m:
            cells = re.split(r"(?<!\\) \| ", m.group(2))
            if len(cells) != 2:
                L.FAILS.append(f"part 2 row {m.group(1)}: {len(cells)} cells")
                continue
            rows.append((int(m.group(1)), cells[0].replace("\\|", "|"), cells[1].replace("\\|", "|")))
    print(f"  part 2: {len(rows)} rename rows")
    rb_lines = rebuilt.split("\n")
    e2_lines = e2p.split("\n")
    miss = 0
    for ln, o, n in rows:
        if e2_lines[ln - 1] != o:
            miss += 1
            L.FAILS.append(f"part 2 row {ln}: original is not E2 line {ln}")
    print(f"  part-2 rows whose original equals the E2 frozen line of that number: {len(rows) - miss}/{len(rows)}")
    # apply rename rows: each original line (outside part-1 spans) replaced by its renamed line
    cnt = {}
    for ln, o, n in rows:
        k = rb_lines.count(o)
        cnt[ln] = k
        rb_lines = [n if l_ == o else l_ for l_ in rb_lines]
    rebuilt2 = "\n".join(rb_lines)
    same = rebuilt2 == prot
    print(f"  E2 frozen protocol + part 1 + part 2 == E2B protocol (byte for byte): {same}")
    if not same:
        a_, b_ = rebuilt2.split("\n"), prot.split("\n")
        import difflib
        for d in list(difflib.unified_diff(a_, b_, "rebuilt", "E2B", n=0, lineterm=""))[:40]:
            print("    " + d[:300])
    L.cmp("protocol reproduced from E2 + listed changes", same, True, "E2B protocol")

    # ---------------------------------------------------------------- b. part 3
    print()
    print("== b. E2B_CHANGES.md part 3 against the E2 frozen and the E2B JSON files ==")
    e2j = {f: json.loads(L.e2_text(f"metrix/e2/{f}")) for f in FILES}
    e2bj = {f: json.loads(L.tree_text(f"metrix/e2b/{f}")) for f in FILES}
    items = re.findall(r"^### (\S+\.json) `([^`]+)`", p3, re.M)
    bl3 = blocks(p3)
    m69 = re.search(r"## 3\. 四个 JSON\((\d+) 处字段改动\)", ch)
    print(f"  part 3: {len(items)} items, {len(bl3)} blocks; stated count {m69.group(1)}")
    L.cmp("part 3 count", (len(items), len(bl3)), (int(m69.group(1)), 2 * int(m69.group(1))), "E2B_CHANGES.md heading")
    bad = 0
    listed = {f: [] for f in FILES}
    for (f, path), (l1, old), (l2, new) in zip(items, bl3[0::2], bl3[1::2]):
        listed[f].append(path)
        try:
            v_old = resolve(e2j[f], path)
        except KeyError:
            v_old = "<absent>"
        try:
            v_new = resolve(e2bj[f], path)
        except KeyError:
            v_new = "<removed>"
        want_old = old if old in ("\"<absent>\"",) else old
        ok_old = (old == "\"<absent>\"" and v_old == "<absent>") or (old != "\"<absent>\"" and json.loads(old) == v_old)
        ok_new = (new == "\"<removed>\"" and v_new == "<removed>") or (new != "\"<removed>\"" and json.loads(new) == v_new)
        if not (ok_old and ok_new and l1 == "原值" and l2 == "新值"):
            bad += 1
            L.FAILS.append(f"part 3 {f} {path}: old {ok_old}, new {ok_new}")
            print(f"    MISMATCH {f} {path}: old {ok_old} new {ok_new}")
        del want_old
    print(f"  items whose 原值 == E2 frozen value and 新值 == E2B value: {len(items) - bad}/{len(items)}")
    unlisted = []
    for f in FILES:
        for d in diffs(e2j[f], e2bj[f]):
            if not any(d == p or d.startswith(p + ".") for p in listed[f]):
                unlisted.append(f"{f} {d}")
    print(f"  fields differing between E2 frozen and E2B but not listed in part 3: {unlisted if unlisted else 'none'}")
    L.cmp("part 3 complete and exact", (bad, unlisted), (0, []), "E2B_CHANGES.md part 3")

    # ---------------------------------------------------------------- c. manifests
    print()
    print("== c. the three manifests against the METRIX-E2 frozen files (all but protocol, version, status, frozen, origin) ==")
    for f in FILES[:3]:
        a = {k: v for k, v in e2j[f].items() if k not in META}
        b = {k: v for k, v in e2bj[f].items() if k not in META}
        dd = diffs(a, b)
        print(f"  {f:<22} top-level keys E2 {len(e2j[f])}, E2B {len(e2bj[f])}; same key order: {list(e2j[f]) == list(e2bj[f])}; differing fields outside the five: {dd if dd else 'none'}")
        L.cmp(f"{f}: equal outside the five fields", (dd, list(e2j[f]) == list(e2bj[f])), ([], True), "METRIX-E2 frozen")
        meta = sorted(k for k in META if e2j[f].get(k) != e2bj[f].get(k))
        print(f"      changed among the five: {meta}; version {e2j[f].get('version')} -> {e2bj[f].get('version')}; status {e2j[f].get('status')} -> {e2bj[f].get('status')}")
    # reference hashes inside the manifests (every 64-hex string) equal
    for f in FILES[:3]:
        ha = sorted(set(re.findall(r"[0-9a-f]{64}", json.dumps({k: v for k, v in e2j[f].items() if k not in META}))))
        hb = sorted(set(re.findall(r"[0-9a-f]{64}", json.dumps({k: v for k, v in e2bj[f].items() if k not in META}))))
        print(f"  {f:<22} sha256-like strings outside the five fields: E2 {len(ha)}, E2B {len(hb)}, equal sets: {ha == hb}")
        L.cmp(f"{f}: reference hashes", ha == hb, True, "METRIX-E2 frozen")

    # ---------------------------------------------------------------- d. serialisation
    print()
    print("== d. JSON serialisation: bytes == json.dumps(obj, indent=1, ensure_ascii=False) + newline ==")
    for f in FILES:
        for tag, raw in (("E2 frozen", L.e2_text(f"metrix/e2/{f}")), ("E2B", L.tree_text(f"metrix/e2b/{f}"))):
            obj = json.loads(raw)
            ok = raw == (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
            print(f"  {tag:<9} {f:<22} {len(raw):>6} bytes; ends with one newline: {raw.endswith(b'}' + bytes([10]))}; canonical indent 1 / ensure_ascii False: {ok}")
            L.cmp(f"{tag} {f} serialisation", ok, True, "indent 1, ensure_ascii False, newline")

    # ---------------------------------------------------------------- e. part 4 rows
    print()
    print("== e. E2B_CHANGES.md part 4 (metrix/CLAUDE.md 12.4 list): 改 / 不改 against the actual changes ==")
    changed_lines = set()
    for o, _ in pairs:
        a = e2p.index(o)
        first = e2p.count("\n", 0, a) + 1
        changed_lines |= set(range(first, first + o.count("\n") + 1))
    renamed = {ln for ln, _, _ in rows}
    t41 = p4[p4.index("### 4.1"):p4.index("### 4.2")]
    wrong = []
    n41 = 0
    for line in t41.splitlines():
        m = re.match(r"^\| (\d+) \| ([^|]*) \| ([^|]*) \| (改[^|]*|不改) \|", line)
        if not m:
            continue
        n41 += 1
        ln, dec = int(m.group(1)), m.group(4)
        if dec.startswith("改") and ln not in changed_lines:
            wrong.append(f"line {ln}: {dec[:30]} but not changed by part 1")
        if dec == "不改" and ln in changed_lines:
            wrong.append(f"line {ln}: 不改 but changed by part 1")
    print(f"  4.1 rows: {n41}; rows whose 改 / 不改 disagrees with part 1: {wrong if wrong else 'none'}")
    L.cmp("4.1 rows consistent with part 1", wrong, [], "E2B_CHANGES.md part 4.1")
    t42 = p4[p4.index("### 4.2"):]
    wrong2 = []
    n42 = 0
    for line in t42.splitlines():
        m = re.match(r"^\| (\S+\.json) \| `([^`]+)` \| ([^|]*) \| (改|不改|删除|新加) \|", line)
        if not m:
            continue
        n42 += 1
        f, path, dec = m.group(1), m.group(2), m.group(4)
        try:
            va = resolve(e2j[f], path)
            ina = True
        except KeyError:
            ina = False
        try:
            vb = resolve(e2bj[f], path)
            inb = True
        except KeyError:
            inb = False
        actual = ("新加" if not ina and inb else "删除" if ina and not inb else "改" if ina and inb and va != vb else "不改" if ina and inb else "absent")
        if actual != dec:
            wrong2.append(f"{f} {path}: listed {dec}, actual {actual}")
    print(f"  4.2 rows: {n42}; rows whose decision disagrees with the files: {wrong2 if wrong2 else 'none'}")
    L.cmp("4.2 rows consistent with the files", wrong2, [], "E2B_CHANGES.md part 4.2")
    # every changed JSON leaf of the check categories appears in 4.2 (information: the list is keyword-based)
    diff_paths = [(f, d) for f in FILES for d in diffs(e2j[f], e2bj[f]) if d.split(".")[0] not in META]
    in42 = set(re.findall(r"^\| (\S+\.json) \| `([^`]+)` \|", t42, re.M))
    notin = [f"{f} {d}" for f, d in diff_paths if (f, d) not in in42 and not any(f == g and (d.startswith(q + ".") or q.startswith(d + ".")) for g, q in in42)]
    print(f"  changed JSON fields (outside the five metadata fields) not named in 4.2: {notin if notin else 'none'}")
    if notin:
        L.NOTES.append(f"changed JSON fields not named in part 4.2 (the list is keyword-based; they are in part 3): {notin}")


if __name__ == "__main__":
    L.run_main(main)
