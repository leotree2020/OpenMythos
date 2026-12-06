"""SANDBOX：不是证据

SB1 acceptance item 3 (OWNER_MESSAGE.md part 三), runtime part: the file system calls of the non-TEST data
preparation (sb1_data.prepare_data_dir, the data step of the formal run) recorded by strace, sorted. Standard library.

  strace -f -qq -e trace=%file -o TRACE python -c "<prepare_data_dir into an empty directory>" INPUTS DATA
  python3 metrix/sandbox/sb1/acceptance/analyze_trace.py TRACE SCRATCH       (TRACE may be gzip: *.gz)

SCRATCH is the directory holding inputs/ and venv/ (printed as $S). Sections: [a] every path under inputs/; [b] every
path in the repository's metrix/ that is not Python source; [c] every other path outside the Python installation and
the system directories; [d] the paths containing "test", split into the Python installation (module imports, counted
by package) and the rest; last, whether any call names the D2 TEST parquet.
"""
import collections
import gzip
import re
import sys

trace, S = sys.argv[1], sys.argv[2]
pat = re.compile(r'^\d+\s+(\w+)\((?:AT_FDCWD|\d+)?,?\s*"([^"]*)"')
calls = collections.defaultdict(set)
n = 0
for line in (gzip.open(trace, "rt", encoding="utf-8") if trace.endswith(".gz") else open(trace, encoding="utf-8")):
    m = pat.match(line)
    if m:
        n += 1
        calls[m.group(2)].add(m.group(1))
LIB = (S + "/venv/", "/usr/local/lib/python3", "/usr/lib/", "/lib/", "/usr/lib64/", "/lib64/", "/etc/", "/proc/", "/sys/",
       "/dev/", "/usr/share/", "/usr/local/share/")
print("SANDBOX：不是证据")
print("file system calls with a path (strace -e trace=%%file): %d; distinct paths: %d" % (n, len(calls)))
print("\n[a] every path under the inputs directory ($S/inputs):")
for p in sorted(calls):
    if p.startswith(S + "/inputs"):
        print("  %-22s %s" % (",".join(sorted(calls[p])), p.replace(S, "$S")))
print("\n[b] every path under the repository's metrix/ that is not a .py/.pyc source file:")
for p in sorted(calls):
    if "/OpenMythos/metrix/" in p and not p.endswith((".py", ".pyc")) and "__pycache__" not in p:
        print("  %-22s %s" % (",".join(sorted(calls[p])), p))
print("\n[c] every other path outside the Python installation and system directories %s:" % (LIB,))
for p in sorted(calls):
    if not p.startswith(S + "/inputs") and "/OpenMythos/metrix/" not in p and not p.startswith(LIB):
        print("  %-22s %s" % (",".join(sorted(calls[p])), p.replace(S, "$S")))
hits = [p for p in sorted(calls) if "test" in p.lower()]
lib = [p for p in hits if p.startswith(LIB)]
other = [p for p in hits if not p.startswith(LIB)]
print("\n[d] paths containing 'test' (case-insensitive): %d; inside the Python installation / system directories %d "
      "(module imports, by top directory below):" % (len(hits), len(lib)))
top = collections.Counter()
for p in lib:
    m = re.search(r"(site-packages/[^/]+|python3\.\d+/[^/]+)", p)
    top[m.group(1) if m else p.split("/")[1]] += 1
for k, v in sorted(top.items()):
    print("  %4d  %s" % (v, k))
print("  outside them (%d):" % len(other))
for p in other:
    print("  %-22s %s" % (",".join(sorted(calls[p])), p.replace(S, "$S")))
d2t = [p for p in calls if "test-00000-of-00001" in p and ".cache" not in p]
print("\nthe D2 TEST parquet (d2_source/all/test-00000-of-00001.parquet): %s" % ("TOUCHED %s" % d2t if d2t else
                                                                             "no file system call names it"))
