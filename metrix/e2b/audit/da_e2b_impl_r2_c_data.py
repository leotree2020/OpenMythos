"""data-auditor, METRIX-E2B implementation work commit 1, round 2, item D5 (with the code identity of the runs).

D5a the smoke repository's step-1 data hashes (results/step1_record.json: files and data_generation.input_sha256) against
    the frozen references: metrix/e2b/DATA_MANIFEST.json and DAMAGE_MANIFEST.json at the freeze commit, and for the
    reused inputs the v1 / v1b / Pilot manifests that the E2B manifests name (their bytes checked against the sha256
    listed in the E2B DATA_MANIFEST where it lists them); plus my own sha256 (bytes and canonical re-serialization) of
    the generated non-TEST data files the smoke left in its work directory <work>/data (DEV / TRAIN only; the inputs
    directory with its sources is not opened).
D5b no TEST data file in the three repositories: in every commit of every ref, no path named test_qa.jsonl,
    general_test.jsonl or d2_test.jsonl; where these names occur in records, they are the synthetic TEST stage of the
    smoke (labelled SYNTHETIC; their sha256 are those of the synthetic unit lists, recomputed here).
D5c the code the smoke, the drills and the tests ran on is the audited staged code: the subtrees metrix/e2b/src,
    run_e2b.py, tests, .gitignore, reports/impl/drills/make_drill_inputs.py, reports/impl/func_identity.py and
    reports/impl/make_submission_note.py are the same objects in the trees 01b0853c (smoke, drills, GPU-trial smoke;
    the git write-tree each of their outputs records), 49680a37 (pytest, func_identity) and f717a174 (this round).

Round 2: copied from my round-1 script da_e2b_impl_r1_c_data.py; changed: the inputs (lib input set r2; the smoke's
work directory smoke_wc1r2), the trees of D5c; the checks are unchanged. D5a and D5b are also run on the round-1
bundles (set r1) by da_e2b_impl_r2_e_preflight.py for the sensitivity check.

Own code only (da_e2b_impl_r2_lib.py); standard library + git; no model weights; no TEST data.

  python3 -B -I metrix/e2b/audit/da_e2b_impl_r2_c_data.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import da_e2b_impl_r2_lib as L  # noqa: E402

TEST_NAMES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")
E2B_FILES = ("facts.jsonl", "train_F.jsonl", "dev_qa.jsonl", "candidates.json", "anchor_text.jsonl",
             "general_dev.jsonl", "d2_dev.jsonl")
TREES = {"01b0853c3cc0c1403cdc9ce22cd1e53876b1b5e3": "smoke, drills, GPU-trial smoke (wc1_smoke.txt, "
                                                      "make_drill_inputs.txt, wc1_gpu_trial_smoke.txt)",
         "49680a37a2144bd668db8e99031fe3c030d7d2b8": "pytest, func_identity (wc1_pytest.txt, func_identity_stdout.txt)",
         "f717a174ea0e497db42c1cc14c47c06cbf73c7cf": "this round (git write-tree of the staged work commit 1)"}
TREE_FILES = ("metrix/e2b/reports/impl/wc1_smoke.txt", "metrix/e2b/reports/impl/wc1_gpu_trial_smoke.txt",
              "metrix/e2b/reports/impl/drills/make_drill_inputs.txt", "metrix/e2b/reports/impl/wc1_pytest.txt",
              "metrix/e2b/reports/impl/func_identity_stdout.txt")
CODE = ("metrix/e2b/src", "metrix/e2b/run_e2b.py", "metrix/e2b/tests", "metrix/e2b/.gitignore",
        "metrix/e2b/reports/impl/drills/make_drill_inputs.py", "metrix/e2b/reports/impl/func_identity.py",
        "metrix/e2b/reports/impl/make_submission_note.py")


def find_hash(obj, h, path=""):
    """Every JSON path of `obj` whose string value contains the hex string h."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += find_hash(v, h, "%s.%s" % (path, k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += find_hash(v, h, "%s[%d]" % (path, i))
    elif isinstance(obj, str) and h in obj:
        out.append(path)
    return out


def canon_file(p):
    """My canonical re-serialization of a data file: jsonl -> one canonical JSON per line, each followed by '\\n';
    json -> the canonical JSON followed by '\\n' (and without, reported if that is the one that matches)."""
    raw = p.read_bytes()
    if p.suffix == ".jsonl":
        lines = raw.decode("utf-8").split("\n")
        if lines and lines[-1] == "":
            lines = lines[:-1]
        return [("".join(L.canonical(json.loads(x)) + "\n" for x in lines)).encode("utf-8")]
    obj = json.loads(raw.decode("utf-8"))
    return [(L.canonical(obj) + "\n").encode("utf-8"), L.canonical(obj).encode("utf-8")]


def run_set(C, with_code=True):
    """D5a and D5b on the current input set (L.SET); D5c when `with_code`. Returns (n_cmp, n_bad)."""
    WORKDATA = L.work("smoke_data")
    print("input set %s: bundles %s ; smoke work data %s" % (
        L.SET, {k: str(v.relative_to(L.REPO)) for k, v in L.BUNDLES.items()}, WORKDATA))
    DM = L.frozen_json("DATA_MANIFEST.json")
    DG = L.frozen_json("DAMAGE_MANIFEST.json")
    refs = {"metrix/e2b/DATA_MANIFEST.json": DM, "metrix/e2b/DAMAGE_MANIFEST.json": DG}
    # the reused manifests, at the freeze commit; their bytes against the E2B DATA_MANIFEST where it lists them
    L.banner("D5a.0 reference manifests at the freeze commit %s" % L.FREEZE)
    C.group("D5a.0 reused manifests")
    listed = DM["reused_frozen_files"]["v1b_files_sha256"]
    for rel in ("metrix/e1-v1b/DATA_MANIFEST.json", "metrix/e1-v1b/DAMAGE_MANIFEST.json",
                "metrix/e1-v1/DATA_MANIFEST.json", "metrix/e1-v1/DAMAGE_MANIFEST.json",
                "metrix/e1-pilot/DATA_MANIFEST.json"):
        b = L.git_show("%s:%s" % (L.FREEZE, rel))
        h = L.sha256_bytes(b)
        refs[rel] = json.loads(b.decode("utf-8"))
        if rel in listed:
            C.eq("%s sha256 == E2B DATA_MANIFEST reused_frozen_files.v1b_files_sha256" % rel, h, listed[rel])
            print("  %s sha256 %s (listed in the E2B DATA_MANIFEST: %s)" % (rel, h, listed[rel]))
        else:
            print("  %s sha256 %s (not listed in the E2B DATA_MANIFEST; used only to locate reference values)" % (
                rel, h))

    L.banner("D5a.1 smoke repository step-1 record (fresh clone)")
    root = L.fresh_clone("smoke")
    f = L.clone_facts(root)
    print("  clone %s: HEAD %s ; commits %d ; status %r" % (root, f["head"], f["commits"], f["status"]))
    s1 = L.load(root / "metrix/e2b/results/step1_record.json")
    C.eq("step1 frozen_commit == freeze commit", s1["frozen_commit"], L.FREEZE)
    files = s1["files"]
    print("  step1 files: %d ; input_sha256: %d (null: %s)" % (
        len(files), len(s1["data_generation"]["input_sha256"]),
        [k for k, v in s1["data_generation"]["input_sha256"].items() if v is None]))
    C.group("D5a.1 data files vs frozen references")
    n_cmp = n_bad = 0
    expected_ref = {fn: [("metrix/e2b/DATA_MANIFEST.json", ".files.%s.reference_canonical_sha256" % fn)]
                    for fn in E2B_FILES}
    expected_ref["general_dev.jsonl"].append(("metrix/e2b/DAMAGE_MANIFEST.json", ".d1.dev.reference_canonical_sha256"))
    expected_ref["d2_dev.jsonl"].append(("metrix/e2b/DAMAGE_MANIFEST.json", ".d2.dev.reference_canonical_sha256"))
    expected_ref["v1_d2_dev.jsonl"] = [("metrix/e2b/DAMAGE_MANIFEST.json", ".excluded_units.v1_and_v1b_dev")]
    expected_ref["v1_facts.jsonl"] = [("metrix/e1-v1b/DATA_MANIFEST.json", None)]
    expected_ref["pilot_facts.jsonl"] = [("metrix/e1-pilot/DATA_MANIFEST.json", None)]
    print("  %-20s %-66s %s" % ("file", "step1 canonical_sha256 (= byte_sha256?)", "reference location(s)"))
    for fn in sorted(files):
        v = files[fn]
        h = v["canonical_sha256"]
        C.ok("%s byte_sha256 == canonical_sha256 (file written canonically)" % fn, v["byte_sha256"] == h)
        locs = []
        for man, path in expected_ref.get(fn, []):
            hits = find_hash(refs[man], h)
            good = (path in hits) if path else bool(hits)
            locs.append("%s%s" % (man, (path if path else " " + ",".join(hits)) if good else " (NOT FOUND)"))
            n_cmp += 1
            n_bad += 0 if good else 1
            C.ok("%s == %s %s" % (fn, man, path or "(any field)"), good, "hash %s not at that location" % h)
        if fn not in expected_ref:
            C.ok("%s has a designated reference" % fn, False, "no reference location known to the auditor")
        print("  %-20s %s %-2s %s" % (fn, h, "=" if v["byte_sha256"] == h else "!=", " ; ".join(locs)))
    C.group("D5a.2 input hashes vs frozen references")
    print("  inputs (data_generation.input_sha256):")
    for k, h in sorted(s1["data_generation"]["input_sha256"].items()):
        if h is None:
            print("  %-28s None (skipped in the smoke: input_skip %s; E2-I13 smoke only)" % (k, s1["input_skip"]))
            C.eq("%s skipped only in smoke mode" % k, (s1["mode"], k in s1["input_skip"]["skipped"]), ("smoke", True))
            continue
        hits = {man: find_hash(obj, h) for man, obj in refs.items()}
        hits = {m: p for m, p in hits.items() if p}
        n_cmp += 1
        n_bad += 0 if hits else 1
        C.ok("input %s found in a frozen reference manifest" % k, bool(hits), "hash %s in no reference" % h)
        print("  %-28s %s -> %s" % (k, h, "; ".join("%s %s" % (m, ",".join(p[:3])) for m, p in hits.items())))
    C.group("D5a.3 generated files in the smoke work directory (my own sha256)")
    print("  directory %s (the smoke's <work>/data; listed: %s)" % (WORKDATA, sorted(p.name for p in WORKDATA.iterdir())))
    C.ok("no TEST file in <work>/data", not any(p.name in TEST_NAMES for p in WORKDATA.iterdir()))
    for fn in sorted(files):
        p = WORKDATA / fn
        if not p.exists():
            C.miss("%s in <work>/data" % fn)
            continue
        hb = L.sha256_file(p)
        hc = [L.sha256_bytes(b) for b in canon_file(p)]
        C.eq("%s: my byte sha256 == step1 byte_sha256" % fn, hb, files[fn]["byte_sha256"])
        C.ok("%s: my canonical re-serialization sha256 == step1 canonical_sha256" % fn,
             files[fn]["canonical_sha256"] in hc, "mine %s" % hc)
        print("  %-20s bytes %s ; canonical %s" % (fn, hb, "=" if hc[0] == hb else hc))
    # facts.jsonl against SPLIT_MANIFEST batches and the fact-id format; K anchor from the name log
    C.group("D5a.4 facts.jsonl vs SPLIT_MANIFEST (generated file)")
    SPLIT = L.frozen_json("SPLIT_MANIFEST.json")
    facts = [json.loads(x) for x in (WORKDATA / "facts.jsonl").read_text(encoding="utf-8").splitlines()]
    ids = [x["fact_id"] for x in facts]
    C.eq("facts: 320 rows, unique ids (DATA_MANIFEST facts.total)", (len(ids), len(set(ids))),
         (DM["facts"]["total"], DM["facts"]["total"]))
    cells = {}
    for x in facts:
        e, rel, st = L.fact_info(x["fact_id"])
        C.eq("%s: exposure / relation / stratum fields == fact_id" % x["fact_id"], (x["exposure"], x["relation"],
                                                                                    x["stratum"]), (e, rel, st))
        cells.setdefault((rel, st), {"learned": 0, "unread": 0})[e] += 1
    C.eq("8 cells x (30 learned + 10 unread) (DATA_MANIFEST facts.per_cell)", sorted(cells.values(), key=str),
         [{"learned": 30, "unread": 10}] * 8)
    for fn, ref, what in (("facts.jsonl", DM["facts_canonical_sha256"], "facts_canonical_sha256"),
                          ("pilot_facts.jsonl", DM["name_generation"]["preseed"]["pilot_facts_canonical_sha256"],
                           "name_generation.preseed.pilot_facts_canonical_sha256"),
                          ("v1_facts.jsonl", DM["name_generation"]["preseed"]["v1_facts_canonical_sha256"],
                           "name_generation.preseed.v1_facts_canonical_sha256")):
        rows = [json.loads(x) for x in (WORKDATA / fn).read_text(encoding="utf-8").splitlines()]
        h = L.sha256_bytes(L.canonical(rows).encode("utf-8"))
        C.eq("%s (%d facts): sha256 of the canonical JSON of the fact list == DATA_MANIFEST %s" % (fn, len(rows), what),
             h, ref)
        print("  %-18s %d facts ; canonical list sha256 %s ; DATA_MANIFEST %s %s" % (fn, len(rows), h, what, ref))
    C.eq("step1 name_log == DATA_MANIFEST name_generation.authoring_draws_per_cell", s1["name_log"],
         DM["name_generation"]["authoring_draws_per_cell"])
    for b in ("batch1", "batch2"):
        lst = SPLIT["batches"][b]
        C.eq("%s: 120 facts, all learned (E2-L-), in facts.jsonl order" % b,
             (len(lst), all(L.fact_info(x)[0] == "learned" for x in lst), lst == [x for x in ids if x in set(lst)]),
             (120, True, True))
        C.eq("%s sha256 (canonical JSON of the list) == SPLIT_MANIFEST %s_sha256" % (b, b),
             L.sha256_bytes(L.canonical(lst).encode("utf-8")), SPLIT["batches"]["%s_sha256" % b])
    C.eq("batch1 and batch2 disjoint, together every learned fact",
         (set(SPLIT["batches"]["batch1"]) & set(SPLIT["batches"]["batch2"]),
          sorted(SPLIT["batches"]["batch1"] + SPLIT["batches"]["batch2"])),
         (set(), sorted(x for x in ids if L.fact_info(x)[0] == "learned")))
    nl = {x["cell"]: x["target_pair"] for x in s1["name_log"]}
    print("  step1 name_log target_pair (answer token counts of the cell): %s" % nl)
    print("  (D1 A2i: the K of the DEV rows in the smoke reduction was 3 for capital natural and 6 for capital random)")
    C.eq("name_log capital cells' target pairs == the K seen in D1 (3, 6)", (nl["capital/natural"], nl["capital/random"]),
         ([3, 3], [6, 6]))

    L.banner("D5b no TEST data file in the three repositories")
    C.group("D5b no TEST data files")
    for name in ("smoke", "normal", "st23_coarse_jump"):
        r = root if name == "smoke" else L.fresh_clone(name)
        hist = L.all_history_paths(r)
        hits = [x for x in hist if x.rsplit("/", 1)[-1] in TEST_NAMES]
        C.eq("%s: no committed path named %s (all refs, every commit; %d paths)" % (name, "/".join(TEST_NAMES),
                                                                                  len(hist)), hits, [])
        _, out = L.sh(["git", "-C", str(r), "grep", "-l", "-E", "|".join(re.escape(x) for x in TEST_NAMES), "HEAD",
                       "--", "metrix/e2b/results", "metrix/e2b/audit", "metrix/e2b/gpu_trial", "metrix/e2b/smoke"],
                      show=False)
        where = [x.split(":", 1)[1] for x in out.split()]
        print("  %s: committed paths named %s: %s ; records mentioning the names: %s" % (
            name, "/".join(TEST_NAMES), hits, where))
        for w in where:
            d = L.load(r / w)
            lab = json.dumps(d.get("synthetic") or d.get("label") or d.get("kind") or "", ensure_ascii=False)
            synthetic = "SYNTHETIC" in json.dumps(d.get("synthetic", ""), ensure_ascii=False)
            if w.endswith(("st10_record.json", "st10_test_counts.json")):
                C.ok("%s %s labelled SYNTHETIC" % (name, w), synthetic)
            print("    %s: %s" % (w, lab[:160]))
        for tn in TEST_NAMES:
            if any(w.endswith("st10_record.json") for w in where):
                print("    %-19s %s: synthetic (a key of st10_record.json files: sha256 of the synthetic unit list; "
                      "no such file in any commit)" % (tn, name))
            else:
                print("    %-19s %s: absent (no file, no record)" % (tn, name))
        if name == "st23_coarse_jump":
            C.eq("st23: no record mentions the TEST file names", where, [])
        if name in ("smoke", "normal"):
            st = L.load(r / "metrix/e2b/results/st10_record.json")
            nu = L.load(r / "metrix/e2b/results/test_details/N.json")["units"]
            qs = [{"fact_id": x["fact_id"], "template_id": x["template_id"]} for x in nu["qa"]]
            ws = [{"domain": x["domain"], "doc_id": x["doc_id"], "n_w": x["n_w"]} for x in nu["d1"]]
            its = [{"item": x["item"]} for x in nu["d2"]]
            for fn, lst in (("test_qa.jsonl", qs), ("general_test.jsonl", ws), ("d2_test.jsonl", its)):
                b = ("\n".join(L.canonical(x) for x in lst) + "\n").encode("utf-8")
                C.eq("%s st10 files[%s] == sha256 of the synthetic unit list" % (name, fn), st["files"][fn],
                     L.sha256_bytes(b))
            C.ok("%s: test_details N labelled SYNTHETIC, d1 doc_ids 'synthetic-*'" % name,
                 "SYNTHETIC" in L.load(r / "metrix/e2b/results/test_details/N.json").get("synthetic", "") and
                 all(x["doc_id"].startswith("synthetic-") for x in nu["d1"]))
            print("    %s st10_record.files: %s" % (name, st["files"]))

    if not with_code:
        return n_cmp, n_bad
    L.banner("D5c the code of the smoke, the drills and the tests == the audited staged code")
    C.group("D5c code identity")
    for fn in TREE_FILES:
        txt = (L.REPO / fn).read_text(encoding="utf-8").splitlines()
        i = txt.index("$ git write-tree")
        C.ok("%s records git write-tree %s (one of the trees compared below)" % (fn, txt[i + 1]), txt[i + 1] in TREES)
    ids_by = {}
    for t, what in TREES.items():
        row = []
        for pth in CODE:
            rc, out = L.sh(["git", "-C", str(L.REPO), "rev-parse", "%s:%s" % (t, pth)], show=False)
            row.append(out.strip() if rc == 0 else None)
        ids_by[t] = row
        print("  tree %s (%s)" % (t, what))
        for pth, oid in zip(CODE, row):
            print("    %-58s %s" % (pth, oid))
    base = ids_by[L.TREE_EXPECTED]
    for t, row in ids_by.items():
        C.eq("tree %s code subtrees == %s's" % (t[:8], L.TREE_EXPECTED[:8]), row, base)
    _, idx = L.sh(["git", "-C", str(L.REPO), "write-tree"], show=False)
    C.eq("staged tree now", idx.strip(), L.TREE_EXPECTED)
    return n_cmp, n_bad


def main():
    ok_head = L.header("da_e2b_impl_r2_c_data.py (item D5)")
    C = L.Cmp("D5")
    n_cmp, n_bad = run_set(C)
    c, m, s = C.summary()
    print("  data hashes compared against frozen references: %d ; mismatched / not found: %d" % (n_cmp, n_bad))
    L.banner("D5 RESULT")
    good = m == 0 and s == 0 and ok_head
    print("  D5: %s (compared %d, mismatches %d, missing %d)" % ("一致" if good else "不一致", c, m, s))
    print("RESULT D5: %s" % ("PASS" if good else "BLOCK"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
