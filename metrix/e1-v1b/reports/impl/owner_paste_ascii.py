"""What the Owner pastes into a terminal must be ASCII only (code-reviewer, work commit 2, round 1, MAJOR 1: readline
takes non-ASCII bytes for editing keys in a non-UTF-8 locale without bracketed paste). Checks:
  (1) RUNBOOK_A100_V1B.md section 3.0: every line of its code blocks (the one line that downloads and runs the script;
      the block that writes the variable file and records the environment);
  (2) scripts/owner_setup_a100.sh: the command lines of the text it prints at the end (the here-document after
      `cat <<EOF`): every line that is not empty and starts neither with "(" nor with a space (those are the
      explanations, which say so themselves).
Prints each checked line with ASCII / NOT ASCII; exit 0 when every one is ASCII. Standard library only.
  python3 owner_paste_ascii.py <metrix/e1-v1b directory>
"""
import sys
from pathlib import Path


def section(lines, head, next_prefix="### "):
    start = next(i for i, x in enumerate(lines) if x.startswith(head))
    stop = next((i for i in range(start + 1, len(lines)) if lines[i].startswith(next_prefix)
                 or lines[i].startswith("## ")), len(lines))
    return lines[start:stop]


def main():
    v = Path(sys.argv[1])
    bad = 0
    checked = 0
    rb = (v / "RUNBOOK_A100_V1B.md").read_text(encoding="utf-8").split("\n")
    sec = section(rb, "### 3.0 ")
    blocks, cur = [], None
    for x in sec:
        if x.startswith("```"):
            if cur is None:
                cur = []
            else:
                blocks.append(cur)
                cur = None
        elif cur is not None:
            cur.append(x)
    print("RUNBOOK_A100_V1B.md section 3.0: %d code blocks" % len(blocks))
    for k, b in enumerate(blocks, 1):
        for x in b:
            ok = x.isascii()
            checked += 1
            bad += not ok
            print("  block %d: %s | %s" % (k, "ASCII" if ok else "NOT ASCII", x))
    sh = (v / "scripts/owner_setup_a100.sh").read_text(encoding="utf-8").split("\n")
    start = next(i for i, x in enumerate(sh) if x.strip() == "cat <<EOF")
    stop = next(i for i in range(start + 1, len(sh)) if sh[i] == "EOF")
    print("scripts/owner_setup_a100.sh: the printed text, lines %d-%d (command lines checked; explanations skipped)"
          % (start + 2, stop))
    for x in sh[start + 1:stop]:
        if not x or x.startswith("(") or x.startswith(" "):
            print("  skip (explanation or empty) | %s" % x)
            continue
        ok = x.isascii()
        checked += 1
        bad += not ok
        print("  command: %s | %s" % ("ASCII" if ok else "NOT ASCII", x))
    print("checked lines: %d; NOT ASCII: %d" % (checked, bad))
    sys.exit(1 if bad or not blocks else 0)


if __name__ == "__main__":
    main()
