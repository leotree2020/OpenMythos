#!/usr/bin/env python3
"""Writes a review subagent's final report verbatim from its transcript (JSONL): the `message` argument of its last
SubagentHandback tool call (the hand-back that delivers the report), unchanged; if the transcript has no hand-back
call, the text blocks of its last assistant message, joined in order, unchanged.
Usage: python3 -I extract_final.py <transcript.jsonl> <output.md>"""
import hashlib
import json
import sys

handback = text = None
with open(sys.argv[1], encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("type") != "assistant":
            continue
        content = rec.get("message", {}).get("content", [])
        for b in content:
            if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "SubagentHandback":
                handback = b["input"]["message"]
        texts = [b["text"] for b in content if isinstance(b, dict) and b.get("type") == "text"]
        if texts:
            text = "".join(texts)
out, src = (handback, "SubagentHandback.message") if handback is not None else (text, "last assistant text")
assert out is not None, "no report found"
with open(sys.argv[2], "w", encoding="utf-8") as f:
    f.write(out)
print("wrote", sys.argv[2], "| source", src, "| chars", len(out), "| sha256", hashlib.sha256(out.encode("utf-8")).hexdigest())
print("last line:", out.rstrip("\n").split("\n")[-1])
