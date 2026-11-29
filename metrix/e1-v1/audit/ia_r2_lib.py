# Data-auditor helpers for E1-V1 IMPLEMENTATION stage A, round 2 (review object: git index tree
# 7c1b34414769afa7555b2ce2ac8ae033467211f8, HEAD dd91cab249d0b87467be2e68af56853659fd7b30).
# Written by the data-auditor; independent of the Executor's code (nothing of metrix/e1-v1/src, metrix/e1-v1/tests,
# metrix/e1-v1/reports or metrix/e1-pilot is imported, called or copied). Re-uses only the auditor's own round-1
# helpers (ia_lib.py, ia_3_leakage.py, ia_5_testpaths.py), whose sha256 are checked against the round-1 run log.
import hashlib
import json
import os
import re
import subprocess

AUDIT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(AUDIT, "..", "..", ".."))
V1 = os.path.join(REPO, "metrix", "e1-v1")
SCRATCH = "/tmp/claude-0/-home-user-OpenMythos/f18fe690-a61b-5ff9-ae8e-2ef1e980ae8e/scratchpad"
GEN3 = os.path.join(SCRATCH, "gen3")                                    # the Executor's round-2 generation
GEN1 = os.path.join(SCRATCH, "gen1")                                    # the Executor's round-1 generation
MINE = os.path.join(SCRATCH, "audit_tmp_impl_a_round1", "gen")          # the auditor's own round-1 regeneration
R1_INPUTS = os.path.join(SCRATCH, "audit_tmp_impl_a_round1", "inputs")  # the auditor's own round-1 downloads
R1_LISTING = os.path.join(SCRATCH, "audit_tmp_impl_a_listing_round1.txt")
R1_STDOUT = os.path.join(AUDIT, "stdout", "impl_a")
TMP_R2 = os.path.join(AUDIT, "tmp_impl_a_r2")
FREEZE = "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
TREE_R1 = "6f7972fd1747ff0754032df3ca998c93d6d88263"
TREE_R2 = "7c1b34414769afa7555b2ce2ac8ae033467211f8"
REVIEW_DIR = os.path.join(V1, "reviews", "tree-" + TREE_R2)

FILES10 = ["facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
           "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl", "pilot_facts.jsonl"]
NINE = FILES10[:9]
TEST_FILE_NAMES = ["test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl"]
FROZEN_FILES = ["METRIX_E1V1_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DOSE_SPACE.json",
                "DAMAGE_MANIFEST.json"]


def git(*args, text=False):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, check=True, text=text).stdout


def blob_at_freeze(name):
    return git("cat-file", "blob", "%s:metrix/e1-v1/%s" % (FREEZE, name))


def frozen_json(name):
    """A manifest as it is in the freeze commit; the caller checks that the working tree has the same bytes."""
    return json.loads(blob_at_freeze(name).decode("utf-8"))


def sha(b):
    return hashlib.sha256(b).hexdigest()


def pf_text():
    with open(os.path.join(V1, "PROTOCOL_FROZEN"), encoding="utf-8") as f:
        return f.read()


def pf_freeze_commit(text):
    m = re.search(r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|", text)
    return m.group(1) if m else None


def round1_script_shas():
    """sha256 of the auditor's round-1 scripts as recorded in the round-1 run log."""
    out = {}
    with open(os.path.join(R1_STDOUT, "ia_run_log.txt"), encoding="utf-8") as f:
        for line in f:
            m = re.match(r"([0-9a-f]{64})  metrix/e1-v1/audit/(\S+)$", line.strip())
            if m:
                out[m.group(2)] = m.group(1)
    return out
