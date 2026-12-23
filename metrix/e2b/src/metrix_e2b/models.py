"""The model files of METRIX E2: the pinned config.json for the CPU smoke model, the weights on the A100 only.

E2 protocol 0 (model Qwen/Qwen3-1.7B at the frozen revision, v1b 0 kept: float32, attn_implementation='eager' (B21);
the CPU does not load model weights), 11.2 ST12 (the model version must be the frozen one); the Owner's
implementation task (CPU only: no weights downloaded or loaded outside the A100; the smoke model: the protocol's
configuration class with fewer layers and a smaller width, randomly initialised; its full configuration and sha256
recorded).

  python -m metrix_e2b.models fetch-config --inputs DIR   config.json of the frozen revision (not a weight file)
                                                        into DIR/qwen_model; allowed on the CPU
  python -m metrix_e2b.models fetch-model --inputs DIR    every *.json and *.safetensors file of the frozen revision
                                                        into DIR/qwen_model; runs the ST8 device check first and
                                                        so refuses any host that is not the A100 (RUNBOOK_A100_E2B.md)

Each prints RESULT: PASS / RESULT: FAIL. The download metadata that huggingface_hub writes next to each file
(.cache/huggingface/download/<file>.metadata, first line = the commit) is how check_model_dir proves that a file was
downloaded from the frozen revision (ST12), as in the Pilot (metrix/e1-pilot/src/metrix_e1/pilot.py check_model_dir).

Copied from metrix/e1-v1b/src/metrix_e1v1b/models.py (commit b76a77d; SUBMISSION_NOTE.md); changed: the model of
the E2 DATA_MANIFEST.json (the same repo and revision as v1b's), the E2 contract and device check, the E2 frozen files.
"""
import argparse
import json
import sys
from pathlib import Path

from . import frozen as FZ
from . import frozen_e2 as FE
from ._cli import run_guarded
from .errors import ST12Error

MODEL_DIR = "qwen_model"
# The smoke model (Implementation Task Order section 7): the pinned config.json with these values replaced.
SMOKE_MODEL_OVERRIDES = {"num_hidden_layers": 2, "hidden_size": 64, "intermediate_size": 128,
                         "num_attention_heads": 4, "num_key_value_heads": 2, "head_dim": 16}
SMOKE_INIT_SEED = 0                 # torch.manual_seed before the random initialisation (every call: the same weights)


def model_dir(inputs_dir):
    return Path(inputs_dir) / MODEL_DIR


def check_model_dir(fz, mdir, weights):
    """ST12 for the model files: config.json (and, with `weights`, every *.safetensors file, at least one) in `mdir`
    was downloaded from the frozen revision (DATA_MANIFEST.json model.revision): the first line of the huggingface_hub
    download metadata of each file is that commit. Returns {file: sha256} of the checked files."""
    rev = fz.data_manifest["model"]["revision"]
    d = Path(mdir)
    names = ["config.json"] + (sorted(p.name for p in d.glob("*.safetensors")) if weights else [])
    if weights and len(names) == 1:
        raise ST12Error("no *.safetensors weight file in %s (python -m metrix_e2b.models fetch-model)" % d)
    out = {}
    for n in names:
        meta = d / ".cache" / "huggingface" / "download" / ("%s.metadata" % n)
        try:
            got = meta.read_text(encoding="utf-8").split("\n")[0].strip()
        except OSError as e:
            raise ST12Error("%s: no download metadata %s (%r)" % (n, meta, e)) from e
        if got != rev:
            raise ST12Error("%s in %s was downloaded from revision %r, the frozen revision is %s" % (n, d, got, rev))
        out[n] = FZ.file_sha256(d / n)
    return out


def fetch_config(fz, inputs_dir):
    """config.json of the frozen revision (no weight file) into <inputs>/qwen_model. Returns {file: sha256}."""
    from huggingface_hub import hf_hub_download
    m = fz.data_manifest["model"]
    hf_hub_download(m["repo"], "config.json", revision=m["revision"], local_dir=str(model_dir(inputs_dir)))
    return check_model_dir(fz, model_dir(inputs_dir), weights=False)


def fetch_model(fz, inputs_dir):
    """The frozen revision's *.json and *.safetensors files into <inputs>/qwen_model, on the A100 host only: the ST8
    device check (compute.check_device in formal mode) runs first and refuses any other host."""
    from huggingface_hub import snapshot_download
    from . import compute as CP
    from . import contract_e2 as CE
    from . import mode as M
    CP.check_device(fz, CE.load(fz), M.FORMAL_MODE)
    m = fz.data_manifest["model"]
    snapshot_download(m["repo"], revision=m["revision"], local_dir=str(model_dir(inputs_dir)),
                      allow_patterns=["*.json", "*.safetensors"])
    return check_model_dir(fz, model_dir(inputs_dir), weights=True)


def smoke_config(fz, inputs_dir):
    """The smoke model's configuration: the pinned config.json (checked: frozen revision) with SMOKE_MODEL_OVERRIDES.
    Returns (config, record) with record = {config_json_sha256, overrides, init_seed, config (the complete
    configuration, to_dict()), config_sha256 (SHA-256 of its canonical JSON, frozen.canonical_bytes)}."""
    from transformers import AutoConfig
    files = check_model_dir(fz, model_dir(inputs_dir), weights=False)
    cfg = AutoConfig.from_pretrained(str(model_dir(inputs_dir)), local_files_only=True)
    for k, v in SMOKE_MODEL_OVERRIDES.items():
        setattr(cfg, k, v)
    full = json.loads(json.dumps(cfg.to_dict(), sort_keys=True, default=str))
    return cfg, {"config_json_sha256": files["config.json"], "overrides": dict(SMOKE_MODEL_OVERRIDES),
                 "init_seed": SMOKE_INIT_SEED, "config": full, "config_sha256": FZ.sha256_hex(FZ.canonical_bytes(full))}


def smoke_model(cfg, device):
    """The randomly initialised smoke model (torch.manual_seed(SMOKE_INIT_SEED), float32, eager attention as
    train.load_model); no weight file is read."""
    import torch
    from transformers import AutoModelForCausalLM
    torch.manual_seed(SMOKE_INIT_SEED)
    m = AutoModelForCausalLM.from_config(cfg, dtype=torch.float32, attn_implementation="eager")
    return m.to(device).eval()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m metrix_e2b.models")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("fetch-config", "fetch-model"):
        sub.add_parser(name).add_argument("--inputs", required=True)
    a = ap.parse_args(argv)
    fz = FE.load()
    files = fetch_config(fz, a.inputs) if a.cmd == "fetch-config" else fetch_model(fz, a.inputs)
    for n, sha in files.items():
        print("%-40s sha256 %s (downloaded from revision %s)" % (n, sha, fz.data_manifest["model"]["revision"]))
    print("RESULT: PASS")
    sys.exit(0)


if __name__ == "__main__":
    run_guarded(main)
