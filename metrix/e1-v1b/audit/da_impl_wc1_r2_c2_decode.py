"""Part C, supplement (v1 section 3 L6 / L8: the texts the n-grams and V1 strings are taken from are the decode of the
ids fed to the model): for the smoke <work>/data anchor_text.jsonl and general_dev.jsonl, text == decode(ids) with
the pinned Qwen tokenizer (tokenizer files only; file sha256 checked against PROTOCOL_FROZEN first; no model weights);
anchor ids <= 128, window ids <= 256; anchor decoded-text content hash (DATA_MANIFEST anchor_text.decoded_texts_hash_rule)
recomputed from the decoded ids. Run with an interpreter that has transformers 5.22.2 (the Executor's venv is used
only as an interpreter with the library; no Executor code is imported). data-auditor; independent."""
import hashlib
import json
import os
import re
import socket
import sys
import datetime
import platform

ROOT = "/home/user/OpenMythos"
D = "/tmp/claude-0/s/664064341806/scratchpad/wc1_smoke_work/smoke/data"
TOK = "/tmp/claude-0/s/664064341806/scratchpad/inputs/qwen_tokenizer"
print("# data-auditor da_impl_wc1_r2_c2_decode.py; host %s; %s; Python %s (%s)" % (
    socket.gethostname(), datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    platform.python_version(), sys.executable))
print("# environment: Claude Code cloud container (CPU only, no GPU); tokenizer files only, no model weights loaded")
print()
pf = open(os.path.join(ROOT, "metrix/e1-v1b/PROTOCOL_FROZEN"), encoding="utf-8").read()
bad = 0
for f in ("tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt"):
    want = re.search(r"`%s` \| `([0-9a-f]{64})`" % re.escape(f), pf).group(1)
    got = hashlib.sha256(open(os.path.join(TOK, f), "rb").read()).hexdigest()
    print("  %-22s %s frozen %s %s" % (f, got, want, "same" if got == want else "DIFFERENT"))
    bad += got != want
print("  files in the tokenizer directory: %s" % sorted(x for x in os.listdir(TOK) if not x.startswith(".")))
import transformers  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402
print("  transformers %s" % transformers.__version__)
tok = AutoTokenizer.from_pretrained(TOK, local_files_only=True)


def rows(p):
    raw = open(p, "rb").read()
    return [json.loads(x) for x in raw[:-1].split(b"\n")]


anchor = rows(D + "/anchor_text.jsonl")
gdev = rows(D + "/general_dev.jsonl")
ma = sum(tok.decode(x["ids"]) != x["text"] for x in anchor)
mw = sum(tok.decode(w["ids"]) != w["text"] for w in gdev)
la = all(len(x["ids"]) <= 128 for x in anchor)
lw = all(len(w["ids"]) <= 256 for w in gdev)
texts = [tok.decode(x["ids"]) for x in anchor]
h = hashlib.sha256(json.dumps(texts, sort_keys=True, ensure_ascii=False, separators=(",", ":"),
                              allow_nan=False).encode("utf-8")).hexdigest()
want = re.search(r"锚文本 512 篇解码文本 \| `([0-9a-f]{64})`", pf).group(1)
print("  anchor documents %d: text != decode(ids): %d; all ids <= 128: %s" % (len(anchor), ma, la))
print("  D1 DEV windows %d: text != decode(ids): %d; all ids <= 256: %s" % (len(gdev), mw, lw))
print("  sha256(canonical JSON list of decode(ids) of the 512 anchor documents) %s; frozen %s: %s" % (
    h, want, "same" if h == want else "DIFFERENT"))
bad += (ma != 0) + (mw != 0) + (not la) + (not lw) + (h != want)
print()
print("PART C2: differences %d" % bad)
print("RESULT: %s" % ("PASS" if bad == 0 else "FAIL"))
sys.exit(0 if bad == 0 else 1)
