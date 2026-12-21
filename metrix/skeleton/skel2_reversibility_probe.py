"""SANDBOX：不是证据

SKEL-2 (metrix/skeleton/OWNER_MESSAGE_2.md part A2): the reversibility test of the full-parameter difference (DELTA)
AS THE MESSAGE DEFINES IT, on the random smoke model, CPU only. No model weight is downloaded or loaded; no TEST file
is opened (sb4_data's TEST guard is installed first); nothing is written except the standard output.

The definition tested (A1, A2):
  difference d = (the trained parameter tensor) - (N's tensor), float32;
  hang on    = add d in place to every parameter tensor;
  take off   = subtract d in place.
The model is E2B's smoke model (metrix_e2b.models.smoke_model: the pinned config.json with 2 layers, width 64, random
initialisation, float32). It is trained by SB16's own DIRECT code (sb16_train.direct_specs / train_f: E2B's F-stage1
then F-rep4.stage2, E2B's streams, optimizer, warmup, clipping; no checks) to the stop steps SB16 recorded for the
seed (read from metrix/sandbox/sb16/results/sb16_result.json: 65 + 66 and 67 + 63 steps). The training sentences are
random token sequences (120 per batch, seeded): the test is about float32 arithmetic on trained tensors, not about
what is learned.

Printed per seed: the four properties of A2 by train.state_sha256 -- (a) N + d == trained, (b) (N + d) - d == N,
(c) N + 0 == N, (d) three rounds of + d, - d == N -- and the element counts behind them; whether ANY float32 value
d' near d gives N + d' == trained for the elements where d does not (so that no other rounding of the difference
repairs (a)); and the same four properties for two other forms, for the report only (neither is implemented in the
skeleton, neither is the message's definition):
  COPY   the message's fallback for (b): the hung-on state is N + d, N's tensors are kept as a copy and put back;
  BITS   d = the int32 difference of the two tensors' bit patterns (wrapping), added to / subtracted from the bit
         pattern in place: 4 bytes per value as float32, exactly invertible.

  SKEL_INPUTS=<dir with qwen_model/config.json> python metrix/skeleton/skel2_reversibility_probe.py
"""
import json
import os
import random
import socket
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SANDBOX = HERE.parent / "sandbox"
for _p in (SANDBOX / "sb16", SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                                  # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
SD = SDD.SD
SD.install_test_guard()                                 # before anything else is read
import sb16_train as CT                                 # noqa: E402
import torch                                            # noqa: E402
from metrix_e2b import contract_e2 as CE                # noqa: E402
from metrix_e2b import frozen_e2 as FE                  # noqa: E402
from metrix_e2b import mode as M                        # noqa: E402
from metrix_e2b import models as MD                     # noqa: E402
from metrix_e2b import train as T                       # noqa: E402

SB16_RESULT = SANDBOX / "sb16" / "results" / "sb16_result.json"
NEAR = 8                                                # float32 neighbours of d tried on each side


def sb16_stops():
    """{seed: (stop1, stop2)}: the stop steps SB16's DIRECT units replayed (E2B's DEV records)."""
    rec = json.loads(SB16_RESULT.read_text(encoding="utf-8"))
    return {u["seed"]: (u["e2b"]["stop1"], u["e2b"]["stop2"]) for u in rec["units"]}


def random_seqs(n_rows, vocab, seed):
    r = random.Random(seed)
    return {b: [[r.randrange(vocab) for _ in range(r.randrange(10, 25))] for _ in range(n_rows)]
            for b in ("batch1", "batch2")}


def params(model):
    return dict(model.named_parameters())               # a tied tensor is listed once


def count(mask):
    return int(mask.sum())


def main():
    print(SD.SANDBOX_LABEL)
    inputs = os.environ.get("SKEL_INPUTS")
    if not inputs:
        raise SystemExit("SKEL_INPUTS is not set (a directory with qwen_model/config.json)")
    fz = FE.load(SD.REPO_ROOT)
    contract = CE.load(fz)
    CT.check_plan(contract)
    cfg, cfg_rec = MD.smoke_config(fz, inputs)
    mode = M.smoke_mode(1000)
    seqs = random_seqs(contract.streams.rows, cfg.vocab_size, 20261221)
    print("environment: host %s; CPU only; torch %s; smoke model config sha256 %s (overrides %s)" % (
        socket.gethostname(), torch.__version__, cfg_rec["config_sha256"], cfg_rec["overrides"]))
    print("training: sb16_train.train_f, E2B F (learning rate %s, weight decay %s, warmup %d), stop steps from %s" % (
        contract.lr["F"], contract.weight_decay["F"], contract.warmup, SB16_RESULT.relative_to(SD.REPO_ROOT)))
    all_ok = True
    for seed, (stop1, stop2) in sorted(sb16_stops().items()):
        n_model = MD.smoke_model(cfg, "cpu")
        n_sha = T.state_sha256(n_model)
        model = MD.smoke_model(cfg, "cpu")
        assert T.state_sha256(model) == n_sha
        for spec in CT.direct_specs(contract, seed, stop1, stop2):
            CT.train_f(model, seqs, spec, contract, mode, "cpu", streams_n=contract.streams.rows)
        model.requires_grad_(False)
        t_sha = T.state_sha256(model)
        n_p, t_p = params(n_model), params(model)
        extra = sorted(set(model.state_dict()) - set(t_p))
        d = {k: (t_p[k].detach() - n_p[k].detach()) for k in t_p}
        total = sum(v.numel() for v in d.values())
        print("\nseed %d: %d + %d steps; %d parameter tensors, %d values (state_dict names that are not parameters: "
              "%s); every difference float32: %s" % (seed, stop1, stop2, len(d), total, extra or "none",
                                                     all(v.dtype == torch.float32 for v in d.values())))
        print("  state_sha256 of N       %s\n  state_sha256 of trained %s" % (n_sha, t_sha))

        def fresh():
            m = MD.smoke_model(cfg, "cpu")
            m.requires_grad_(False)
            return m

        # ---- the message's definition: float32 d, in-place add / subtract
        m = fresh()
        with torch.no_grad():
            for k, p in params(m).items():
                p.add_(d[k])
        a = T.state_sha256(m) == t_sha
        with torch.no_grad():
            for k, p in params(m).items():
                p.sub_(d[k])
        b = T.state_sha256(m) == n_sha
        z = fresh()
        with torch.no_grad():
            for k, p in params(z).items():
                p.add_(torch.zeros_like(p))
        c = T.state_sha256(z) == n_sha
        r = fresh()
        with torch.no_grad():
            for _ in range(3):
                for k, p in params(r).items():
                    p.add_(d[k])
                for k, p in params(r).items():
                    p.sub_(d[k])
        dd = T.state_sha256(r) == n_sha
        print("  AS DEFINED (float32 d; hang on = add in place; take off = subtract in place):")
        print("    (a) state_sha256 after hanging on == trained:        %s" % a)
        print("    (b) state_sha256 after taking off == N:              %s" % b)
        print("    (c) state_sha256 with the all-zero difference == N:  %s" % c)
        print("    (d) state_sha256 after 3 rounds of on / off == N:    %s" % dd)
        bad_a = bad_b = bad_t = changed = unrepairable = 0
        tensors_a = 0
        for k in d:
            n, t, dk = n_p[k].detach(), t_p[k].detach(), d[k]
            on = n + dk
            miss = on != t
            bad_a += count(miss)
            tensors_a += int(bool(miss.any()))
            bad_b += count((on - dk) != n)
            bad_t += count((t - dk) != n)
            changed += count(t != n)
            if miss.any():
                nn, tt, cand_lo, cand_hi = n[miss], t[miss], dk[miss].clone(), dk[miss].clone()
                found = torch.zeros_like(nn, dtype=torch.bool)
                for _ in range(NEAR):
                    cand_lo = torch.nextafter(cand_lo, torch.full_like(cand_lo, float("-inf")))
                    cand_hi = torch.nextafter(cand_hi, torch.full_like(cand_hi, float("inf")))
                    found |= ((nn + cand_lo) == tt) | ((nn + cand_hi) == tt)
                unrepairable += count(~found)
        print("    values changed by the training: %d of %d (%.2f%%)" % (changed, total, 100.0 * changed / total))
        print("    values with N + d != trained:        %d (%.4f%% of all; in %d of %d tensors)" % (
            bad_a, 100.0 * bad_a / total, tensors_a, len(d)))
        print("    values with (N + d) - d != N:        %d (%.4f%%)" % (bad_b, 100.0 * bad_b / total))
        print("    values with trained - d != N:        %d (%.4f%%)" % (bad_t, 100.0 * bad_t / total))
        print("    of the values with N + d != trained, those where none of the %d float32 neighbours of d on each "
              "side gives N + d' == trained: %d (%s)" % (NEAR, unrepairable,
                                                        "no other rounding of the difference repairs (a)"
                                                        if unrepairable else "all repairable"))

        # ---- COPY: the message's fallback for (b): N's tensors kept and put back (does not touch (a))
        m = fresh()
        keep = {k: p.detach().clone() for k, p in params(m).items()}
        with torch.no_grad():
            for k, p in params(m).items():
                p.add_(d[k])
        a2 = T.state_sha256(m) == t_sha
        with torch.no_grad():
            for k, p in params(m).items():
                p.copy_(keep[k])
        b2 = T.state_sha256(m) == n_sha
        print("  COPY (the fallback of A2: N's tensors kept in memory, put back on taking off): (a) %s  (b) %s  -- "
              "the fallback repairs (b) and (d), not (a)" % (a2, b2))

        # ---- BITS: int32 difference of the bit patterns (report only; NOT the message's definition)
        di = {k: (t_p[k].detach().view(torch.int32) - n_p[k].detach().view(torch.int32)) for k in t_p}
        m = fresh()
        with torch.no_grad():
            for k, p in params(m).items():
                p.view(torch.int32).add_(di[k])
        a3 = T.state_sha256(m) == t_sha
        with torch.no_grad():
            for k, p in params(m).items():
                p.view(torch.int32).sub_(di[k])
        b3 = T.state_sha256(m) == n_sha
        z = fresh()
        with torch.no_grad():
            for k, p in params(z).items():
                p.view(torch.int32).add_(torch.zeros_like(di[k]))
        c3 = T.state_sha256(z) == n_sha
        r = fresh()
        with torch.no_grad():
            for _ in range(3):
                for k, p in params(r).items():
                    p.view(torch.int32).add_(di[k])
                for k, p in params(r).items():
                    p.view(torch.int32).sub_(di[k])
        d3 = T.state_sha256(r) == n_sha
        print("  BITS (int32 difference of the bit patterns, 4 bytes per value; not the message's definition): "
              "(a) %s  (b) %s  (c) %s  (d) %s" % (a3, b3, c3, d3))
        all_ok = all_ok and a and b and c and dd
    print("\nRESULT: the four properties of A2 with the difference as the message defines it: %s" % (
        "ALL HOLD" if all_ok else "DO NOT ALL HOLD (see (a) above): float32 N + (trained - N) is not bitwise the "
                                  "trained tensor"))
    return 0 if all_ok else 2


if __name__ == "__main__":
    sys.exit(main())
