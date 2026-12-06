"""data-auditor round 1, item F: replay draws of batch-1 facts (F-rep1: 1 per step, S_max 240; F-rep4: 4 per step,
S_max 360) and the F-rep1 batch-2 part (7 per step), from the stream rule of protocol 5.3 /
DATA_MANIFEST.json seeds.purposes, written from the text (rng_rule of v1 section 0). No data file needed except the
batch lists (my own regeneration, item B). Run:
  /tmp/claude-0/s/640774189447/scratchpad/venv/bin/python -B metrix/e2/audit/da_r1_f_streams.py
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import da_r1_lib as L  # noqa: E402

FAILS = []


def stream(seed, purpose_fmt, n, length):
    """Concatenation of P_k = rng_rule(seed, purpose with <k> = k).shuffle(list(range(n))), k = 1, 2, ..."""
    out, k = [], 0
    while len(out) < length:
        k += 1
        p = list(range(n))
        L.rng_rule(seed, purpose_fmt.format(k=k)).shuffle(p)
        out.extend(p)
    return out[:length]


def steps(seed, purpose_fmt, n, m, s_count):
    st = stream(seed, purpose_fmt, n, m * s_count)
    return [st[(s - 1) * m: s * m] for s in range(1, s_count + 1)]


def dist(counter, n):
    c = Counter(counter.get(i, 0) for i in range(n))
    return dict(sorted(c.items()))


def expect(label, got, want):
    ok = got == want
    if not ok:
        FAILS.append(label)
    print(f"    {label:<44} {got}  {'== protocol 5.3 / Executor' if ok else 'MISMATCH; protocol/Executor: ' + str(want)}")


def main():
    d = L.load_cache()
    b1, b2 = L.batches(d["e2"])
    assert len(b1) == len(b2) == 120
    purposes = L.e2_json("DATA_MANIFEST.json")["seeds"]["purposes"]
    print("purposes (DATA_MANIFEST):", purposes["replay_order"], "|", purposes["stage2_order"])
    print("stream rule (DATA_MANIFEST):", purposes["stream_rule"])
    REPLAY = "e2:replay:batch1:{k}"
    STAGE2 = "e2:stage2:order:{k}"
    first60 = {}
    for seed in (101, 202, 303, 909):
        print(f"\n  seed {seed}")
        rep1 = steps(seed, REPLAY, 120, 1, 240)
        for S, want in ((60, {0: 60, 1: 60}), (120, {1: 120}), (240, {2: 120})):
            c = Counter(r for st in rep1[:S] for r in st)
            expect(f"F-rep1 after {S:>3} steps: facts by draws", dist(c, 120), want)
        first60[seed] = {r for st in rep1[:60] for r in st}
        rep4 = steps(seed, REPLAY, 120, 4, 360)
        for S, want in ((60, {2: 120}), (120, {4: 120}), (240, {8: 120}), (360, {12: 120})):
            c = Counter(r for st in rep4[:S] for r in st)
            expect(f"F-rep4 after {S:>3} steps: facts by draws", dist(c, 120), want)
        # F-rep1 uses the first rows of the same replay stream as F-rep4 (same purpose): prefix property
        print("    F-rep1 replay rows == first 240 positions of the F-rep4 replay stream:",
              [r for st in rep1 for r in st] == [r for st in rep4 for r in st][:240])
        b2s = steps(seed, STAGE2, 120, 7, 240)
        rep_steps = [s for s, st in enumerate(b2s, 1) if len(set(st)) < len(st)]
        want_rep = 1 if seed == 909 else 0
        expect("F-rep1 batch-2 part: steps with a repeated row", len(rep_steps), want_rep)
        print("      steps:", rep_steps, "; batch-2 rows by draws after 240 steps:",
              dist(Counter(r for st in b2s for r in st), 120))
        # boundary steps (a step crossing two permutations) for information
        cross = [s for s in range(1, 241) if ((s - 1) * 7) // 120 != (s * 7 - 1) // 120]
        print("      steps crossing a permutation boundary:", len(cross))
    common = first60[101] & first60[202] & first60[303]
    expect("F-rep1: batch-1 facts drawn by step 60 in all three seeds (101, 202, 303)", len(common), 18)
    print("    (each seed draws", [len(first60[s]) for s in (101, 202, 303)], "; expected under independence 120/8 = 15)")
    # map to fact ids for the record
    print("    common fact_ids:", [b1[i] for i in sorted(common)])
    print("\nITEM F RESULT:", "ALL EQUAL" if not FAILS else "MISMATCHES: " + ", ".join(FAILS))


if __name__ == "__main__":
    main()
