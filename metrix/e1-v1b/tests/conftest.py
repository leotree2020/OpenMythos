"""Shared fixtures of the METRIX E1-V1B unit tests (Implementation Task Order V1.0 (E1-V1B), section 2).

The tests need the pinned non-model inputs downloaded by `python -m metrix_e1v1b.data fetch --inputs DIR`; the
directory is given by the environment variable METRIX_INPUTS_DIR. Without it the tests that need it fail (they are not
skipped). No model weights, no GPU, no TEST data.

  METRIX_INPUTS_DIR=DIR python -m pytest metrix/e1-v1b/tests

Copied from metrix/e1-v1/tests/conftest.py (commit a8de7a43) and adapted: the contract, the parsed data rows, a
random-initialisation Qwen3 model of the protocol's class reduced in depth and width (no weights are loaded), and a
reduced contract for short CPU training runs (a smaller S_max; every other value frozen).
"""
import os
import sys
from pathlib import Path

import pytest

V1 = Path(__file__).resolve().parents[1]
SRC = V1 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metrix_e1v1b import data as D            # noqa: E402
from metrix_e1v1b import frozen as FZ         # noqa: E402


@pytest.fixture(scope="session")
def inputs_dir():
    d = os.environ.get("METRIX_INPUTS_DIR")
    if not d or not Path(d).is_dir():
        pytest.fail("METRIX_INPUTS_DIR must name the directory written by `python -m metrix_e1v1b.data fetch`")
    return Path(d)


@pytest.fixture(scope="session")
def fz():
    return FZ.load()


@pytest.fixture(scope="session")
def generated(fz, inputs_dir, tmp_path_factory):
    """The 9 non-TEST data files and the auxiliary Pilot facts written by data.generate into a fresh directory."""
    out = tmp_path_factory.mktemp("generated")
    files, info = D.generate(fz, inputs_dir)
    D.write(files, out)
    return {"dir": out, "files": files, "info": info}


@pytest.fixture(scope="session")
def tok(fz, inputs_dir):
    p, dp = D.params(fz), D.DD.damage_params(fz)
    return D.load_qwen_tokenizer(p, D.check_inputs(fz, p, dp, inputs_dir)[0])


# ------------------------------------------------------------------------------------------ stage B fixtures

def tiny_config(layers=2):
    """A random-initialisation Qwen3 configuration of the protocol's model class with the protocol tokenizer's
    vocabulary (real token ids work), reduced in depth and width. No weights are loaded."""
    from transformers import Qwen3Config
    return Qwen3Config(vocab_size=151936, hidden_size=64, intermediate_size=128, num_hidden_layers=layers,
                       num_attention_heads=4, num_key_value_heads=2, head_dim=16, tie_word_embeddings=True)


def tiny_model(seed=0, layers=2):
    import torch
    from transformers import Qwen3ForCausalLM
    torch.manual_seed(seed)
    return Qwen3ForCausalLM(tiny_config(layers)).eval()


def _guard():
    """A stops.MarginGuard for CPU training runs of section 10 step 6 and later in tests (no git repository: the
    guard's own checks are test 8, tests/test_stops.py)."""
    from metrix_e1v1b import stops as STP
    return STP.MarginGuard("(test: no repository)", None, None, None)


GUARD = _guard()


@pytest.fixture(scope="session")
def contract(fz):
    from metrix_e1v1b import contract as C
    return C.load(fz)


def small_contract(contract, s_max=30, n_boot=None):
    """The frozen contract with S_max = `s_max` (the checked runs F, A, L and the L selection stop after the check at
    s_max at the latest; the check intervals 15 and 3 unchanged) and, if given, n_boot bootstrap replicates: for short
    CPU runs in tests only."""
    import dataclasses
    methods = dict(contract.methods)
    spp = contract.training.steps_per_pass
    for m in ("F", "L", "A", "L_select"):
        methods[m] = dataclasses.replace(methods[m], max_steps=s_max, passes=-(-s_max // spp))
    out = dataclasses.replace(contract, methods=methods, iso=dataclasses.replace(contract.iso, s_max=s_max))
    if n_boot is not None:
        out = dataclasses.replace(out, statistics=dataclasses.replace(contract.statistics, n_boot=n_boot))
    return out


@pytest.fixture(scope="session")
def data_rows(generated):
    """The parsed non-TEST data files ({file name: rows}; candidates.json as its object)."""
    import json
    out = {n: FZ.parse_jsonl(b) for n, b in generated["files"].items() if n.endswith(".jsonl")}
    out["candidates.json"] = json.loads(generated["files"]["candidates.json"])
    return out
