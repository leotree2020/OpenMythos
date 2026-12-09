"""SANDBOX：不是证据

SB4 / SB5 data (metrix/sandbox/sb4/OWNER_MESSAGE.md; SB5 imports this module): the TEST guard of both runs, the new
non-TEST inputs of SB4 (GSM8K train split, IFEval, the official IFEval checking code, NLTK's punkt_tab data), their
fixed revisions and sha256, the seeded samples, and the loading of the official checker.

The E2B non-TEST data (TRAIN, DEV) are generated and checked by SB3's functions (metrix/sandbox/sb3/sb3_data.py:
prepare_data_dir, load_rows, load_tokenizer, synthetic_data), imported and only called; nothing under metrix/sandbox/sb3/
or metrix/e2b/ is written (importing this module turns off Python's bytecode cache).

New inputs (each downloaded once by `sb4_data.py fetch`, checked against the values fixed here before every use):
- GSM8K: openai/gsm8k at revision GSM8K["revision"], ONLY the train split file main/train-00000-of-00001.parquet
  (7473 rows). Its test split is never downloaded, hashed or opened (left for a later formal protocol; the TEST guard
  refuses the file names of every TEST split, TEST_GUARD_PARQUET).
- IFEval: google/IFEval at revision IFEVAL["revision"], ifeval_input_data.jsonl (541 prompts). The prompts SB4 uses
  (ifeval_sample) may later be placed only in a DEV set (OWNER_MESSAGE.md part A item 4).
- The official IFEval checking code: google-research/google-research at commit CHECKER["commit"], the four files of
  instruction_following_eval/ the checks need (evaluation_lib.py, instructions.py, instructions_registry.py,
  instructions_util.py), unchanged, each checked by sha256; imported from <inputs>/ifeval_checker/.
- NLTK punkt_tab (the second Owner message of OWNER_MESSAGE.md: method 1): nltk/nltk_data at commit PUNKT_TAB["commit"],
  packages/tokenizers/punkt_tab.zip (sha256 fixed), unpacked to <inputs>/nltk_data/tokenizers/punkt_tab/ (the sha256
  of every unpacked file is checked through PUNKT_TAB["tree_sha256"]). nltk.data.path is set to <inputs>/nltk_data only,
  so the checks never download anything and never read another NLTK data directory. Needed by the checks
  length_constraints:number_sentences and change_case:capital_word_frequency (64 of the 541 prompts).
- langdetect: DetectorFactory.seed = LANGDETECT_SEED before any check (the same Owner message: the official code sets
  no seed, so its language checks could differ between processes).
The Python dependencies of the checker: metrix/sandbox/sb4/requirements_ifeval.lock (pinned with hashes; installed in
the same venv after metrix/e1-v1b/requirements.lock).
"""
import hashlib
import json
import os
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True               # no bytecode cache in metrix/e2b/src or metrix/sandbox/sb3 (read-only)
SB4_DIR = Path(__file__).resolve().parent
REPO_ROOT = SB4_DIR.parents[2]
SB3_DIR = REPO_ROOT / "metrix" / "sandbox" / "sb3"
E2B_SRC = REPO_ROOT / "metrix" / "e2b" / "src"
for _p in (SB3_DIR, E2B_SRC):                # sb3_* and metrix_e2b are imported read-only (no bytecode cache)
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from metrix_e2b import frozen as FZ          # noqa: E402
from metrix_e2b import frozen_e2 as FE       # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SANDBOX_LABEL = "SANDBOX：不是证据"
SEED = 101                                   # OWNER_MESSAGE.md part A: seed 101

# ------------------------------------------------------------------------------------------------ TEST guard
# OWNER_MESSAGE.md: no Metrix TEST is generated or read; no E2B TEST file, TEST detail directory or the TEST result
# file is opened. The guard (a Python audit hook, installed first by every SB4 / SB5 entry point and by the tests)
# refuses, with PermissionError, every open() and directory listing of: a file named as an E2B TEST file
# (frozen_e2.TEST_FILES), any split file of a TEST split (TEST_GUARD_PARQUET: MMLU's and GSM8K's), anything
# inside a TEST detail directory, the TEST result and marker files, metrix/e2b/audit/ and anything in it, and any file under
# metrix/e2b/results/ that is not one of RESULTS_ALLOWED (the N DEV record, the step-1 record, the DEV run records of
# the E2B baselines SB4 / SB5 compare with). The names are written in the block below only.
# --- TEST guard names (the only TEST file names in the SB4 / SB5 sources; the tests allow them in this block only)
TEST_GUARD_NAMES = ("test_evaluation_result.json", "test_evaluation_marker.json")
TEST_GUARD_DIR = "test_details"
TEST_GUARD_PARQUET = ("test-", ".parquet")
# --- end of the TEST guard names
E2B_RESULTS = REPO_ROOT / "metrix" / "e2b" / "results"
E2B_AUDIT = REPO_ROOT / "metrix" / "e2b" / "audit"
BASELINE_RUNS = ("F-stage1", "A-stage1", "F-seq", "A-seq", "F-rep4")
RESULTS_ALLOWED = frozenset(["n_dev_record.json", "step1_record.json"] + [
    "runs/%s-%d.json" % (k, s) for k in BASELINE_RUNS for s in (101, 202, 303)])
_GUARD = {"installed": False, "refused": []}


def is_test_path(path):
    """True for a path the TEST guard refuses (see above)."""
    p = Path(os.fsdecode(path))
    name = p.name
    if name in FE.TEST_FILES or name in TEST_GUARD_NAMES or TEST_GUARD_DIR in p.parts:
        return True
    if name.startswith(TEST_GUARD_PARQUET[0]) and name.endswith(TEST_GUARD_PARQUET[1]):
        return True
    rp = Path(os.path.abspath(p))
    if rp == E2B_AUDIT or E2B_AUDIT in rp.parents:
        return True
    if E2B_RESULTS in rp.parents:
        return str(rp.relative_to(E2B_RESULTS)) not in RESULTS_ALLOWED
    return False


def _audit(event, args):
    if event in ("open", "os.listdir", "os.scandir") and args and isinstance(args[0], (str, bytes, Path)):
        if is_test_path(args[0]):
            _GUARD["refused"].append(str(args[0]))
            raise PermissionError("SB4 TEST guard: %s is not opened (OWNER_MESSAGE.md: no TEST file)" % (args[0],))


def install_test_guard():
    """Install the audit hook once per process (it cannot be removed). Returns True."""
    if not _GUARD["installed"]:
        sys.addaudithook(_audit)
        _GUARD["installed"] = True
    return True


# ------------------------------------------------------------------------------------------------ the new inputs

GSM8K = {"repo": "openai/gsm8k", "revision": "740312add88f781978c0658806c59bc2815b9866",
         "file": "main/train-00000-of-00001.parquet", "bytes": 2306545,
         "sha256": "ea82612ea9582142387730c793eb67d3b12849002bc0b7fa6f8efafa7351419d", "rows": 7473,
         "dir": "gsm8k_source"}
IFEVAL = {"repo": "google/IFEval", "revision": "966cd89545d6b6acfd7638bc708b98261ca58e84",
          "file": "ifeval_input_data.jsonl", "bytes": 207111,
          "sha256": "6a85310ca8ce15eff755aa08a3a4ff931c7e273e7515ebb3c492ea85fd8288f2", "rows": 541,
          "dir": "ifeval_source"}
CHECKER = {"repo": "google-research/google-research", "commit": "cd1487a47bbe6d08ab025cd7a522ca3da0c79a58",
           "package": "instruction_following_eval", "dir": "ifeval_checker",
           "url": "https://raw.githubusercontent.com/google-research/google-research/%s/instruction_following_eval/%s",
           "files": {"evaluation_lib.py": "35decc06000718487f44d7deafa6d3f48a8ec0886281edf40162c0265b7d248c",
                     "instructions.py": "60e086f5342a03ce8e18b64bbcccf86308f523c08aa826707a562150a52f3edf",
                     "instructions_registry.py": "ec92d72c264f6d906978613085db262356174300370a3fffe6fefd5969ce9cfc",
                     "instructions_util.py": "a73797261eee5bf447e279d82a2b700b1bdd3cb1193412dbab1270a85832bc6b"}}
PUNKT_TAB = {"repo": "nltk/nltk_data", "commit": "550b6625bcef1f2abff2ff770a5a0d272c9c6b2a",
             "file": "packages/tokenizers/punkt_tab.zip", "bytes": 4319076,
             "sha256": "e57f64187974277726a3417ca6f181ec5403676c717672eef6a748a7b20e0106",
             "url": "https://raw.githubusercontent.com/nltk/nltk_data/%s/packages/tokenizers/punkt_tab.zip",
             "dir": "nltk_data", "zip_dir": "nltk_zip", "files": 77, "unpacked_bytes": 10885330,
             "tree_sha256": "bdec439fe57fada5f9aa0a7d9f2b73441077751ad9885efc4aab28624f6e9612"}
LANGDETECT_SEED = 0
NEW_INPUTS = ("gsm8k_train", "ifeval_input", "ifeval_checker", "punkt_tab_zip", "punkt_tab_tree")

# Sizes and samples (OWNER_MESSAGE.md part A items 3, 4): rng_rule(SEED, purpose).shuffle(list(range(rows))), the first
# n positions, in that order.
GSM8K_N, GSM8K_PURPOSE = 200, "sb4:gsm8k:train:sample"
IFEVAL_N, IFEVAL_PURPOSE = 150, "sb4:ifeval:sample"


def gsm8k_path(inputs):
    return Path(inputs) / GSM8K["dir"] / GSM8K["file"]


def ifeval_path(inputs):
    return Path(inputs) / IFEVAL["dir"] / IFEVAL["file"]


def checker_dir(inputs):
    """The directory put on sys.path; the package is <it>/instruction_following_eval/."""
    return Path(inputs) / CHECKER["dir"]


def punkt_zip_path(inputs):
    return Path(inputs) / PUNKT_TAB["zip_dir"] / "punkt_tab.zip"


def nltk_dir(inputs):
    return Path(inputs) / PUNKT_TAB["dir"]


def file_sha256(path):
    return FZ.file_sha256(Path(path))


def _check_file(path, sha, size=None, what=""):
    p = Path(path)
    if not p.is_file():
        raise ImplementationFail("%s %s is missing (sb4_data.py fetch)" % (what, p))
    got = file_sha256(p)
    if got != sha or (size is not None and p.stat().st_size != size):
        raise ImplementationFail("%s %s: sha256 %s, %d bytes; SB4 fixes %s%s" % (
            what, p, got, p.stat().st_size, sha, "" if size is None else ", %d bytes" % size))
    return got


def tree_sha256(root):
    """sha256 over the sorted relative paths of every file under root: path + '\\0' + its sha256 + '\\n' (the value
    fixed in PUNKT_TAB was computed this way from the zip's members)."""
    root = Path(root)
    files = sorted((p.relative_to(root.parent).as_posix(), p) for p in root.rglob("*") if p.is_file())
    h = hashlib.sha256()
    for rel, p in files:
        h.update(rel.encode() + b"\0" + file_sha256(p).encode() + b"\n")
    return h.hexdigest(), len(files), sum(p.stat().st_size for _, p in files)


def check_new_inputs(inputs):
    """Every new input against its fixed value. Returns {key: sha256 or tree sha256}."""
    out = {"gsm8k_train": _check_file(gsm8k_path(inputs), GSM8K["sha256"], GSM8K["bytes"], "GSM8K train"),
           "ifeval_input": _check_file(ifeval_path(inputs), IFEVAL["sha256"], IFEVAL["bytes"], "IFEval")}
    pkg = checker_dir(inputs) / CHECKER["package"]
    out["ifeval_checker"] = {n: _check_file(pkg / n, sha, None, "IFEval checker") for n, sha in
                             sorted(CHECKER["files"].items())}
    extra = sorted(p.name for p in pkg.iterdir() if p.is_file() and p.name not in CHECKER["files"]
                   and p.suffix == ".py")
    if extra:
        raise ImplementationFail("IFEval checker directory %s holds other Python files %s" % (pkg, extra))
    out["punkt_tab_zip"] = _check_file(punkt_zip_path(inputs), PUNKT_TAB["sha256"], PUNKT_TAB["bytes"], "punkt_tab")
    tree, n, size = tree_sha256(nltk_dir(inputs) / "tokenizers" / "punkt_tab")
    if (tree, n, size) != (PUNKT_TAB["tree_sha256"], PUNKT_TAB["files"], PUNKT_TAB["unpacked_bytes"]):
        raise ImplementationFail("unpacked punkt_tab: tree sha256 %s, %d files, %d bytes; SB4 fixes %s, %d, %d" % (
            tree, n, size, PUNKT_TAB["tree_sha256"], PUNKT_TAB["files"], PUNKT_TAB["unpacked_bytes"]))
    others = sorted(str(p.relative_to(nltk_dir(inputs))) for p in nltk_dir(inputs).iterdir()
                    if p.name != "tokenizers") + sorted(
        str(p.relative_to(nltk_dir(inputs))) for p in (nltk_dir(inputs) / "tokenizers").iterdir()
        if p.name != "punkt_tab")
    if others:
        raise ImplementationFail("%s holds other NLTK data %s" % (nltk_dir(inputs), others))
    out["punkt_tab_tree"] = tree
    return out


def _download(url, dest, sha, size):
    import urllib.request
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = urllib.request.urlopen(url, timeout=120).read()
    got = hashlib.sha256(data).hexdigest()
    if got != sha or (size is not None and len(data) != size):
        raise ImplementationFail("%s: sha256 %s, %d bytes; SB4 fixes %s" % (url, got, len(data), sha))
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, dest)


def fetch_new_inputs(inputs):
    """Download the new inputs of SB4 (module docstring) into `inputs`; nothing is downloaded that is not listed there.
    Returns check_new_inputs(inputs)."""
    from huggingface_hub import hf_hub_download
    d = Path(inputs)
    hf_hub_download(GSM8K["repo"], GSM8K["file"], revision=GSM8K["revision"], repo_type="dataset",
                    local_dir=d / GSM8K["dir"])
    hf_hub_download(IFEVAL["repo"], IFEVAL["file"], revision=IFEVAL["revision"], repo_type="dataset",
                    local_dir=d / IFEVAL["dir"])
    pkg = checker_dir(d) / CHECKER["package"]
    for name, sha in sorted(CHECKER["files"].items()):
        _download(CHECKER["url"] % (CHECKER["commit"], name), pkg / name, sha, None)
    _download(PUNKT_TAB["url"] % PUNKT_TAB["commit"], punkt_zip_path(d), PUNKT_TAB["sha256"], PUNKT_TAB["bytes"])
    target = nltk_dir(d) / "tokenizers"
    if (target / "punkt_tab").exists():
        raise ImplementationFail("%s exists; use a new --inputs directory for the unpacked punkt_tab" % target)
    with zipfile.ZipFile(punkt_zip_path(d)) as z:
        for m in z.infolist():
            if m.filename.startswith("/") or ".." in Path(m.filename).parts:
                raise ImplementationFail("punkt_tab.zip member %r leaves the target directory" % m.filename)
        z.extractall(target)
    return check_new_inputs(d)


# ------------------------------------------------------------------------------------------------ rows and samples

def sample_order(n_rows, purpose, seed=SEED):
    order = list(range(n_rows))
    FZ.rng_rule(seed, purpose).shuffle(order)
    return order


def read_gsm8k(inputs):
    """The GSM8K train rows (checked first), file order: [{"row", "question", "answer"}]."""
    import pyarrow.parquet as pq
    p = gsm8k_path(inputs)
    _check_file(p, GSM8K["sha256"], GSM8K["bytes"], "GSM8K train")
    rows = pq.read_table(str(p), columns=["question", "answer"]).to_pylist()
    if len(rows) != GSM8K["rows"]:
        raise ImplementationFail("%s has %d rows, SB4 fixes %d" % (p, len(rows), GSM8K["rows"]))
    return [dict(r, row=i) for i, r in enumerate(rows)]


def gsm8k_sample(rows, n=GSM8K_N):
    order = sample_order(len(rows), GSM8K_PURPOSE)
    return [rows[i] for i in order[:n]]


def read_ifeval(inputs):
    """The IFEval prompts (checked first), file order: [{"key", "prompt", "instruction_id_list", "kwargs"}]."""
    p = ifeval_path(inputs)
    _check_file(p, IFEVAL["sha256"], IFEVAL["bytes"], "IFEval")
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
    if len(rows) != IFEVAL["rows"] or len({r["prompt"] for r in rows}) != len(rows):
        raise ImplementationFail("%s: %d rows (SB4 fixes %d, prompts unique)" % (p, len(rows), IFEVAL["rows"]))
    for r in rows:
        if len(r["kwargs"]) != len(r["instruction_id_list"]):
            raise ImplementationFail("IFEval key %s: kwargs and instructions differ in number" % r["key"])
    return rows


def ifeval_sample(rows, n=IFEVAL_N):
    order = sample_order(len(rows), IFEVAL_PURPOSE)
    return [rows[i] for i in order[:n]]


# ------------------------------------------------------------------------------------------------ the checker

_CHECKER = {}


def load_checker(inputs):
    """The official checking code (instruction_following_eval.evaluation_lib) from <inputs>/ifeval_checker after the
    hash checks; nltk.data.path = [<inputs>/nltk_data] only; langdetect seeded (module docstring). Returns the
    module (cached per process)."""
    if "lib" in _CHECKER:
        if _CHECKER["inputs"] != str(Path(inputs).resolve()):
            raise ImplementationFail("the IFEval checker is already loaded from %s" % _CHECKER["inputs"])
        return _CHECKER["lib"]
    check_new_inputs(inputs)
    import langdetect
    import nltk
    nltk.data.path[:] = [str(nltk_dir(inputs).resolve())]
    langdetect.DetectorFactory.seed = LANGDETECT_SEED
    root = str(checker_dir(inputs).resolve())
    if root not in sys.path:
        sys.path.insert(0, root)
    import importlib
    lib = importlib.import_module("%s.evaluation_lib" % CHECKER["package"])
    loaded = Path(lib.__file__).resolve()
    if loaded.parent != (checker_dir(inputs) / CHECKER["package"]).resolve():
        raise ImplementationFail("the IFEval checker was imported from %s" % loaded)
    _CHECKER.update(lib=lib, inputs=str(Path(inputs).resolve()))
    return lib


def checker_versions():
    import importlib.metadata as md
    return {p: md.version(p) for p in ("absl-py", "langdetect", "nltk", "immutabledict", "joblib", "six",
                                       "cloudpickle", "defusedxml", "click", "regex", "tqdm")}


# ------------------------------------------------------------------------------------------------------ command

def main(argv=None):
    """python metrix/sandbox/sb4/sb4_data.py fetch --inputs DIR    the new SB4 inputs (no TEST split file)
       python metrix/sandbox/sb4/sb4_data.py check --inputs DIR    check them, print the samples"""
    import argparse
    ap = argparse.ArgumentParser(prog="sb4_data.py")
    ap.add_argument("cmd", choices=("fetch", "check"))
    ap.add_argument("--inputs", required=True)
    a = ap.parse_args(argv)
    install_test_guard()
    print(SANDBOX_LABEL, flush=True)
    got = fetch_new_inputs(a.inputs) if a.cmd == "fetch" else check_new_inputs(a.inputs)
    for k in NEW_INPUTS:
        v = got[k]
        if isinstance(v, dict):
            for n, sha in v.items():
                print("%-16s %-28s sha256 %s = SB4 fixed value" % (k, n, sha), flush=True)
        else:
            print("%-16s %-28s %s %s = SB4 fixed value" % (k, "", "tree sha256" if k == "punkt_tab_tree" else
                                                         "sha256", v), flush=True)
    print("sources: GSM8K %s@%s %s (train split only); IFEval %s@%s %s; checker %s@%s; punkt_tab %s@%s" % (
        GSM8K["repo"], GSM8K["revision"], GSM8K["file"], IFEVAL["repo"], IFEVAL["revision"], IFEVAL["file"],
        CHECKER["repo"], CHECKER["commit"], PUNKT_TAB["repo"], PUNKT_TAB["commit"]), flush=True)
    g = gsm8k_sample(read_gsm8k(a.inputs))
    f = ifeval_sample(read_ifeval(a.inputs))
    print("GSM8K sample: %d train rows (rng_rule(%d, %r)); first 10 rows %s" % (len(g), SEED, GSM8K_PURPOSE,
                                                                             [r["row"] for r in g[:10]]), flush=True)
    print("IFEval sample: %d prompts (rng_rule(%d, %r)); keys %s" % (len(f), SEED, IFEVAL_PURPOSE,
                                                                   [r["key"] for r in f]), flush=True)
    lib = load_checker(a.inputs)
    print("IFEval checker: %s; libraries %s" % (Path(lib.__file__).relative_to(Path(a.inputs).resolve()),
                                                json.dumps(checker_versions(), sort_keys=True)), flush=True)
    print("RESULT: PASS", flush=True)


if __name__ == "__main__":
    main()
