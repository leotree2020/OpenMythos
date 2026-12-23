"""The execution interface of the leakage checks of E1-V1B (v1 protocol section 3, kept by v1b; interpretation
V1B-I21):

  python -m metrix.e1_v1b.check_leakage --data <DATA_DIR> --split-manifest metrix/e1-v1b/SPLIT_MANIFEST.json \
      --damage-manifest metrix/e1-v1b/DAMAGE_MANIFEST.json --out <DATA_DIR>/leakage_report.json

SPLIT_MANIFEST.json leakage_checks.command names v1's module, metrix.e1_v1.check_leakage: the copied manifest is a v1
record (v1b section 0). This module is v1's metrix/e1-v1/src/metrix/e1_v1/check_leakage.py (commit a8de7a43) with
the package names of v1b; it lives under metrix/e1-v1b/src as a namespace-package portion of `metrix` (with
PYTHONPATH=metrix/e1-v1b/src the command above works from the repository root). It only delegates to
metrix_e1v1b.leakage (no logic of its own).
"""
from metrix_e1v1b._cli import run_guarded
from metrix_e1v1b.leakage import main

if __name__ == "__main__":
    run_guarded(main)
