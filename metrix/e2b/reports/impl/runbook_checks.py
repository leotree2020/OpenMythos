#!/usr/bin/env python3
"""Checks behind statements of metrix/e2b/RUNBOOK_A100_E2B.md (original message part C6), read-only:

1. the branch rules of metrix-e2 (gh api rules/branches/metrix-e2; RUNBOOK opening item 3);
2. the freeze tag metrix-e2b-frozen on the remote (git ls-remote; opening item 4);
3. the boot script metrix/e1-v1b/scripts/owner_setup_a100.sh: the same git blob on metrix-e2 (HEAD) and on the v1b
   branch the one-line boot command downloads from (3.0 (a)); used unchanged;
4. file-name conflicts: every repository path the E2B run writes (the code's constants: record.RESULTS_REL,
   record.GPU_TRIAL_REL, testgate's ST10 / marker / result / details paths, the approvals directory, the data-auditor's
   files named by the RUNBOOK) is listed with `git ls-files` (no tracked file there may exist yet: none expected) and
   with `git check-ignore -v` (no ignore rule may hide it: no output expected); the approval sequence numbers in use;
5. placeholders: every fenced code block of the RUNBOOK (the commands to paste or send) is searched for '<...>' and for
   the boot script's placeholders '<github-user-name>' / '<commit-email>'; the git identity of 3.0 (b) (1);
6. pending(): the interpretations still open (the TEST commands refuse while it is non-empty; opening item 2).

Run from the repository root: python3 -I metrix/e2b/reports/impl/runbook_checks.py
"""
import re
import subprocess
import sys
from pathlib import Path

RUNBOOK = Path("metrix/e2b/RUNBOOK_A100_E2B.md")
FREEZE = "89c64b089e7917541cfb36f6dc6daad5dfad1f1d"
BOOT = "metrix/e1-v1b/scripts/owner_setup_a100.sh"
V1B_BRANCH = "metrix-e1-v1b-protocol-v1"
problems = []


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    print("$ " + " ".join(cmd))
    out = (p.stdout + p.stderr).rstrip("\n")
    if out:
        print(out)
    print("exit=%d" % p.returncode)
    return p


print("1. branch rules of metrix-e2")
p = run(["gh", "api", "repos/leotree2020/OpenMythos/rules/branches/metrix-e2", "--jq", "[.[] | .type] | sort"])
if p.returncode != 0 or p.stdout.strip() != '["deletion","non_fast_forward"]':
    problems.append("branch rules: %r" % p.stdout.strip())

print("\n2. the freeze tag")
p = run(["git", "ls-remote", "origin", "refs/tags/metrix-e2b-frozen", "refs/heads/metrix-e2"])
print("   tag pushed: %s" % ("refs/tags/metrix-e2b-frozen" in p.stdout))
if "refs/tags/metrix-e2b-frozen" in p.stdout and FREEZE not in p.stdout:
    problems.append("the tag does not point at the freeze commit")

print("\n3. the boot script")
run(["git", "fetch", "-q", "origin", V1B_BRANCH])
a = run(["git", "rev-parse", "HEAD:" + BOOT]).stdout.strip()
b = run(["git", "rev-parse", "FETCH_HEAD:" + BOOT]).stdout.strip()
run(["git", "log", "-1", "--format=%H %cI", "--", BOOT])
print("   same blob on metrix-e2 and %s: %s" % (V1B_BRANCH, a == b))
if a != b:
    problems.append("boot script blobs differ")

print("\n4. file-name conflicts (paths the E2B run writes into the repository)")
sys.path.insert(0, "metrix/e2b/src")
from metrix_e2b import approvals as AP  # noqa: E402
from metrix_e2b import record as R  # noqa: E402
from metrix_e2b import testgate as TG  # noqa: E402
written = [R.RESULTS_REL + "/", R.GPU_TRIAL_REL + "/", TG.ST10_RECORD_REL, TG.MARKER_REL, TG.RESULT_REL,
           TG.TEST_DETAILS_REL, TG.SELECTION_REL, TG.N_DEV_REL, TG.AUDITOR_COUNTS_REL,
           "metrix/e2b/audit/st10_d1_test_exclusions.json", "metrix/e2b/audit/stdout/",
           "metrix/e2b/audit/termination_check.formal.py", "metrix/e2b/audit/termination_check.formal.txt",
           "metrix/e2b/audit/termination_check.formal.md", "metrix/e2b/audit/termination_check.formal.json",
           "metrix/e2b/results/command_output/"]
print("   paths:", written)
p = run(["git", "ls-files", "--"] + [w.rstrip("/") for w in written] + ["metrix/e2b/audit/termination_check.*",
                                                                          "metrix/e2b/audit/st10_*"])
if p.stdout.strip():
    problems.append("tracked files where the run writes: %s" % p.stdout.split())
probe = [w + "x.json" if w.endswith("/") else w for w in written]
p = run(["git", "check-ignore", "-v", "--no-index"] + probe)
if p.stdout.strip():
    problems.append("ignored paths: %s" % p.stdout.split("\n"))
p = run(["git", "ls-files", "--", AP.APPROVALS_REL])
nums = sorted(int(m.group(1)) for m in (re.match(r"(\d\d)_", Path(f).name) for f in p.stdout.split()) if m)
print("   approval sequence numbers in use: %s; the next is %02d (02_gpu_rental.md in the RUNBOOK)" % (
    nums, max(nums) + 1))
if max(nums) + 1 != 2:
    problems.append("the next approval number is not 02")

print("\n5. placeholders in the RUNBOOK's fenced code blocks")
inside, n_blocks, n_lines, hits = False, 0, 0, []
for i, line in enumerate(RUNBOOK.read_text(encoding="utf-8").split("\n"), 1):
    if line.strip().startswith("```"):
        inside = not inside
        n_blocks += inside
        continue
    if inside:
        n_lines += 1
        for m in re.finditer(r"<[^<>\n]*>", line):
            hits.append((i, m.group(0)))
print("   %d code blocks, %d lines; '<...>' found: %s" % (n_blocks, n_lines, hits))
literal = {(i, s) for i, s in hits if s == "<set>"}    # sed 's/=.*/=<set>/' in 3.2a: the literal text written to env.txt
print("   of these, literal text (not a placeholder): %s" % sorted(literal))
if set(hits) - literal:
    problems.append("placeholders in code blocks: %s" % sorted(set(hits) - literal))
text = RUNBOOK.read_text(encoding="utf-8")
for s in ("<github-user-name>", "<commit-email>"):
    print("   %s in the RUNBOOK: %d" % (s, text.count(s)))
    if text.count(s):
        problems.append(s)
ident = ['git config user.name "leotree2020"', 'git config user.email "useki303@gmail.com"']
print("   git identity lines present: %s" % [text.count(x) for x in ident])
if [text.count(x) for x in ident] != [1, 1]:
    problems.append("git identity lines")

print("\n6. interpretations")
from metrix_e2b import interpretations as I  # noqa: E402
print("   pending(): %s" % I.pending())
print("   pending_problem(): %s" % I.pending_problem())

print("\nproblems: %s" % (problems or "none"))
print("RESULT: %s" % ("FAIL" if problems else "PASS"))
sys.exit(1 if problems else 0)
