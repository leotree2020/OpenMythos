"""SANDBOX：不是证据

Tests of SB10 (CPU only; no model weights). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb10/test_sb10.py

metrix/sandbox/sb10/OWNER_MESSAGE.md parts C and F item 2: the plan (E2B's frozen stage-1 rule: coarse 6, per step
after 0.40, stop 0.80, S_max 160); SB9's selection read (SELECTED only: NO_CONFIG and INCOMPLETE refused, a
configuration not of part B refused); the table directory (never overwritten, the disk rule on the A100); the earlier
result read (missing, another kind, smoke / A100 mixed, outside the repository, not committed, another device, other
code: refused); the tables saved at the stop (file, its sha256, tables_sha256, never overwritten); the time rules
(the simulated-clock smokes' designed outcomes); the smoke outputs when present (first line, the stop paths, the table
files, for_sb11, the analysis recomputed by the script); the RUN_ON_A100.md commands.
"""
import json
import re
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "sb9"))

import run_sb10 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import sb10_analysis as AN                      # noqa: E402
import sb9_analysis as AN9                      # noqa: E402
import sb9_estimate as EST                      # noqa: E402

GR, G = RUN.GR, RUN.G
torch, SD, T = GR.torch, GR.SD, GR.T
F = Fraction
SD.install_test_guard()


@pytest.fixture(scope="module")
def contract():
    return GR.CE.load(GR.FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb10"] == ("GROW-s1-101", "GROW-s1-202")
    spec = G.grow_spec(contract, 1, 101, 1e-2, run="GROW-s1-101")
    assert (spec.steps, spec.target, tuple(spec.parts), spec.weight_decay, spec.learning_rate) == \
        (160, "Acq1", (("stage1", 8),), 0.0, 1e-2)
    sched = T.CheckSchedule(GR.DT.check_rule(contract, 1), 1, spec.steps, F(1, 5))
    assert [q for q in range(1, 25) if sched.kind(q)] == [6, 12, 18, 24]


# ------------------------------------------------------------------------------------------------ SB9's selection

def _sb9(word, name="G4", layers=(0, 7, 14, 21), lr=1e-2):
    cfg = None if word != AN9.SELECTED else {"name": name, "number": 4, "layers": list(layers), "lr": lr,
                                              "reach": 6, "d1_diff": 0.01}
    return {"record": {"for_sb10": {"selection": {"word": word, "selected": name if cfg else None, "config": cfg,
                                                  "why": "test"}}}}


def test_selected_config():
    cfg = RUN.selected_config(_sb9(AN9.SELECTED))
    assert (cfg["name"], cfg["layers"], cfg["lr"], cfg["reach"]) == ("G4", [0, 7, 14, 21], 1e-2, 6)
    assert RUN.selected_config(_sb9(AN9.SELECTED, "G1", (0,), 1e-3))["layers"] == [0]
    with pytest.raises(SystemExit, match="NO_CONFIG"):
        RUN.selected_config(_sb9(AN9.NO_CONFIG))
    with pytest.raises(SystemExit, match="INCOMPLETE"):
        RUN.selected_config(_sb9(AN9.INCOMPLETE))
    with pytest.raises(SystemExit, match="not one of part B"):
        RUN.selected_config(_sb9(AN9.SELECTED, "G5"))
    with pytest.raises(SystemExit, match="not one of part B"):
        RUN.selected_config(_sb9(AN9.SELECTED, "G4", (0, 7), 1e-2))
    with pytest.raises(SystemExit, match="not one of part B"):
        RUN.selected_config(_sb9(AN9.SELECTED, "G4", (0, 7, 14, 21), 1e-3))


# ------------------------------------------------------------------------------------------------ the table directory

def test_check_tables_dir(tmp_path, monkeypatch):
    layers = [0, 7, 14, 21]
    rec = RUN.check_tables_dir(tmp_path, True, layers, 2048)
    assert rec["needed_bytes"] is None and rec["table_bytes"] == 4 * (1 << 18) * 2048 * 4
    need = 2 * G.table_bytes(layers, 2048) + 10 ** 9
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need - 1))
    with pytest.raises(SystemExit, match="bytes free"):
        RUN.check_tables_dir(tmp_path, False, layers, 2048)
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need))
    assert RUN.check_tables_dir(tmp_path, False, layers, 2048)["needed_bytes"] == need
    (tmp_path / RUN.TABLES_DIR).mkdir()
    assert RUN.check_tables_dir(tmp_path, False, layers, 2048)["needed_bytes"] == need      # empty: fine
    (tmp_path / RUN.TABLES_DIR / "GROW-s1-101-step015.pt").write_bytes(b"x")
    with pytest.raises(SystemExit, match="already holds files"):
        RUN.check_tables_dir(tmp_path, True, layers, 2048)


# ------------------------------------------------------------------------------------------------ the earlier result

def _write(path, rec):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path


def test_read_previous(tmp_path, monkeypatch):
    base = {"label": SD.SANDBOX_LABEL, "for_sb10": {}, "smoke": None, "device": {"name": "NVIDIA A100 80GB PCIe"},
            "code_sha256": GR.code_sha256(RUN.SB9_CODE)}
    with pytest.raises(SystemExit, match="does not exist"):
        GR.read_previous(tmp_path / "none.json", False, "x", "SB9", "for_sb10", RUN.SB9_CODE)
    p = _write(tmp_path / "a.json", dict(base, label="other"))
    with pytest.raises(SystemExit, match="is not a SB9 result"):
        GR.read_previous(p, False, "x", "SB9", "for_sb10", RUN.SB9_CODE)
    p = _write(tmp_path / "b.json", {k: v for k, v in base.items() if k != "for_sb10"})
    with pytest.raises(SystemExit, match="is not a SB9 result"):
        GR.read_previous(p, False, "x", "SB9", "for_sb10", RUN.SB9_CODE)
    p = _write(tmp_path / "c.json", base)
    with pytest.raises(SystemExit, match="an A100 result, this run is a smoke"):
        GR.read_previous(p, True, "cpu (smoke)", "SB9", "for_sb10", RUN.SB9_CODE)
    with pytest.raises(SystemExit, match="outside the repository"):
        GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)
    q = _write(tmp_path / "s.json", dict(base, smoke="SMOKE"))
    with pytest.raises(SystemExit, match="a smoke output, this run is the A100 run"):
        GR.read_previous(q, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)
    # the A100 checks with the repository root moved to tmp_path (committed_as_is is git's: replaced here)
    monkeypatch.setattr(GR, "REPO", tmp_path)
    monkeypatch.setattr(GR, "committed_as_is", lambda rel: (False, "origin/metrix-e2"))
    with pytest.raises(SystemExit, match="not committed as it is in origin/metrix-e2"):
        GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)
    monkeypatch.setattr(GR, "committed_as_is", lambda rel: (True, None))
    with pytest.raises(SystemExit, match="ran on 'NVIDIA A100 80GB PCIe', this machine has 'NVIDIA A100-SXM4-80GB'"):
        GR.read_previous(p, False, "NVIDIA A100-SXM4-80GB", "SB9", "for_sb10", RUN.SB9_CODE)
    got = GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)
    assert got["record"]["for_sb10"] == {} and len(got["sha256"]) == 64
    code = dict(base["code_sha256"])
    code["sb9/grow.py"] = "0" * 64
    p2 = _write(tmp_path / "d.json", dict(base, code_sha256=code))
    with pytest.raises(SystemExit, match="ran other code than this run's in sb9/grow.py"):
        GR.read_previous(p2, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)
    code = dict(base["code_sha256"])
    code["sb9/test_sb9.py"] = "0" * 64                      # a test file changed: not the code SB9 ran
    p3 = _write(tmp_path / "e.json", dict(base, code_sha256=code))
    assert GR.read_previous(p3, False, "NVIDIA A100 80GB PCIe", "SB9", "for_sb10", RUN.SB9_CODE)


# ------------------------------------------------------------------------------------------------ the tables saved

class _Clock:
    t = 0.0

    def now(self):
        return self.t


def test_save_tables_at_the_stop(tmp_path):
    from transformers import Qwen3Config, Qwen3ForCausalLM
    torch.manual_seed(0)
    cfg = Qwen3Config(vocab_size=1000, hidden_size=16, intermediate_size=32, num_hidden_layers=8,
                      num_attention_heads=2, num_key_value_heads=1, head_dim=8)
    grow = G.GrowModel(Qwen3ForCausalLM(cfg).float().eval(), (0, 7))
    try:
        with torch.no_grad():
            grow.table(7)[5] = 1.5
        g = GR.LM.Guard(EST.FIRST_ESTIMATE, "T", now=_Clock().now, watchdog=False)
        g.start()
        out = {"name": "GROW-s1-101", "seconds": {}, "memory": {}}
        op = GR.LM.operation(g, GR.LM.Memory("cpu"), out["seconds"], out["memory"])
        logs = []
        ctx = SimpleNamespace(shared={"tables_dir": tmp_path / "tables"}, device="cpu", log=logs.append)
        rec = RUN.save_tables(ctx, grow, "GROW-s1-101", 15, op, out)
        path = Path(rec["path"])
        assert path == tmp_path / "tables" / "GROW-s1-101-step015.pt" and rec["bytes"] == path.stat().st_size
        assert rec["sha256"] == G.file_sha256(path) and rec["tables_sha256"] == G.tables_sha256(grow)
        assert (rec["step"], rec["layers"]) == (15, [0, 7]) and set(out["seconds"]) == {"save_tables", "hash_file"}
        with pytest.raises(GR.ImplementationFail, match="not overwritten"):
            RUN.save_tables(ctx, grow, "GROW-s1-101", 15, op, out)
    finally:
        grow.close()


# ------------------------------------------------------------------------------------------------ time rules, smoke

def test_smoke_designs_follow_the_rule(contract):
    """The smoke design's paths under E2B's stage-1 rule (CheckSchedule) as SMOKE_PATHS says."""
    design = RUN.SMOKE_DESIGN

    def run(name):
        sched = T.CheckSchedule(GR.DT.check_rule(contract, 1), 1, 160, F(1, 5))
        for q in range(1, 161):
            k = sched.kind(q)
            if k is not None:
                sched.record(q, k, F(design[name]["batch1"](q), 100))
            sched.after_step(q)
            if sched.stopped:
                return sched.outcome, sched.s_star, q, sched.switch_step
    assert run("GROW-s1-101")[:3] == (T.REACHED, 15, 15)
    assert run("GROW-s1-202")[0] == T.COARSE_JUMP and run("GROW-s1-202")[2] == 12


def _load(p):
    if not p.exists():
        pytest.skip("%s not present" % p)
    text = p.read_text(encoding="utf-8")
    return text, json.loads(text)


def test_smoke_output_when_present():
    text, res = _load(RUN.SMOKE_DIR / RUN.RESULT_JSON)
    assert text.split("\n", 1)[0] == AN.first_line() and res["test_guard_refused"] == []
    by = {u["name"]: u for u in res["units"]}
    assert [by[n]["status"] for n in RUN.UNITS] == ["DONE", "DONE"]
    u1, u2 = by["GROW-s1-101"], by["GROW-s1-202"]
    assert (u1["outcome"], u1["s_star"], u1["stop_step"], u1["switch_step"]) == (T.REACHED, 15, 15, 12)
    assert (u2["outcome"], u2["stop_step"]) == (T.COARSE_JUMP, 12)
    assert res["config"]["name"] == res["sb9"]["selection"]["selected"] == "G4"
    for u in (u1, u2):
        tf = u["tables_file"]
        assert Path(tf["path"]).name == G.file_name(u["name"], u["stop_step"]) and tf["layers"] == [0, 7, 14, 21]
        assert u["n_check"]["equal"] and set(u["stats"]["tables"]) == {"0", "7", "14", "21"}
        assert all(v["rows_updated"] == v["nonzero_rows"] > 0 for v in u["stats"]["tables"].values())
        for part in ("evaluation", "d2prime", "gsm8k", "ifeval"):
            assert u[part] is not None
        if Path(tf["path"]).exists():                     # the smoke's work directory (this machine only)
            assert G.file_sha256(tf["path"]) == tf["sha256"]
    f11 = res["for_sb11"]
    assert set(f11["seeds"]) == {"101", "202"} and f11["seeds"]["101"]["trained_to_stop"]
    assert f11["seeds"]["101"]["tables_file"]["sha256"] == u1["tables_file"]["sha256"]
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(
        "SANDBOX：不是证据 · SB10：GROW 阶段 1（配置 G4）")


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb10"][name]
    for s in res["for_sb11"]["seeds"].values():
        if s["status"] != "DONE":
            assert not s["trained_to_stop"] or s["tables_file"] is None or s["tables_file"]["sha256"]


def test_analysis_script_recomputes_the_smoke_outputs():
    paths = [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]
    for p in paths:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb10_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert "run_sb10.py" in text and "$WORK/sb10" in text and "metrix/sandbox/sb9/RUN_ON_A100.md" in text
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        assert "<" not in block.replace("<<'EOF'", "").replace("2>&1", "") and "TODO" not in block and \
            "..." not in block, block[:80]
    assert 'git pull --no-rebase origin metrix-e2' in text

