"""Protocol v1 section 3 / SPLIT_MANIFEST.json leakage_checks.command, the execution interface of the leakage checks:

  python -m metrix.e1_v1.check_leakage --data <DATA_DIR> --split-manifest metrix/e1-v1/SPLIT_MANIFEST.json \
      --damage-manifest metrix/e1-v1/DAMAGE_MANIFEST.json --out <DATA_DIR>/leakage_report.json

The module path of the manifest cannot be a directory of the repository (metrix/e1-v1 has a hyphen), so it lives here,
under metrix/e1-v1/src, as a namespace-package portion of `metrix` (as in the Pilot): with PYTHONPATH=metrix/e1-v1/src
the command above works from the repository root. It only delegates to metrix_e1v1.leakage (no logic of its own).
"""
from metrix_e1v1._cli import run_guarded
from metrix_e1v1.leakage import main

if __name__ == "__main__":
    run_guarded(main)
