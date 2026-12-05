"""Records and committed result files of METRIX E1-V1B.

v1b protocol section 14 (two experiment records with the Pilot section 10 template, no field dropped; every reported
value and its per-unit values in the committed result files; TARGET_SPACE.json reported_values lists every file and
field -- the copied DATA_MANIFEST.json keeps v1's list, which names v1's files and is not read), section 10 (the
record of every step; the GPU trial's record under gpu_trial/), section 0 (library versions, environment and
provenance), section 16 (the approvals used). The template's field names are read from the Pilot protocol at the
Pilot freeze commit (contract.pilot); the result files and their required fields from TARGET_SPACE.json
reported_values (reported_entries).

A result record is {"kind", "mode", "label", "frozen_commit", <fields>}; result_record() refuses a record that lacks a
field reported_values requires for its file. Formal records go to RESULTS_REL (the GPU trial's to GPU_TRIAL_REL);
smoke and preflight records carry their label in every file and are refused there, and a formal record outside them is
refused (write_record).

Copied from metrix/e1-v1/src/metrix_e1v1/record.py (commit a8de7a43; SUBMISSION_NOTE.md) and rewritten: the source of
reported_values (TARGET_SPACE.json), the record kinds l_selection and gpu_trial, the GPU trial directory.
"""
import importlib.metadata
import json
import platform
import re
import socket
import subprocess
import sys
from pathlib import Path

from . import frozen as FZ
from . import interpretations as INT
from .errors import ImplementationFail, ST12Error

RESULTS_REL = FZ.V1B_REL + "/results"
GPU_TRIAL_REL = FZ.V1B_REL + "/gpu_trial"
LIBRARIES = ("torch", "transformers", "tokenizers", "huggingface_hub", "safetensors", "numpy", "pyarrow", "jinja2")
# record kind -> repository path (the names of TARGET_SPACE.json reported_values)
KIND_FILES = {"step1": RESULTS_REL + "/step1_record.json", "preflight": RESULTS_REL + "/preflight_record.json",
              "n_dev": RESULTS_REL + "/n_dev_record.json", "gate_d": RESULTS_REL + "/gate_d_record.json",
              "margin": RESULTS_REL + "/margin_record.json", "run": RESULTS_REL + "/runs/<run>.json",
              "gate0": RESULTS_REL + "/gate0_record.json", "l_selection": RESULTS_REL + "/l_selection_record.json",
              "selection_freeze": RESULTS_REL + "/selection_freeze_record.json",
              "st10": RESULTS_REL + "/st10_record.json",
              "test_evaluation_result": RESULTS_REL + "/test_evaluation_result.json",
              "gpu_trial": GPU_TRIAL_REL + "/trial_record.json"}


# --------------------------------------------------------------------------------------- reported_values (14)

# Fields an interpretation adds to a reported_values entry whose value names them and whose field list does not:
# V1B-I19, the TEST memory pre-check values (V1-I35) of the st10 entry are test_load_precheck of the ST10 record.
ADDED_FIELDS = {RESULTS_REL + "/st10_record.json": ("test_load_precheck",)}
# The layout of test_load_precheck (test_data.test_load_values; evaluate.test_load_check): evaluate.TEST_LOAD_PARTS and
# str(evaluate.TEST_LOAD_RATIO), not imported here (evaluate imports torch; tests/test_termination.py compares them).
TEST_LOAD_PARTS = ("qa", "d1", "d2")
TEST_LOAD_KEYS = ("batch_size", "dev", "over", "test")
TEST_LOAD_RATIO = "3/2"


def reported_entries(fz):
    """TARGET_SPACE.json reported_values as [{"value", "files": [repository patterns], "fields": [...]}]: 'A and B'
    names two paths; fields are comma separated; the fields of ADDED_FIELDS follow those of the list."""
    out = []
    for e in fz.target_space["reported_values"]:
        files = [f.strip() for f in e["file"].split(" and ")]
        for f in files:
            if not f.startswith(FZ.V1B_REL + "/"):
                raise ImplementationFail("reported_values file %r is not under %s" % (f, FZ.V1B_REL))
        fields = [x.strip() for x in e["field"].split(",")]
        for f in files:
            fields += [x for x in ADDED_FIELDS.get(f, ()) if x not in fields]
        out.append({"value": e["value"], "files": files, "fields": fields})
    return out


def test_load_problems(value):
    """The layout of the TEST memory pre-check values in the ST10 record (V1B-I19; test_data.test_load_values):
    {"parts": {qa, d1, d2: {"batch_size", "dev", "test": integers >= 0, "over": bool}}, "ratio": "3/2", ...}.
    Returns the problems (none when the layout holds); the values themselves are not judged here."""
    if not isinstance(value, dict):
        return ["is %s, not the pre-check values" % ("null" if value is None else type(value).__name__)]
    parts = value.get("parts")
    if not isinstance(parts, dict) or sorted(parts) != sorted(TEST_LOAD_PARTS):
        return ["parts %r, expected %s" % (sorted(parts) if isinstance(parts, dict) else parts, list(TEST_LOAD_PARTS))]
    out = []
    for k in TEST_LOAD_PARTS:
        x = parts[k]
        if not isinstance(x, dict) or sorted(x) != sorted(TEST_LOAD_KEYS):
            out.append("part %s: keys %r, expected %s" % (k, sorted(x) if isinstance(x, dict) else x,
                                                          list(TEST_LOAD_KEYS)))
        elif not (all(type(x[n]) is int and x[n] >= 0 for n in ("batch_size", "dev", "test"))
                  and type(x["over"]) is bool):
            out.append("part %s: values %r" % (k, x))
    if value.get("ratio") != TEST_LOAD_RATIO:
        out.append("ratio %r, expected %r" % (value.get("ratio"), TEST_LOAD_RATIO))
    return out


def required_fields(fz, kind):
    """The fields reported_values requires in the file of a record kind (union over its entries)."""
    rel = KIND_FILES[kind]
    need = []
    for e in reported_entries(fz):
        if rel in e["files"]:
            need += [f for f in e["fields"] if f not in need]
    if not need:
        raise ImplementationFail("reported_values names no field of %s" % rel)
    return need


def result_record(fz, mode, kind, fields):
    """A result record of `kind` with `fields` (a dict); every field reported_values requires must be present."""
    missing = [f for f in required_fields(fz, kind) if f not in fields]
    if missing:
        raise ImplementationFail("%s record lacks the reported fields %s (TARGET_SPACE.json reported_values)" % (
            kind, missing))
    clash = sorted({"kind", "mode", "label", "frozen_commit"} & set(fields))
    if clash:
        raise ImplementationFail("%s record: reserved keys %s in the fields" % (kind, clash))
    return dict({"kind": kind, "mode": mode.name, "label": mode.label, "frozen_commit": fz.record.commit}, **fields)


# ------------------------------------------------------------------------------------------- experiment record

def template_fields(pilot_protocol_text):
    """The field names of the Pilot section 10 template (the code block after '## 10. Experiment Record Template')."""
    m = re.search(r"## 10\. Experiment Record Template\n\n[^\n]*\n\n```\n(.*?)\n```", pilot_protocol_text, flags=re.DOTALL)
    if m is None:
        raise ImplementationFail("Pilot protocol section 10 template not found")
    fields = []
    for ln in m.group(1).split("\n"):
        f = re.fullmatch(r"([^:]+):", ln)
        if f is None:
            raise ImplementationFail("Pilot section 10 template line %r is not 'Field:'" % ln)
        fields.append(f.group(1))
    return fields


def _git(root, *args):
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=False)
    return r.stdout.strip() if r.returncode == 0 else None


def library_versions():
    out = {}
    for lib in LIBRARIES:
        try:
            out[lib] = {"metadata": importlib.metadata.version(lib)}
        except importlib.metadata.PackageNotFoundError:
            out[lib] = {"metadata": None}
    import torch
    import transformers
    out["torch"]["__version__"] = torch.__version__
    out["transformers"]["__version__"] = transformers.__version__
    return out


def environment(fz, device=None, determinism=None, data_hashes=None, approvals=None):
    """The environment and provenance block of a record (protocol 0, 14, 16): interpreter, library versions, CUDA,
    device, determinism, git state, PROTOCOL_FROZEN and the freeze commit, data hashes, the approvals used ({event:
    {rel, blob, sha256}}), the interpretations."""
    import torch
    pf = (fz.repo_root / FZ.PROTOCOL_FROZEN_REL).read_bytes()
    if FZ.sha256_hex(pf) != fz.record.source_sha256:
        raise ST12Error("PROTOCOL_FROZEN changed after it was loaded")
    root = fz.repo_root
    env = {"python": sys.version, "platform": platform.platform(), "hostname": socket.gethostname(),
           "libraries": library_versions(),
           "cuda": {"torch_cuda": torch.version.cuda, "cudnn": torch.backends.cudnn.version(),
                    "available": torch.cuda.is_available()},
           "device": device, "determinism": determinism,
           "git": {"head": _git(root, "rev-parse", "HEAD"), "branch": _git(root, "rev-parse", "--abbrev-ref", "HEAD"),
                   "status_porcelain": _git(root, "status", "--porcelain")},
           "protocol_frozen": {"version": fz.record.version, "commit": fz.record.commit,
                               "file_sha256": dict(fz.record.file_sha256),
                               "PROTOCOL_FROZEN_sha256": fz.record.source_sha256},
           "data_hashes": data_hashes, "approvals": approvals or {}, "interpretations": INT.as_records()}
    env["git"]["dirty"] = bool(env["git"]["status_porcelain"])
    return env


def experiment_record(fz, contract, mode, experiment_id, values, env):
    """An experiment record with every field of the Pilot section 10 template (protocol 14: no field dropped)."""
    fields = template_fields(contract.pilot.protocol_text)
    missing = [f for f in fields if f not in values]
    extra = [k for k in values if k not in fields]
    if missing or extra:
        raise ImplementationFail("record %s: missing template fields %s, unknown fields %s" % (experiment_id, missing, extra))
    if values["Experiment ID"] != experiment_id:
        raise ImplementationFail("Experiment ID field %r differs from %r" % (values["Experiment ID"], experiment_id))
    return {"kind": "experiment_record", "mode": mode.name, "label": mode.label, "frozen_commit": fz.record.commit,
            "experiment_id": experiment_id, "template": {f: values[f] for f in fields}, "environment": env}


# ---------------------------------------------------------------------------------------------------- writing

def _under(path, root):
    p, r = Path(path).resolve(), Path(root).resolve()
    return p == r or r in p.parents


def write_record(rec, path, repo_root):
    """Write a record as JSON. A smoke or preflight record (label set) is refused inside the formal results
    directory and the GPU trial directory; a formal record outside them is refused (the GPU trial record only in the
    GPU trial directory); a non-formal record without its label is refused."""
    path = Path(path)
    trial = rec.get("kind") in ("gpu_trial", "gpu_trial_clock")
    formal_dir = _under(path.parent, Path(repo_root) / (GPU_TRIAL_REL if trial else RESULTS_REL))
    if rec["mode"] != "formal" and (_under(path.parent, Path(repo_root) / RESULTS_REL)
                                    or _under(path.parent, Path(repo_root) / GPU_TRIAL_REL)):
        raise ImplementationFail("%s record refused in the formal directory %s" % (rec["mode"], path.parent))
    if rec["mode"] == "formal" and not formal_dir:
        raise ImplementationFail("formal %s record must be written under %s, not %s" % (
            rec.get("kind"), GPU_TRIAL_REL if trial else RESULTS_REL, path.parent))
    if rec["mode"] != "formal" and not rec.get("label"):
        raise ImplementationFail("%s record without its label" % rec["mode"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    return path


# ------------------------------------------------------------------------------------------- committed records

class NotCommitted(Exception):
    pass


def committed_json(repo_root, rel, ref="HEAD"):
    """(parsed JSON object, SHA-256 of the bytes) of `rel` committed at `ref` whose working-tree bytes are the same.
    Raises NotCommitted otherwise (also for JSON that is not an object)."""
    r = subprocess.run(["git", "-C", str(repo_root), "cat-file", "blob", "%s:%s" % (ref, rel)], capture_output=True,
                       check=False)
    if r.returncode != 0:
        raise NotCommitted("%s is not committed at %s" % (rel, ref))
    wt = Path(repo_root) / rel
    if not wt.is_file() or wt.read_bytes() != r.stdout:
        raise NotCommitted("%s in the working tree differs from its committed version" % rel)
    try:
        obj = json.loads(r.stdout)
    except ValueError as e:
        raise NotCommitted("%s does not parse: %r" % (rel, e)) from e
    if not isinstance(obj, dict):
        raise NotCommitted("%s is a JSON %s, not an object" % (rel, type(obj).__name__))
    return obj, FZ.sha256_hex(r.stdout)


def pushed_record(repo_root, rel, kind, frozen_commit, remote_commit, mode_name="formal"):
    """(record, sha256) of a record of `kind` and mode that is in `remote_commit` (the remote branch's latest commit,
    fetched by the caller) with the same bytes at HEAD and in the working tree ("提交并推送"). Raises NotCommitted."""
    rec, sha = committed_json(repo_root, rel, "HEAD")
    other, sha_r = committed_json(repo_root, rel, remote_commit)
    if sha != sha_r:
        raise NotCommitted("%s at HEAD differs from the pushed one" % rel)
    if rec.get("kind") != kind or rec.get("mode") != mode_name:
        raise NotCommitted("%s is not a %s record of mode %s (kind %r, mode %r)" % (rel, kind, mode_name,
                                                                                  rec.get("kind"), rec.get("mode")))
    if rec.get("frozen_commit") != frozen_commit:
        raise NotCommitted("%s names freeze commit %r, PROTOCOL_FROZEN %s" % (rel, rec.get("frozen_commit"), frozen_commit))
    return rec, sha
