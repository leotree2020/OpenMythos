#!/usr/bin/env python3
"""data-auditor round 1 (METRIX-E1-V1B draft), supplementary item F: recompute
the draft section 12 / 15 numbers (counts in the ST11 formula, E for
t_chk = 20.13 s and 25 s, 1.3 x E rounded up to 0.5 h, the t_chk at which
ST11 would trigger, sensitivity, the t_chk token model, the v1 memory ratio)
from the committed v1 records. Written from scratch.

Usage: python3 -I metrix/e1-v1b/audit/da_r1_estimate.py   (repo root)
"""
import json
import math
import os
import re

ROOT = os.getcwd()
pre = json.load(open(os.path.join(ROOT, "metrix/e1-v1/results/preflight_record.json")))["preflight"]
ms = pre["measured_seconds"]
print("# data-auditor round 1: supplementary F (section 12 / 15 numbers)")
print("measured_seconds:", {k: round(v, 4) for k, v in sorted(ms.items())})

# counts derived from the draft's run plan (sections 6.3, 6.7, 6.9, 10, 11), upper bounds
seeds = 3
main_runs = 3 * seeds            # F, L, A
lsel = 2
checks_per_run = 480 // 3
counts = {
    "t_load": 1 + 3 + 3 + 3 + 6 + lsel + main_runs + 3 + 1,       # N, Z0, P+, F@d0, S/Y, L sel, main, A base copy, TEST N
    "t_F": 3 * 60 + 3 * 330 + 3 * 330 + 6 * 330 + 3 * 480,      # Z0, P+, F@d0, S/Y, main F
    "t_L": lsel * 480 + 3 * 480,
    "t_A": 3 * 480,
    "t_chk": (main_runs + lsel) * checks_per_run,
    "t_ev": 1 + 3 + 3 + 1 + 3 + 6 + 3 + main_runs * 3,             # N, Z0, P+, G-D4, F@d0, S/Y, G0.8, s_t
    "t_save": 15 + main_runs * 3,
    "t_reload": 3 + 1 + 3 + 9 + main_runs * 3,
    "test_full": 1 + main_runs * 3,
    "test_fact": 9,
}
print("counts:", counts)
draft_counts = {"t_load": 31, "t_F": 5580, "t_L": 2400, "t_A": 1440, "t_chk": 1760, "t_ev": 47,
                "t_save": 42, "t_reload": 43, "test_full": 28, "test_fact": 9}
print("counts equal to the draft formula's constants:", counts == draft_counts)


def E(tchk):
    G = ms["G"] + 3 * tchk
    s = (G + counts["t_load"] * ms["t_load"] + counts["t_F"] * ms["t_F"] + counts["t_L"] * ms["t_L"]
         + counts["t_A"] * ms["t_A"] + counts["t_chk"] * tchk + counts["t_ev"] * ms["t_ev"]
         + counts["t_save"] * ms["t_save"] + counts["t_reload"] * ms["t_reload"]
         + counts["test_full"] * 1.26 * ms["t_ev"] + counts["test_fact"] * 0.53 * ms["t_ev"])
    return s / 3600, counts["t_chk"] * tchk / s


def roundup_half(x):
    return math.ceil(x * 2 - 1e-12) / 2


def tchk_limit(H):
    # E(t) = 0.875 H solved for t (E linear in t)
    a, _ = E(0.0)
    b = (E(1.0)[0] - a)
    return (0.875 * H - a) / b


# token model for t_chk
qa, cb, d1, d2 = 78032, 13288, 99557, 107377
learned = qa * 480 / 640
tot_pad = qa + cb + d1 + d2 * 1.3
tot = qa + cb + d1 + d2
t_tok = learned / tot_pad * ms["t_ev"]
t_tok_np = learned / tot * ms["t_ev"]
pilot_qa_s = 21.47 * (1280 * 30.481) / 70549
t_pilot = pilot_qa_s * learned / (1280 * 30.481)
print(f"t_chk token model: learned tokens {learned:.0f}; share {learned / tot_pad:.4f} -> {t_tok:.2f} s; "
      f"no padding share {learned / tot:.4f} -> {t_tok_np:.2f} s; Pilot scaling -> {t_pilot:.2f} s")
for tc in (round(t_tok, 2), 25.0):
    e, share = E(tc)
    H = roundup_half(1.3 * e)
    print(f"t_chk {tc:5.2f} s: E {e:.3f} h; checks share {share * 100:.1f}%; 1.3E {1.3 * e:.3f} h -> H {H} h; "
          f"ST11 bound {0.875 * H} h; ST11 holds for t_chk <= {tchk_limit(H):.2f} s")
for tc in (15.0, 30.0, 40.0):
    e, _ = E(tc)
    print(f"sensitivity t_chk {tc:4.1f} s: E {e:.3f} h; 1.3E rounded up to 0.5 h: {roundup_half(1.3 * e)} h")
mem = pre["memory_check"]
mx = max(v["max_memory_reserved"] for v in mem["methods"].values())
print(f"v1 preflight max_memory_reserved max {mx} / total {mem['total_memory']} = {mx / mem['total_memory']:.4f}")
