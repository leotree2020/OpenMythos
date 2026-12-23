"""SANDBOX：不是证据

Tests of base_select (CPU only; OWNER_MESSAGE.md E). No model weights and no tokenizer are downloaded or loaded: the
model is FakeModel (3 parameters) and the tokenizer is FakeTok (one token per character). From the repository root:
  python -m pytest -q -p no:cacheprovider metrix/specialist/base_select/test_base_select.py
The parameter formula is also compared with randomly initialized small models of the two classes (no download).
"""
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import base_select as BS                         # noqa: E402

RAW = [json.loads(line) for line in open(BS.DEV_FILE, encoding="utf-8")]


# --------------------------------------------------------------------------------------------------- the fakes

class FakeTok:
    """One token per character (id = code point, capped). `thinking`: a Qwen3-like template that reacts to
    enable_thinking; without it the template takes no such argument (Phi-like) and refuses it."""
    pad_token_id = 0

    def __init__(self, thinking):
        self.thinking = thinking

    def encode(self, text, add_special_tokens=False):
        assert add_special_tokens is False
        return [ord(c) if ord(c) < 250 else 250 + ord(c) % 6 for c in text]

    def apply_chat_template(self, messages, tokenize=False, add_generation_prompt=False, **kw):
        assert tokenize is False and add_generation_prompt is True
        assert [m["role"] for m in messages] == ["user"]                       # one user turn, no system prompt
        if self.thinking:
            assert set(kw) == {"enable_thinking"}
            tail = "<|e|>\n<|a|>\n" + ("" if kw["enable_thinking"] else "<nt>\n\n")
        else:
            assert kw == {}
            tail = "<|e|><|a|>"
        return "<|u|>" + messages[0]["content"] + tail


class FakeModel(torch.nn.Module):
    """3 parameters. logits[b, t, v] = sin(s[b, t] * (v + 1) * w1 + w2), s = prefix sum of ids * sin(position * w0):
    each position depends on its prefix only, so right padding cannot change the last real position."""
    VOCAB = 256

    def __init__(self):
        super().__init__()
        self.w = torch.nn.Parameter(torch.tensor([0.37, 0.011, 0.5], dtype=torch.float64))

    def forward(self, input_ids, attention_mask=None):
        pos = torch.arange(1, input_ids.shape[1] + 1, dtype=torch.float64)
        s = torch.cumsum(input_ids.double() * torch.sin(pos * self.w[0]), dim=1)
        v = torch.arange(1, self.VOCAB + 1, dtype=torch.float64)
        logits = torch.sin(s[..., None] * v * self.w[1] + self.w[2]).float()
        return type("Out", (), {"logits": logits})()


def test_fake_model_has_at_most_ten_parameters():
    assert sum(p.numel() for p in FakeModel().parameters()) == 3


@pytest.fixture(scope="module")
def questions():
    return BS.load_questions()


@pytest.fixture(scope="module")
def scored(questions):
    return BS.score_model(FakeModel(), FakeTok(True), "qwen3-1.7b", "qwen3", questions, "cpu")


# ------------------------------------------------------------------------------------------------ candidates (A)

def test_candidates_are_exactly_the_four(tmp_path):
    rows = BS.load_candidates()
    assert [r["hf_name"] for r in rows] == ["Qwen/Qwen3-1.7B", "Qwen/Qwen3-4B", "Qwen/Qwen3-8B",
                                            "microsoft/Phi-4-mini-instruct"]
    assert [r["revision"] for r in rows] == ["70d244cc86ccca08cf5af4e1e306ecf908b1ad5e", "", "", ""]
    assert sorted(BS.RUN_ORDER) == sorted(r["key"] for r in rows)
    assert BS.RUN_ORDER == ("qwen3-1.7b", "qwen3-4b", "phi-4-mini-instruct", "qwen3-8b")           # D2
    assert BS.CANDIDATES_FILE.read_text(encoding="utf-8").startswith('{\n "label": "%s"' % BS.LABEL)
    doc = json.loads(BS.CANDIDATES_FILE.read_text(encoding="utf-8"))

    def refused(change):
        d = json.loads(json.dumps(doc))
        change(d)
        p = tmp_path / "c.json"
        p.write_text(json.dumps(d), encoding="utf-8")
        with pytest.raises(BS.Stop):
            BS.load_candidates(p)

    refused(lambda d: d["candidates"].append({"key": "x", "hf_name": "a/b", "revision": "", "family": "qwen3"}))
    refused(lambda d: d["candidates"].pop())
    refused(lambda d: d["candidates"][1].update(hf_name="Qwen/Qwen3-14B"))
    refused(lambda d: d["candidates"][0].update(revision=""))                 # the reference stays at E2B's revision
    refused(lambda d: d["candidates"][2].update(revision="main"))             # a branch name is not a revision
    d = json.loads(json.dumps(doc))
    d["candidates"][3]["revision"] = "0" * 40                                  # filled in on the run day: accepted
    p = tmp_path / "ok.json"
    p.write_text(json.dumps(d), encoding="utf-8")
    assert BS.load_candidates(p)[3]["revision"] == "0" * 40


def test_memory_formula_examples():
    m = BS.memory_numbers(1_000_000_000)
    assert (m["bf16_weights_gb"], m["adamw_full_train_gb"], m["adamw_minus_80_gb"], m["over_80_gb"]) == \
        (2.0, 16.0, -64.0, False)
    m = BS.memory_numbers(5_000_000_000)                       # exactly 80 GB: not over (the line is > 80 GB)
    assert (m["adamw_full_train_gb"], m["adamw_minus_80_gb"], m["over_80_gb"]) == (80.0, 0.0, False)
    assert m["trainable_line"] != BS.NOT_TRAINABLE
    m = BS.memory_numbers(8_000_000_000)
    assert (m["bf16_weights_gb"], m["adamw_full_train_gb"], m["adamw_minus_80_gb"], m["over_80_gb"]) == \
        (16.0, 128.0, 48.0, True)
    assert m["trainable_line"] == "单张 A100 不能全参数训练"
    assert BS.memory_numbers(5_000_000_001)["over_80_gb"] is True
    # a hand-computed configuration (Qwen3-like fields; tied output layer)
    cfg = {"model_type": "qwen3", "vocab_size": 1000, "hidden_size": 64, "num_hidden_layers": 3,
           "intermediate_size": 128, "num_attention_heads": 4, "num_key_value_heads": 2, "head_dim": 16,
           "tie_word_embeddings": True}
    attn = 64 * 64 + 2 * 64 * 32 + 64 * 64 + 2 * 16
    assert BS.param_count(cfg) == 1000 * 64 + 3 * (attn + 3 * 64 * 128 + 2 * 64) + 64 == 175136
    assert BS.param_count(dict(cfg, tie_word_embeddings=False)) == 175136 + 64000
    table = BS.memory_table([{"key": "k", "hf_name": "n"}], lambda key: cfg)
    assert table[0]["parameters"] == 175136 and table[0]["adamw_full_train_gb"] == round(175136 * 16 / 1e9, 3)
    with pytest.raises(BS.Stop):
        BS.param_count(dict(cfg, model_type="llama"))


@pytest.mark.parametrize("mt,extra", [
    ("qwen3", {"head_dim": 8}), ("qwen3", {"head_dim": 12, "attention_bias": True}),
    ("qwen3", {"head_dim": 8, "tie_word_embeddings": True}), ("phi3", {}), ("phi3", {"tie_word_embeddings": True})])
def test_param_count_equals_small_random_models(mt, extra):
    """The formula against randomly initialized small models of the same classes (nothing is downloaded)."""
    from transformers import CONFIG_MAPPING, AutoModelForCausalLM
    kw = dict(vocab_size=50, hidden_size=32, intermediate_size=48, num_hidden_layers=2, num_attention_heads=4,
              num_key_value_heads=2, pad_token_id=0, bos_token_id=1, eos_token_id=2, **extra)
    cfg = CONFIG_MAPPING[mt](**kw)
    model = AutoModelForCausalLM.from_config(cfg)
    assert BS.param_count(cfg.to_dict()) == sum(p.numel() for p in model.parameters())


# ------------------------------------------------------------------------------------------- prompts (B1, B3)

def test_questions_are_the_360_dev_questions(questions):
    assert len(questions) == 360 == len(RAW)
    for q, raw in zip(questions, RAW):
        assert q["prompt_a"] == raw["prompt_a"] and q["prompt_b"] == raw["prompt_b"] and q["id"] == raw["id"]
        assert set(q) == {"id", "type", "steps", "category", "answer", "prompt_a", "prompt_b"}     # no prompt_c
    assert BS.KINDS == ("a", "b")
    hashes = BS.exam_data_hashes()
    assert "data/dev_questions.jsonl" in hashes and all(a == b for a, b in hashes.values())
    BS.check_exam_data()


@pytest.mark.parametrize("family,thinking", [("qwen3", True), ("phi", False)])
def test_prompt_is_unchanged_in_every_input(questions, family, thinking):
    tok = FakeTok(thinking)
    head, tail = BS.template_parts(tok, family)
    assert tail.endswith("<nt>\n\n") == thinking                 # enable_thinking=False reached the Qwen3 template
    letter_ids = BS.check_letter_tokens(tok)
    for q, raw in zip(questions, RAW):
        for kind in BS.KINDS:
            prompt = raw["prompt_" + kind]
            text = BS.chat_text(tok, family, q["prompt_" + kind])
            assert text == head + prompt + tail
            ids = BS.context_ids(tok, family, q["prompt_" + kind], letter_ids, BS.LETTERS[q["type"]])
            assert ids == tok.encode(head) + tok.encode(prompt) + tok.encode(tail)
            assert "".join(chr(i) for i in ids[len(tok.encode(head)):len(ids) - len(tok.encode(tail))]) == prompt


def test_template_checks_stop():
    class Stripping(FakeTok):
        def apply_chat_template(self, messages, **kw):
            return "<|u|>" + messages[0]["content"].strip().lower() + "<|a|>"

    with pytest.raises(BS.Stop):
        BS.chat_text(Stripping(False), "phi", "Question A?\n")

    class Deaf(FakeTok):                                        # ignores enable_thinking
        def apply_chat_template(self, messages, **kw):
            return "<|u|>" + messages[0]["content"] + "<|a|>"

    with pytest.raises(BS.Stop):
        BS.template_parts(Deaf(True), "qwen3")
    assert BS.template_parts(Deaf(False), "phi") == ("<|u|>", "<|a|>")
    assert BS.CHAT_KWARGS == {"qwen3": {"enable_thinking": False}, "phi": {}}


# ------------------------------------------------------------------------------------------------- letters (B2)

def test_letter_sets_by_type(questions, scored):
    assert BS.LETTERS == {"LAYER": "ABCDEFG", "CONFLICT": "ABCD", "MATCH": "ABCD"}
    rows, info = scored
    assert info["letter_token_ids"] == {x: ord(x) for x in "ABCDEFG"}
    kinds = {q["id"]: q["type"] for q in questions}
    for r in rows:
        want = "ABCDEFG" if kinds[r["id"]] == "LAYER" else "ABCD"
        assert r["letters"] == want and list(r["logits"]) == list(want)
        assert r["choice"] in tuple(want) + ("tie",) and r["answer"] in want
    for raw in RAW:
        assert len(raw["options"]) == len(BS.LETTERS[raw["type"]])


def test_letter_token_checks_stop():
    class TwoTokens(FakeTok):
        def encode(self, text, add_special_tokens=False):
            return [1, 2] if text == "C" else super().encode(text)

    class SameToken(FakeTok):
        def encode(self, text, add_special_tokens=False):
            return [65] if text in ("A", "B") else super().encode(text)

    class Merging(FakeTok):                                     # the letter merges with the end of the context
        def encode(self, text, add_special_tokens=False):
            ids = super().encode(text)
            return ids[:-2] + [249] if len(ids) > 1 and text[-1] in "ABCDEFG" else ids

    with pytest.raises(BS.Stop):
        BS.check_letter_tokens(TwoTokens(True))
    with pytest.raises(BS.Stop):
        BS.check_letter_tokens(SameToken(True))
    ok = BS.check_letter_tokens(Merging(False))
    with pytest.raises(BS.Stop):
        BS.context_ids(Merging(False), "phi", "Some question", ok, "ABCD")


# -------------------------------------------------------------------------------------------------- judging (B2)

def test_judge_takes_the_largest_logit():
    lg = {"A": -1.5, "B": 0.25, "C": 0.2, "D": -7.0}
    assert BS.judge(lg, "ABCD", "B") == ("B", True)
    assert BS.judge(lg, "ABCD", "C") == ("B", False)
    assert BS.judge({"A": -3.0, "B": -2.0, "C": -9.0, "D": -2.5}, "ABCD", "B") == ("B", True)       # all negative
    assert BS.judge({"A": 1.0, "B": 1.0, "C": 0.0, "D": 0.0}, "ABCD", "A") == ("tie", False)        # a tie is wrong
    assert BS.judge({"A": 1.0, "B": 0.0, "C": 0.0, "D": 0.0}, "ABCD", "A") == ("A", True)           # tie below the top
    seven = dict(zip("ABCDEFG", [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7]))
    assert BS.judge(seven, "ABCDEFG", "G") == ("G", True)
    # only the question's letters compete: E-G are not read for a four-option question
    assert BS.judge(dict(seven), "ABCD", "D") == ("D", True)


def test_scores_equal_an_unbatched_forward(questions, scored):
    """Every 7th row: the stored logits are those of the fake model on that context alone (batch of 1, no padding),
    and the choice is the letter of the largest."""
    rows, info = scored
    assert len(rows) == 720 == info["forward_passes"] and info["batch_size"] == BS.BATCH_SIZE == 8
    assert [r["prompt"] for r in rows] == ["a"] * 360 + ["b"] * 360
    assert [r["id"] for r in rows[:360]] == [q["id"] for q in questions] == [r["id"] for r in rows[360:]]
    model, tok = FakeModel(), FakeTok(True)
    by_id = {q["id"]: q for q in questions}
    for r in rows[::7]:
        q = by_id[r["id"]]
        ids = tok.encode(BS.chat_text(tok, "qwen3", q["prompt_" + r["prompt"]]))
        assert r["n_tokens"] == len(ids)
        with torch.no_grad():
            last = model(torch.tensor([ids])).logits[0, -1]
        want = {x: float(last[ord(x)]) for x in r["letters"]}
        assert r["logits"] == want
        best = max(want, key=want.get)
        assert sorted(want.values())[-1] > sorted(want.values())[-2] and r["choice"] == best
        assert r["correct"] == (best == q["answer"]) and r["answer"] == q["answer"]
    assert info["recheck"]["identical"] and info["recheck"]["compared"] == 40
    assert len(info["recheck"]["questions"]) == 20 == len(set(info["recheck"]["questions"]))


def test_recheck_finds_a_model_that_is_not_deterministic(questions):
    class Drifting(FakeModel):
        calls = 0

        def forward(self, input_ids, attention_mask=None):
            out = super().forward(input_ids)
            Drifting.calls += 1
            out.logits = out.logits + Drifting.calls * 1e-3
            return out

    _, info = BS.score_model(Drifting(), FakeTok(False), "phi-4-mini-instruct", "phi", questions[:24], "cpu")
    assert not info["recheck"]["identical"] and len(info["recheck"]["differing"]) == info["recheck"]["compared"]


def test_non_finite_logits_stop(questions):
    class Broken(FakeModel):
        def forward(self, input_ids, attention_mask=None):
            out = super().forward(input_ids)
            out.logits = out.logits * float("nan")
            return out

    with pytest.raises(BS.Stop):
        BS.score_model(Broken(), FakeTok(False), "phi-4-mini-instruct", "phi", questions[:8], "cpu")


# ------------------------------------------------------------------------------------------------- summary (B4)

# exam_v1/README.md section 4: questions per type x steps x (generic, proprietary)
EXAM_COUNTS = {("LAYER", 1): (19, 21), ("LAYER", 2): (19, 21), ("LAYER", 3): (19, 21),
               ("CONFLICT", 1): (16, 24), ("CONFLICT", 2): (14, 26), ("CONFLICT", 3): (12, 28),
               ("MATCH", 1): (18, 22), ("MATCH", 2): (14, 26), ("MATCH", 3): (10, 30)}


def test_summary_denominators_are_the_question_counts(scored):
    rows, _ = scored
    s = BS.summarize("qwen3-1.7b", "Qwen/Qwen3-1.7B", "r", rows)
    assert s["label"] == BS.LABEL and s["rows"] == 720 and s["batch_size"] == 8
    assert len(s["cells"]) == 2 * 3 * 3 * 2
    for c in s["cells"]:
        g, p = EXAM_COUNTS[(c["type"], c["steps"])]
        assert c["n"] == (g if c["category"] == "generic" else p)
        mine = [r for r in rows if (r["prompt"], r["type"], r["steps"], r["category"]) ==
                (c["prompt"], c["type"], c["steps"], c["category"])]
        assert c["n"] == len(mine) and c["correct"] == sum(r["correct"] for r in mine)
        assert c["accuracy"] == round(c["correct"] / c["n"], 4)
    for kind in "ab":
        assert sum(c["n"] for c in s["cells"] if c["prompt"] == kind) == 360
        assert [x["n"] for x in s["by_type"] if x["prompt"] == kind] == [120, 120, 120]
        assert all(x["n"] == 40 for x in s["by_type_steps"] if x["prompt"] == kind)
        assert [x["n"] for x in s["by_type_category"] if x["prompt"] == kind] == [57, 63, 42, 78, 42, 78]
        o = [x for x in s["overall"] if x["prompt"] == kind][0]
        assert o["n"] == 360 and o["correct"] == sum(c["correct"] for c in s["cells"] if c["prompt"] == kind)
    a, b = (Fraction(x["correct"], 360) for x in s["overall"])
    assert s["b_minus_a"]["ALL"] == round(float(b - a), 4)
    assert s["ties"] == sum(r["choice"] == "tie" for r in rows)


def test_two_runs_give_the_same_bytes(questions, scored, tmp_path):
    rows1, _ = scored
    rows2, _ = BS.score_model(FakeModel(), FakeTok(True), "qwen3-1.7b", "qwen3", questions, "cpu")
    for name, rows in (("one", rows1), ("two", rows2)):
        BS.write_model_results(tmp_path / name, "qwen3-1.7b", "Qwen/Qwen3-1.7B", "r" * 40, rows)
    for f in ("per_question.jsonl", "summary.json"):
        one, two = (tmp_path / "one" / f).read_bytes(), (tmp_path / "two" / f).read_bytes()
        assert one == two and len(one) > 1000
    lines = (tmp_path / "one" / "per_question.jsonl").read_text(encoding="utf-8").splitlines()
    head = json.loads(lines[0])
    assert len(lines) == 721 and head["label"] == BS.LABEL and head["batch_size"] == 8 and head["rows"] == 720
    row = json.loads(lines[1])
    assert set(row) == {"model", "prompt", "id", "type", "steps", "category", "letters", "logits", "choice", "answer",
                        "correct", "n_tokens"}
    assert (tmp_path / "one" / "summary.json").read_text(encoding="utf-8").startswith('{\n "label": "%s"' % BS.LABEL)
    with pytest.raises(BS.Stop):                                 # results are never overwritten
        BS.write_model_results(tmp_path / "one", "qwen3-1.7b", "Qwen/Qwen3-1.7B", "r" * 40, rows1)


def _artificial(key, n_correct):
    """360 x 2 rows with n_correct[type] correct answers per type under both prompt kinds."""
    rows = []
    for kind in BS.KINDS:
        left = dict(n_correct)
        for raw in RAW:
            ok = left[raw["type"]] > 0
            left[raw["type"]] -= ok
            rows.append({"model": key, "prompt": kind, "id": raw["id"], "type": raw["type"], "steps": raw["steps"],
                         "category": raw["category"], "letters": BS.LETTERS[raw["type"]], "logits": {},
                         "choice": raw["answer"] if ok else "tie", "answer": raw["answer"], "correct": bool(ok),
                         "n_tokens": 1})
    return BS.summarize(key, key, "r", rows)


def test_summary_md_reading_lines():
    """C2 on artificial values around the lines: 8/120 = 0.0667 < 0.07, 9/120 = 0.075; 14/360 < 0.04 <= 15/360."""
    base = {"LAYER": 40, "CONFLICT": 40, "MATCH": 40}
    s = [_artificial("qwen3-1.7b", base), _artificial("qwen3-4b", dict(base, LAYER=48, CONFLICT=49, MATCH=37))]
    memory = [dict({"key": k, "hf_name": k}, **BS.memory_numbers(n)) for k, n in
              (("qwen3-1.7b", 1_700_000_000), ("qwen3-8b", 8_200_000_000))]
    md = BS.summary_md(s, memory, {"models": {}, "not_run": {"qwen3-8b": "未开始"}})
    assert md.startswith(BS.LABEL + "\n")
    lines = {(m[0], m[1]): (m[2], m[3]) for m in re.findall(
        r"^\| \((a|b)\) \| qwen3-4b − qwen3-1.7b \| (\S+) \| (\S+) \| (\S+) \|$", md, flags=re.M)}
    assert lines[("a", "LAYER")] == ("+0.0667", "分不出")
    assert lines[("a", "CONFLICT")] == ("+0.0750", "差不小于分辨线")
    assert lines[("a", "MATCH")] == ("-0.0250", "分不出")
    assert lines[("a", "全部")] == ("+0.0389", "分不出")                       # 14 / 360
    s[1] = _artificial("qwen3-4b", dict(base, LAYER=48, CONFLICT=49, MATCH=38))
    md = BS.summary_md(s, memory, {"models": {}, "not_run": {}})
    assert re.search(r"^\| \(b\) \| qwen3-4b − qwen3-1.7b \| 全部 \| \+0\.0417 \| 差不小于分辨线 \|$", md, flags=re.M)
    assert "LAYER 0.143，CONFLICT 0.25，MATCH 0.25" in md
    assert "| qwen3-8b | 8200000000 | 16.400 | 131.200 | +51.200 | 单张 A100 不能全参数训练 |" in md
    assert "| qwen3-1.7b | 1700000000 | 3.400 | 27.200 | -52.800 | 估算不超过 80 GB |" in md
    assert "不含推荐" in md and md.count("推荐") == 1                          # C5
    assert BS.GUESS == {"LAYER": Fraction(1, 7), "CONFLICT": Fraction(1, 4), "MATCH": Fraction(1, 4)}
    assert BS.RESOLUTION == {"type": Fraction(7, 100), "all": Fraction(4, 100)}


# ------------------------------------------------------------------------------------------- the run's flow (D)

class FakeClock:
    def __init__(self, per_call):
        self.start, self.t, self.per_call = 0.0, 0.0, per_call

    def elapsed(self):
        self.t += self.per_call
        return self.t

    def may_start_model(self):
        return self.elapsed() < BS.LIMIT_NO_NEW_MODEL_S


@pytest.fixture
def run_env(tmp_path, monkeypatch, questions):
    rows = [dict(r, revision=r["revision"] or "%040x" % i) for i, r in enumerate(BS.load_candidates())]
    monkeypatch.setattr(BS, "load_candidates", lambda path=None: rows)
    res = tmp_path / "results"
    res.mkdir()
    memory = [dict({"key": r["key"], "hf_name": r["hf_name"]}, **BS.memory_numbers(10 ** 9 * (i + 1) * 2))
              for i, r in enumerate(rows)]
    (res / "candidates_memory.json").write_text(BS.dump({"label": BS.LABEL, "candidates": memory}), encoding="utf-8")
    commits, loaded = [], []

    def loader(inputs, row):
        loaded.append(row["key"])
        rec = {"files": [], "config_parameters": 3, "actual_parameters": 3, "param_count_matches_config": True,
               "seconds": {"download": 0.0, "sha256": 0.0, "load": 0.0}}
        return FakeModel(), FakeTok(row["family"] == "qwen3"), rec

    def commit(paths, message):
        assert all(Path(p).is_file() for p in paths)
        commits.append(([str(Path(p).relative_to(res)) for p in paths], message))

    def run(clock, **kw):
        kw.setdefault("loader", loader)
        return BS.run_all("unused", tmp_path / "work", results_dir=res, device="cpu", clock=clock, commit=commit,
                          questions=questions[::15], release_fn=lambda m: None,
                          env={"gpu": {"name": "fake", "driver": "0"}, "run_commit": "c" * 40}, **kw)

    return run, res, commits, loaded


def test_run_order_commits_and_outputs(run_env):
    run, res, commits, loaded = run_env
    assert run(FakeClock(1.0)) == 0
    assert loaded == ["qwen3-1.7b", "qwen3-4b", "phi-4-mini-instruct", "qwen3-8b"]
    assert len(commits) == 4                                     # one commit per model, each right after the model
    for key, (paths, message) in zip(loaded, commits):
        assert paths == ["manifest.json", "SUMMARY.md", key + "/per_question.jsonl", key + "/summary.json"]
        assert key in message and "SANDBOX" in message
    manifest = json.loads((res / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["label"] == BS.LABEL and list(manifest["models"]) == loaded and manifest["not_run"] == {}
    for key in loaded:
        m = manifest["models"][key]
        assert m["end"] == "DONE" and m["recheck"]["identical"] and m["batch_size"] == 8
        assert {"download", "sha256", "load", "score", "recheck", "total"} <= set(m["seconds"])
        assert (res / key / "per_question.jsonl").read_text(encoding="utf-8").startswith('{"label": "%s"' % BS.LABEL)
    md = (res / "SUMMARY.md").read_text(encoding="utf-8")
    assert md.startswith(BS.LABEL + "\n") and md.count("推荐") == 1 and md.count("| DONE |") == 4
    # a second run does nothing: no model is loaded again, nothing is overwritten or committed
    before = {p: p.read_bytes() for p in res.rglob("*") if p.is_file()}
    assert run(FakeClock(1.0)) == 0 and len(commits) == 4 and len(loaded) == 4
    assert before == {p: p.read_bytes() for p in res.rglob("*") if p.is_file()}


def test_no_new_model_after_55_minutes(run_env):
    run, res, commits, loaded = run_env
    assert run(FakeClock(700.0)) == 0                            # the clock passes 55 minutes after two models
    assert loaded == ["qwen3-1.7b", "qwen3-4b"]
    manifest = json.loads((res / "manifest.json").read_text(encoding="utf-8"))
    assert list(manifest["models"]) == loaded
    assert sorted(manifest["not_run"]) == ["phi-4-mini-instruct", "qwen3-8b"]
    assert all("55 分钟" in v for v in manifest["not_run"].values())
    assert len(commits) == 3 and commits[-1][0] == ["manifest.json", "SUMMARY.md"]      # finished models stay committed
    md = (res / "SUMMARY.md").read_text(encoding="utf-8")
    assert md.count("| DONE |") == 2 and md.count("未开始") == 2
    assert BS.LIMIT_NO_NEW_MODEL_S == 3300 and BS.LIMIT_HARD_S == 3600


def test_a_stop_inside_a_model_ends_the_run(run_env):
    run, res, commits, loaded = run_env

    def loader(inputs, row):
        loaded.append(row["key"])
        if row["key"] == "qwen3-4b":
            raise BS.Stop("letters are not single tokens")
        return FakeModel(), FakeTok(True), {"files": [], "config_parameters": 3, "actual_parameters": 3,
                                            "param_count_matches_config": True, "seconds": {}}

    assert run(FakeClock(1.0), loader=loader) == 1
    assert loaded == ["qwen3-1.7b", "qwen3-4b"] and not (res / "qwen3-4b").exists()
    manifest = json.loads((res / "manifest.json").read_text(encoding="utf-8"))
    assert list(manifest["models"]) == ["qwen3-1.7b"] and "letters" in manifest["not_run"]["qwen3-4b"]


def test_clock_is_kept_and_watchdog_fires(tmp_path):
    now = [1000.0]
    c = BS.Clock(tmp_path / "w" / "clock.json", now=lambda: now[0])
    now[0] = 1000.0 + 3299
    assert c.may_start_model()
    now[0] = 1000.0 + 3300
    assert not c.may_start_model()
    again = BS.Clock(tmp_path / "w" / "clock.json", now=lambda: now[0])        # a restart continues the same clock
    assert again.start == 1000.0 and again.elapsed() == 3300
    now[0] = 1000.0 + 3600
    fired = []
    t = BS.start_watchdog(again, exit_fn=fired.append)
    t.join(5)
    assert fired == [3]
    assert (tmp_path / "w" / "clock.json").read_text(encoding="utf-8").startswith('{\n "label": "%s"' % BS.LABEL)


def test_gpu_name_rule(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "get_device_properties", lambda i: type("P", (), {"total_memory": 1})())
    monkeypatch.setattr(BS.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": "1.0\n"})())
    for name, ok in (("NVIDIA A100 80GB PCIe", True), ("NVIDIA A100-SXM4-80GB", True), ("NVIDIA A100-SXM4-40GB", False),
                     ("NVIDIA H100 80GB HBM3", False)):
        monkeypatch.setattr(torch.cuda, "get_device_name", lambda i, n=name: n)
        if ok:
            assert BS.gpu_record()["name"] == name
        else:
            with pytest.raises(BS.Stop):
                BS.gpu_record()


# ------------------------------------------------------------------------------------------------ the documents

def test_readme_states_the_reading_lines():
    text = (HERE / "README.md").read_text(encoding="utf-8")
    assert text.startswith(BS.LABEL + "\n")
    for s in ("LAYER 1/7 = 0.143", "CONFLICT 与 MATCH 0.25", "差 < 0.07", "差 < 0.04", "(b) − (a)", "上限参照",
              "> 80 GB", "单张 A100 不能全参数训练", "不写「推荐」", "须 Owner 批准并提交记录", "运行日不得改"):
        assert s in text, s
    assert text.count("推荐") == 1


def test_run_on_a100_commands():
    text = (HERE / "RUN_ON_A100.md").read_text(encoding="utf-8")
    assert text.startswith(BS.LABEL + "\n")
    blocks = re.findall(r"```bash\n(.*?)```", text, flags=re.S)
    assert len(blocks) >= 8
    for block in blocks:
        for bad in ("<", "TODO", "XXX", "$YOUR", "..."):
            assert bad not in block.replace("<<'EOF'", "").replace("2>&1", ""), (bad, block[:80])
    joined = "".join(blocks)
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for cmd in ("base_select.py prepare", "base_select.py preflight", "base_select.py run"):
        assert joined.count(cmd) == 1, cmd
    assert joined.index("base_select.py prepare") < joined.index("base_select.py preflight") < \
        joined.index("base_select.py run")
    added = [w for line in re.findall(r"^git add (.*)$", joined, flags=re.M) for w in line.split()]
    assert added and all(w.startswith("metrix/specialist/base_select/") for w in added), added
    for s in ("A100", "80GB", "60 分钟", "55 分钟", "1.7B → 4B → Phi-4-mini → 8B", "不在机器上改代码", "停下报告",
              "推算", "metrix/e1-v1b/scripts/owner_setup_a100.sh"):
        assert s in text, s
