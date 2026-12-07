"""Shared fixtures of the METRIX E2B tests (the Owner's implementation task, part C4).

No model weights, no GPU, no TEST data, no downloaded inputs: the models are random-initialisation Qwen3 models of
the protocol's class reduced in depth and width, the rows synthetic. (The smoke test, run_e2b.py smoke, reads the
pinned non-model inputs; no test here does.)

  python -m pytest metrix/e2/tests

Copied from metrix/e1-v1b/tests/conftest.py (commit b76a77d; SUBMISSION_NOTE.md) and adapted: the E2 frozen files and
contract, the tiny model, no generated data (the smoke test generates it).
"""
import sys
from pathlib import Path

import pytest

E2 = Path(__file__).resolve().parents[1]
SRC = E2 / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from metrix_e2b import contract_e2 as CE      # noqa: E402
from metrix_e2b import frozen_e2 as FE        # noqa: E402


@pytest.fixture(scope="session")
def fz():
    return FE.load()


@pytest.fixture(scope="session")
def contract(fz):
    return CE.load(fz)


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
