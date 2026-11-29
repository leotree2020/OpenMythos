"""The TEST generator of METRIX E1-V1 (protocol v1 section 10 step 10; sections 2.3, 7.2, 3, 9.5, 13 ST10, ST13, 16).

Before anything is generated (no TEST row is read or decoded before these hold): the code is committed
(testgate.code_commit); the checkout and the commit and push preconditions of the ST10 record
(testgate.check_commit_preconditions); no ST10 record exists (testgate.refuse_if_st10_record: TEST is generated once);
the TestAuthorization (testgate.authorize: no PENDING interpretation, the Gate 0, Gate D and selection freeze records
committed and pushed, the Owner approval of test_generation pushed); --out outside the repository and without TEST
files; ST12 for the inputs and the data directory (data.verify). In the current state of the implementation the
authorization refuses (no Gate 0, Gate D or selection freeze record and no approval is committed and pushed; since
the ruling on stage B no interpretation is PENDING).

Then: test_qa.jsonl (every fact x the TEST templates of its relation, fact order then template order; protocol 2.3),
general_test.jsonl and d2_test.jsonl (damage_data.build_d1_test, build_d2_test: 7.2 with the exclusions of 3; too few
units -> ST10) are written to --out; the TEST part of the leakage checks runs (leakage.run_test_part: counts only);
the ST10 record is written (testgate.write_st10_record) and committed and pushed (that path only). The data-auditor's
L6 / L8 TEST counts and the TEST evaluation follow outside this command. A push refused after generation: TEST counts
as generated (the record in the working tree refuses any further generation), BLOCKED, the Owner decides (C1 ruling 2).

  python -m metrix_e1v1.test_data --inputs DIR --data DIR --out DIR      (RESULT: PASS / RESULT: FAIL)

Ported from metrix/e1-pilot/src/metrix_e1/test_data.py (PROVENANCE.md).
"""
import argparse
import sys
from pathlib import Path

from . import damage_data as DD
from . import data as D
from . import frozen as FZ
from . import leakage as LK
from . import names as NM
from . import testgate as TG
from ._cli import run_guarded
from .errors import ImplementationFail

__test__ = False


def test_per_fact(fz):
    return int(NM.match(r"(\d+) questions per fact \(learned and unread\), TEST templates; generated only in protocol "
                        r"section 10 step 10", fz.split_manifest["splits"]["TEST"], "splits.TEST").group(1))


def build_test_qa(fz, facts, authorization):
    """Protocol 2.3: every fact x the TEST templates of its relation (fact order, then template order); rows
    {fact_id, template_id, question}. Only with a verified authorization."""
    LK.verify_authorization(authorization, fz)
    tpl, n = D.templates_by(fz), test_per_fact(fz)
    out = []
    for f in facts:
        ts = tpl.get((f["relation"], "TEST"), [])
        if len(ts) != n:
            raise ImplementationFail("%s: %d TEST templates, the manifest says %d" % (f["relation"], len(ts), n))
        out += [{"fact_id": f["fact_id"], "template_id": t["template_id"], "question": D.fill(t, f)} for t in ts]
    return out


def _outside(path, root):
    p, r = Path(path).resolve(), Path(root).resolve()
    return p != r and r not in p.parents


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e1v1.test_data")
    ap.add_argument("--inputs", required=True)
    ap.add_argument("--data", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    fz = FZ.load()
    root = fz.repo_root
    TG.code_commit(root)
    if not _outside(a.out, root):
        raise ImplementationFail("--out %s must lie outside the repository (no TEST content is committed)" % a.out)
    out = Path(a.out)
    present = [n for n in TG.TEST_FILES if (out / n).exists()]
    if present:
        raise ImplementationFail("TEST files already in %s: %s" % (out, present))
    TG.check_commit_preconditions(fz, root, "the ST10 record")
    TG.refuse_if_st10_record(fz, root)
    auth = TG.authorize(fz, root)
    D.verify(fz, a.inputs, a.data)
    p, dp = D.params(fz), DD.damage_params(fz)
    paths = D.check_inputs(fz, p, dp, a.inputs)[0]
    tok, ptok = D.load_qwen_tokenizer(p, paths), D.load_parcae_tokenizer(paths)
    data = LK.load_data(a.data)
    strings = NM.strings_of(data["facts"])
    test_qa = build_test_qa(fz, data["facts"], auth)
    d1, d1_info = DD.build_d1_test(fz, dp, tok, ptok, paths["eval_sets"], data["general_dev"], data["anchor_text"],
                                   strings, auth)
    d2, d2_info = DD.build_d2_test(fz, dp, paths["d2_test_source"], data["d2_dev"], data["anchor_text"], strings, auth)
    blobs = {"test_qa.jsonl": FZ.jsonl_bytes(test_qa), "general_test.jsonl": FZ.jsonl_bytes(d1),
             "d2_test.jsonl": FZ.jsonl_bytes(d2)}
    out.mkdir(parents=True, exist_ok=True)
    for n, b in blobs.items():
        (out / n).write_bytes(b)
    report = LK.run_test_part(fz, data, test_qa, d1, d2, auth)
    exclusions = {"D1": d1_info["excluded"], "D2": d2_info["excluded"]}
    TG.write_st10_record(fz, auth, report, blobs, exclusions, root)
    TG.commit_paths(fz, root, [TG.ST10_RECORD_REL], "metrix: E1-V1 ST10 record (section 10 step 10: TEST part counts, "
                    "TEST file sha256)", "the ST10 record")
    for c in LK.TEST_CHECKS:
        print("%-4s %s" % (c, report["checks"][c]["value"]))
    print("RESULT: PASS")
    sys.exit(0)


if __name__ == "__main__":
    run_guarded(main)
