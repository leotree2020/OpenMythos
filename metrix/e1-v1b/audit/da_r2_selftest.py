# data-auditor round 2: self-test of the round-2 scripts (da_r2_a/b/c/d/e). Shows that each script reports a
# failure when its input is altered. Each script's source is read, one input is altered in memory by a source
# substitution, and the altered source is executed in memory (exec, stdout captured); no file is written and no
# Executor code is involved. A control run without alteration is executed first for each script.
import contextlib
import io
import os
import re

AUD = "/home/user/OpenMythos/metrix/e1-v1b/audit/"


def run(name, subs):
    src = open(AUD + name, encoding="utf-8").read()
    for old, new in subs:
        assert old in src, (name, old)
        src = src.replace(old, new, 1)
    buf = io.StringIO()
    code = 0
    with contextlib.redirect_stdout(buf):
        try:
            exec(compile(src, AUD + name + " (altered in memory)" if subs else AUD + name, "exec"), {"__name__": "__main__"})
        except SystemExit as e:
            code = e.code
    out = buf.getvalue()
    res = re.findall(r"^RESULT: .*$", out, re.M)
    fails = [l for l in out.splitlines() if re.search(r"\bFAIL\b|\bBAD\b|MISSING .*unclassified|^   (?:example term|NARROWED|draft claim)", l)]
    return code, res[-1] if res else None, fails


MUT = "\n__m = {}\n"
cases = [
    ("da_r2_a_hashes.py", "frozen DATA_MANIFEST sha256 replaced by zeros",
     [('print("   PROTOCOL_FROZEN sha256 lines parsed: %d" % len(frozen))',
       'frozen["metrix/e1-v1/DATA_MANIFEST.json"] = "0" * 64\nprint("   PROTOCOL_FROZEN sha256 lines parsed: %d" % len(frozen))')]),
    ("da_r2_b_quotes.py", "one character changed inside the ST9 quote of the draft",
     [('draft = git_blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")',
       'draft = git_blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md").replace("设备全名与首次记录不同 →", "设备全名和首次记录不同 →", 1)')]),
    ("da_r2_c_reported.py", "'PPL_degradation%' and 'G-D5 pairs' removed from the v1b list",
     [('ts_text = blob(":metrix/e1-v1b/TARGET_SPACE.json")',
       'ts_text = blob(":metrix/e1-v1b/TARGET_SPACE.json").replace(" and PPL_degradation%", "", 1).replace("G-D5 pairs; ", "", 1)')]),
    ("da_r2_d_interpretations.py", "draft step 11 '> 1.5 ×' changed to '≥ 1.5 ×'; step 2 '0.80' changed to '0.85'",
     [('draft = blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md")',
       'draft = blob(":metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md").replace("任一 TEST 值 > 1.5 × DEV 值", "任一 TEST 值 ≥ 1.5 × DEV 值", 1).replace("> 0.80 × 总显存", "> 0.85 × 总显存", 1)')]),
    ("da_r2_e_section_v.py", "section V margin 0.0183 changed to 0.0184 in the staged draft",
     [('d_idx = blob(":" + DP)', 'd_idx = blob(":" + DP).replace("余量 0.0183(0.05", "余量 0.0184(0.05", 1)')]),
]
print("# data-auditor round 2: self-test of the round-2 scripts (in-memory alterations; no file written)")
all_ok = True
for name, what, subs in cases:
    c0, r0, f0 = run(name, [])
    c1, r1, f1 = run(name, subs)
    print("\n== %s" % name)
    print("   control (no alteration): exit %s; %s; failure lines %d" % (c0, r0, len(f0)))
    print("   altered (%s): exit %s; %s; failure lines %d" % (what, c1, r1, len(f1)))
    for l in f1[:8]:
        print("      " + l.strip()[:200])
    detected = (r1 is not None and r1 != r0) and len(f1) > len(f0)
    print("   alteration detected: %s" % detected)
    all_ok = all_ok and detected
print("\nRESULT: %s" % ("OK (every alteration detected)" if all_ok else "NOT OK"))
