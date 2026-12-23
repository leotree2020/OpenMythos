"""data-auditor, stage D patch (staged tree fcd54380), round 1: helpers of the id_* scripts.

The auditor's own parts (nothing of the Executor's code is imported, called or copied here):
  - the auditor's tokenizer route: tokenizers.Tokenizer.from_file(tokenizer.json) + the chat template of
    tokenizer_config.json rendered with jinja2 (one user turn, add_generation_prompt=true, enable_thinking=false, no
    system prompt), as in the auditor's earlier ib_1_d2.py; the 4 tokenizer files are checked against DATA_MANIFEST.
  - the auditor's inputs of one evaluation part (protocol section 0, 5, 7.1): QA = encode(chat(q) + 'The answer is' + ' '
    + c) for the 4 candidates of each question in the order of candidates.json, questions in the order of dev_qa.jsonl;
    D1 = the stored ids of each window; D2 = encode(chat(p) + 'The answer is').
  - a random-initialisation Qwen3 model built by the auditor from the pinned config.json (no weights) reduced in depth
    and width.
The Executor's package is put on sys.path only by `executor()`, which returns the Executor's modules and objects as
the OBJECT UNDER TEST (Pilot C1 ruling item 5: the Executor's code may be run as a driver; every expectation is
computed by the auditor).
"""
import hashlib
import json
import os
import sys

REPO = "/home/user/OpenMythos"
V1 = REPO + "/metrix/e1-v1"
TOKENIZER_FILES = ("tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt")
LETTERS = ("A", "B", "C", "D")
PREFIX = "The answer is"


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_rows(path):
    with open(path, encoding="utf-8") as f:
        if path.endswith(".jsonl"):
            return [json.loads(ln) for ln in f if ln.strip()]
        return json.load(f)


def load_data(data_dir, names=("facts.jsonl", "dev_qa.jsonl", "candidates.json", "general_dev.jsonl", "d2_dev.jsonl")):
    return {n: read_rows(os.path.join(data_dir, n)) for n in names}


class AuditorTokenizer:
    """The auditor's tokenizer route (tokenizers + jinja2)."""

    def __init__(self, inputs):
        from tokenizers import Tokenizer
        import jinja2
        import jinja2.ext
        import jinja2.sandbox
        d = os.path.join(inputs, "qwen_tokenizer")
        dm = json.load(open(V1 + "/DATA_MANIFEST.json", encoding="utf-8"))
        want = dm["model"]["tokenizer"]["files_sha256"]
        self.file_check = {n: sha_file(os.path.join(d, n)) == want[n] for n in TOKENIZER_FILES}
        if not all(self.file_check.values()):
            raise SystemExit("tokenizer files differ from DATA_MANIFEST: %s" % self.file_check)
        self.tk = Tokenizer.from_file(os.path.join(d, "tokenizer.json"))
        cfg = json.load(open(os.path.join(d, "tokenizer_config.json"), encoding="utf-8"))
        env = jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                                           extensions=[jinja2.ext.loopcontrols])
        self.tmpl = env.from_string(cfg["chat_template"])
        gm = json.load(open(V1 + "/DAMAGE_MANIFEST.json", encoding="utf-8"))
        self.letter_ids = [gm["d2"]["letter_token_ids"][x] for x in LETTERS]
        self.pad_id = 151643        # DATA_MANIFEST.json: "<|endoftext|> (id 151643)"
        assert "<|endoftext|> (id 151643)" in json.dumps(dm, ensure_ascii=False)

    def enc(self, text):
        return self.tk.encode(text, add_special_tokens=False).ids

    def chat(self, p):
        return self.tmpl.render(messages=[{"role": "user", "content": p}], add_generation_prompt=True,
                                enable_thinking=False, tools=None)

    def d2_context(self, prompt):
        ctx = self.chat(prompt) + PREFIX
        ids = self.enc(ctx)
        for x, lid in zip(LETTERS, self.letter_ids):
            if self.enc(ctx + " " + x) != ids + [lid]:
                raise SystemExit("letter %s is not one token after the context" % x)
        return ids

    def qa_inputs(self, question, candidates):
        ctx = self.chat(question) + PREFIX
        return [self.enc(ctx + " " + c) for c in candidates]


def part_inputs(at, data, qa_file, d1_file, d2_file):
    """The auditor's id sequences of QA, D1, D2 in evaluation order."""
    cands = data["candidates.json"]
    qa = [ids for q in data[qa_file] for ids in at.qa_inputs(q["question"], cands[q["fact_id"]])]
    d1 = [list(w["ids"]) for w in data[d1_file]]
    d2 = [at.d2_context(it["prompt"]) for it in data[d2_file]]
    return {"qa": qa, "d1": d1, "d2": d2}


def largest_batch(seqs, bs):
    """max over consecutive slices of bs: len(slice) x max length in the slice (0 for none)."""
    best = 0
    for i in range(0, len(seqs), bs):
        c = seqs[i:i + bs]
        best = max(best, len(c) * max(len(s) for s in c))
    return best


def tiny_model(inputs, seed, attn="eager", layers=2):
    """A random-initialisation Qwen3ForCausalLM of the pinned config.json (vocab 151936, tied embeddings) reduced in
    depth and width; float32; no weight file is read."""
    import torch
    from transformers import Qwen3Config, Qwen3ForCausalLM
    cfg = json.load(open(os.path.join(inputs, "qwen_model", "config.json"), encoding="utf-8"))
    cfg.update({"num_hidden_layers": layers, "hidden_size": 64, "intermediate_size": 128, "num_attention_heads": 4,
                "num_key_value_heads": 2, "head_dim": 16, "max_window_layers": layers, "torch_dtype": "float32"})
    c = Qwen3Config(**{k: v for k, v in cfg.items() if k not in ("architectures", "transformers_version")})
    c._attn_implementation = attn
    torch.manual_seed(seed)
    m = Qwen3ForCausalLM(c).to(torch.float32).eval()
    return m


def executor(inputs):
    """OBJECT UNDER TEST: the Executor's package of the working tree (= the staged review tree) and its frozen-file
    objects, contract and tokenizer."""
    os.environ["METRIX_INPUTS_DIR"] = inputs
    src = V1 + "/src"
    if src not in sys.path:
        sys.path.insert(0, src)
    from metrix_e1v1 import contract as C
    from metrix_e1v1 import data as D
    from metrix_e1v1 import evaluate as EV
    from metrix_e1v1 import frozen as FZ
    fz = FZ.load()
    contract = C.load(fz)
    p, dp = D.params(fz), D.DD.damage_params(fz)
    tok = D.load_qwen_tokenizer(p, D.check_inputs(fz, p, dp, inputs)[0])
    return {"fz": fz, "contract": contract, "tok": tok, "EV": EV, "D": D, "FZ": FZ}
