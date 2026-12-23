#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree 536eec00), round 1, item 4 (Review Gate ruling on stage C, item 5): DRIVER of
the Executor's pipeline.verify_checkpoint_hashes, run AS THE OBJECT UNDER TEST (Pilot C1 ruling item 5: the Executor's
code may be run as the object under test; the expected results are the auditor's own).

The expected hashes are the auditor's B25 values of ic2_4_ckpt_hashes.py (own implementation; <mine json>); the run
records are those read from the smoke's bare repository before the clone (ic2_1_precheck (e)). The Executor's code is
imported from the review repository (metrix/e1-v1/src): pipeline.Run (smoke mode, as the smoke built it, --work a fresh
directory in the session scratch), pipeline.cpu_base_model (the random small model on the CPU), pipeline.checkpoint_of
naming, pipeline.verify_checkpoint_hashes, pipeline.run_test_evaluate. Nothing is written into the repository, the
smoke's --work or the original checkpoint files; changed copies go to <scratch>/ic2_corrupt/.

Cases and expectations (the ruling, item 5: "任一不等或文件读不出:停止,不写 TEST 标记,状态 BLOCKED ... TEST 不算已开始"):
 (A) the 15 full checkpoints of the smoke as they are (F at d0, S, Y = the full checkpoints a TEST marker can name in this
     smoke; Z0 and P+ as further full checkpoints): returns, each recomputed hash = the auditor's B25 = the run record's.
 (B) a copy with one byte changed in the middle of the file (tensor data), (C) a copy with its first byte changed, (D)
     a copy truncated by one byte, (E) a path that does not exist, (F) the run record's state_sha256 changed in one hex
     digit, (G) the marker's state_sha256 changed: each ProtocolStop, status BLOCKED, stop code None, message containing
     "TEST not started".
 (H) pipeline.run_test_evaluate with test_evaluate replaced by a stand-in that runs the CPU check of case (B): returns
     (False, "BLOCKED"); no experiment record (final_record not called); no TEST marker file in the repository.
 (I) the L path (no L checkpoint exists in this smoke): an L checkpoint constructed by the auditor with the Executor's
     train.prepare / train.save_checkpoint on the small base (adapter tensors set to random values), its expected hash
     rebuilt INDEPENDENTLY by the auditor (V1-I11: B25 over base + adapter; the base tensors from the Z0-seed101 full
     checkpoint, whose B25 equals N's; each wrapped Linear's weight key 'X.weight' renamed 'X.base.weight' -- the
     attribute name of train.LoRALinear, the only fact taken from the Executor's code -- plus the file's 'X.lora_A',
     'X.lora_B'): (I1) as saved: returns that hash; (I2) one byte changed in the adapter tensor data: BLOCKED; (I3) the
     base changed (one parameter of the CPU base +1e-3): BLOCKED (the base hash is checked).
Usage: ic2_4b_verify_driver.py <repo root> <run-checkpoint json> <mine json> <inputs dir> <scratch dir>
"""
import copy
import hashlib
import json
import os
import shutil
import sys

import torch

REPO, CKJSON, MINE, INPUTS, SCR = sys.argv[1:6]
sys.path.insert(0, os.path.join(REPO, "metrix/e1-v1/src"))
from metrix_e1v1 import errors as ER        # noqa: E402  (object under test)
from metrix_e1v1 import mode as MO          # noqa: E402
from metrix_e1v1 import pipeline as P       # noqa: E402
from metrix_e1v1 import testgate as TG      # noqa: E402
from metrix_e1v1 import train as T          # noqa: E402

RESULTS = []


def b25(sd):
    """The auditor's own B25 (as in ic2_4_ckpt_hashes.py)."""
    h = hashlib.sha256()
    for k in sorted(sd):
        t = sd[k].detach().to("cpu").contiguous()
        h.update(k.encode("utf-8") + b"\0" + str(t.dtype).encode("utf-8") + b"\0" + str(tuple(t.shape)).encode("utf-8")
                 + b"\0")
        h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def record(case, expected, got, ok):
    RESULTS.append((case, ok))
    print("  [%s] %s\n      expected: %s\n      got:      %s" % ("OK" if ok else "MISMATCH", case, expected, got))


def expect_blocked(case, fn):
    try:
        out = fn()
    except ER.ProtocolStop as e:
        msg = str(e)
        ok = e.status == "BLOCKED" and e.stop is None and "TEST not started" in msg
        record(case, "ProtocolStop, stop None, status BLOCKED, 'TEST not started' in the message",
               "ProtocolStop stop=%r status=%r message=%r" % (e.stop, e.status, msg[:330]), ok)
        return
    except Exception as e:      # noqa: BLE001
        record(case, "ProtocolStop BLOCKED", "other exception %r" % (e,), False)
        return
    record(case, "ProtocolStop BLOCKED", "returned %r" % (out,), False)


def main():
    info = json.load(open(CKJSON, encoding="utf-8"))
    mine = json.load(open(MINE, encoding="utf-8"))["checkpoints"]
    nsha = info["n_state_sha256"]
    work = os.path.join(SCR, "ic2_driver_work")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    cdir = os.path.join(SCR, "ic2_corrupt")
    shutil.rmtree(cdir, ignore_errors=True)
    os.makedirs(cdir)
    logs = []
    r = P.Run(MO.smoke_mode(2, 4), INPUTS, work, "cpu", repo_root=REPO, log=lambda m: logs.append(m))
    print("pipeline.Run (object under test): mode %s, root %s, --work %s" % (r.mode.name, r.root, r.work))
    runs = {rn: {"checkpoints": v["checkpoints"]} for rn, v in info["runs"].items()}
    dose = json.load(open(os.path.join(REPO, "metrix/e1-v1/DOSE_SPACE.json"), encoding="utf-8"))
    ladder = dose["dose"]["ladder_passes"]
    d0j = ladder.index(dose["dose"]["d0_passes"]) + 1
    cpu_base = P.cpu_base_model(r)
    base_mine = b25(cpu_base.state_dict())
    print("pipeline.cpu_base_model: the small model on the CPU; auditor B25 %s; N in n_dev_record.json %s; equal: %s "
          "(informational: the smoke base is rebuilt identically)" % (base_mine, nsha, base_mine == nsha))
    print("d0 = %d passes = dose index %d (DOSE_SPACE.json)" % (dose["dose"]["d0_passes"], d0j))

    models = {"N": {"state_sha256": nsha}}
    for rn, v in mine.items():
        name = "%s@%d" % (rn, d0j) if rn.startswith("F-") else rn
        models[name] = {"state_sha256": v["state_sha256"]}
    print("\n(A) the 15 full checkpoints as they are:", ", ".join(n for n in models if n != "N"))
    logs.clear()
    try:
        out = P.verify_checkpoint_hashes(r, models, runs, cpu_base)
        exp = {n: m["state_sha256"] for n, m in models.items() if n != "N"}
        record("(A) verify_checkpoint_hashes returns the auditor's B25 for every checkpoint (%d)" % len(exp),
               "%d hashes equal to the auditor's" % len(exp),
               "%d returned, %d equal; %d log lines 'equals the pushed one'" % (
                   len(out), sum(out.get(n) == h for n, h in exp.items()),
                   sum("equals the pushed one" in m for m in logs)), out == exp)
    except Exception as e:      # noqa: BLE001
        record("(A) verify_checkpoint_hashes on the intact files", "returns", "raised %r" % (e,), False)

    fname = "F-seed101@%d" % d0j
    src = mine["F-seed101"]["path"]
    size = os.path.getsize(src)

    def variant(tag, edit):
        dst = os.path.join(cdir, "F-seed101-pass11.%s.pt" % tag)
        shutil.copyfile(src, dst)
        edit(dst)
        rr = copy.deepcopy(runs)
        rr["F-seed101"]["checkpoints"][0]["path"] = dst
        return dst, rr

    def flip(off):
        def ed(p):
            with open(p, "r+b") as f:
                f.seek(off)
                b = f.read(1)
                f.seek(off)
                f.write(bytes([b[0] ^ 0x01]))
        return ed

    one = {fname: models[fname]}
    print("\n(B)-(G) one changed input each (the original files are not touched; copies in %s)" % cdir)
    dst, rr = variant("byte_mid", flip(size // 2))
    print("  (B) copy %s: byte at offset %d of %d xor 0x01" % (os.path.basename(dst), size // 2, size))
    expect_blocked("(B) one byte changed in the tensor data", lambda: P.verify_checkpoint_hashes(r, one, rr, cpu_base))
    rr_b = rr
    dst, rr = variant("byte_first", flip(0))
    print("  (C) copy %s: byte at offset 0 xor 0x01" % os.path.basename(dst))
    expect_blocked("(C) first byte (zip header) changed", lambda: P.verify_checkpoint_hashes(r, one, rr, cpu_base))

    def trunc(p):
        with open(p, "r+b") as f:
            f.truncate(size - 1)
    dst, rr = variant("truncated", trunc)
    print("  (D) copy %s: truncated to %d bytes" % (os.path.basename(dst), size - 1))
    expect_blocked("(D) truncated by one byte", lambda: P.verify_checkpoint_hashes(r, one, rr, cpu_base))
    rr = copy.deepcopy(runs)
    rr["F-seed101"]["checkpoints"][0]["path"] = os.path.join(cdir, "does-not-exist.pt")
    expect_blocked("(E) the file does not exist", lambda: P.verify_checkpoint_hashes(r, one, rr, cpu_base))
    rr = copy.deepcopy(runs)
    h = rr["F-seed101"]["checkpoints"][0]["state_sha256"]
    rr["F-seed101"]["checkpoints"][0]["state_sha256"] = ("0" if h[0] != "0" else "1") + h[1:]
    expect_blocked("(F) the run record's state_sha256 differs (file intact)",
                   lambda: P.verify_checkpoint_hashes(r, one, rr, cpu_base))
    bad_marker = {fname: {"state_sha256": ("0" if h[0] != "0" else "1") + h[1:]}}
    expect_blocked("(G) the marker's state_sha256 differs (file and run record intact)",
                   lambda: P.verify_checkpoint_hashes(r, bad_marker, runs, cpu_base))

    print("\n(H) run_test_evaluate's handling of the CPU check's stop (test_evaluate replaced by a stand-in that runs "
          "the check of case (B); final_record replaced by a recorder, so nothing is written)")
    calls = []
    real_te, real_fr = P.test_evaluate, P.final_record
    P.test_evaluate = lambda run: (P.verify_checkpoint_hashes(run, one, rr_b, cpu_base), None)
    P.final_record = lambda *a, **k: calls.append((a, k))
    marker = os.path.join(REPO, TG.MARKER_REL)
    try:
        ret = P.run_test_evaluate(r)
    except Exception as e:      # noqa: BLE001
        ret = "raised %r" % (e,)
    finally:
        P.test_evaluate, P.final_record = real_te, real_fr
    record("(H) run_test_evaluate: (False, 'BLOCKED'), no experiment record, no marker",
           "(False, 'BLOCKED'); final_record calls 0; %s absent" % TG.MARKER_REL,
           "%r; final_record calls %d; marker exists %s; log: %s" % (
               ret, len(calls), os.path.exists(marker), [m[:120] for m in logs if "refused before it began" in m]),
           ret == (False, "BLOCKED") and not calls and not os.path.exists(marker))

    print("\n(I) the L path, on an L checkpoint constructed by the auditor (no L checkpoint exists in this smoke)")
    spec = next(s for s in r.plan if s.name == "L-seed101")
    model = copy.deepcopy(cpu_base)
    T.prepare(model, spec, r.contract, r.mode)
    g = torch.Generator().manual_seed(20261129)
    with torch.no_grad():
        for k, p in model.named_parameters():
            if k.rsplit(".", 1)[-1] in ("lora_A", "lora_B"):
                p.copy_(torch.randn(p.shape, generator=g, dtype=p.dtype) * 0.01)
    k_pass = r.contract.dose.passes[0]
    ldir = os.path.join(cdir, "L")
    ck = T.save_checkpoint(model, spec, k_pass, ldir, base_state_sha256=base_mine)
    in_memory = b25(model.state_dict())
    del model
    pay = torch.load(ck["path"], map_location="cpu", weights_only=True)
    z0 = torch.load(mine["Z0-seed101"]["path"], map_location="cpu", weights_only=True)["state_dict"]
    print("  constructed: %s (%d bytes; kind %r; %d adapter tensors; base_state_sha256 %s)" % (
        os.path.basename(ck["path"]), os.path.getsize(ck["path"]), pay["kind"], len(pay["adapter"]),
        pay["base_state_sha256"]))
    print("  base for the independent rebuild: Z0-seed101 full checkpoint, auditor B25 %s (= N: %s)" % (
        b25(z0), b25(z0) == nsha))
    wrapped = {}
    prefixes = {k.rsplit(".", 1)[0] for k in pay["adapter"]}
    for k, t in z0.items():
        pre, _, leaf = k.rpartition(".")
        wrapped["%s.base.%s" % (pre, leaf) if pre in prefixes else k] = t
    wrapped.update(pay["adapter"])
    rebuilt = b25(wrapped)
    print("  wrapped modules %d; rebuilt state dict %d keys (base %d + adapter %d)" % (
        len(prefixes), len(wrapped), len(z0), len(pay["adapter"])))
    record("(I0) auditor rebuild (V1-I11) = auditor B25 of the in-memory wrapped model = save_checkpoint's state_sha256",
           rebuilt, "in-memory %s; save_checkpoint %s" % (in_memory, ck["state_sha256"]),
           rebuilt == in_memory == ck["state_sha256"])
    j1 = 1
    lname = "L-seed101@%d" % j1
    lruns = {"L-seed101": {"checkpoints": [{"pass": k_pass, "path": ck["path"], "state_sha256": rebuilt,
                                            "bytes": os.path.getsize(ck["path"])}]}}
    lmodels = {lname: {"state_sha256": rebuilt}}
    try:
        out = P.verify_checkpoint_hashes(r, lmodels, lruns, cpu_base)
        record("(I1) verify_checkpoint_hashes on the constructed L checkpoint", {lname: rebuilt}, out,
               out == {lname: rebuilt})
    except Exception as e:      # noqa: BLE001
        record("(I1) verify_checkpoint_hashes on the constructed L checkpoint", "returns", "raised %r" % (e,), False)
    lsize = os.path.getsize(ck["path"])
    lcopy = os.path.join(cdir, "L-seed101-pass%02d.byte.pt" % k_pass)
    shutil.copyfile(ck["path"], lcopy)
    # the adapter tensor data: the last stored tensor lies before the zip central directory; change a byte inside the
    # largest data/ entry of the archive (found by the auditor from the zip directory)
    import zipfile
    with zipfile.ZipFile(lcopy) as zf:
        big = max((i for i in zf.infolist() if "/data/" in i.filename), key=lambda i: i.file_size)
        with open(lcopy, "rb") as f:
            f.seek(big.header_offset + 26)
            nlen = int.from_bytes(f.read(2), "little")
            xlen = int.from_bytes(f.read(2), "little")
        off = big.header_offset + 30 + nlen + xlen + big.file_size // 2
    flip(off)(lcopy)
    print("  (I2) copy %s: byte at offset %d (inside %s, %d bytes) xor 0x01" % (os.path.basename(lcopy), off,
                                                                              big.filename, big.file_size))
    lr2 = copy.deepcopy(lruns)
    lr2["L-seed101"]["checkpoints"][0]["path"] = lcopy
    expect_blocked("(I2) L checkpoint with one byte changed in the adapter data",
                   lambda: P.verify_checkpoint_hashes(r, lmodels, lr2, cpu_base))
    other = copy.deepcopy(cpu_base)
    with torch.no_grad():
        next(iter(other.parameters())).view(-1)[0] += 1e-3
    expect_blocked("(I3) the CPU base differs from the base the L checkpoint was trained on",
                   lambda: P.verify_checkpoint_hashes(r, lmodels, lruns, other))
    print("  (L checkpoint size %d bytes)" % lsize)

    n_bad = sum(1 for _, ok in RESULTS if not ok)
    print("\nRESULT item 4 (object under test pipeline.verify_checkpoint_hashes): %d cases, %d not as expected %s" % (
        len(RESULTS), n_bad, [c for c, ok in RESULTS if not ok] or ""))
    return 0 if not n_bad else 1


if __name__ == "__main__":
    sys.exit(main())
