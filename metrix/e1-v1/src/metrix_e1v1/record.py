"""Records and committed result files of METRIX E1-V1.

Protocol v1 section 14 (two experiment records with the Pilot section 10 template, no field dropped; every reported
value and its per-unit values in the committed result files; DATA_MANIFEST.json reported_values lists every file and
field), section 10 (the record of every step), section 0 (library versions, environment and provenance), section 16
(the approvals used). The template's field names are read from the Pilot protocol at the Pilot freeze commit
(contract.pilot); the result files and their required fields from DATA_MANIFEST.json reported_values
(reported_entries).

A result record is {"kind", "mode", "label", "frozen_commit", <fields>}; result_record() refuses a record that lacks a
field reported_values requires for its file. Formal records go to RESULTS_REL; smoke and preflight records carry their
label in every file and are refused there, and a formal record outside it is refused (Implementation Task Order
section 3; write_record).

Ported from metrix/e1-pilot/src/metrix_e1/record.py (PROVENANCE.md); the record kinds and reported_values are E1-V1's.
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

RESULTS_REL = FZ.V1_REL + "/results"
LIBRARIES = ("torch", "transformers", "tokenizers", "huggingface_hub", "safetensors", "numpy", "pyarrow", "jinja2")
# record kind -> file under RESULTS_REL (the names of DATA_MANIFEST.json reported_values)
KIND_FILES = {"step1": "step1_record.json", "preflight": "preflight_record.json", "n_dev": "n_dev_record.json",
              "gate_d": "gate_d_record.json", "margin": "margin_record.json", "run": "runs/<run>.json",
              "gate0": "gate0_record.json", "selection_freeze": "selection_freeze_record.json",
              "st10": "st10_record.json", "test_evaluation_result": "test_evaluation_result.json"}


# --------------------------------------------------------------------------------------- reported_values (14)

def reported_entries(fz):
    """DATA_MANIFEST.json reported_values as [{"value", "files": [repository patterns], "fields": [...]}]: 'A and B'
    names two paths; fields are comma separated."""
    out = []
    for e in fz.data_manifest["reported_values"]:
        files = [f.strip() for f in e["file"].split(" and ")]
        for f in files:
            if not f.startswith(FZ.V1_REL + "/"):
                raise ImplementationFail("reported_values file %r is not under %s" % (f, FZ.V1_REL))
        out.append({"value": e["value"], "files": files, "fields": [x.strip() for x in e["field"].split(",")]})
    return out


def required_fields(fz, kind):
    """The fields reported_values requires in the file of a record kind (union over its entries)."""
    rel = "%s/%s" % (RESULTS_REL, KIND_FILES[kind])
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
        raise ImplementationFail("%s record lacks the reported fields %s (DATA_MANIFEST.json reported_values)" % (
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
    directory; a formal record outside it is refused; a non-formal record without its label is refused."""
    path = Path(path)
    formal_dir = _under(path.parent, Path(repo_root) / RESULTS_REL)
    if rec["mode"] != "formal" and formal_dir:
        raise ImplementationFail("%s record refused in the formal results directory %s" % (rec["mode"], path.parent))
    if rec["mode"] == "formal" and not formal_dir:
        raise ImplementationFail("formal record must be written under %s, not %s" % (RESULTS_REL, path.parent))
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
