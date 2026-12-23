"""SANDBOX：不是证据

Tests of SB13 (CPU only; no model weights). From the repository root:
  python -m pytest -v -p no:cacheprovider metrix/sandbox/sb13/test_sb13.py
metrix/sandbox/sb13/OWNER_MESSAGE.md part F item 2 for SB13: the plan (E2B's stage-1 check rule with at most 240
steps); SB12's selection as SB13 reads it (SELECTED with "all" or a list of layers; NO_CONFIG, INCOMPLETE, a
configuration that is not part B's and other dictionaries refused); SB12's result as read (grow_run.read_previous
with the code of sb12 / sb9 / sb6 / sb4); the table directory; the tables and the dictionary saved at the stop (the
record SB14 reads); the smoke designs under the rule; the timed stop (the simulated-clock smokes' designed outcomes)
and the smoke outputs when present; RUN_ON_A100.md.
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

import run_sb13 as RUN                          # noqa: E402  (installs SB4's TEST guard in this process)
import sb13_analysis as AN                      # noqa: E402

GR2, G2, AN12, EST = RUN.GR2, RUN.G2, RUN.AN12, RUN.EST
GR, G = GR2.GR, G2.G
torch, SD, T = GR.torch, GR.SD, GR.T
F = Fraction
SD.install_test_guard()
SANDBOX = HERE.parent
ALLOWED_AFTER = ("metrix/sandbox/sb12/OWNER_RUN_APPROVAL.md", "metrix/sandbox/sb12/results/",
                 "metrix/sandbox/sb13/results/", "metrix/sandbox/sb14/results/", "metrix/sandbox/sb8/")


@pytest.fixture(scope="module")
def contract():
    return GR.CE.load(GR.FE.load(SD.REPO_ROOT))


def test_plan(contract):
    assert RUN.check_plan(contract)
    assert RUN.UNITS == EST.ORDER["sb13"] == ("GROW2-s1-101", "GROW2-s1-202")
    spec = G2.grow2_spec(contract, 1, 101, 3e-2, run="GROW2-s1-101")
    assert (spec.steps, spec.target, tuple(spec.parts), spec.weight_decay, spec.learning_rate, spec.run) == \
        (240, "Acq1", (("stage1", 8),), 0.0, 3e-2, "GROW2-s1-101")
    rule = RUN.stage1_rule(contract)
    assert (rule.coarse, rule.fine, rule.threshold[1], rule.stop_level) == (6, 3, F(2, 5), F(4, 5))
    assert RUN.STAGE1_FINE == EST.FINE[1] == 3 and contract.checks.fine == 1           # E2B's own rule: every step
    sched = T.CheckSchedule(rule, 1, spec.steps, F(1, 5))
    assert [q for q in range(1, 250) if sched.kind(q)] == list(range(6, 241, 6))       # coarse to the cap 240
    sched.record(6, T.COARSE, F(2, 5))                                  # >= 0.40: a check every 3 steps from 9
    assert [q for q in range(7, 250) if sched.kind(q)] == list(range(9, 241, 3))
    assert all(sched.kind(q) == T.FINE for q in range(9, 241, 3))


def _replay(contract, values, a0=F(1, 5)):
    """Stage 1 under SB13's rule with the check value values(q) at every check: (outcome, s*, last step, switch,
    [check steps])."""
    sched = T.CheckSchedule(RUN.stage1_rule(contract), 1, 240, a0)
    for q in range(1, 241):
        k = sched.kind(q)
        if k is not None:
            sched.record(q, k, F(values(q), 100))
        sched.after_step(q)
        if sched.stopped:
            return sched.outcome, sched.s_star, q, sched.switch_step, [c[0] for c in sched.checks]


def test_stage1_checks_every_3_steps_after_the_switch(contract):
    """OWNER_MESSAGE_PATCH.md item 1: after Acq1 >= 0.40 the check steps are 3 apart, counted from the switch; a
    value >= 0.80 between check steps does not stop the stage (at most 2 more steps); coarse 6 and the cap 240
    unchanged."""
    # switch at the coarse check of step 12; the value is >= 0.80 from step 16: no check at 16 or 17, the stop at 18
    got = _replay(contract, lambda q: 30 if q < 12 else (50 if q < 16 else 85))
    assert got == (T.REACHED, 18, 18, 12, [6, 12, 15, 18])
    # >= 0.80 exactly at a check step: stops there
    assert _replay(contract, lambda q: 30 if q < 12 else (50 if q < 21 else 80))[:3] == (T.REACHED, 21, 21)
    # the check steps after any switch sw (a coarse step) are sw + 3, sw + 6, ... up to the cap
    for sw in (6, 18, 48, 234):
        steps = _replay(contract, lambda q, sw=sw: 30 if q < sw else 50)[4]
        fine = [q for q in steps if q > sw]
        assert fine == list(range(sw + 3, 241, 3)) and [q for q in steps if q <= sw] == list(range(6, sw + 1, 6))
    assert RUN.outcome_text({"outcome": T.REACHED, "s_star": 18, "switch_step": 12}, None) == \
        "REACHED: s* = 18 (a check every 3 steps from step 15)"
    # never >= 0.40: coarse checks only, NEVER at 240; switch at 48 and never 0.80: 8 coarse + 64 fine checks
    assert _replay(contract, lambda q: 30)[:3] == (T.NEVER, None, 240)
    got = _replay(contract, lambda q: 30 if q < 48 else 50)
    assert got[:4] == (T.NEVER, None, 240, 48) and len(got[4]) == 8 + 64
    # a_0 >= 0.40: checks every 3 steps from step 3 on
    assert _replay(contract, lambda q: 50, a0=F(1, 2))[4] == list(range(3, 241, 3))
    # a coarse value >= 0.80 before any switch: COARSE_JUMP at that coarse step
    assert _replay(contract, lambda q: 85)[:3] == (T.COARSE_JUMP, None, 6)
    assert RUN.SB12_CODE == GR2.SHARED_CODE and RUN.CODE_DIRS[0] == HERE


# ------------------------------------------------------------------------------------------------ SB12's selection

DICT = {"stage1": {"dictionary_sha256": "a" * 64}, "stage2": {"dictionary_sha256": "b" * 64}}


def _sb12(word, name="H4", layers=(0, 7, 14, 21), lr=1e-2, dicts=None, not_run=()):
    cfg = None if word != AN12.SELECTED else {
        "name": name, "number": int(name[1]), "layers": layers if layers == "all" else list(layers), "lr": lr,
        "reach": 24, "d1_diff": 0.01}
    return {"record": {"for_sb13": {
        "selection": {"word": word, "selected": name if cfg else None, "config": cfg, "not_run": list(not_run),
                      "why": "test"},
        "dictionary_sha256": dicts or {k: v["dictionary_sha256"] for k, v in DICT.items()}}}}


def test_selected_config():
    cfg = RUN.selected_config(_sb12(AN12.SELECTED), DICT)
    assert (cfg["name"], cfg["layers"], cfg["lr"], cfg["reach"]) == ("H4", (0, 7, 14, 21), 1e-2, 24)
    assert GR2.config_record(cfg, 28)["layers_resolved"] == [0, 7, 14, 21]
    cfg = RUN.selected_config(_sb12(AN12.SELECTED, "H1", "all", 1e-2), DICT)
    assert cfg["layers"] == "all" and GR2.config_record(cfg, 28)["layers_resolved"] == list(range(28))
    assert G2.config_layers(cfg, 28) == tuple(range(28))
    assert RUN.selected_config(_sb12(AN12.SELECTED, "H7", (0,), 3e-2, not_run=["H6"]), DICT)["lr"] == 3e-2
    with pytest.raises(SystemExit, match="NO_CONFIG"):
        RUN.selected_config(_sb12(AN12.NO_CONFIG), DICT)
    with pytest.raises(SystemExit, match="INCOMPLETE"):
        RUN.selected_config(_sb12(AN12.INCOMPLETE), DICT)
    for bad in (("H8", (0,), 1e-2), ("H4", (0, 7), 1e-2), ("H4", (0, 7, 14, 21), 3e-3), ("H1", (0,), 1e-2),
                ("H6", "all", 1e-2)):
        with pytest.raises(SystemExit, match="not one of part B"):
            RUN.selected_config(_sb12(AN12.SELECTED, *bad), DICT)
    with pytest.raises(SystemExit, match="the stage2 dictionary built here differs from SB12's"):
        RUN.selected_config(_sb12(AN12.SELECTED, dicts={"stage1": "a" * 64, "stage2": "c" * 64}), DICT)
    with pytest.raises(SystemExit, match="the stage1 dictionary built here differs from SB12's"):
        RUN.selected_config(_sb12(AN12.SELECTED, dicts={"stage1": None, "stage2": "b" * 64}), DICT)


# ------------------------------------------------------------------------------------------------ the table directory

def test_check_tables_dir(tmp_path, monkeypatch):
    rec = RUN.check_tables_dir(tmp_path, True, 28, 2048, 1808)
    assert rec["needed_bytes"] is None and rec["table_bytes"] == 28 * 1808 * 2048 * 4
    need = 2 * G2.table_bytes(28, 2048, 1808) + 10 ** 9
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need - 1))
    with pytest.raises(SystemExit, match="bytes free"):
        RUN.check_tables_dir(tmp_path, False, 28, 2048, 1808)
    monkeypatch.setattr(RUN.shutil, "disk_usage", lambda p: SimpleNamespace(free=need))
    assert RUN.check_tables_dir(tmp_path, False, 28, 2048, 1808)["needed_bytes"] == need
    (tmp_path / RUN.TABLES_DIR).mkdir()
    assert RUN.check_tables_dir(tmp_path, False, 28, 2048, 1808)["needed_bytes"] == need      # empty: fine
    (tmp_path / RUN.TABLES_DIR / "GROW2-s1-101-step015.pt").write_bytes(b"x")
    with pytest.raises(SystemExit, match="already holds files"):
        RUN.check_tables_dir(tmp_path, True, 28, 2048, 1808)


# ------------------------------------------------------------------------------------------------ the earlier result

def _write(path, rec):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec), encoding="utf-8")
    return path


def test_read_previous(tmp_path, monkeypatch):
    args = ("SB12", "for_sb13", RUN.SB12_CODE)
    base = {"label": SD.SANDBOX_LABEL, "for_sb13": {}, "smoke": None, "device": {"name": "NVIDIA A100 80GB PCIe"},
            "code_sha256": GR.code_sha256(RUN.SB12_CODE)}
    assert any(k.startswith("sb12/") for k in base["code_sha256"]) and any(
        k.startswith("sb9/") for k in base["code_sha256"])
    with pytest.raises(SystemExit, match="does not exist"):
        GR.read_previous(tmp_path / "none.json", False, "x", *args)
    p = _write(tmp_path / "b.json", {k: v for k, v in base.items() if k != "for_sb13"})
    with pytest.raises(SystemExit, match="is not a SB12 result"):
        GR.read_previous(p, False, "x", *args)
    p = _write(tmp_path / "c.json", base)
    with pytest.raises(SystemExit, match="an A100 result, this run is a smoke"):
        GR.read_previous(p, True, "cpu (smoke)", *args)
    with pytest.raises(SystemExit, match="outside the repository"):
        GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", *args)
    q = _write(tmp_path / "s.json", dict(base, smoke="SMOKE"))
    with pytest.raises(SystemExit, match="a smoke output, this run is the A100 run"):
        GR.read_previous(q, False, "NVIDIA A100 80GB PCIe", *args)
    monkeypatch.setattr(GR, "REPO", tmp_path)
    monkeypatch.setattr(GR, "committed_as_is", lambda rel: (False, "origin/metrix-e2"))
    with pytest.raises(SystemExit, match="not committed as it is in origin/metrix-e2"):
        GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", *args)
    monkeypatch.setattr(GR, "committed_as_is", lambda rel: (True, None))
    with pytest.raises(SystemExit, match="ran on 'NVIDIA A100 80GB PCIe', this machine has 'NVIDIA A100-SXM4-80GB'"):
        GR.read_previous(p, False, "NVIDIA A100-SXM4-80GB", *args)
    got = GR.read_previous(p, False, "NVIDIA A100 80GB PCIe", *args)
    assert got["record"]["for_sb13"] == {} and len(got["sha256"]) == 64
    code = dict(base["code_sha256"])
    code["sb12/grow2.py"] = "0" * 64
    p2 = _write(tmp_path / "d.json", dict(base, code_sha256=code))
    with pytest.raises(SystemExit, match="ran other code than this run's in sb12/grow2.py"):
        GR.read_previous(p2, False, "NVIDIA A100 80GB PCIe", *args)
    code = dict(base["code_sha256"])
    code["sb12/test_sb12.py"] = "0" * 64                    # a test file changed: not the code SB12 ran
    p3 = _write(tmp_path / "e.json", dict(base, code_sha256=code))
    assert GR.read_previous(p3, False, "NVIDIA A100 80GB PCIe", *args)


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
    d = G2.Dictionary([(1, 2), (3, 4), (1, 2, 3)])
    grow = G2.Grow2Model(Qwen3ForCausalLM(cfg).float().eval(), (0, 7), d)
    try:
        with torch.no_grad():
            grow.table(7)[2] = 1.5
        g = GR.LM.Guard(EST.FIRST_ESTIMATE, "T", now=_Clock().now, watchdog=False)
        g.start()
        out = {"name": "GROW2-s1-101", "seconds": {}, "memory": {}}
        op = GR.LM.operation(g, GR.LM.Memory("cpu"), out["seconds"], out["memory"])
        logs = []
        ctx = SimpleNamespace(shared={"tables_dir": tmp_path / "tables"}, device="cpu", log=logs.append)
        rec = RUN.save_tables(ctx, grow, "GROW2-s1-101", 15, op, out)
        path = Path(rec["path"])
        assert path == tmp_path / "tables" / "GROW2-s1-101-step015.pt" and rec["bytes"] == path.stat().st_size
        assert rec["sha256"] == G2.file_sha256(path)
        assert rec["tables_sha256"] == G2.tables_sha256(G2.model_tables(grow))
        assert (rec["dictionary_sha256"], rec["keys"]) == (d.sha256(), 3)
        assert (rec["step"], rec["layers"]) == (15, [0, 7]) and set(out["seconds"]) == {"save_tables", "hash_file"}
        assert set(AN.TABLE_KEYS) <= set(rec)
        payload = torch.load(path, map_location="cpu", weights_only=True)
        assert payload["keys"] == [[1, 2], [3, 4], [1, 2, 3]] and payload["kind"] == G2.FILE_KIND
        assert torch.equal(payload["tables"]["7"], grow.table(7)) and payload["rows"] == 3
        with pytest.raises(GR.ImplementationFail, match="not overwritten"):
            RUN.save_tables(ctx, grow, "GROW2-s1-101", 15, op, out)
    finally:
        grow.close()


def test_for_sb14():
    tf = {k: k for k in AN.TABLE_KEYS}
    res = {"config": {"name": "H1", "layers": "all"}, "code_commit": "c", "smoke": None,
           "dictionary": DICT, "sb12": {"path": "p", "sha256": "s", "code_commit": "c12", "selection": {"word": "x"},
                                        "host": "h"},
           "units": [{"name": "GROW2-s1-101", "status": "DONE", "outcome": T.REACHED, "s_star": 30, "stop_step": 30,
                      "switch_step": 24, "end_check": {"step": 30}, "parts_done": ["train", "stats", "save"],
                      "tables_file": dict(tf, save_seconds=1.0)},
                     {"name": "GROW2-s1-202", "status": "CUT", "parts_done": []}]}
    f = AN.for_sb14(res)
    assert f["seeds"]["101"]["trained_to_stop"] and f["seeds"]["101"]["tables_file"] == tf
    assert not f["seeds"]["202"]["trained_to_stop"] and f["seeds"]["202"]["tables_file"] is None
    assert f["dictionary_sha256"] == {"stage1": "a" * 64, "stage2": "b" * 64}
    assert f["sb12"] == {"path": "p", "sha256": "s", "code_commit": "c12", "selection": {"word": "x"}}


# ------------------------------------------------------------------------------------------------ time rules, smoke

def test_smoke_designs_follow_the_rule(contract):
    """The smoke design's paths under E2B's stage-1 rule (CheckSchedule, cap 240) as SMOKE_PATHS says."""
    def run(design):
        sched = T.CheckSchedule(RUN.stage1_rule(contract), 1, 240, F(1, 5))
        for q in range(1, 241):
            k = sched.kind(q)
            if k is not None:
                sched.record(q, k, F(design(q), 100))
            sched.after_step(q)
            if sched.stopped:
                return sched.outcome, sched.s_star, q, sched.switch_step
    assert run(RUN.SMOKE_DESIGN["GROW2-s1-101"]["batch1"])[:3] == (T.REACHED, 15, 15)
    got = run(RUN.SMOKE_DESIGN["GROW2-s1-202"]["batch1"])
    assert got[0] == T.COARSE_JUMP and got[2] == 12
    assert run(lambda q: 30) == (T.NEVER, None, 240, None)                     # the cap: 240 steps
    for name in EST.SIM_COSTS["sb13"]:
        rows = EST.sim_rows("sb13", name)
        d = RUN.sim_design(rows)
        for unit, (sw, ss) in rows.items():
            assert run(d[unit]["batch1"])[:3] == (T.REACHED, ss, ss)


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_timed_stop_designs(name):
    res, _ = EST.simulate(EST.sim_ops("sb13", name), "sb13")
    assert {r["model"]: r["status"] for r in res} == EST.SIM_EXPECT["sb13"][name]
    assert EST.SIM_EXPECT["sb13"][name]["GROW2-s1-202"] == {"hard": "CUT", "soft": "NOT_RUN"}[name]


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
    u1, u2 = by["GROW2-s1-101"], by["GROW2-s1-202"]
    assert (u1["outcome"], u1["s_star"], u1["stop_step"], u1["switch_step"]) == (T.REACHED, 15, 15, 12)
    assert (u2["outcome"], u2["stop_step"]) == (T.COARSE_JUMP, 12)
    assert res["config"]["name"] == res["sb12"]["selection"]["selected"] == "H4"
    layers = res["config"]["layers_resolved"]
    for u in (u1, u2):
        tf = u["tables_file"]
        assert Path(tf["path"]).name == G.file_name(u["name"], u["stop_step"]) and tf["layers"] == layers
        assert tf["dictionary_sha256"] == res["dictionary"]["stage1"]["dictionary_sha256"]
        assert tf["keys"] == res["dictionary"]["stage1"]["keys"]["all"]
        assert u["n_check"]["equal"] and set(u["stats"]["tables"]) == {str(x) for x in layers}
        assert all(v["rows_updated"] == v["nonzero_rows"] > 0 for v in u["stats"]["tables"].values())
        for part in ("evaluation", "d2prime", "gsm8k", "ifeval"):
            assert u[part] is not None
        if Path(tf["path"]).exists():                     # the smoke's work directory (this machine only)
            assert G2.file_sha256(tf["path"]) == tf["sha256"]
    f14 = res["for_sb14"]
    assert set(f14["seeds"]) == {"101", "202"} and f14["seeds"]["101"]["trained_to_stop"]
    assert f14["seeds"]["101"]["tables_file"]["sha256"] == u1["tables_file"]["sha256"]
    assert (RUN.SMOKE_DIR / RUN.SUMMARY_MD).read_text(encoding="utf-8").startswith(
        "SANDBOX：不是证据 · SB13：GROW2 阶段 1（配置 H4）")


@pytest.mark.parametrize("name", ["hard", "soft"])
def test_sim_smoke_outputs_when_present(name):
    _, res = _load(RUN.SIM_DIR / name / RUN.RESULT_JSON)
    assert {u["name"]: u["status"] for u in res["units"]} == EST.SIM_EXPECT["sb13"][name]
    s = res["for_sb14"]["seeds"]
    assert s["101"]["trained_to_stop"] and s["101"]["tables_file"]["sha256"]
    if name == "soft":                                    # not started: no stage 1, no file
        assert not s["202"]["trained_to_stop"] and s["202"]["tables_file"] is None


def test_analysis_script_recomputes_the_smoke_outputs():
    paths = [RUN.SMOKE_DIR / RUN.RESULT_JSON] + [RUN.SIM_DIR / n / RUN.RESULT_JSON for n in ("hard", "soft")]
    for p in paths:
        if not p.exists():
            pytest.skip("%s not present" % p)
        got = subprocess.run([sys.executable, str(HERE / "sb13_analysis.py"), str(p)], capture_output=True,
                             text=True)
        assert got.returncode == 0 and "RESULT: PASS" in got.stdout, got.stdout + got.stderr


def test_run_on_a100_commands():
    p = HERE / "RUN_ON_A100.md"
    if not p.exists():
        pytest.skip("RUN_ON_A100.md not written yet")
    text = p.read_text(encoding="utf-8")
    assert text.startswith(SD.SANDBOX_LABEL)
    assert "run_sb13.py" in text and "$WORK/sb13" in text and "metrix/sandbox/sb12/RUN_ON_A100.md" in text
    assert "--force" not in text and "push -f" not in text and "--tags" not in text
    for block in re.findall(r"```bash\n(.*?)```", text, flags=re.S):
        assert "<" not in block.replace("<<'EOF'", "").replace("2>&1", "") and "TODO" not in block and \
            "..." not in block, block[:80]
    assert 'git pull --no-rebase origin metrix-e2' in text and "不得删除或移动" in text
    assert "git merge-base --is-ancestor" in text and all(path in text for path in ALLOWED_AFTER)
