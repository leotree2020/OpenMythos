"""data-auditor, implementation work commit 1, round 2 (staged tree 6675008b on HEAD 98d254d0), item E: no TEST.

 E1. No test_qa.jsonl, general_test.jsonl or d2_test.jsonl (file names) in the drill and smoke work directories
     (round 2: drills_r2/<name>, smoke_r2, gt_smoke_r2) nor in my fresh clones of the drill bundles.
 E2. No MMLU all/test parquet in the inputs directory and none on this file system (file-name search only);
     no model weight file in the inputs (qwen_model holds config.json only).
 E3. input_skip (E2-I13): every JSON record in the three drill clones, the smoke repositories of the work
     directories and reports/impl/wc1_smoke/smoke_report.json that has a key "input_skip": its value names only
     d2_test_source, the record is a smoke record, and step1_record data_generation.input_sha256.d2_test_source is
     null; the --skip-input option appears only in smoke commands (reports/impl/*.txt, drills/normal_smoke_stdout.txt).
     The E2-I13 text is printed (read as text from metrix/e2/src/metrix_e2/interpretations.py; nothing imported).
 E4. The synthetic TEST stage of the normal drill holds no TEST content: st10_record and test_details are labelled
     SYNTHETIC / SMOKE; the three st10 "files" sha256 are recomputed as sha256 of the canonical JSONL of the
     synthetic unit lists in test_details/N.json (QA: {fact_id, template_id}; D1: {domain, doc_id, n_w}; D2: {item});
     the QA units carry no question text; the TEST templates named are the frozen v1b TEST templates of each
     fact's relation; the trial's TEST code path ran on the DEV files.
 E6. (round 2) The smoke's TEST-generator refusal: in reports/impl/wc1_smoke/smoke_report.json, in the drill clones'
     smoke reports and in the steps 10-12 experiment record's Actual.smoke_refusals, refusals.test_generator has
     refused true, out_exists false and stop_record_exists false, its command carries --out and --stop-record, its
     return code is not 0 and its stdout says RESULT: FAIL; the --out and --stop-record paths named in the commands
     do not exist on disk now.
 E5. eval_sets.jsonl: rows counted by the row-prefix bytes only (per domain and split; no test row decoded or
     parsed), vs step1_record data_generation.eval_sets_rows_by_domain_split.

My own code only; no Executor code imported, called or copied. Standard library; CPU only; no TEST data read. Run:
  /usr/bin/env python3 -I -B /home/user/OpenMythos/metrix/e2/audit/da_impl_r2_e_notest.py
"""
import hashlib
import json
import os
import platform
import re
import socket
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_impl_r2_lib as L  # noqa: E402  (data-auditor's own library)

S = "/tmp/claude-0/s/126974184287/scratchpad"
DRILLS = ["normal", "declined", "no_forgetting"]
CLONES = L.WORK + "/clones"
WORKDIRS = [S + "/drills_r2/" + n for n in DRILLS] + [S + "/smoke_r2", S + "/gt_smoke_r2"]
TEST_NAMES = ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"]
PREFIX = re.compile(rb'^\{"domain": "([^"\\]*)", "split": "([^"\\]*)", ')
FAILS = []
N = [0]


def cmp(label, got, want, width=96):
    N[0] += 1
    ok = got == want
    if not ok:
        FAILS.append(label)
    g = got if len(str(got)) < 110 else str(got)[:110] + "..."
    print(f"  {label:<{width}} {g}  {'== expected' if ok else 'MISMATCH; expected: ' + str(want)[:300]}")
    return ok


def sh(cmd):
    p = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    print("  $ " + cmd)
    out = p.stdout.rstrip("\n")
    for line in out.split("\n") if out else []:
        print("    " + line)
    print("    (exit %d, %d lines)" % (p.returncode, len(out.split("\n")) if out else 0))
    return [x for x in out.split("\n") if x]


def canon_jsonl_sha(rows):
    return hashlib.sha256("".join(L.canon(r) + "\n" for r in rows).encode("utf-8")).hexdigest()


def walk_key(o, key, path=""):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield path + "." + k, v
            yield from walk_key(v, key, path + "." + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk_key(v, key, "%s[%d]" % (path, i))


def main():
    print("data-auditor impl r2 item E (no TEST); host", socket.gethostname(), "; python", platform.python_version(),
          "; standard library, CPU only; no model, no TEST data")
    print("repository HEAD", L.git(L.REPO, "rev-parse", "HEAD").decode().strip(), "; staged tree", L.staged_tree(L.REPO))

    # ------------------------------------------------------------------ E1
    print("\n== E1. TEST data file names in the work directories and the clones")
    for d in WORKDIRS + [CLONES]:
        hits = sh("find %s \\( -name test_qa.jsonl -o -name general_test.jsonl -o -name d2_test.jsonl \\) -print" % d)
        cmp("TEST data files under %s" % d, hits, [])
    for d in WORKDIRS:
        if os.path.isdir(d + "/data"):
            cmp("%s/data holds only the 10 non-TEST files + LABEL.txt" % d, sorted(os.listdir(d + "/data")),
                sorted(["LABEL.txt", "anchor_text.jsonl", "candidates.json", "d2_dev.jsonl", "dev_qa.jsonl", "facts.jsonl",
                        "general_dev.jsonl", "pilot_facts.jsonl", "train_F.jsonl", "v1_d2_dev.jsonl", "v1_facts.jsonl"]))

    # ------------------------------------------------------------------ E2
    print("\n== E2. MMLU test parquet and model weights")
    inputs = sh("find %s/inputs -type f -not -path '*/.cache/*' | sort" % S)
    cmp("input files (outside .cache)", [x.replace(S + "/inputs/", "") for x in inputs],
        ["anchor_source/data/sample-100BT/train/shard_00000.parquet", "d2_source/all/validation-00000-of-00001.parquet",
         "parcae_tokenizer/tokenizer.json", "qwen_model/config.json", "qwen_tokenizer/merges.txt",
         "qwen_tokenizer/tokenizer.json", "qwen_tokenizer/tokenizer_config.json", "qwen_tokenizer/vocab.json"])
    allpq = sh("find / -xdev \\( -path /proc -o -path /sys -o -path '*/site-packages' \\) -prune -o -type f -name '*.parquet' -print 2>/dev/null | sort")
    cmp("parquet files on this file system (outside Python site-packages) named test* or in a directory test/",
        [x for x in allpq if os.path.basename(x).startswith("test") or "/test/" in x], [])
    cmp("parquet files outside site-packages: only the anchor shard and MMLU all/validation copies",
        sorted(set(os.path.basename(x) for x in allpq)), ["shard_00000.parquet", "validation-00000-of-00001.parquet"])
    sp = sh("find / -xdev \\( -path /proc -o -path /sys \\) -prune -o -type f -name '*.parquet' -path '*/site-packages/*' -print 2>/dev/null | sed 's#.*/site-packages/##' | sort")
    cmp("parquet files inside site-packages are library test fixtures (pyarrow/tests/...), not MMLU",
        [x for x in sp if not x.startswith("pyarrow/tests/")], [])
    hits = sh("find %s/inputs -type f \\( -name '*.safetensors' -o -name '*.bin' -o -name '*.pt' -o -name '*.pth' \\) -print" % S)
    cmp("model weight files in the inputs", hits, [])

    # ------------------------------------------------------------------ E3
    print("\n== E3. input_skip (E2-I13)")
    with open(L.REPO + "/metrix/e2/src/metrix_e2/interpretations.py", encoding="utf-8") as f:
        src = f.read()
    m = re.search(r'\{"id": "E2-I13".*?"reason": "[^"]*"\}', src, re.S)
    text = re.sub(r'"\s*\n\s*"', "", m.group(0)) if m else None
    print("  E2-I13 entry (text of interpretations.py, staged):", text)
    roots = [os.path.join(CLONES, n) for n in DRILLS] + [d + "/smoke_repo" for d in WORKDIRS if os.path.isdir(d + "/smoke_repo")]
    found = []
    for root in roots:
        for dp, dn, fn in os.walk(root):
            if "/.git" in dp or "test_details" in dp:
                continue
            for x in fn:
                if not x.endswith(".json"):
                    continue
                p = os.path.join(dp, x)
                try:
                    o = L.load(p)
                except (ValueError, UnicodeDecodeError):
                    continue
                for path, v in walk_key(o, "input_skip"):
                    found.append((p, path, v, o.get("mode") if isinstance(o, dict) else None))
    found.append((L.REPO + "/metrix/e2/reports/impl/wc1_smoke/smoke_report.json", ".input_skip",
                  L.load(L.REPO + "/metrix/e2/reports/impl/wc1_smoke/smoke_report.json")["input_skip"],
                  L.load(L.REPO + "/metrix/e2/reports/impl/wc1_smoke/smoke_report.json")["mode"]))
    vals = Counter()
    bad = []
    for p, path, v, mode in found:
        skipped = v["skipped"] if isinstance(v, dict) else v
        vals[json.dumps(v, ensure_ascii=False, sort_keys=True)] += 1
        if skipped != ["d2_test_source"] or mode != "smoke":
            bad.append((p, path, v, mode))
    print("  records with input_skip:", len(found), "; distinct values:")
    for k, c in sorted(vals.items()):
        print("    %4d x %s" % (c, k))
    cmp("input_skip values other than d2_test_source, or in a non-smoke record", bad, [])
    for n in DRILLS:
        s1 = L.load(os.path.join(CLONES, n, "metrix/e2/results/step1_record.json"))
        cmp("%s step1_record input_skip" % n, s1["input_skip"], {"note": "E2-I13: smoke only", "skipped": ["d2_test_source"]})
        cmp("%s step1_record data_generation.input_sha256.d2_test_source (not hashed, not read)" % n,
            s1["data_generation"]["input_sha256"]["d2_test_source"], None)
    lines = []
    for p in ("reports/impl/wc1_smoke.txt", "reports/impl/wc1_gpu_trial_smoke.txt", "reports/impl/drills/normal_smoke_stdout.txt"):
        with open(L.REPO + "/metrix/e2/" + p, encoding="utf-8") as f:
            for i, line in enumerate(f, 1):
                if "--skip-input" in line and "run_e2.py" in line:
                    lines.append((p, i, line.strip()))
    for p, i, line in lines:
        print("  %s:%d: %s" % (p, i, line[:260]))
    cmp("--skip-input only in smoke commands ('run_e2.py smoke' or 'gpu-trial --smoke')",
        [x for x in lines if not re.search(r"run_e2\.py (smoke|gpu-trial --smoke) ", x[2])], [])
    # round 2: the new E2-I13 text says the smoke records that name the inputs record the skip in their field
    # input_skip; check: the text says so, and every JSON record (clones, smoke repositories) that names the inputs
    # (a key input_sha256 anywhere) has a key input_skip naming d2_test_source
    cmp("E2-I13 text names the field input_skip (round-1 wording observation)", bool(text and "input_skip" in text
        and "deviation" not in text.split("work commit 1 round 1")[0]), True)
    named, without = 0, []
    for root in roots:
        for dp, dn, fn in os.walk(root):
            if "/.git" in dp or "test_details" in dp:
                continue
            for x in fn:
                if x.endswith(".json"):
                    p = os.path.join(dp, x)
                    try:
                        o = L.load(p)
                    except (ValueError, UnicodeDecodeError):
                        continue
                    if any(True for _ in walk_key(o, "input_sha256")):
                        named += 1
                        if not any(True for _ in walk_key(o, "input_skip")):
                            without.append(p)
    print("  records naming the inputs (key input_sha256):", named)
    cmp("records naming the inputs without an input_skip field", without, [])

    # ------------------------------------------------------------------ E4
    print("\n== E4. the synthetic TEST stage (normal) holds no TEST content")
    e2 = os.path.join(CLONES, "normal", "metrix", "e2")
    st = L.load(e2 + "/results/st10_record.json")
    print("  st10_record label / synthetic:", st["label"], "/", st["synthetic"])
    print("  st10_record synthetic_units:", st["synthetic_units"])
    nd = L.load(e2 + "/results/test_details/N.json")
    u = nd["units"]
    qa = [{"fact_id": x["fact_id"], "template_id": x["template_id"]} for x in u["qa"]]
    d1 = [{"domain": x["domain"], "doc_id": x["doc_id"], "n_w": x["n_w"]} for x in u["d1"]]
    d2 = [{"item": x["item"]} for x in u["d2"]]
    cmp("st10 files test_qa.jsonl = sha256(canonical JSONL of the N QA units {fact_id, template_id})", canon_jsonl_sha(qa), st["files"]["test_qa.jsonl"])
    cmp("st10 files general_test.jsonl = sha256(canonical JSONL of the N D1 units {domain, doc_id, n_w})", canon_jsonl_sha(d1), st["files"]["general_test.jsonl"])
    cmp("st10 files d2_test.jsonl = sha256(canonical JSONL of the N D2 units {item})", canon_jsonl_sha(d2), st["files"]["d2_test.jsonl"])
    keys = Counter(k for x in u["qa"] for k in x)
    cmp("QA unit keys (no question text)", sorted(keys), ["K", "answer_index", "correct", "fact_id", "prediction", "scores", "template_id", "top2_gap"])
    tm = json.loads(L.git(L.REPO, "show", L.V1B_FREEZE + ":metrix/e1-v1b/SPLIT_MANIFEST.json"))["templates"]
    facts = {f["fact_id"]: f for f in (json.loads(x) for x in open(S + "/drills_r2/normal/data/facts.jsonl", encoding="utf-8"))}
    fids = list(dict.fromkeys(x["fact_id"] for x in qa))
    want = [{"fact_id": f, "template_id": t["template_id"]} for f in fids for t in tm
            if t["set"] == "TEST" and t["relation"] == facts[f]["relation"]]
    cmp("QA units = each fact x the v1b TEST templates of its relation (template ids only)", qa, want)
    labels = set()
    for fn in sorted(os.listdir(e2 + "/results/test_details")):
        o = L.load(e2 + "/results/test_details/" + fn)
        labels.add((o.get("label"), o.get("synthetic", "")[:9]))
    cmp("test_details labels (label, synthetic prefix)", sorted(labels), [("SMOKE — NOT A RESULT", "SYNTHETIC")])
    tr = L.load(e2 + "/gpu_trial/trial_record.json")
    cmp("trial test_code_path files (DEV files in place of TEST files)", tr["test_code_path"]["files"],
        {"d1": "general_dev.jsonl", "d2": "d2_dev.jsonl", "qa": "dev_qa.jsonl"})

    # ------------------------------------------------------------------ E6
    print("\n== E6. the smoke's TEST-generator refusal wrote neither --out nor the stop file")
    srcs = [("reports/impl/wc1_smoke/smoke_report.json", L.load(L.REPO + "/metrix/e2/reports/impl/wc1_smoke/smoke_report.json")["refusals"]["test_generator"])]
    for n in DRILLS:
        e2 = os.path.join(CLONES, n, "metrix", "e2")
        if os.path.exists(e2 + "/smoke/smoke_report.json"):
            sr = L.load(e2 + "/smoke/smoke_report.json")
            if "refusals" in sr:
                srcs.append(("%s clone smoke/smoke_report.json" % n, sr["refusals"]["test_generator"]))
            else:
                print("  %s clone smoke/smoke_report.json: no refusals (stop %s before step 10; steps 10-11 not run)" % (
                    n, (sr.get("stop") or {}).get("code")))
                cmp("%s: a smoke report without refusals has a stop before step 10" % n,
                    (sr.get("stop") or {}).get("code"), "ST25")
        else:
            print("  %s clone: no smoke report (last pushed commit is the drill input)" % n)
        for x in sorted(os.listdir(e2 + "/results")):
            if x.startswith("experiment_record_steps10-12"):
                act = L.load(e2 + "/results/" + x)["template"]["Actual"]
                srcs.append(("%s clone %s Actual.smoke_refusals" % (n, x), act["smoke_refusals"]["test_generator"]))
    for label, tg in srcs:
        cmd = tg["command"]
        out_p = cmd[cmd.index("--out") + 1] if "--out" in cmd else None
        stop_p = cmd[cmd.index("--stop-record") + 1] if "--stop-record" in cmd else None
        print("  %s: returncode %s, reason %r, --out %s, --stop-record %s" % (label, tg["returncode"], tg.get("reason", "")[:60], out_p, stop_p))
        cmp("%s: refused / out_exists / stop_record_exists" % label,
            (tg.get("refused"), tg.get("out_exists"), tg.get("stop_record_exists")), (True, False, False))
        cmp("%s: command has --out and --stop-record (the stop record is required)" % label,
            (out_p is not None, stop_p is not None), (True, True))
        cmp("%s: returncode != 0, stdout RESULT: FAIL" % label, (tg["returncode"] != 0, tg["stdout"].strip()), (True, "RESULT: FAIL"))
        cmp("%s: --out and --stop-record paths absent on disk now" % label,
            (os.path.exists(out_p) if out_p else None, os.path.exists(stop_p) if stop_p else None), (False, False))

    # ------------------------------------------------------------------ E5
    print("\n== E5. eval_sets.jsonl rows by prefix only")
    es = L.REPO + "/research/mini_mythos/stage1/results/r1/eval_sets.jsonl"
    cnt = Counter()
    with open(es, "rb") as f:
        for line in f:
            mm = PREFIX.match(line)
            cnt["%s/%s" % (mm.group(1).decode(), mm.group(2).decode()) if mm else "no prefix"] += 1
    print("  row counts by prefix:", dict(sorted(cnt.items())))
    s1 = L.load(os.path.join(CLONES, "normal", "metrix/e2/results/step1_record.json"))
    cmp("prefix counts = step1_record data_generation.eval_sets_rows_by_domain_split", dict(cnt),
        s1["data_generation"]["eval_sets_rows_by_domain_split"])

    print("\n  comparisons", N[0], "; mismatches", len(FAILS))
    print("\nITEM E RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + "; ".join(FAILS))


if __name__ == "__main__":
    main()
