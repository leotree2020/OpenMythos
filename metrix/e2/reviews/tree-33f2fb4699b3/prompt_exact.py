#!/usr/bin/env python3
"""Exact comparison of the prompt a review subagent received (first user message of its transcript, read as
../tree-86368d641184/prompt_eq.py reads it) with the invocation file, without stripping any newline.
Usage: python3 -I prompt_exact.py <transcript.jsonl> <invocation.txt>"""
import json,sys
sent=None
for line in open(sys.argv[1],encoding="utf-8"):
    if not line.strip(): continue
    r=json.loads(line)
    if r.get("type")!="user": continue
    c=r.get("message",{}).get("content")
    if isinstance(c,list): c="".join(b.get("text","") for b in c if isinstance(b,dict) and b.get("type")=="text")
    if isinstance(c,str) and c: sent=c; break
text=open(sys.argv[2],encoding="utf-8").read()
print("sent == file (exact, byte for byte):", "EQUAL" if sent==text else "DIFFERENT")
sys.exit(0 if sent==text else 1)
