# ib_1: D2 scoring input (protocol v1 sections 0 and 7.1; DAMAGE_MANIFEST d2.letter_token_ids), recomputed by the
# data-auditor and compared item by item with the Executor's reports/impl/b/cases/d2_contexts.json (review tree).
#   primary route : tokenizers.Tokenizer.from_file(tokenizer.json) + the chat template of tokenizer_config.json rendered
#                   with jinja2 by the auditor (one user turn, add_generation_prompt=true, enable_thinking=false, no
#                   system prompt), cross-checked against a literal construction of the same string;
#   second route  : transformers AutoTokenizer (library only) apply_chat_template(tokenize=False) + encode.
# Only the 4 checked tokenizer files are loaded (copies in audit/tmp_impl_b/qwen_tokenizer, ib_0). No model, no TEST.
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ib_lib as L  # noqa: E402

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ok = True


def check(cond, what):
    global ok
    L.out(("OK   " if cond else "FAIL ") + what)
    ok = ok and bool(cond)


for name in L.TOKENIZER_FILES:   # the copies made by ib_0 must still be the checked bytes
    dm_sha = L.frozen_json("DATA_MANIFEST.json")["model"]["tokenizer"]["files_sha256"][name]
    check(L.file_sha(os.path.join(L.TOKDIR, name)) == dm_sha, "tokenizer copy %s sha256 = DATA_MANIFEST" % name)
check(sorted(os.listdir(L.TOKDIR)) == sorted(L.TOKENIZER_FILES), "tokenizer directory holds only the 4 files")

dmg = L.frozen_json("DAMAGE_MANIFEST.json")
proto = L.frozen_protocol_text()
manifest_ids = dmg["d2"]["letter_token_ids"]
L.out("DAMAGE_MANIFEST d2.letter_token_ids:", json.dumps(manifest_ids))
check("`\" A\"`、`\" B\"`、`\" C\"`、`\" D\"` 各是一个 token(id 362、425、356、422" in proto,
      "protocol section 0 states the 4 letters and ids 362, 425, 356, 422")
check("chat(p) + 'The answer is' + ' ' + letter" in dmg["d2"]["scoring"], "DAMAGE_MANIFEST d2.scoring: chat(p) + 'The answer is' + ' ' + letter")
check("`chat(p) + \"The answer is\" + \" \" + ℓ`" in proto, "protocol section 0: chat(p) + \"The answer is\" + \" \" + ℓ")
PREFIX = "The answer is"
LETTERS = ["A", "B", "C", "D"]

# ------------------------------------------------------------------------------------------- primary route
from tokenizers import Tokenizer  # noqa: E402
import jinja2  # noqa: E402
import jinja2.sandbox  # noqa: E402
import jinja2.ext  # noqa: E402

tk = Tokenizer.from_file(os.path.join(L.TOKDIR, "tokenizer.json"))


def enc(text):
    return tk.encode(text, add_special_tokens=False).ids


cfg = json.load(open(os.path.join(L.TOKDIR, "tokenizer_config.json"), encoding="utf-8"))
env = jinja2.sandbox.ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                                   extensions=[jinja2.ext.loopcontrols])
tmpl = env.from_string(cfg["chat_template"])


def chat(p):
    return tmpl.render(messages=[{"role": "user", "content": p}], add_generation_prompt=True, enable_thinking=False,
                       tools=None)


def chat_literal(p):
    return "<|im_start|>user\n" + p + "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"


got_letters = {x: enc(" " + x) for x in LETTERS}
L.out("auditor: encode(' ' + letter) =", json.dumps(got_letters))
check(all(len(v) == 1 for v in got_letters.values()), "each of ' A', ' B', ' C', ' D' is exactly one token")
check({x: v[0] for x, v in got_letters.items()} == manifest_ids, "the 4 ids equal DAMAGE_MANIFEST d2.letter_token_ids")
L.out("id -> token string:", {i: tk.id_to_token(i) for i in (362, 425, 356, 422)})

d2_path = os.path.join(L.EXEC_GEN, "d2_dev.jsonl")
d2_sha, items = L.canonical_sha_of_file(d2_path)
check(d2_sha == L.frozen_json("DATA_MANIFEST.json")["files"]["d2_dev.jsonl"]["reference_canonical_sha256"],
      "d2_dev.jsonl canonical sha256 %s = reference (re-checked)" % d2_sha)
check(len(items) == 800 and [it["item"] for it in items] == list(range(800)), "d2_dev.jsonl: 800 items numbered 0..799 in order")
check(all(it["answer"] in LETTERS for it in items), "every answer is a letter A-D")
special_like = [it["item"] for it in items if "<|" in it["prompt"] or "|>" in it["prompt"] or "<think>" in it["prompt"]
                or "</think>" in it["prompt"]]
L.out("prompts containing '<|', '|>', '<think>' or '</think>':", len(special_like), special_like[:10])

mine = []
template_equal_literal = 0
append_ok = 0
for it in items:
    s = chat(it["prompt"])
    if s == chat_literal(it["prompt"]):
        template_equal_literal += 1
    ctx = s + PREFIX
    ids = enc(ctx)
    good = all(enc(ctx + " " + x) == ids + [manifest_ids[x]] for x in LETTERS)
    append_ok += good
    mine.append({"item": it["item"], "context_ids": len(ids), "context_ids_sha256": L.sha(json.dumps(ids).encode()),
                 "ids": ids, "ctx": ctx})
check(template_equal_literal == 800, "rendered chat template = literal '<|im_start|>user\\n' + p + '<|im_end|>\\n<|im_start|>assistant\\n<think>\\n\\n</think>\\n\\n' for %d / 800" % template_equal_literal)
check(append_ok == 800, "encode(chat(p) + 'The answer is' + ' ' + l) = encode(chat(p) + 'The answer is') + [id(l)] for all 4 letters: %d / 800 items" % append_ok)
mean = sum(m["context_ids"] for m in mine) / 800
L.out("auditor: context ids min %d, max %d, mean %.6f" % (min(m["context_ids"] for m in mine), max(m["context_ids"] for m in mine), mean))
check(round(mean, 3) == dmg["d2"]["datasets"]["mmlu"]["authoring_dev"]["context_ids_mean"],
      "mean context ids rounded to 3 decimals = DAMAGE_MANIFEST authoring_dev.context_ids_mean %s" % dmg["d2"]["datasets"]["mmlu"]["authoring_dev"]["context_ids_mean"])

# ------------------------------------------------------------------------------------------- second route
from transformers import AutoTokenizer  # noqa: E402

htok = AutoTokenizer.from_pretrained(L.TOKDIR, local_files_only=True)
L.out("transformers tokenizer class:", type(htok).__name__)
same_str = same_ids = 0
for it, m in zip(items, mine):
    s = htok.apply_chat_template([{"role": "user", "content": it["prompt"]}], tokenize=False, add_generation_prompt=True,
                                 enable_thinking=False)
    same_str += (s + PREFIX == m["ctx"])
    ids = htok.encode(s + PREFIX, add_special_tokens=False)
    same_ids += (ids == m["ids"] and all(htok.encode(s + PREFIX + " " + x, add_special_tokens=False) == ids + [manifest_ids[x]]
                                         for x in LETTERS))
check(same_str == 800, "transformers apply_chat_template string = auditor's rendered string: %d / 800" % same_str)
check(same_ids == 800, "transformers encode ids (context and context + ' ' + letter) = tokenizers ids: %d / 800" % same_ids)
check({x: htok.encode(" " + x, add_special_tokens=False) for x in LETTERS} == got_letters, "transformers letter ids = tokenizers letter ids")

# ------------------------------------------------------------------------------------- compare with the Executor
ex = L.case_json("d2_contexts.json")
L.out("Executor d2_contexts.json letters:", json.dumps(ex["letters"]))
check(ex["letters"] == manifest_ids == {x: v[0] for x, v in got_letters.items()}, "Executor letters = manifest = auditor")
check(len(ex["items"]) == 800 and set(ex["items"][0]) == {"item", "context_ids", "context_ids_sha256"},
      "Executor file: 800 rows with keys item, context_ids, context_ids_sha256")
diff_item = [i for i, (e, m) in enumerate(zip(ex["items"], mine)) if e["item"] != m["item"]]
diff_n = [m["item"] for e, m in zip(ex["items"], mine) if e["context_ids"] != m["context_ids"]]
diff_h = [m["item"] for e, m in zip(ex["items"], mine) if e["context_ids_sha256"] != m["context_ids_sha256"]]
check(not diff_item, "item order equal (differences: %d)" % len(diff_item))
check(not diff_n, "context id counts equal for every item (differences: %d %s)" % (len(diff_n), diff_n[:10]))
check(not diff_h, "sha256 of json.dumps(context ids) equal for every item (differences: %d %s)" % (len(diff_h), diff_h[:10]))
L.out("first 3 items (auditor):", [(m["item"], m["context_ids"], m["context_ids_sha256"]) for m in mine[:3]])
L.out("first 3 items (Executor):", [(e["item"], e["context_ids"], e["context_ids_sha256"]) for e in ex["items"][:3]])
L.out("sha256 over the auditor's 800 (item, count, sha) rows:", L.sha(json.dumps([[m["item"], m["context_ids"], m["context_ids_sha256"]] for m in mine]).encode()))
L.out("sha256 over the Executor's 800 (item, count, sha) rows:", L.sha(json.dumps([[e["item"], e["context_ids"], e["context_ids_sha256"]] for e in ex["items"]]).encode()))
L.out("example context (item 0), repr of the last 80 characters:", repr(mine[0]["ctx"][-80:]))
L.out("example context (item 0), last 12 ids:", mine[0]["ids"][-12:])

L.out("RESULT:", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
