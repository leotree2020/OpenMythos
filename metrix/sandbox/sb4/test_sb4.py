"""SANDBOX：不是证据

Tests of SB4 (CPU only; no model weights; the smoke model is random). From the repository root:
  SB4_INPUTS=DIR [SB4_DATA=DIR] python -m pytest -v -p no:cacheprovider metrix/sandbox/sb4/test_sb4.py
SB4_INPUTS: SB3's non-TEST inputs, qwen_model/config.json and SB4's new inputs (sb4_data.py fetch); SB4_DATA: E2B's
generated non-TEST files (the real D2 DEV items); the tests that need them are skipped without them.

OWNER_MESSAGE.md part C item 2:
- no Metrix TEST file is opened: the SB4 / SB5 sources name no TEST file outside the guard block of sb4_data.py (static
  scan); the guard refuses the TEST files of this checkout and lets SB4's / SB5's files through (the strace checks of
  the smokes are in acceptance/);
- GSM8K: only the train split file is downloaded (the download functions replaced by recorders) and read; the sample;
- the official IFEval checker gives the expected judgements on made-up outputs (also the two NLTK-based checks), with
  no download (nltk.data.path is the pinned punkt_tab only); langdetect seeded: the same result in two processes;
- the answer extraction rules (GSM8K) as unit tests;
- the D2' selection rule;
- the time stops of the run (the Guard with SB4's first estimates, run_all's NOT_RUN / CUT, the simulated-clock
  scenarios replayed by sb4_estimate.simulate and, when present, the outcome of the simulated-clock smokes).
And: the four scoring methods (one letter token each; method 1 is evaluate's D2); next_token_scores equals
evaluate.next_token_logprobs bitwise and score_method(method 1) equals evaluate.score_d2; training without checks
equals training with checks up to the stop (F, A, R-T; state_sha256 after every step); the plan against the records;
the reproducibility comparisons; the intervals recomputed from the smoke output.
"""
import dataclasses
import json
import os
import re
import subprocess
import sys
import zipfile
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_sb4 as RUN                           # noqa: E402  (installs the SB4 TEST guard in this process)
import sb4_analysis as AN                       # noqa: E402
import sb4_data as SD                           # noqa: E402
import sb4_estimate as EST                      # noqa: E402
import sb4_eval as EV                           # noqa: E402
import sb4_limits as LM                         # noqa: E402
import sb3_data as SD3                          # noqa: E402
import sb3_train as TR                          # noqa: E402
from metrix_e2b import contract_e2 as CE        # noqa: E402
from metrix_e2b import data as D                # noqa: E402
from metrix_e2b import evaluate as E            # noqa: E402
from metrix_e2b import frozen_e2 as FE          # noqa: E402
from metrix_e2b import mode as M                # noqa: E402
from metrix_e2b import models as MD             # noqa: E402
from metrix_e2b import train as T               # noqa: E402

INPUTS = os.environ.get("SB4_INPUTS")
DATA = os.environ.get("SB4_DATA")
needs_inputs = pytest.mark.skipif(not INPUTS, reason="SB4_INPUTS not set")
needs_data = pytest.mark.skipif(not (INPUTS and DATA), reason="SB4_INPUTS and SB4_DATA not set")
F = Fraction
SD.install_test_guard()
MODE = M.smoke_mode(1000)


@pytest.fixture(scope="module")
def fz():
    return FE.load(SD.REPO_ROOT)


@pytest.fixture(scope="module")
def contract(fz):
    return CE.load(fz)


@pytest.fixture(scope="module")
def tok(fz):
    if not INPUTS:
        pytest.skip("SB4_INPUTS not set")
    return SD3.load_tokenizer(fz, INPUTS)


# ------------------------------------------------------------------------------------------------ no TEST

FORBIDDEN = (r"test_qa", r"general_test", r"d2_test", r"d1_test", r"test_details", r"test_evaluation", r"test-",
             r"test_data", r"TEST_LOAD", r"test_load", r"\bsplit=", r"split\s*=\s*['\"]", r"['\"]test['\"]",
             r"['\"]TEST['\"]", r"build_d1_test", r"build_d2_test", r"count_rows\(", r"fetch_inputs\(",
             r"check_inputs\(", r"generate\(fz", r"listdir\(", r"scandir\(", r"os\.walk", r"rglob")
# The directory listings of the sources: the unpacked punkt_tab tree under --inputs (its sha256; the allowed files).
ALLOWED_LISTING = {("sb4_data.py", "files = sorted((p.relative_to(root.parent).as_posix(), p) for p in root.rglob"),
                   ("sb4_check_trace.py", "allowed |= {p.resolve() for p in tree.rglob(")}


def sources():
    out = sorted(p for p in HERE.glob("*.py") if not p.name.startswith("test_"))
    sb5 = HERE.parent / "sb5"
    out += sorted(p for p in sb5.glob("*.py") if not p.name.startswith("test_"))
    return out


def test_sources_name_no_test():
    """The only TEST names of the SB4 / SB5 sources: the guard block of sb4_data.py. evaluate_model is called only
    with parts=P.EVAL_PARTS (DEV), never with a split; the GSM8K file is the train split's."""
    data_lines = (HERE / "sb4_data.py").read_text(encoding="utf-8").splitlines()
    a = data_lines.index("# --- TEST guard names (the only TEST file names in the SB4 / SB5 sources; the tests allow "
                         "them in this block only)")
    b = data_lines.index("# --- end of the TEST guard names")
    assert b - a == 4
    hits = []
    for p in sources():
        lines = p.read_text(encoding="utf-8").splitlines()
        for i, ln in enumerate(lines, 1):
            if p.name == "sb4_data.py" and a + 1 < i < b + 1:
                continue
            for pat in FORBIDDEN:
                if re.search(pat, ln) and not any(p.name == f and s in ln for f, s in ALLOWED_LISTING):
                    hits.append((p.name, i, pat))
        text = "\n".join(lines)
        for m in re.finditer(r"evaluate_model\(([^)]*)\)", text):
            assert "parts=P.EVAL_PARTS" in m.group(1) and "split" not in m.group(1), (p.name, m.group(0))
    assert hits == []
    assert SD.GSM8K["file"].startswith("main/train-") and SD.GSM8K["file"].endswith(".parquet")


def _refused(path):
    before = len(SD._GUARD["refused"])
    with pytest.raises(PermissionError, match="SB4 TEST guard"):
        open(path, "rb").close()
    assert SD._GUARD["refused"][before:] == [str(path)]


def test_guard_refuses_the_test_files_of_this_checkout(tmp_path):
    res = SD.E2B_RESULTS
    for name in SD.TEST_GUARD_NAMES + ("gpu_clock.json", "device_ledger.json", "runs/F-cons-101.json",
                                       "runs/Z-101.json"):
        if (res / name).exists():
            _refused(res / name)
    details = res / SD.TEST_GUARD_DIR
    if details.exists():
        with pytest.raises(PermissionError):
            os.listdir(details)
        _refused(details / "any_name.json")
    if SD.E2B_AUDIT.exists():
        with pytest.raises(PermissionError):
            os.listdir(SD.E2B_AUDIT)
    split_file = SD.TEST_GUARD_PARQUET[0] + "00000-of-00001" + SD.TEST_GUARD_PARQUET[1]
    for name in FE.TEST_FILES + (split_file,):
        _refused(tmp_path / name)
    _refused(tmp_path / "main" / split_file)
    _refused(tmp_path / "x" / SD.TEST_GUARD_DIR / "a.json")


def test_guard_lets_the_sb4_sb5_files_through(tmp_path):
    used = ["n_dev_record.json", "step1_record.json"] + ["runs/%s.json" % r for r in (
        "F-stage1-101", "A-stage1-101", "F-seq-101", "F-seq-202", "A-seq-101", "A-seq-202", "F-rep4-101",
        "F-rep4-202")]
    for name in used:
        assert name in SD.RESULTS_ALLOWED
        open(SD.E2B_RESULTS / name, "rb").close()
    for p in (SD.SB3_DIR / "results" / "sb3_result.json", tmp_path / "train-00000-of-00001.parquet",
              tmp_path / "ifeval_input_data.jsonl", tmp_path / "punkt_tab.zip", tmp_path / "d2_dev.jsonl"):
        assert not SD.is_test_path(p), p


def test_fetch_downloads_only_the_train_split(tmp_path, monkeypatch):
    import huggingface_hub
    hf, urls = [], []
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda repo, f, **k: hf.append((repo, f, k)))

    def fake_download(url, dest, sha, size):
        urls.append(url)
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        if dest.name.endswith(".zip"):
            with zipfile.ZipFile(dest, "w") as z:
                z.writestr("punkt_tab/README", "x")
        else:
            Path(dest).write_text("x")
    monkeypatch.setattr(SD, "_download", fake_download)
    monkeypatch.setattr(SD, "check_new_inputs", lambda d: {})
    SD.fetch_new_inputs(tmp_path)
    assert [(r, f) for r, f, _ in hf] == [(SD.GSM8K["repo"], SD.GSM8K["file"]), (SD.IFEVAL["repo"], SD.IFEVAL["file"])]
    assert [k["revision"] for _, _, k in hf] == [SD.GSM8K["revision"], SD.IFEVAL["revision"]]
    assert len(urls) == len(SD.CHECKER["files"]) + 1 and all(SD.CHECKER["commit"] in u or SD.PUNKT_TAB["commit"] in u
                                                              for u in urls)
    assert not any(SD.is_test_path(f) for _, f, _ in hf) and not any(SD.is_test_path(u) for u in urls)


@needs_inputs
def test_gsm8k_train_rows_and_sample():
    rows = SD.read_gsm8k(INPUTS)
    assert len(rows) == SD.GSM8K["rows"] == 7473
    s = SD.gsm8k_sample(rows)
    assert len(s) == 200 and len({r["row"] for r in s}) == 200
    assert [r["row"] for r in s[:10]] == [5085, 4989, 7283, 2328, 1955, 1557, 615, 6581, 4706, 127]
    assert SD.gsm8k_sample(rows, 7) == s[:7]
    files = sorted(str(p.relative_to(Path(INPUTS) / SD.GSM8K["dir"])) for p in
                   (Path(INPUTS) / SD.GSM8K["dir"]).glob("*/*.parquet"))
    assert files == [SD.GSM8K["file"]]


@needs_inputs
def test_ifeval_rows_and_sample():
    rows = SD.read_ifeval(INPUTS)
    assert len(rows) == 541
    s = SD.ifeval_sample(rows)
    assert len(s) == 150 and len({r["key"] for r in s}) == 150
    assert [r["key"] for r in s[:4]] == [1001, 2359, 1216, 24]
    assert SD.ifeval_sample(rows, 5) == s[:5]


# ------------------------------------------------------------------------------------------------ GSM8K rules

@pytest.mark.parametrize("text,want", [
    ("The total is 1,234 apples and 5 pears.", "5"),
    ("Answer: 1,234", "1234"),
    ("Answer: 10,000,000", "10000000"),
    ("Answer: -7", "-7"),
    ("(-3)", "-3"),
    ("3-2=1", "1"),
    ("x-7", "7"),
    ("5x-3", "3"),
    ("$18.00", "18.00"),
    ("It costs 2.", "2"),
    ("Answer: 12,34", "34"),
    ("1.5.", "1.5"),
    ("<think>The answer is 99</think>\nAnswer: 5", "5"),
    ("<think>99</think>", None),
    ("no number here", None),
    ("Answer: 0.5", "0.5"),
])
def test_extract_last_number(text, want):
    assert EV.extract_last_number(text) == want


def test_numbers_in_and_normalize():
    assert EV.numbers_in("3-2=1") == ["3", "2", "1"]
    assert EV.numbers_in("a -4 and 1,000.5") == ["-4", "1000.5"]
    assert EV.normalize_number("18") == EV.normalize_number("18.00") == EV.normalize_number("1,8")
    assert EV.normalize_number(None) is None and EV.normalize_number("abc") is None


def test_gsm8k_gold_and_judge():
    ans = "She pays 3 * 6 = <<3*6=18>>18 dollars.\n#### 18"
    assert EV.gsm8k_gold(ans) == EV.normalize_number("18")
    assert EV.gsm8k_judge("so she pays $18.00.\nAnswer: 18.00", ans)["correct"]
    assert not EV.gsm8k_judge("Answer: 17", ans)["correct"]
    j = EV.gsm8k_judge("I do not know", ans)
    assert j == {"pred": None, "pred_value": None, "gold": "18", "correct": False}
    assert EV.gsm8k_gold("x #### 1,000") == EV.normalize_number("1000")
    with pytest.raises(Exception):
        EV.gsm8k_gold("no hashes")


# ------------------------------------------------------------------------------------------------ IFEval checker

def _row(key, ids, kwargs, prompt="Write something."):
    return {"key": key, "prompt": prompt, "instruction_id_list": ids, "kwargs": kwargs}


IFEVAL_CASES = [
    (_row(1, ["punctuation:no_comma"], [{}]), "Hello world", (True, True)),
    (_row(2, ["punctuation:no_comma"], [{}]), "Hello, world", (False, False)),
    (_row(3, ["punctuation:no_comma"], [{}]), "Sure, here it is:\nhello world", (False, True)),
    (_row(4, ["change_case:english_lowercase"], [{}]), "this is all in lower case english text.", (True, True)),
    (_row(5, ["change_case:english_lowercase"], [{}]), "This Is Not Lower Case.", (False, False)),
    (_row(6, ["detectable_format:title"], [{}]), "<<My Title>>\nSome text.", (True, True)),
    (_row(7, ["detectable_format:title"], [{}]), "My Title\nSome text.", (False, False)),
    (_row(8, ["length_constraints:number_sentences"], [{"relation": "less than", "num_sentences": 3}]),
     "One sentence here. Another one here.", (True, True)),
    (_row(9, ["length_constraints:number_sentences"], [{"relation": "at least", "num_sentences": 3}]),
     "One sentence here. Another one here.", (False, False)),
    (_row(10, ["change_case:capital_word_frequency"], [{"capital_relation": "less than", "capital_frequency": 2}]),
     "HELLO world, how are you?", (True, True)),
    (_row(11, ["change_case:capital_word_frequency"], [{"capital_relation": "less than", "capital_frequency": 2}]),
     "HELLO WORLD HOW ARE YOU", (False, False)),
    (_row(12, ["language:response_language"], [{"language": "en"}]),
     "This answer is written in plain English, with ordinary words and sentences.", (True, True)),
    (_row(13, ["language:response_language"], [{"language": "de"}]),
     "This answer is written in plain English, with ordinary words and sentences.", (False, False)),
    (_row(14, ["punctuation:no_comma", "change_case:english_lowercase"], [{}, {}]), "hello there friend",
     (True, True)),
    (_row(15, ["punctuation:no_comma"], [{}]), "   ", (False, False)),
]


@needs_inputs
@pytest.mark.parametrize("row,response,want", IFEVAL_CASES, ids=[str(c[0]["key"]) for c in IFEVAL_CASES])
def test_ifeval_official_checker_on_made_up_outputs(row, response, want):
    lib = SD.load_checker(INPUTS)
    got = EV.ifeval_judge(lib, row, response)
    assert (got["strict"], got["loose"]) == want
    assert len(got["strict_list"]) == len(row["instruction_id_list"])


@needs_inputs
def test_checker_reads_only_the_pinned_nltk_data():
    import langdetect
    import nltk
    SD.load_checker(INPUTS)
    assert nltk.data.path == [str(SD.nltk_dir(INPUTS).resolve())]
    assert langdetect.DetectorFactory.seed == SD.LANGDETECT_SEED == 0
    s = EV.ifeval_summary([{"strict": True, "loose": True, "strict_list": [True, False], "loose_list": [True, True]},
                           {"strict": False, "loose": True, "strict_list": [False], "loose_list": [True]}])
    assert (s["strict"], s["loose"], s["instruction_strict"], s["instruction_loose"]) == (F(1, 2), 1, F(1, 3), 1)


@needs_inputs
def test_langdetect_is_the_same_in_two_processes():
    code = ("import sys; sys.path.insert(0, %r); import sb4_data as SD; SD.install_test_guard(); "
            "SD.load_checker(%r); from langdetect import detect_langs; "
            "print([str(x) for x in detect_langs('Ok fine, ja gut, si bueno, oui.')])" % (str(HERE), INPUTS))
    outs = [subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1")) for _ in range(2)]
    assert all(o.returncode == 0 for o in outs), [o.stderr[-2000:] for o in outs]
    assert outs[0].stdout == outs[1].stdout and outs[0].stdout.strip()


# ------------------------------------------------------------------------------------------------ D2' rule

def _c(n, mass, acc):
    return {"number": n, "name": "m%d" % n, "median_letter_mass": mass, "acc": acc}


def test_select_d2prime():
    assert EV.select_d2prime([_c(1, 0.1, F(9, 10)), _c(2, 0.6, F(1, 2)), _c(3, 0.7, F(3, 5)),
                              _c(4, 0.5, F(3, 5))])["number"] == 3
    assert EV.select_d2prime([_c(1, 0.4999999, F(1)), _c(2, 0.2, F(1))]) is None
    assert EV.select_d2prime([_c(2, 0.5, F(1, 5)), _c(4, 0.99, F(1, 10))])["number"] == 2
    assert EV.select_d2prime([_c(4, 0.9, F(1, 2)), _c(3, 0.8, F(1, 2))])["number"] == 3
    assert EV.select_d2prime([]) is None and EV.MASS_THRESHOLD == F(1, 2)


def test_summarize_scores_and_letter_mass():
    import math
    rows = [{"scores": [math.log(0.5), math.log(0.25), math.log(0.125), math.log(0.0625)], "correct": True,
             "top_id": 7, "letter_mass": 0.9375},
            {"scores": [math.log(0.01)] * 4, "correct": False, "top_id": 9, "letter_mass": 0.04},
            {"scores": [math.log(0.2)] * 4, "correct": False, "top_id": 7, "letter_mass": 0.8}]
    assert EV.letter_mass(rows[0]["scores"]) == pytest.approx(0.9375, abs=1e-15)

    class Tok:
        def decode(self, ids):
            return "<%d>" % ids[0]
    s = EV.summarize_scores(rows, Tok(), (7, 8, 10, 11))
    assert s["acc"] == F(1, 3) and s["letter_mass"]["median"] == 0.8
    assert s["top_tokens"] == [{"token": "<7>", "id": 7, "count": 2}, {"token": "<9>", "id": 9, "count": 1}]
    assert s["top_is_a_letter"] == 2


# ------------------------------------------------------------------------------------------------ the methods

@pytest.fixture(scope="module")
def smoke(fz, contract, tok):
    from metrix_e2b import compute as CP
    CP.set_determinism(contract)
    tr = contract.v1b.training
    rows, batches, _ = SD3.synthetic_data(fz, tok, tr.anchor_n_docs)
    cfg, _ = MD.smoke_config(fz, INPUTS)
    b_rows = {k: D.batch_rows(rows["train_F.jsonl"], v) for k, v in batches.items()}
    seqs = T.encode_batches(tok, b_rows, tr.endoftext_id)
    return {"rows": rows, "cfg": cfg, "seqs": seqs, "anchors": [r["ids"] for r in rows["anchor_text.jsonl"]],
            "n": len(seqs["batch1"])}


@needs_inputs
def test_methods_add_one_letter_token(fz, contract, tok, smoke):
    ev, dp = contract.v1b.evaluation, EV.d2_params(fz)
    EV.check_method1_is_d2(tok, ev)
    assert EV.letter_ids(EV.METHODS[0], tok) == (362, 425, 356, 422)
    assert EV.letter_ids(EV.METHODS[1], tok) == EV.letter_ids(EV.METHODS[2], tok) == (32, 33, 34, 35)
    assert EV.letter_ids(EV.METHODS[3], tok) == (362, 425, 356, 422)
    for it in smoke["rows"]["d2_dev.jsonl"]:
        p = it["prompt"]
        ctx = {m.name: EV.context_text(m, tok, p, ev, dp) for m in EV.METHODS}
        assert ctx["F1"] == E.chat_prompt(tok, p) + "The answer is"
        assert EV.method_context(EV.METHODS[0], tok, p, ev, dp) == E.d2_context(tok, p, ev)
        assert ctx["chat-first"].endswith("<|im_start|>assistant\n<think>\n\n</think>\n\n")
        assert ctx["chat-only"] == E.chat_prompt(tok, p + EV.LETTER_ONLY)
        assert ctx["plain"].startswith(dp.d2_instruction + "\n\nQuestion: ") and ctx["plain"].endswith("\nAnswer:")
        assert "<|" not in ctx["plain"]
        for m in EV.METHODS:
            EV.method_context(m, tok, p, ev, dp)


EXAMPLES = {
    "F1": "<|im_start|>user\nAnswer the following multiple choice question with the letter of the correct option.\n\n"
          "Which of the following languages is NOT an example of a creole language in use today?\nA. Haitian Creole\n"
          "B. Bazaar Malay\nC. Swahili\nD. Hindi<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
          "The answer is D",
    "chat-first": "<|im_start|>user\nAnswer the following multiple choice question with the letter of the correct "
                  "option.\n\nWhich of the following languages is NOT an example of a creole language in use today?"
                  "\nA. Haitian Creole\nB. Bazaar Malay\nC. Swahili\nD. Hindi<|im_end|>\n<|im_start|>assistant\n"
                  "<think>\n\n</think>\n\nD",
    "chat-only": "<|im_start|>user\nAnswer the following multiple choice question with the letter of the correct "
                 "option.\n\nWhich of the following languages is NOT an example of a creole language in use today?\n"
                 "A. Haitian Creole\nB. Bazaar Malay\nC. Swahili\nD. Hindi\n\nAnswer with only the letter (A, B, C, "
                 "or D) of the correct option.<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\nD",
    "plain": "Answer the following multiple choice question with the letter of the correct option.\n\nQuestion: Which "
             "of the following languages is NOT an example of a creole language in use today?\nA. Haitian Creole\n"
             "B. Bazaar Malay\nC. Swahili\nD. Hindi\nAnswer: D",
}


@needs_data
def test_real_d2_items_and_example_texts(fz, contract, tok):
    ev, dp = contract.v1b.evaluation, EV.d2_params(fz)
    items = SD3.load_rows(DATA, ("d2_dev.jsonl",))["d2_dev.jsonl"]
    assert len(items) == 700 and items[0]["answer"] == "D"
    for m in EV.METHODS:
        assert EV.example_text(tok, m, items[0]["prompt"], ev, dp, letter="D") == EXAMPLES[m.name]
        for it in items:
            EV.method_context(m, tok, it["prompt"], ev, dp)


@needs_inputs
def test_next_token_scores_equal_evaluate(contract, tok, smoke):
    ev = contract.v1b.evaluation
    items = smoke["rows"]["d2_dev.jsonl"]
    model = MD.smoke_model(smoke["cfg"], "cpu")
    ctxs = [E.d2_context(tok, it["prompt"], ev) for it in items]
    want = E.next_token_logprobs(model, ctxs, ev.d2_letter_ids, ev.endoftext_id, "cpu", 4)
    got = EV.next_token_scores(model, ctxs, ev.d2_letter_ids, ev.endoftext_id, "cpu", 4)
    assert [g["scores"] for g in got] == want
    ref = E.score_d2(model, tok, items, ev, "cpu", EV.SCORE_BATCH)
    rows = EV.score_method(model, tok, items, EV.METHODS[0], ev, EV.d2_params(FE.load(SD.REPO_ROOT)), "cpu")
    assert [(r["item"], r["scores"], r["correct"], r["prediction"]) for r in rows] == [
        (r["item"], r["scores"], r["correct"], r["prediction"]) for r in ref]
    for g in got:
        assert g["top_logprob"] >= max(g["scores"])


# ------------------------------------------------------------------------------------------------ training

def _train(contract, sm, recipe, stage, checks, steps=None, on_event=None, a0=None):
    m = MD.smoke_model(sm["cfg"], "cpu")
    base = T.make_base_copy(m) if recipe.extra == "kl" else None
    spec = T.stage_spec(contract, stage, SD.SEED)
    if steps is not None:
        spec = dataclasses.replace(spec, steps=steps)
    shas = []
    res = TR.train_stage_sb3(m, sm["seqs"], spec, contract, MODE, "cpu", a0, on_event, recipe,
                             docs=sm["anchors"] if recipe.text else None, base=base, checks=checks,
                             log_fn=lambda e: shas.append(T.state_sha256(m)), streams_n=sm["n"])
    return res, shas


@needs_inputs
@pytest.mark.parametrize("name", ["F", "A", "R-T"])
def test_training_without_checks_equals_training_with_checks_up_to_the_stop(contract, smoke, name):
    """With checks: a_0 = 1/5, coarse 6 at 1/2 (switch), per-step 7, 8 at 1/2, 9 at 4/5: REACHED at 9. Without
    checks and 9 steps (run_sb4's way): the same model after every step, the same losses."""
    md = next(x for x in RUN.MODELS if x.name == name)

    def on_event(ev):
        if ev["kind"] != "check":
            return {}
        return {"acq1": F(4, 5) if ev["step"] >= 9 else F(1, 2), "acq2": F(1, 10)}
    r_c, sha_c = _train(contract, smoke, md.recipe, md.stage_key, True, on_event=on_event, a0=F(1, 5))
    r_n, sha_n = _train(contract, smoke, md.recipe, md.stage_key, False, steps=9)
    assert (r_c["outcome"], r_c["s_star"], r_c["stop_step"]) == (T.REACHED, 9, 9)
    assert r_n["steps_run"] == r_n["stop_step"] == 9 and r_n["outcome"] is None and r_n["checks"] == []
    assert sha_c == sha_n and len(set(sha_n)) == 9
    for key in ("rows", "lr", "ce", "loss", "grad_norm"):
        assert [e[key] for e in r_c["log"]] == [e[key] for e in r_n["log"]], key


def test_plan_against_the_contract_and_the_records(contract):
    assert RUN.check_plan(contract)
    assert [(m.name, m.steps) for m in RUN.MODELS] == [("N", 0), ("F", 65), ("A", 52), ("R-T", 90)]
    assert [m.recipe for m in RUN.MODELS[1:]] == [TR.NO_EXTRAS, TR.A_TEXT_ONLY, TR.RECIPES["R-T"]]
    assert AN.reference("F")["state_sha256"].startswith("625bf2ba961f")
    assert AN.reference("A")["state_sha256"].startswith("9e345f4bf7bd")
    assert AN.reference("R-T")["s_star"] == 90 and AN.reference("R-T")["state_sha256"] is None
    bad = (RUN.ModelDef("F", TR.NO_EXTRAS, 64, "F-stage1"),)
    with pytest.raises(Exception, match="s\\*"):
        RUN.check_plan(contract, bad)
    with pytest.raises(Exception, match="configuration"):
        RUN.check_plan(contract, (RUN.ModelDef("F", TR.A_TEXT_ONLY, 65, "F-stage1"),))


# ------------------------------------------------------------------------------------------------ time rules

class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t


def test_guard_first_estimates_and_rules():
    c = FakeClock()
    g = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4", now=c.now, watchdog=False)
    g.start()
    c.t = LM.HARD_SECONDS - LM.SB4_FIRST_ESTIMATE["gen_gsm8k"] + 1.0
    with pytest.raises(LM.TimeLimit, match="not started"):
        g.may_start("gen_gsm8k", "x")
    c.t = 0.0
    with g.op("gen_gsm8k", "x") as r:
        c.t += 50.0
    assert r["seconds"] >= 0
    g.observe("gen_gsm8k", 50.0)
    assert g.estimate("gen_gsm8k") == 75.0
    c.t = LM.HARD_SECONDS - 74.0
    with pytest.raises(LM.TimeLimit):
        g.may_start("gen_gsm8k", "x")
    c.t = LM.HARD_SECONDS - 76.0
    g.may_start("gen_gsm8k", "x")
    c.t = LM.SOFT_SECONDS
    assert not g.may_start_run()
    kinds = {"load", "verify_n", "base_copy", "state_sha", "evaluation", "d2_diag", "a2", "d2prime", "gen_gsm8k",
             "gen_ifeval"} | {"step_%s" % m.recipe.name for m in RUN.MODELS[1:]}
    assert kinds == set(LM.SB4_FIRST_ESTIMATE)
    for sc in EST.SIM_COSTS.values():
        assert set(sc) == kinds


def test_watchdog_label_and_exit(capfd):
    import threading
    ended, codes = threading.Event(), []

    def exit_fn(code):
        codes.append(code)
        ended.set()
    g = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4", hard=0.05, grace=0.0, exit_fn=exit_fn)
    g.start()
    assert ended.wait(5.0) and codes == [LM.WATCHDOG_EXIT]
    assert "[SB4 watchdog]" in capfd.readouterr().err


def test_run_all_not_run_and_cut():
    c = FakeClock()
    g = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4", now=c.now, watchdog=False)
    g.start()
    seen = []

    def one(ctx, md, out):
        seen.append(md.name)
        c.t += 1500.0
        out["gpu_seconds"] = 1500.0
        if md.name == "A":
            out["status"] = RUN.CUT
            raise LM.TimeLimit("test")
        out["status"] = RUN.DONE
    models = []
    end = RUN.run_all(SimpleNamespace(guard=g, write=None), models, one=one)
    assert seen == ["N", "F", "A"] and [m["status"] for m in models] == ["DONE", "DONE", "CUT", "NOT_RUN"]
    assert end.startswith("time limit during A")
    c2 = FakeClock()
    g2 = LM.Guard(LM.SB4_FIRST_ESTIMATE, "SB4", now=c2.now, watchdog=False)
    g2.start()

    def slow(ctx, md, out):
        c2.t += LM.SOFT_SECONDS
        out["status"] = RUN.DONE
    models = []
    end = RUN.run_all(SimpleNamespace(guard=g2, write=None), models, one=slow)
    assert [m["status"] for m in models] == ["DONE", "NOT_RUN", "NOT_RUN", "NOT_RUN"] and "no new model" in end


@pytest.mark.parametrize("scenario", sorted(EST.SIM_COSTS))
def test_sim_scenarios_replayed(scenario):
    rows, end = EST.simulate(EST.sim_ops(EST.SIM_COSTS[scenario]))
    assert {r["model"]: r["status"] for r in rows} == EST.SIM_EXPECT[scenario]
    assert end <= LM.HARD_SECONDS


@pytest.mark.parametrize("scenario", sorted(EST.SIM_COSTS))
def test_sim_smoke_outputs_when_present(scenario):
    p = RUN.SIM_DIR / scenario / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no simulated-clock smoke output")
    res = json.loads(p.read_text(encoding="utf-8"))
    got = {m["name"]: m["status"] for m in res["models"]}
    assert got == EST.SIM_EXPECT[scenario] and res["exit_code"] == 0
    rows, end = EST.simulate(EST.sim_ops(EST.SIM_COSTS[scenario]))
    assert res["gpu_seconds"] == pytest.approx(end)
    for m in res["models"]:
        if m["status"] == "CUT":
            assert m["parts_done"] and m["end"].startswith("time limit")


def test_simulate_rules_on_made_up_ops():
    ops = {"N": [("evaluation", 3000.0)], "F": [("load", 400.0)], "A": [("load", 1.0)], "R-T": [("load", 1.0)]}
    rows, _ = EST.simulate(ops)            # F's load: first estimate 120 s (3000 + 120 <= 3600); A at 3400 s >= 3300
    assert [r["status"] for r in rows] == ["DONE", "DONE", "NOT_RUN", "NOT_RUN"]
    ops = {"N": [("load", 3000.0)], "F": [("load", 100.0)], "A": [], "R-T": []}
    rows, _ = EST.simulate(ops)            # F's load: 1.5 x 3000 s > 600 s left: not started
    assert [r["status"] for r in rows] == ["DONE", "CUT", "NOT_RUN", "NOT_RUN"] and rows[1]["done_ops"] == 0
    ops = {"N": [("load", 3000.0), ("evaluation", 500.0), ("evaluation", 1.0)], "F": [], "A": [], "R-T": []}
    rows, _ = EST.simulate(ops)
    assert rows[0]["status"] == "CUT" and rows[0]["done_ops"] == 2


# ------------------------------------------------------------------------------------------------ analysis

def test_compare_scores_and_units():
    a = [{"item": 0, "scores": [1.0, 2.0, 3.0, 4.0], "correct": True},
         {"item": 1, "scores": [1.0, 2.0, 3.0, -0.0], "correct": False}]
    b = [{"item": 0, "scores": [1.0, 2.0, 3.0, 4.0], "correct": True},
         {"item": 1, "scores": [1.0, 2.0, 3.5, 0.0], "correct": False}]
    c = RUN.compare_scores(a, b)
    assert (c["unequal"], c["max_abs_diff"], c["acc_equal"]) == (1, 0.5, True)
    u = AN.compare_units({"d2": a, "d1": [{"doc_id": "x", "nll": 1.0}]}, {"d2": a, "d1": [{"doc_id": "x", "nll": 1.5}]})
    assert u["d2"]["unequal"] == 0 and u["d1"]["unequal"] == 1 and u["qa"] == {"compared": False}
    s = AN.compare_summary({"acq1": "1/2", "damage": {"D1-diff": {"dnll": 0.1}}},
                           {"acq1": "1/2", "damage": {"D1-diff": {"dnll": 0.2}}})
    assert s["acq1"]["equal"] and not s["D1-diff"]["equal"]


def test_median_bootstrap_and_mean_interval(contract):
    st = contract.v1b.statistics
    x, n = [0.1, 0.5, 0.9, 0.2], [0.1, 0.1, 0.1, 0.1]
    r = EV.median_bootstrap(x, n, st, "SB4:test-median")
    assert r["point"] == pytest.approx(0.35 - 0.1) and r["replicates"] == st.n_boot
    assert r == EV.median_bootstrap(x, n, st, "SB4:test-median")
    from metrix_e2b import stats as S
    assert EV.mean_interval([1, 0, 1], st, "SB4:p", EV.CI) == S.d2_bootstrap([1.0, 0.0, 1.0], st, "SB4:p", EV.CI)


def test_intervals_recomputed_from_the_smoke_output(capsys):
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    assert AN.main([str(p)]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_smoke_output_when_present():
    p = RUN.SMOKE_DIR / RUN.RESULT_JSON
    if not p.exists():
        pytest.skip("no smoke output")
    res = json.loads(p.read_text(encoding="utf-8"))
    assert res["label"] == SD.SANDBOX_LABEL and res["exit_code"] == 0
    assert [m["status"] for m in res["models"]] == ["DONE"] * 4
    n = res["models"][0]
    assert n["diag_vs_evaluation"]["unequal"] == 0
    assert res["a2"]["selected"]["number"] == 2              # designed masses: 2 and 3 eligible, N's accuracy decides
    assert all(m["d2prime"]["number"] == 2 for m in res["models"])
    assert res["test_guard_refused"] == []
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(SD.SANDBOX_LABEL)


def test_check_trace_fetch_mode(tmp_path, capsys):
    """sb4_check_trace --fetch: the download's own working files pass; any other file, and any TEST split file (also
    only tried, also with --fetch), fail."""
    import sb4_check_trace as CT
    inputs = (tmp_path / "inputs").resolve()
    train = inputs / SD.GSM8K["dir"] / SD.GSM8K["file"]
    allowed = {train, (SD.checker_dir(inputs) / SD.CHECKER["package"] / "instructions.py")}
    dl = inputs / SD.GSM8K["dir"] / ".cache" / "huggingface"
    split = SD.TEST_GUARD_PARQUET[0] + "00000-of-00001" + SD.TEST_GUARD_PARQUET[1]
    yes = [dl / ".gitignore", dl / "CACHEDIR.TAG", dl / "download" / "main" / (train.name + ".lock"),
           dl / "download" / "main" / "abc=.ea82.incomplete", dl / "download" / "main" / "tmp_1234",
           SD.checker_dir(inputs) / SD.CHECKER["package"] / "instructions.py.tmp"]
    no = [dl / "download" / "main" / (split + ".lock"), dl / "other.txt", inputs / "x.tmp",
          inputs / SD.GSM8K["dir"] / "main" / "abc.incomplete"]
    assert [CT.fetch_working_file(p, inputs, allowed) for p in yes] == [True] * len(yes)
    assert [CT.fetch_working_file(p, inputs, allowed) for p in no] == [False] * len(no)

    def run(lines, *flags):
        trace = tmp_path / ("t%d.txt" % len(list(tmp_path.glob("t*.txt"))))
        trace.write_text("".join('1 openat(AT_FDCWD, "%s", O_RDONLY|O_CLOEXEC) = %d\n' % (p, rc) for p, rc in lines))
        code = CT.main([str(trace), "--inputs", str(inputs)] + list(flags))
        return code, capsys.readouterr().out
    work = [(dl / "download" / "main" / "abc=.ea82.incomplete", 3)]
    assert run(work)[0] == 1 and run(work, "--fetch")[0] == 0
    tried = [(inputs / SD.GSM8K["dir"] / "main" / split, -1)]
    code, out = run(tried, "--fetch")
    assert code == 1 and "a path the TEST guard refuses: none" not in out


def test_memory_paths_by_hand():
    """sb4_estimate.memory_paths on a made-up shape: the formulas of its docstring."""
    cfg = {"num_hidden_layers": 2, "num_attention_heads": 4, "num_key_value_heads": 2, "head_dim": 8,
           "vocab_size": 100, "intermediate_size": 16}
    got = EST.memory_paths(cfg, {"gsm8k": [3, 5], "ifeval": [4]}, {"F1": 10}, batch=2, new=6)
    assert got["scoring F1 (longest 10)"] == (2 * 10 * 100 * 4 + 2 * 2 * 4 * 100 * 4 + 3 * 2 * 10 * 16 * 4, {
        "logits": 8000, "attention": 6400, "mlp": 3840})
    cache = 2 * (5 + 5) * 2 * 2 * 2 * 8 * 4
    pre = 2 * 5 * 100 * 4 + 2 * 2 * 4 * 25 * 4 + 3 * 2 * 5 * 16 * 4
    dec = 2 * 2 * 4 * 10 * 8 * 4 + 2 * 2 * 2 * 10 * 8 * 4 + 2 * 100 * 4
    assert got["generation gsm8k (longest context 5, cache 10 tokens)"] == (cache + max(pre, dec), {
        "kv_cache": cache, "prefill" if pre >= dec else "decode_step": max(pre, dec)})
