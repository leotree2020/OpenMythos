"""Paste text into an interactive bash on a real pseudo-terminal, as a terminal emulator does, and report what bash
received (code-reviewer, work commit 2, round 1, MAJOR 1 and its MINOR on D6: the earlier D6 fed the text to
`bash -i` from a file, without a tty and without bracketed paste).

The child is `bash --norc -i` on a pty (readline active), with LANG and LC_ALL set to --lang and INPUTRC holding
`set enable-bracketed-paste on|off`. The text is written to the pty master the way a terminal sends a paste: newlines
as carriage returns; with --bracketed on it is wrapped in ESC[200~ ... ESC[201~ and followed by one Enter (readline
then executes the pasted buffer as a whole). Then a probe line is typed: it saves `history` (what bash received) and,
with --function NAME, `declare -f NAME`, and prints a marker; then `exit`.

Checks (printed as EQUAL / DIFFERENT):
  --expect-line FILE   the last history entry before the probe equals the text of FILE (its one line);
  --function NAME --source FILE
                       `declare -f NAME` in the pasted shell equals `declare -f NAME` of a non-interactive bash that
                       reads only that function's definition from FILE (lines from "NAME() (" to the next line ")").
Also prints the probe's $? (the pasted command's exit status) and whether the shell answered the probe (still open).
Exit status 0 when the shell answered the probe and every check asked for is EQUAL, else 1.
The pty transcript is printed with ESC shown as <ESC>, other control bytes as <0xNN> and carriage returns dropped.
Standard library only.  python3 paste_pty.py --lang C --bracketed off --paste FILE [checks] [--env K=V ...]
"""
import argparse
import os
import pty
import select
import subprocess
import sys
import tempfile
import time


def read_until(fd, marker, timeout):
    out = b""
    end = time.time() + timeout
    while time.time() < end:
        r, _, _ = select.select([fd], [], [], 0.2)
        if fd in r:
            try:
                chunk = os.read(fd, 65536)
            except OSError:
                break
            if not chunk:
                break
            out += chunk
            if marker and marker in out:
                break
    return out


def show(b):
    s = []
    for ch in b.decode("utf-8", "replace"):
        o = ord(ch)
        if ch == "\r":
            continue
        if ch == "\x1b":
            s.append("<ESC>")
        elif o < 32 and ch not in "\n\t":
            s.append("<0x%02X>" % o)
        else:
            s.append(ch)
    return "".join(s)


def function_text(path, name):
    lines = open(path, encoding="utf-8").read().split("\n")
    start = next(i for i, x in enumerate(lines) if x.startswith(name + "() ("))
    stop = next(i for i in range(start + 1, len(lines)) if lines[i] == ")")
    return "\n".join(lines[start:stop + 1]) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True)
    ap.add_argument("--bracketed", choices=("on", "off"), required=True)
    ap.add_argument("--paste", required=True)
    ap.add_argument("--expect-line")
    ap.add_argument("--function")
    ap.add_argument("--source")
    ap.add_argument("--env", action="append", default=[])
    ap.add_argument("--timeout", type=float, default=600)
    a = ap.parse_args()
    text = open(a.paste, "rb").read()
    work = tempfile.mkdtemp(prefix="paste_pty_")
    inputrc = os.path.join(work, "inputrc")
    with open(inputrc, "w") as f:
        f.write("set enable-bracketed-paste %s\n" % a.bracketed)
    env = {"TERM": "xterm-256color", "LANG": a.lang, "LC_ALL": a.lang, "INPUTRC": inputrc, "PS1": "PS1$ ",
           "PS2": "PS2> ", "HISTFILE": os.path.join(work, "hist"), "HOME": os.environ.get("HOME", "/root"),
           "PATH": os.environ.get("PATH", "/usr/bin:/bin")}
    for kv in a.env:
        k, v = kv.split("=", 1)
        env[k] = v
    print("# pty paste: LANG=LC_ALL=%s; bracketed paste %s; pasted file %s (%d bytes); HOME=%s" % (
        a.lang, a.bracketed, a.paste, len(text), env["HOME"]))
    pid, fd = pty.fork()
    if pid == 0:
        os.execve("/bin/bash", ["bash", "--norc", "-i"], env)
    out = read_until(fd, b"PS1$ ", 20)
    body = text[:-1] if text.endswith(b"\n") else text
    if a.bracketed == "on":
        os.write(fd, b"\x1b[200~" + body.replace(b"\n", b"\r") + b"\x1b[201~" + b"\r")
    else:
        for line in body.split(b"\n"):
            os.write(fd, line + b"\r")
            time.sleep(0.01)
    hist = os.path.join(work, "received.txt")
    decl = os.path.join(work, "declared.txt")
    probe = 'rc=$?; history 2 > %s; %s echo "__PROBE__ rc=$rc"\r' % (
        hist, ("declare -f %s > %s;" % (a.function, decl)) if a.function else "")
    os.write(fd, probe.encode())
    out += read_until(fd, b"__PROBE__ rc=", a.timeout)
    out += read_until(fd, b"PS1$ ", 10)
    answered = b"__PROBE__ rc=" in out
    os.write(fd, b"exit\r")
    out += read_until(fd, None, 5)
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    print("# ---- pty transcript ----")
    print(show(out))
    print("# ---- checks ----")
    tail = out.split(b"__PROBE__ rc=")[-1] if answered else b""
    print("shell answered the probe after the paste (still open): %s" % ("yes" if answered else "NO"))
    if answered:
        print("probe: exit status of the pasted command: %s" % tail.split(b"\n")[0].decode().strip())
    ok = answered
    if a.expect_line:
        want = open(a.expect_line, encoding="utf-8").read().rstrip("\n")
        got = ""
        if os.path.exists(hist):
            entries = open(hist, encoding="utf-8", errors="replace").read().rstrip("\n").split("\n")
            got = entries[0].split(None, 1)[1] if entries and len(entries[0].split(None, 1)) > 1 else ""
        same = got == want
        ok = ok and same
        print("received command == the line of %s: %s" % (a.expect_line, "EQUAL" if same else "DIFFERENT"))
        if not same:
            print("  received: %r" % got)
            print("  expected: %r" % want)
    if a.function:
        got = open(decl, encoding="utf-8", errors="replace").read() if os.path.exists(decl) else ""
        ref = subprocess.run(["bash", "-c", function_text(a.source, a.function) + "declare -f " + a.function],
                             capture_output=True, text=True, env={"LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}).stdout
        same = got == ref and got != ""
        ok = ok and same
        print("declare -f %s in the pasted shell == the definition read from %s: %s (%d vs %d bytes)" % (
            a.function, a.source, "EQUAL" if same else "DIFFERENT", len(got.encode()), len(ref.encode())))
        if not same:
            import difflib
            d = list(difflib.unified_diff(ref.split("\n"), got.split("\n"), "file", "pasted", lineterm="", n=0))
            print("  first differing lines (unified diff, at most 30 lines):")
            for x in d[:30]:
                print("  " + x)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
