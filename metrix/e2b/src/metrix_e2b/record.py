"""Records and committed result files of METRIX E2.

E2 protocol 14 (v1b 14 kept: two experiment records with the Pilot section 10 template, no field dropped; every
reported value and its per-unit values in the committed result files; the report list is ARM_SPACE.json
reported_values, each entry naming its files and the top-level fields that hold the value), 12 (the record of every
step and run; the GPU trial's record under gpu_trial/), 0 (library versions, environment and provenance), 16 (the
approvals used). The template's field names are read from the Pilot protocol at the Pilot freeze commit (the v1b
contract's pilot); the result files and their fields from ARM_SPACE.json reported_values (reported_entries).

A result record is {"kind", "mode", "label", "frozen_commit", <fields>}; result_record() refuses a record that lacks a
field reported_values names for its file. Formal records go to RESULTS_REL (the GPU trial's to GPU_TRIAL_REL); smoke
and preflight records carry their label and are refused there; a formal record outside them is refused.

Copied from metrix/e1-v1b/src/metrix_e1v1b/record.py (commit b76a77d; SUBMISSION_NOTE.md) and rewritten: the E2 paths,
the record kinds of E2, the parsing of the E2 reported_values entries (reported_entries; several files per entry with
per-file field lists "<file>: <fields>; <file>: <fields>", a bare file name in the directory of the path before it,
"(...)" after a field name is a note, "whole file" means presence only).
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
from . import frozen_e2 as FE
from . import interpretations as INT
from .errors import ImplementationFail, ST12Error

RESULTS_REL = FE.E2_REL + "/results"
GPU_TRIAL_REL = FE.E2_REL + "/gpu_trial"
AUDIT_REL = FE.E2_REL + "/audit"
LIBRARIES = ("torch", "transformers", "tokenizers", "huggingface_hub", "safetensors", "numpy", "pyarrow", "jinja2")
WHOLE_FILE = "whole file"
# record kind -> repository path (the files of ARM_SPACE.json reported_values)
KIND_FILES = {"gpu_trial": GPU_TRIAL_REL + "/trial_record.json", "step1": RESULTS_REL + "/step1_record.json",
              "preflight": RESULTS_REL + "/preflight_record.json", "n_dev": RESULTS_REL + "/n_dev_record.json",
              "rag_dev": RESULTS_REL + "/rag_dev_record.json", "run": RESULTS_REL + "/runs/<run>.json",
              "selection_freeze": RESULTS_REL + "/selection_freeze_record.json",
              "st10": RESULTS_REL + "/st10_record.json",
              "test_evaluation_result": RESULTS_REL + "/test_evaluation_result.json"}
# The fields of each file as the entries name them (checked against the parse of reported_values, reported_entries).
EXPECTED_FIELDS = {
    GPU_TRIAL_REL + "/trial_record.json": ["parts", "device", "equality", "decision"],
    GPU_TRIAL_REL + "/gpu_clock.json": [WHOLE_FILE],
    RESULTS_REL + "/step1_record.json": ["files", "batches", "leakage", "d1_dev", "device"],
    RESULTS_REL + "/preflight_record.json": ["preflight"],
    RESULTS_REL + "/n_dev_record.json": ["summary", "units", "pn"],
    RESULTS_REL + "/rag_dev_record.json": ["summary", "retrieval", "units"],
    RESULTS_REL + "/runs/<run>.json": ["start", "checks", "stop", "evaluation", "cost", "draws", "z"],
    RESULTS_REL + "/selection_freeze_record.json": ["statuses", "not_run", "equality", "early_stop", "dev_values",
                                                    "test_checkpoints"],
    RESULTS_REL + "/st10_record.json": ["files", "v1b_regeneration", "counts", "exclusions", "d1_test", "test_load"],
    RESULTS_REL + "/test_evaluation_result.json": ["summaries", "units", "rag", "d1_windows", "values", "comparisons",
                                                   "matching", "f_cons_r", "secondary", "cost", "interference",
                                                   "f_rep1_groups", "rag_comparison", "qualification", "final"],
    RESULTS_REL + "/test_details/": ["summaries", "units", "rag", "d1_windows", "values", "comparisons", "matching",
                                     "f_cons_r", "secondary", "cost", "interference", "f_rep1_groups",
                                     "rag_comparison", "qualification", "final"],
    RESULTS_REL + "/gpu_clock.json": [WHOLE_FILE],
    RESULTS_REL + "/device_ledger.json": [WHOLE_FILE],
    AUDIT_REL + "/termination_check.*": ["result"],
    RESULTS_REL + "/experiment_record_*.json": ["template"],
}
# The layout of the TEST memory pre-check values in the ST10 record (test_data.test_load_values; evaluate.test_load_check;
# reported_values[7] "TEST memory pre-check (V1-I35) result", field test_load).
TEST_LOAD_PARTS = ("qa", "d1", "d2")
TEST_LOAD_KEYS = ("batch_size", "dev", "over", "test")
TEST_LOAD_RATIO = "3/2"


# --------------------------------------------------------------------------------------- reported_values (14)

def _paths(spec):
    """'a/b/c.json, d.json and a/e/' -> ['a/b/c.json', 'a/b/d.json', 'a/e/']: a bare name lies in the directory of the
    path before it."""
    out = []
    for part in re.split(r", | and ", spec):
        part = part.strip()
        if "/" not in part.rstrip("/"):
            if not out:
                raise ImplementationFail("reported_values file %r starts with a bare name" % spec)
            part = out[-1].rsplit("/", 1)[0] + "/" + part
        out.append(part)
    return out


def _field_names(text):
    """'parts, device, equality (E1, Z), decision' -> ['parts', 'device', 'equality', 'decision']."""
    text = re.sub(r"\s*\([^)]*\)", "", text)
    return [x.strip() for x in text.split(",") if x.strip()]


def reported_entries(fz):
    """ARM_SPACE.json reported_values as [{"value", "files": [repository patterns], "fields": {file: [field names]}}].
    A field list "<name>: <fields>; <name>: <fields>" names the fields per file (<name> the file's base name); a plain
    list applies to every file of the entry. The parse is checked against EXPECTED_FIELDS (a misread entry stops)."""
    out = []
    for e in fz.arm_space["reported_values"]:
        files = _paths(e["file"])
        for f in files:
            if not f.startswith(FE.E2_REL + "/"):
                raise ImplementationFail("reported_values file %r is not under %s" % (f, FE.E2_REL))
        fields = {}
        if re.match(r"[^,;]+\.json: ", e["field"]):
            for chunk in e["field"].split("; "):
                name, _, lst = chunk.partition(": ")
                hit = [f for f in files if Path(f).name == name]
                if len(hit) != 1:
                    raise ImplementationFail("reported_values field part %r names no single file of %s" % (chunk, files))
                fields[hit[0]] = [WHOLE_FILE] if lst.strip() == WHOLE_FILE else _field_names(lst)
        else:
            lst = [WHOLE_FILE] if e["field"].strip() == WHOLE_FILE else _field_names(e["field"])
            fields = {f: list(lst) for f in files}
        for f in files:
            if fields.get(f) != EXPECTED_FIELDS.get(f):
                raise ImplementationFail("reported_values: the fields of %s read as %r, the implementation expects %r"
                                         % (f, fields.get(f), EXPECTED_FIELDS.get(f)))
        out.append({"value": e["value"], "files": files, "fields": fields})
    return out


def test_load_problems(value):
    """The layout of the st10 record's test_load: {"parts": {qa, d1, d2: {"batch_size", "dev", "test": integers >= 0,
    "over": bool}}, "ratio": "3/2", "decision": ...}. Returns the problems (none when the layout holds)."""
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
    if value.get("decision") not in ("PASS", "OVER"):
        out.append("decision %r, expected PASS or OVER" % (value.get("decision"),))
    return out


def required_fields(fz, kind):
    """The fields reported_values names in the file of a record kind (union over its entries)."""
    rel = KIND_FILES[kind]
    need = []
    for e in reported_entries(fz):
        for f in e["fields"].get(rel, []):
            if f != WHOLE_FILE and f not in need:
                need.append(f)
    if not need:
        raise ImplementationFail("reported_values names no field of %s" % rel)
    return need


def result_record(fz, mode, kind, fields):
    """A result record of `kind` with `fields`; every field reported_values names for its file must be present."""
    missing = [f for f in required_fields(fz, kind) if f not in fields]
    if missing:
        raise ImplementationFail("%s record lacks the reported fields %s (ARM_SPACE.json reported_values)" % (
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
    device, determinism, git state, PROTOCOL_FROZEN and the freeze commit, data hashes, the approvals used, the
    interpretations."""
    import torch
    pf = (fz.repo_root / FE.PROTOCOL_FROZEN_REL).read_bytes()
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
    fields = template_fields(contract.v1b.pilot.protocol_text)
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
    """Write a record as JSON. A smoke or preflight record is refused inside the formal results directory and the GPU
    trial directory of `repo_root`; a formal record outside them is refused (the GPU trial record only in the GPU trial
    directory); a non-formal record without its label is refused."""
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
    Raises NotCommitted otherwise."""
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
    """(record, sha256) of a record of `kind` and mode that is in `remote_commit` (the remote branch's latest commit)
    with the same bytes at HEAD and in the working tree ("提交并推送"). Raises NotCommitted."""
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
