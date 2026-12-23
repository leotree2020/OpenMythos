"""SANDBOX：不是证据

SKEL-3: the estimate of the A100 run's time and disk (metrix/CLAUDE.md 12.3, 12.6). Every number here is an
ESTIMATE (推算): the run has not been made. Each row names the measurement it starts from (实测, with its file)
and the factor applied. Nothing is loaded; the script only adds up.

  python metrix/skeleton/skel3_estimate.py

Measured starting points (all on an A100 80GB PCIe):
  base4b   metrix/base4b/results/n_baseline.json, trainability.json and command_output/b4_run.txt (the 4B, float32,
           2026-12-23): load 11.3-12.5 s; state_sha256 60.5 s; full DEV evaluation (QA 640 + D1 400 + D2 700 units)
           254.1 s; D2' 154.0 s; GSM8K 200 items 241.1 s; IFEval 150 items 185.8 s; recipe B 0.63 s a step (median;
           slowest 0.99 s), peak 48.9 GB allocated / 50.8 GB reserved; setup + download + sha256 30 s.
  base_select  metrix/specialist/base_select/results/qwen3-4b/summary.json (the 4B in bf16): 720 forward passes of
           prompts (a) and (b) in 25.6 s.
  SKEL-2   metrix/skeleton/results/2/skel2_result.json (the 1.7B: 1,720,574,976 values, a 6.88 GB file):
           delta_make 4.4-4.6 s, save 12.0-15.2 s, hash_file 4.5-4.8 s, delta_apply 4.5-7.1 s, reload 31.0-34.8 s
           (it holds one state_sha256 of N); factor to the 4B: 4,022,468,096 / 1,720,574,976 = 2.34.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skel3_logic as S3                         # noqa: E402

K = S3.MODEL_PARAMETERS / 1_720_574_976          # 2.34
SHA, LOAD, D2P, GSM, IFE = 60.5, 12.5, 154.0, 241.1, 185.8
EXAM_A = (15.0, 40.0)        # 360 passes of (a): base_select's (a)+(b) took 25.6 s in bf16; float32 weights under
#                              autocast and the recheck: taken as 1x-3x of 13 s
EXAM_C = (45.0, 150.0)       # prompt (c) is 3.3x the words of (a) (exam_v1 README C2); eager attention: 3.3x-4x of (a)
STEP = (0.63, 1.5)           # base4b's median step on E2B's 8 short sentences; the rule sentences are longer
D1 = (60.0, 254.1)           # the D1 part alone was not timed: between a quarter and the whole of the full evaluation
GEN = (1.0, 2.1)             # a trained model may write up to the 512-token limit on every item (N: mean 240 / 261)

ROWS = (
    ("setup", "shared setup, 4B download and sha256", (30.0, 180.0), "base4b 30 s; a cold download is slower"),
    ("base", "load + state_sha256 + exam (a)", (LOAD + SHA + EXAM_A[0], LOAD + SHA + EXAM_A[1]), "base4b, base_select"),
    ("rag", "retrieval check + exam (c)", EXAM_C, "base_select x prompt length"),
    ("train", "120 steps", (120 * STEP[0], 120 * STEP[1]), "base4b recipe B"),
    ("train", "2 light checks: exam (a) + D2'", (2 * (EXAM_A[0] + D2P), 2 * (EXAM_A[1] + D2P)), "base4b D2'"),
    ("delta", "state_sha256 x 4 (trained, second N, taken off, hung on)", (4 * SHA, 4 * SHA), "base4b"),
    ("delta", "load of the second N", (LOAD, LOAD), "base4b"),
    ("delta", "difference made, saved, file sha256, taken off", (K * (4.4 + 12.0 + 4.5 + 4.5), K * (4.6 + 15.2 + 4.8 + 7.1)),
     "SKEL-2 x 2.34"),
    ("delta", "file read back and hung on (with N's state_sha256)", (K * 31.0, K * 34.8), "SKEL-2 x 2.34"),
    ("module", "exam (a)", EXAM_A, "base_select"),
    ("module", "D1", D1, "base4b (part of 254.1 s)"),
    ("module", "D2'", (D2P, D2P), "base4b"),
    ("module", "GSM8K 200", (GSM * GEN[0], GSM * GEN[1]), "base4b x generation length"),
    ("module", "IFEval 150", (IFE * GEN[0], IFE * GEN[1]), "base4b x generation length"),
    ("module", "taken off + state_sha256", (K * 4.5 + SHA, K * 7.1 + SHA), "SKEL-2 x 2.34, base4b"),
    ("all", "5 commits and pushes, 7 result writes", (15.0, 60.0), "base4b: 2-3 s a segment"),
)


def main():
    print(S3.LABEL)
    print("SKEL-3 A100 run: estimate (推算; 没有实测). Seconds, low - high.")
    lo = hi = 0.0
    seg = {}
    for name, what, (a, b), src in ROWS:
        lo, hi = lo + a, hi + b
        s = seg.setdefault(name, [0.0, 0.0])
        s[0], s[1] = s[0] + a, s[1] + b
        print("  %-7s %-58s %7.0f - %-7.0f [%s]" % (name, what, a, b, src))
    print("per segment: " + "; ".join("%s %.1f-%.1f min" % (k, v[0] / 60, v[1] / 60) for k, v in seg.items()))
    print("total: %.0f - %.0f s = %.1f - %.1f min (no new segment from %d min; hard stop at %d min)" % (
        lo, hi, lo / 60, hi / 60, S3.SOFT_SECONDS // 60, S3.HARD_SECONDS // 60))
    start_module = sum(v[1] for k, v in seg.items() if k not in ("module",))
    print("the segment module starts at the latest (high ends) at %.1f min: before the %d-minute line" % (
        start_module / 60, S3.SOFT_SECONDS // 60))
    print("GPU memory (推算 from base4b's measured recipe B): training peak about 49 GB allocated / 51 GB reserved, "
          "more with the longer rule sentences; delta: the trained model + a second N on the GPU = 32.2 GB (the "
          "int32 difference is kept on the CPU, moved one tensor at a time); evaluation: 16.1 GB + activations")
    print("host memory (推算): the difference is held on the CPU (skel_delta): about %.1f GB, and once more "
          "while the file is written or read" % (S3.DELTA_BYTES / 1e9))
    print("disk (computed, not measured): the difference file %d bytes = %.2f GB (4 bytes x %d values, plus a small "
          "header); required free in --work before the run: 2 x %d x 4 + 10^9 = %d bytes = %.1f GB" % (
              S3.DELTA_BYTES, S3.DELTA_BYTES / 1e9, S3.MODEL_PARAMETERS, S3.MODEL_PARAMETERS, S3.DISK_NEEDED,
              S3.DISK_NEEDED / 1e9))
    print("disk for the 4B files: 8,060,896,856 bytes (measured: base_select's record); inputs below 1 GB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
