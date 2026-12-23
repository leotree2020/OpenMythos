#!/usr/bin/env python3
"""Compares the prompt a review subagent received (the first user message of its transcript, JSONL) with the
invocation file: sha256 and length of both, and whether the file without its trailing newline equals the prompt.
Usage: python3 -I prompt_eq.py <transcript.jsonl> <invocation.txt>"""
import hashlib
import json
import sys

sent = None
with open(sys.argv[1], encoding="utf-8") as f:
    for line in f:
        if not line.strip():
            continue
        rec = json.loads(line)
        if rec.get("type") != "user":
            continue
        c = rec.get("message", {}).get("content")
        if isinstance(c, list):
            c = "".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text")
        if isinstance(c, str) and c:
            sent = c
            break
assert sent is not None, "no user message found"
text = open(sys.argv[2], encoding="utf-8").read()
h = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()
print("sent    sha256 %s chars %d" % (h(sent), len(sent)))
print("file    sha256 %s chars %d" % (h(text), len(text)))
print("file without trailing newline == sent:", "EQUAL" if text.rstrip("\n") == sent else "DIFFERENT")
sys.exit(0 if text.rstrip("\n") == sent else 1)
