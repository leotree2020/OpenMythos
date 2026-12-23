"""SANDBOX：不是证据

SKEL-3 smoke (OWNER_MESSAGE_3.md part E; `python metrix/skeleton/run_skel3.py --smoke`): the whole flow of
run_skel3.run_segments on the CPU with E2B's random small model, nothing downloaded, no real weights, no tokenizer
files. What is real and what stands in:

  real      the model object: E2B's smoke model (metrix_e2b.models.smoke_model, random weights) built from the
            configuration SKEL-2's committed smoke record holds (smoke/2/skel2_result.json; the container has no
            Qwen config to derive it from) -- its state_sha256 must be that record's N;
            the 360 DEV questions, the 84 manual sections and the 84 training sentences of exam_v1; the letter
            scoring (base_select.score_model); the retrieval and its check against exam_v1's records; the training
            (sb16_train.train_f, recipe B: gradient checkpointing and bitsandbytes AdamW8bit, 120 steps, light
            checks at 40 and 80); the difference (skel_delta), its file, taken off / hung on again by open_mode and
            every state_sha256 check; the words; every output file.
  stand-in  the tokenizer: SmokeTokenizer below (a word-level stand-in with Qwen3's chat-template text; the real
            tokenizer is not in this container and may not be downloaded);
            the four E2B rulers (D1-diff, D2', GSM8K, IFEval): stand_in_rulers returns base4b's N values (D1-diff:
            the reference NLL + 0.01) -- E2B's fixed item sets and the tokenizer are not here. Their code path
            (run_skel3.e2b_rulers) is NOT exercised by the smoke run;
            base_select's comparison: there is no record of the smoke model (compare.equal is None);
            git: nothing is committed or pushed; the clock is real but nothing comes near it.
The numbers of a random model mean nothing; the smoke run shows that the flow runs end to end.
"""
import hashlib
import json
import re
import socket
import sys
import tempfile
from pathlib import Path

import torch
from transformers import AutoConfig

HERE = Path(__file__).resolve().parent
SKEL2_SMOKE = HERE / "smoke" / "2" / "skel2_result.json"
NOTE = ("SMOKE（CPU，E2B 的随机小模型；分词器与四把 E2B 尺子是替身，数值没有含义，只说明流程跑通）")
EVAL_UNITS = 8


class SmokeTokenizer:
    """Word-level stand-in: a token per run of letters / digits / underscore and per other character except the
    space; ids from a hash (below the model's vocabulary), the option letters A-G fixed. The chat text is Qwen3's
    template for one user turn (with enable_thinking=False the empty think block follows the generation prompt)."""
    pad_token_id = 151643
    eos_token_id = 151645
    PIECE = re.compile(r"[A-Za-z0-9_]+|[^A-Za-z0-9_ ]")
    LETTERS = {x: 10 + i for i, x in enumerate("ABCDEFG")}

    def __init__(self, vocab_size):
        self.n = min(vocab_size, 151000) - 1000

    def encode(self, text, add_special_tokens=False):
        if add_special_tokens:
            raise ValueError("the stand-in adds no special tokens")
        return [self.LETTERS[p] if p in self.LETTERS else
                1000 + int(hashlib.sha256(p.encode("utf-8")).hexdigest()[:12], 16) % self.n
                for p in self.PIECE.findall(text)]

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=True, enable_thinking=True):
        if tokenize or not add_generation_prompt or len(messages) != 1 or messages[0]["role"] != "user":
            raise ValueError("the stand-in renders one user turn with the generation prompt, as text")
        return "<|im_start|>user\n%s<|im_end|>\n<|im_start|>assistant\n%s" % (
            messages[0]["content"], "" if enable_thinking else "<think>\n\n</think>\n\n")


def smoke_config():
    """(config, record) of E2B's smoke model as SKEL-2's smoke run recorded it."""
    from metrix_e2b import frozen as FZ
    sm = json.loads(SKEL2_SMOKE.read_text(encoding="utf-8"))
    rec, n_sha = sm["model"]["smoke_model"], sm["n"]["state_sha256"]
    want = dict(rec["config"])
    if FZ.sha256_hex(FZ.canonical_bytes(want)) != rec["config_sha256"]:
        raise SystemExit("REFUSED: the smoke model's recorded configuration does not have its recorded sha256")
    kw = {k: v for k, v in want.items() if k not in ("model_type", "transformers_version")}
    kw["num_hidden_layers"] = len(kw["layer_types"])        # the constructor's own check; E2B sets the overrides after
    cfg = AutoConfig.for_model(want["model_type"], **kw)
    cfg.num_hidden_layers = want["num_hidden_layers"]
    got = json.loads(json.dumps(cfg.to_dict(), sort_keys=True, default=str))
    if got != want:
        raise SystemExit("REFUSED: the rebuilt smoke configuration differs from the recorded one")
    return cfg, {"config_sha256": rec["config_sha256"], "source": "metrix/skeleton/smoke/2/skel2_result.json",
                 "n_state_sha256_recorded": n_sha}


def stand_in_rulers(S3):
    values_of = {"d1_diff": S3.REFERENCE_NLL + 0.01, "d2prime": S3.N_BASELINE["d2prime"],
                 "gsm8k": S3.N_BASELINE["gsm8k"], "ifeval_loose": S3.N_BASELINE["ifeval_loose"]}

    def rulers(model, wanted, who, op, values, detail):
        for k in wanted:
            with op("stand_in_%s" % k, "%s: stand-in for %s" % (who, S3.RULER_NAMES[k])):
                values[k] = values_of[k]
            detail[k] = {"stand_in": True, "value": values_of[k],
                         "note": "not measured: a designed value (base4b's N value; D1-diff: the reference + 0.01)"}
    return rulers


def run(RS, out_dir=None, steps_note=None):
    """The smoke run with run_skel3's own segments (`RS`: the run_skel3 module). Returns the exit code: 0 when the
    five segments are DONE and the delta word is DELTA_OK_4B."""
    from metrix_e2b import contract_e2 as CE
    from metrix_e2b import frozen_e2 as FE
    from metrix_e2b import mode as M
    from metrix_e2b import models as MD
    S3, R4, T, L = RS.S3, RS.R4, RS.T, RS.L
    out_dir = Path(out_dir) if out_dir is not None else RS.SMOKE_DIR
    print(NOTE, flush=True)
    contract = CE.load(FE.load(RS.REPO))
    plan = RS.check_plan(contract)
    RS.BS.check_exam_data()
    questions, rules, train_rows = RS.load_exam()
    cfg, cfg_rec = smoke_config()
    tok = SmokeTokenizer(cfg.vocab_size)
    seqs = T.encode_corpus(tok, train_rows, contract.v1b.training.endoftext_id)
    work = Path(tempfile.mkdtemp(prefix="skel3_smoke_"))
    clock = L.Clock(work / "clock.json")
    R4.log("smoke: %d questions, %d sections, %d training sentences (%d stand-in tokens); work dir %s" % (
        len(questions), len(rules), len(seqs), sum(len(s) for s in seqs), work))

    def load_base():
        return MD.smoke_model(cfg, "cpu")

    env = RS.Env(contract=contract, mode=M.smoke_mode(EVAL_UNITS), device="cpu", clock=clock, load_base=load_base,
                 tok=tok, questions=questions, rules=rules, seqs=seqs, rulers=stand_in_rulers(S3),
                 module_dir=work / "modules", commit=lambda segment: "not committed (smoke)",
                 n_sha=cfg_rec["n_state_sha256_recorded"], base_reference=None,
                 base_model={"smoke": "E2B's random smoke model", "config_sha256": cfg_rec["config_sha256"]},
                 train_data=RS.train_data_record(train_rows, seqs))
    res = RS.new_result({
        "smoke": True, "note": NOTE, "started_utc": R4.utc(), "hostname": socket.gethostname(),
        "environment": "CPU (no GPU): smoke", "device": {"name": "cpu (smoke)", "total_memory": None},
        "run_commit": RS.B4.git("rev-parse", "HEAD"), "torch": torch.__version__, "command": sys.argv,
        "model": {"smoke_model": cfg_rec, "parameters": None}, "plan_from_contract": plan,
        "stand_ins": {"tokenizer": "skel3_smoke.SmokeTokenizer (word-level)",
                      "rulers": "skel3_smoke.stand_in_rulers (designed values; e2b_rulers is not run)",
                      "base_select_comparison": "none", "git": "nothing committed or pushed"},
        "exam": {"questions": len(questions), "sections": len(rules)}, "train_data": env.train_data,
        "determinism_first": RS.B4.DETERMINISM.get("settings")})
    env.write = RS.writer(env, res, out_dir, NOTE)
    v = RS.run_segments(env, res)
    RS.log_words(v)
    done = [k for k in S3.SEGMENTS if res["segments"][k]["status"] == S3.DONE]
    ok = len(done) == len(S3.SEGMENTS) and v["delta"]["word"] == S3.DELTA_OK and \
        res["segments"][S3.SEG_RAG]["retrieval"]["equal"]
    R4.log("smoke: segments DONE %d of %d; outputs in %s" % (len(done), len(S3.SEGMENTS), R4.shown(out_dir)))
    print("RESULT: %s" % ("SMOKE PASS" if ok else "SMOKE FAIL"))
    return 0 if ok else 1
