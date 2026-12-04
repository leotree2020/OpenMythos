"""METRIX-E1-V1B protocol draft: every v1 sentence quoted as replaced (v1 原句:「...」) occurs exactly once in the v1
protocol; TARGET_SPACE.json parses. Standard library only. Usage (repository root):
python3 -I metrix/e1-v1b/reports/authoring/v1_quote_check.py
"""
import json, re, sys
v1 = open("metrix/e1-v1/METRIX_E1V1_PROTOCOL.md", encoding="utf-8").read()
p = open("metrix/e1-v1b/METRIX_E1V1B_PROTOCOL.md", encoding="utf-8").read()
def extract(text, marker):
    out = []
    i = 0
    while True:
        j = text.find(marker, i)
        if j < 0: return out
        k = j + len(marker); depth = 1; m = k
        while depth:
            c = text[m]
            if c == "「": depth += 1
            elif c == "」": depth -= 1
            m += 1
        out.append((text.count("\n", 0, j) + 1, text[k:m-1])); i = m
quotes = [x for x in extract(p, "v1 原句:「") if x[1] != "…"]  # skip the format example in the header
bad = 0
for line, q in quotes:
    n = v1.count(q)
    ok = n == 1
    bad += 0 if ok else 1
    print("line %4d occurrences in v1 %d %s :: %s" % (line, n, "OK" if ok else "BAD", q[:70].replace("\n", " ")))
print("quotes", len(quotes), "bad", bad)
reps = [x for x in extract(p, "替换为:「") if x[1] != "…"]
print("replacement texts", len(reps))
json.load(open("metrix/e1-v1b/TARGET_SPACE.json", encoding="utf-8")); print("TARGET_SPACE.json parses")
