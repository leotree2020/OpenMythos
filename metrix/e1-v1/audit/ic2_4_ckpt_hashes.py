#!/usr/bin/env python3
"""data-auditor, stage C patch (staged tree 536eec00), round 1, item 4 (Review Gate ruling on stage C, item 5): the
data-auditor's own B25 state_sha256 of every checkpoint file of the smoke's --work, compared with the run records.

Written by the data-auditor. Nothing of the Executor's code is imported, called or copied; torch is used only to read
the checkpoint files (torch.load(weights_only=True); random small smoke model, not the real model's weights).

B25 (Pilot interpretations, adopted by protocol v1 section 0; protocol section 0 "按 state_dict() 键排序,逐键写入键名、
dtype、shape 与张量原始字节的 SHA-256"): h = SHA-256(); for each key k of the state dict in sorted order (Python string
order), t = the tensor detached, on the CPU, contiguous: h.update(UTF-8(k) + b'\\0' + str(t.dtype) + b'\\0' +
str(tuple(t.shape)) + b'\\0'), then h.update(the raw bytes of t, flattened, viewed as uint8, host byte order); hex digest.
A full checkpoint file of the smoke holds {"kind": "full", "state_dict": <the model's state dict>} (protocol 6.7: the
complete FP32 state_dict): the hash is computed over that state dict; a strict load into the model gives the same keys,
dtypes, shapes and values, so it is the B25 of the reloaded model.
V1-I11 (L): B25 over the whole LoRA-wrapped model (base and adapter); the file holds only the adapter and the base hash.
Usage: ic2_4_ckpt_hashes.py <scratch run-checkpoint json of ic2_1_precheck (e)> <work dir> <out json>
"""
import hashlib
import json
import os
import sys

import torch


def b25(sd):
    h = hashlib.sha256()
    for k in sorted(sd):
        t = sd[k].detach().to("cpu").contiguous()
        h.update(k.encode("utf-8") + b"\0" + str(t.dtype).encode("utf-8") + b"\0" + str(tuple(t.shape)).encode("utf-8")
                 + b"\0")
        h.update(t.reshape(-1).view(torch.uint8).numpy().tobytes())
    return h.hexdigest()


def main(ck_json, work, out_json):
    info = json.load(open(ck_json, encoding="utf-8"))
    runs, nsha = info["runs"], info["n_state_sha256"]
    print("run records read from the smoke's bare repository before the clone (ic2_1_precheck (e)), branch head",
          info["branch_head"])
    print("N state_sha256 (n_dev_record.json):", nsha)
    bad, n, mine = [], 0, {}
    listed = set()
    print("\n%-12s %-24s %10s %-10s %-66s %s" % ("run", "file", "bytes", "kind", "auditor B25 state_sha256", "vs run record"))
    for rn, rec in runs.items():
        for c in rec["checkpoints"]:
            p = c["path"]
            listed.add(os.path.realpath(p))
            size = os.path.getsize(p) if os.path.isfile(p) else None
            pay = torch.load(p, map_location="cpu", weights_only=True)
            kind = pay.get("kind")
            if kind == "full":
                sd = pay["state_dict"]
                h = b25(sd)
                f32 = all(t.dtype == torch.float32 for t in sd.values() if t.is_floating_point())
            else:
                h, f32 = None, None
            dp = [d for d in rec["dose_points"] if d["checkpoint"] and d["checkpoint"].get("pass") == c["pass"]]
            dp_sha = dp[0]["checkpoint"].get("state_sha256") if len(dp) == 1 else "<no single dose point>"
            ok = h == c["state_sha256"] == dp_sha and size == c["bytes"] and f32
            n += 1
            print("%-12s %-24s %10s %-10s %-66s %s" % (rn, os.path.basename(p), size, kind, h,
                                                     "OK (run record checkpoints[], dose point, bytes, float32)" if ok
                                                     else "MISMATCH record %s dose point %s bytes %s float32 %s" % (
                                                         c["state_sha256"], dp_sha, c["bytes"], f32)))
            if not ok:
                bad.append("%s %s" % (rn, os.path.basename(p)))
            mine[rn] = {"path": p, "pass": c["pass"], "state_sha256": h, "bytes": size, "kind": kind,
                        "keys": len(pay.get("state_dict", {})) if kind == "full" else None}
            del pay
    print("\nruns with no checkpoint in their run record:", sorted(rn for rn, r in runs.items() if not r["checkpoints"]))
    lr = [rn for rn in runs if rn.startswith("L-")]
    print("L runs and their saved checkpoints: %s" % {rn: len(runs[rn]["checkpoints"]) for rn in lr})
    print("  -> no L checkpoint exists in this smoke (protocol 6.7 saved none: no L dose point within tau_DEV = 0.10 of "
          "a target 0.70 / 0.80 / 0.90, and L has no always-saved checkpoint); the L path of the CPU check is exercised "
          "only on a checkpoint the auditor constructs (ic2_4b_verify_driver.py (I)).")
    pre = info.get("preflight_checkpoint") or {}
    if pre.get("path"):
        pay = torch.load(pre["path"], map_location="cpu", weights_only=True)
        h = b25(pay["state_dict"])
        ok = h == pre.get("state_sha256") and os.path.getsize(pre["path"]) == pre.get("bytes")
        n += 1
        print("\npreflight checkpoint %s: auditor B25 %s, preflight_record %s, bytes %s / %s: %s" % (
            os.path.basename(pre["path"]), h, pre.get("state_sha256"), os.path.getsize(pre["path"]), pre.get("bytes"),
            "OK" if ok else "MISMATCH"))
        if not ok:
            bad.append("preflight checkpoint")
        listed.add(os.path.realpath(pre["path"]))
        del pay
    z0 = {rn: mine[rn]["state_sha256"] == nsha for rn in mine if rn.startswith("Z0-")}
    print("\nZ0 checkpoints whose B25 equals N's (report only, protocol 7.5 G-D1):", z0)
    on_disk = []
    for d in ("checkpoints", "preflight"):
        for f in sorted(os.listdir(os.path.join(work, d))):
            if f.endswith(".pt"):
                on_disk.append(os.path.realpath(os.path.join(work, d, f)))
    unlisted = sorted(set(on_disk) - listed)
    print("checkpoint files in --work/checkpoints and --work/preflight: %d; not named by a run record or the preflight "
          "record: %s" % (len(on_disk), unlisted or "none"))
    n += 1
    if unlisted:
        bad.append("unlisted checkpoint files %s" % unlisted)
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump({"checkpoints": mine, "n_state_sha256": nsha}, f, indent=1, sort_keys=True)
    print("\nauditor hashes written to", out_json)
    print("RESULT item 4 (independent B25): %d comparisons (%d checkpoint files), %d mismatches %s" % (
        n, len(mine) + (1 if pre.get("path") else 0), len(bad), bad or ""))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
