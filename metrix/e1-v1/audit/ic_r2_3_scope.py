# ic_r2_3 (item 3): the new metrix/e1-v1/.gitignore re-includes nothing but metrix/e1-v1/results/runs/.
# Method (own): three scratch repositories (git init, no commit), each holding a placeholder file for every path of a
# path universe, and the .gitignore files of the review tree:
#   WITH    = every .gitignore of the review tree (root, research/..., metrix/e1-v1/.gitignore);
#   WITHOUT = the same without metrix/e1-v1/.gitignore (the round-1 state);
#   NORUNS  = WITHOUT with the root line `runs` removed (what the re-inclusion should restore under results/runs/).
# Path universe: every file of the review tree (git ls-tree -r), every untracked file of the real working tree
# (git ls-files --others, ignored ones included), for every directory D of the review tree the probes D/runs/<f> and
# D/results/runs/<f>, and probes under and around metrix/e1-v1/results/runs/ (checkpoint-, TEST-, cache-, log-like).
# Expectations: (1) WITH ignores a subset of what WITHOUT ignores (the new file makes nothing ignored);
# (2) every path WITHOUT ignores but WITH does not lies under metrix/e1-v1/results/runs/; (3) under
# metrix/e1-v1/results/runs/, WITH ignores a path iff NORUNS does or a further directory `runs` lies below
# results/runs/ (the negation is anchored to results/runs/ of metrix/e1-v1, root `runs` still applies deeper);
# (4) outside metrix/e1-v1/results/runs/, WITH = WITHOUT. Plus static: in this tree no code writes anything but the
# run record into results/runs/ (checkpoints go to the caller's ckpt_dir; TEST --out must be outside the repository).
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ic_r2_lib as R2  # noqa: E402
L = R2.L

c = L.Checker()
RUNS = R2.RES + "runs/"
tracked = [p for p in L.git("ls-tree", "-r", "--name-only", L.TREE).decode("utf-8").split("\n") if p]
untr = [p for p in L.git("ls-files", "--others").decode("utf-8").split("\n") if p]
gis = [p for p in tracked if os.path.basename(p) == ".gitignore"]
L.out("review tree: %d files, .gitignore files %s; real working tree: %d untracked files" % (len(tracked), gis, len(untr)))
c(L.P + ".gitignore" in gis, "the review tree holds metrix/e1-v1/.gitignore")
dirs = sorted({os.path.dirname(p) for p in tracked} | {""})
dirs = sorted({"/".join(d.split("/")[:i]) for d in dirs for i in range(len(d.split("/")) + 1)})
probes = []
for d in dirs:
    pre = d + "/" if d else ""
    probes += [pre + "runs/ic_probe.json", pre + "results/runs/ic_probe.json"]
special = [RUNS + x for x in ("F-seed101.json", "P+-seed303.json", "ckpt.pt", "model.safetensors", "F-seed101/pass3.pt",
                              "F-seed101/x.json", "L-seed101/adapter.pt", "test_qa.jsonl", "general_test.jsonl",
                              "d2_test.jsonl", "__pycache__/m.cpython-313.pyc", "m.pyc", "a.log", "logs/a.txt",
                              "models/w.bin", ".env", "x~", "runs/nested.json", "sub/runs/nested.json", "venv/x.py")]
special += [L.P + "runs/x.json", L.P + "reports/runs/x.json", L.P + "results/x/runs/y.json", L.P + "results/ckpt.pt",
            L.P + "results/test_qa.jsonl", L.P + "results/x/model.safetensors", L.P + "src/results/runs/x.json",
            L.P + "audit/results/runs/x.json", "metrix/e1-pilot/results/runs/x.json", "metrix/results/runs/x.json",
            "results/runs/x.json", L.P + "results/runs.json", L.P + "results/runs_x/y.json"]
universe = sorted(set(tracked) | set(untr) | set(probes) | set(special))
# a placeholder cannot be both a file and a directory: drop the (probe) paths that would collide
files = set(universe)
prefixes = {"/".join(p.split("/")[:i]) for p in universe for i in range(1, len(p.split("/")))}
collide = sorted(p for p in files if p in prefixes)
universe = [p for p in universe if p not in collide]
L.out("path universe: %d (tracked %d, untracked %d, directory probes %d, special probes %d; dropped as file/dir "
      "collisions %d: %s)" % (len(universe), len(tracked), len(untr), len(probes), len(special), len(collide), collide[:5]))
c(all(p in universe for p in special), "every special probe is in the universe")


def make(name, drop_new, drop_runs_line):
    d = os.path.join(L.TMP, "r2scope", name)
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    subprocess.run([L.REAL_GIT, "init", "-q", d], check=True)
    for p in universe:
        fp = os.path.join(d, p)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        open(fp, "wb").close()
    for g in gis:
        if drop_new and g == L.P + ".gitignore":
            os.remove(os.path.join(d, g)) if os.path.exists(os.path.join(d, g)) else None
            continue
        data = L.blob(L.TREE, g)
        if g == ".gitignore" and drop_runs_line:
            lines = data.decode("utf-8").split("\n")
            assert lines.count("runs") == 1 and lines.index("runs") == 24
            data = "\n".join(x for x in lines if x != "runs").encode("utf-8")
        with open(os.path.join(d, g), "wb") as f:
            f.write(data)
    return d


W, WO, NR = make("with", False, False), make("without", True, False), make("noruns", True, True)
c(not os.path.exists(os.path.join(WO, L.P + ".gitignore")) and os.path.exists(os.path.join(W, L.P + ".gitignore")),
  "WITH has metrix/e1-v1/.gitignore, WITHOUT and NORUNS do not")
iw, iwo, inr = set(R2.ignored(W, universe)), set(R2.ignored(WO, universe)), set(R2.ignored(NR, universe))
L.out("ignored: WITH %d, WITHOUT %d, NORUNS %d (of %d)" % (len(iw), len(iwo), len(inr), len(universe)))
newly_in = sorted(iwo - iw)
newly_out = sorted(iw - iwo)
L.out("re-included by the new file (ignored WITHOUT, not WITH): %d" % len(newly_in))
for p in newly_in:
    L.out("  + " + p)
L.out("newly ignored by the new file (ignored WITH, not WITHOUT): %d %s" % (len(newly_out), newly_out[:10]))
c(newly_out == [], "(1) the new file makes nothing ignored that was not ignored before")
c(newly_in and all(p.startswith(RUNS) for p in newly_in),
  "(2) every re-included path lies under metrix/e1-v1/results/runs/ (%d paths)" % len(newly_in))
under = [p for p in universe if p.startswith(RUNS)]


def deeper_runs(p):
    return "runs" in p[len(RUNS):].split("/")[:-1]


exp = {p for p in under if p in inr or deeper_runs(p)}
got = {p for p in under if p in iw}
L.out("under results/runs/: %d paths; WITH ignores %s" % (len(under), sorted(got)))
c(got == exp, "(3) under results/runs/, WITH ignores exactly what NORUNS ignores plus paths below a deeper `runs` "
              "directory (the root rules other than `runs` still apply: __pycache__, *.pyc, *.log, logs, models/, "
              ".env, *~, venv)")
outside = [p for p in universe if not p.startswith(RUNS)]
c(all((p in iw) == (p in iwo) for p in outside), "(4) outside metrix/e1-v1/results/runs/ WITH = WITHOUT for all %d "
                                                 "paths" % len(outside))
c(all((p in iw) == (p in iwo) for p in untr), "the real working tree's %d untracked files keep their status (none is "
                                              "under results/runs/)" % len(untr))
for p in [L.P + "runs/x.json", L.P + "reports/runs/x.json", L.P + "results/x/runs/y.json", L.P + "src/results/runs/x.json",
          L.P + "audit/results/runs/x.json", "metrix/e1-pilot/results/runs/x.json", "metrix/results/runs/x.json",
          "results/runs/x.json", RUNS + "runs/nested.json", RUNS + "sub/runs/nested.json"]:
    c(p in iw, "still ignored WITH (not re-included): %s" % p)
newly_cp = [p for p in newly_in if re.search(r"\.(pt|safetensors|bin)$|_test\.jsonl$|test_qa\.jsonl$", p)]
L.out("checkpoint- or TEST-like probe names re-included under results/runs/: %s" % newly_cp)
c(all(p not in iwo for p in (L.P + "results/ckpt.pt", L.P + "results/test_qa.jsonl", L.P + "results/x/model.safetensors")),
  "the same names elsewhere in results/ were never ignored (no root rule for *.pt, *.safetensors, *.jsonl): "
  "keeping checkpoints and TEST out of git never depended on the `runs` rule")

L.out("== static: what the code of this tree writes into results/runs/")
src_files = [p for p in tracked if p.startswith(L.P + "src/metrix_e1v1/") and p.endswith(".py")]
hits = []
for p in src_files:
    for i, ln in enumerate(L.blob(L.TREE, p).decode("utf-8").splitlines(), 1):
        if re.search(r"runs/|\"runs\"|'runs'", ln):
            hits.append((p[len(L.P):], i, ln.strip()))
for h in hits:
    L.out("  %s:%d  %s" % h)
c(sorted((h[0], h[1]) for h in hits) == [("src/metrix_e1v1/record.py", 34), ("src/metrix_e1v1/termination.py", 5),
                                         ("src/metrix_e1v1/testgate.py", 416), ("src/metrix_e1v1/testgate.py", 418)],
  "results/runs/ is named only by record.KIND_FILES (run record), the termination docstring and testgate's reader")
tr = L.blob(L.TREE, L.P + "src/metrix_e1v1/train.py").decode("utf-8")
calls = [p for p in src_files if re.search(r"\b(save_checkpoint|dose_point_handler)\(", L.blob(L.TREE, p).decode())]
c(calls == [L.P + "src/metrix_e1v1/train.py"] and "d = Path(ckpt_dir)" in tr,
  "checkpoints are written only by train.save_checkpoint into the caller's ckpt_dir; no src caller passes a path "
  "(run_v1.py, the caller, is not in this tree)")
td = L.blob(L.TREE, L.P + "src/metrix_e1v1/test_data.py").decode("utf-8")
c('must lie outside the repository (no TEST content is committed)' in td, "test_data refuses a TEST --out inside the "
                                                                          "repository")
c(not os.path.exists(L.REPO + "/run_v1.py") and not os.path.exists(os.path.join(L.V1, "run_v1.py")) and
  L.git("ls-tree", L.TREE, "--", L.P + "run_v1.py").decode() == "", "run_v1.py is not in the review tree")
sys.exit(c.result())
