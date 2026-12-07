"""data-auditor, E2B implementation-ruling patch, round 1, item R4: the five frozen files and PROTOCOL_FROZEN. Their
blobs in the staged tree equal those at the freeze commit 89c64b0 (PROTOCOL_FROZEN: at c97a87e); the sha256 of each
staged blob equals the value PROTOCOL_FROZEN records; the working-tree bytes give the same sha256.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_e2b_ruling_r1_lib as L  # noqa: E402

V = L.Verdicts()
T = L.REVIEWED_TREE
FIVE = [L.E2B + "/" + n for n in ("METRIX_E2B_PROTOCOL.md", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json",
                                  "DAMAGE_MANIFEST.json", "ARM_SPACE.json")]
PF = L.E2B + "/PROTOCOL_FROZEN"
print("# R4 -- frozen files in the staged tree %s. Host vm (CPU only)." % T)
print()
L.sh(["git", "write-tree"])
L.sh(["git", "rev-parse", L.FREEZE, L.FROZEN_MARK])
L.sh(["git", "diff", "--stat", L.FREEZE, T, "--", *FIVE])
L.sh(["git", "diff", "--stat", L.FROZEN_MARK, T, "--", PF])
L.sh(["git", "log", "--format=%h %s", L.FREEZE + "..HEAD", "--", *FIVE, PF])

pf_text = L.blob_bytes(T, PF).decode("utf-8")
recorded = dict((p, h) for h, p in re.findall(r"^([0-9a-f]{64})  (metrix/e2b/\S+)$", pf_text, flags=re.M))
print("sha256 recorded in PROTOCOL_FROZEN for metrix/e2b/:", recorded)
V.add("PROTOCOL_FROZEN records a sha256 for each of the five files", sorted(recorded) == sorted(FIVE))
V.add("PROTOCOL_FROZEN names the freeze commit 89c64b0 in full", L.FREEZE in pf_text)
print()
print("%-40s %-42s %-42s %-64s %s" % ("file", "blob (staged)", "blob (freeze)", "sha256 (staged blob)", "worktree"))
for p in FIVE + [PF]:
    ref = L.FROZEN_MARK if p == PF else L.FREEZE
    bs, bf = L.blob_id(T, p), L.blob_id(ref, p)
    h = L.sha256(L.blob_bytes(T, p))
    with open(os.path.join(L.ROOT, p), "rb") as f:
        hw = L.sha256(f.read())
    print("%-40s %-42s %-42s %s %s" % (p.split("/")[-1], bs, bf, h, "=" if hw == h else "!="))
    V.add("%s: staged blob = blob at %s" % (p, ref[:7]), bs == bf and bs is not None)
    V.add("%s: working-tree sha256 = staged blob sha256" % p, hw == h)
    if p != PF:
        V.add("%s: sha256 = PROTOCOL_FROZEN's record" % p, recorded.get(p) == h, h)
    else:
        print("  PROTOCOL_FROZEN sha256: %s" % h)
# PROTOCOL_FROZEN is first introduced at c97a87e and not changed since
L.sh(["git", "log", "--format=%H %s", "--", PF])
V.add("PROTOCOL_FROZEN: last commit that changed it is c97a87e",
      L.git("log", "-1", "--format=%H", "--", PF).strip() == L.FROZEN_MARK)
print()
print("the five sha256 (staged blobs):")
for p in FIVE:
    print("  %s  %s" % (L.sha256(L.blob_bytes(T, p)), p))
print()
ok = V.summary("R4")
