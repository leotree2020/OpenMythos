"""METRIX E2 trial memory patch, part A item 1 (Owner message metrix/e2/tasks/E2_TRIAL_MEMORY_PATCH_OWNER_MESSAGE.md): a
check of the diagnosis against the two committed GPU trial records. Reads committed files and the per-batch loads of
diag_batch_load.py (diag_e2.json, diag_v1b.json, this directory); no GPU, no model, no TEST.

  python excess_check.py <repository root>

The diagnosis: the CUDA caching allocator keeps a freed block for reuse; a later, larger request cannot use a smaller
free block, so a new segment is reserved while the smaller ones stay cached. Before the patch the device cache was
released only before and after each part (evaluate._score_parts, acquisition_check, rag.evaluate at a35dff1), not
between the batches of a part. So within one part, when the batch loads rise through new maxima, every earlier new
maximum's blocks stay cached under the largest batch. The model of that:

  predicted excess (reserved - allocated) of a part ~= k x sum(load of every new maximum before the part's largest
  batch) x vocabulary x 4 bytes,

with k = the float32 tensors of a batch's full logits shape held at once: 2 in sequence_logprobs (logits and their
log_softmax: qa, cb, d1, the check, RAG), 1 in next_token_logprobs (D2 takes the last position first). The parts of
an evaluation are released between each other, so the evaluation's max_memory_reserved is reached in the part where
its max_memory_allocated is reached -- the part whose largest batch holds the most logits bytes (k x largest load) --
and the predicted reserved is the measured allocated plus that part's predicted excess (capped at the device: when
the device is full the allocator frees its cache and retries). This is an order-of-magnitude check of the mechanism,
not a model of the allocator (activations, block rounding and segment splitting are ignored).
"""
import json
import sys
from pathlib import Path

REPO = Path(sys.argv[1]).resolve()
HERE = REPO / "metrix" / "e2" / "reports" / "trial_memory"
VOCAB, GB = 151936, 1e9
K = {"qa": 2, "cb": 2, "d1": 2, "d2": 1}


def predicted(shape, k):
    loads, top = shape["loads"], shape["shape"]["argmax"]
    earlier = [i for i in shape["shape"]["new_maxima_at"] if i < top]
    return k * sum(loads[i] for i in earlier) * VOCAB * 4, earlier


def measured(rec, part):
    out = [(p["arm"], p["memory"]["max_memory_allocated"], p["memory"]["max_memory_reserved"]) for p in rec["parts"]
           if p["part"] == part and p.get("memory")]
    return out


def main():
    diag = {**json.loads((HERE / "diag_e2.json").read_bytes()), **json.loads((HERE / "diag_v1b.json").read_bytes())}
    recs = {"E2": json.loads((REPO / "metrix/e2/gpu_trial/trial_record.json").read_bytes()),
            "v1b": json.loads((REPO / "metrix/e1-v1b/gpu_trial/trial_record.json").read_bytes())}
    for proj, rec in recs.items():
        tot = rec["device"]["total_memory"]
        print("== %s trial (%s, %s): total %.2f GB, bound 0.80 x total = %.2f GB, decision %s" % (
            proj, rec["device"]["hostname"], rec["device"]["name"], tot / GB, 0.8 * tot / GB, rec["decision"]["result"]))
    cases = (("E2", "full DEV evaluation", ("full DEV evaluation / qa", "full DEV evaluation / d1", "full DEV evaluation / d2")),
             ("v1b", "full DEV evaluation", ("full DEV evaluation / qa", "full DEV evaluation / d1", "full DEV evaluation / d2",
                                             "full DEV evaluation / cb")),
             ("E2", "check", ("check / qa (learned)",)),
             ("v1b", "learning-quantity check", ("check / qa (learned)",)),
             ("E2", "RAG DEV evaluation", ("RAG DEV evaluation / qa",)))
    for proj, part, keys in cases:
        tot = recs[proj]["device"]["total_memory"]
        peak = None
        for key in keys:
            k = K[key.rsplit("/ ", 1)[1].split(" ")[0]]
            pred, earlier = predicted(diag[proj][key], k)
            sh = diag[proj][key]["shape"]
            held = k * sh["max"] * VOCAB * 4
            print("%s %-22s %-28s largest batch %2d (load %5d, k %d: %.2f GB of logits); earlier new maxima %s loads %s "
                  "-> predicted excess %.2f GB" % (proj, part, key, sh["argmax"], sh["max"], k, held / GB, earlier,
                                                    [diag[proj][key]["loads"][i] for i in earlier], pred / GB))
            if peak is None or held > peak[0]:
                peak = (held, key, pred)
        print("    the allocated peak is in %s (the most logits bytes); its predicted excess %.2f GB" % (peak[1], peak[2] / GB))
        for arm, a, r in measured(recs[proj], part):
            print("    %-28s allocated %.2f GB; reserved measured %.2f GB, predicted %.2f GB%s; measured excess %.2f GB"
                  % (arm, a / GB, r / GB, min(a + peak[2], tot) / GB, " (capped at the device)" if a + peak[2] > tot
                     else "", (r - a) / GB))


if __name__ == "__main__":
    main()
