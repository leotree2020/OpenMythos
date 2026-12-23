"""Stop conditions (v1b section 13 with the v1 and Pilot rows it keeps; stops.py) and compute (v1b section 12;
compute.py).

  ST15 guard  training from section 10 step 6 refuses while results/margin_record.json is not committed and pushed (a
              throw-away git repository with a bare remote; train.train_run refuses without the guard);
  ST11        the v1b formula (with t_chk; Task Order (E1-V1B) 1.2 (h)) gives the hand-computed value for given
              timings; its constants come from the frozen protocol line (a changed line is refused);
Also every stop: its code, status and action text (v1b rows ST20-ST22, v1b replacements, v1 rows and bullets, Pilot
rows), ST14, ST18, ST19, ST10, ST20, ST21, ST22.

Copied from metrix/e1-v1/tests/test_stops.py (commit a8de7a43) and adapted to v1b.
"""
import dataclasses
import json
import subprocess
from fractions import Fraction

import pytest

from conftest import small_contract, tiny_model
from metrix_e1v1b import compute as CP
from metrix_e1v1b import contract as C
from metrix_e1v1b import mode as M
from metrix_e1v1b import stops as STP
from metrix_e1v1b import train as T
from metrix_e1v1b.errors import ImplementationFail, ProtocolStop

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]
BRANCH = "metrix-e1-v1b-protocol-v1"
REL = "metrix/e1-v1b/results/margin_record.json"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    work.mkdir()
    git(work, "init", "-q", "-b", BRANCH)
    git(work, "remote", "add", "origin", str(remote))
    (work / "README").write_text("x\n")
    git(work, "add", ".")
    git(work, "commit", "-q", "-m", "start")
    git(work, "push", "-q", "origin", BRANCH)
    return work


def _margin(fz, mode="formal"):
    return json.dumps({"kind": "margin", "mode": mode, "label": None, "frozen_commit": fz.record.commit,
                       "margin": {"m": {"D1-diff": 0.05}}})


# --------------------------------------------------------------------------------------------- test 8 (ST15)

def test_8_training_from_step_6_refuses_without_the_pushed_margin_record(repo, fz, contract, tok, data_rows):
    with pytest.raises(ProtocolStop, match="prevents ST15.*not committed and pushed") as e:
        STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "formal")
    assert (e.value.stop, e.value.status) == (None, "BLOCKED")
    p = repo / REL
    p.parent.mkdir(parents=True)
    p.write_text(_margin(fz))
    with pytest.raises(ProtocolStop, match="not committed and pushed"):                 # working tree only
        STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "formal")
    git(repo, "add", REL)
    git(repo, "commit", "-q", "-m", "margin")
    with pytest.raises(ProtocolStop, match="not committed and pushed"):                 # committed, not pushed
        STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "formal")
    git(repo, "push", "-q", "origin", BRANCH)
    guard = STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "formal")
    assert isinstance(guard, STP.MarginGuard)
    with pytest.raises(ProtocolStop, match="is not the smoke MARGIN_RECORD"):
        STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "smoke")
    p.write_text(_margin(fz).replace("0.05", "0.06"))
    with pytest.raises(ProtocolStop, match="not committed and pushed"):                 # changed after the push
        STP.require_margin_record(repo, BRANCH, fz.record.commit, REL, "formal")
    # train_run: every run from step 6 (F@d0, S, Y, the L selection, F, A, L) refuses without the guard; Z0 and P+
    # (step 4) and the GPU trial arms do not need it
    c = small_contract(contract)
    ev = lambda e: {"a_q": Fraction("0.9")} if e["kind"] == "check" else {}          # noqa: E731
    for spec in (T.RunSpec("F_d0", 101), T.RunSpec("S", 101), T.RunSpec("Y", 101), T.RunSpec("L_select", 404, 1e-4),
                 T.RunSpec("F", 101), T.RunSpec("A", 101), T.RunSpec("L", 101, 3e-4)):
        with pytest.raises(ProtocolStop, match="ST15"):
            T.train_run(tiny_model(), tok, data_rows, spec, c, M.smoke_mode(1), "cpu", on_event=ev)
    T.train_run(tiny_model(), tok, data_rows, T.RunSpec("Z0", 101), c, M.smoke_mode(1), "cpu", on_event=ev)
    T.train_run(tiny_model(), tok, data_rows, T.RunSpec("F", 101), c, M.smoke_mode(1), "cpu", margin=guard, on_event=ev)


# --------------------------------------------------------------------------------------------- test 13 (ST11)

ST11_M = {"G": 600.0, "t_load": 20.0, "t_F": 0.25, "t_L": 0.3, "t_A": 0.5, "t_chk": 25.0, "t_ev": 100.0, "t_save": 20.0,
           "t_reload": 10.0}


def test_13_st11_formula_hand_computed(fz, contract):
    """v1b section 12: E = [G + 31 t_load + 4860 t_F + 1200 t_L + 720 t_A + 836 t_chk + 38 t_ev + 33 t_save
    + 34 t_reload + 19 x 1.26 t_ev + 9 x 0.53 t_ev] / 3600; bound 0.875 x H = 0.875 x 12 = 10.5 h."""
    m = ST11_M
    e, info = CP.st11_estimate(contract, m)
    hand = (600 + 31 * 20 + 4860 * 0.25 + 1200 * 0.3 + 720 * 0.5 + 836 * 25 + 38 * 100 + 33 * 20 + 34 * 10
            + 19 * 1.26 * 100 + 9 * 0.53 * 100) / 3600
    assert e == pytest.approx(hand, rel=1e-12) and info["bound_hours"] == 0.875 * 12 == 10.5
    assert info["exceeds"] is False
    STP.st11(fz, contract, 10.5)
    with pytest.raises(STP.Stop, match="ST11"):
        STP.st11(fz, contract, 10.5001)
    for q in ("t_A", "t_chk"):
        with pytest.raises(ValueError, match=q):
            CP.st11_estimate(contract, {k: v for k, v in m.items() if k != q})


@pytest.mark.parametrize("old, new", [("38·t_ev", "39·t_ev"), ("33·t_save", "34·t_save"), ("836·t_chk", "800·t_chk")])
def test_13_st11_constants_come_from_the_frozen_line(fz, contract, old, new):
    """The terms are read from the frozen line and compared with TARGET_SPACE.json gpu.st11_estimate and counts: a
    changed line is refused (IMPLEMENTATION_FAIL), never silently used."""
    line = C.protocol_line(fz.protocol_text, "  E = [ ")
    assert line.count(old) == 1
    f = dataclasses.replace(fz, protocol_text=fz.protocol_text.replace(line, line.replace(old, new)))
    with pytest.raises(ImplementationFail):
        C.load(f)


def test_preflight_step_seconds():
    log = [{"seconds": s} for s in (5.0, 5.5, 6.0, 6.75)]
    per, mean = CP.step_seconds(log)
    assert per == [5.0, 0.5, 0.5, 0.75] and mean == pytest.approx(0.5833333333333334)


# ------------------------------------------------------------------------------------------------- the stops

def test_actions_come_from_the_frozen_protocols(fz, contract):
    assert STP.action(fz, contract, "ST14").startswith("停;不运行第 6 步起的任何训练")
    assert STP.action(fz, contract, "ST18").startswith("停;BLOCKED")
    # v1 ruling on stage B item 7 (IB-55), kept: ST3's action is section 10 step 6, no further training
    st3 = STP.action(fz, contract, "ST3")
    assert st3.startswith("停,不跑其余训练 (v1b section 10 step 6: no further training, F@d0 seeds 202 and 303, S, Y, "
                          "L selection and main runs included; v1 section 13: 对象改为 F 的种子 101 在 d0")
    assert st3.endswith("Pilot section 11 row: 阳性对照未过:停;不跑 L、A、S、Y)")
    assert STP.action(fz, contract, "ST10").startswith("停止;不评测 TEST;BLOCKED;报告 Owner (E1-V1 section 13: 范围扩大")
    assert STP.action(fz, contract, "ST7").startswith("停并报告进度") and "上限为 H = 12 小时" in STP.action(fz, contract, "ST7")
    assert "0.875 × 12 = 10.5 小时" in STP.action(fz, contract, "ST11")
    assert STP.action(fz, contract, "ST9").startswith("整批作废") and "gpu_trial_redo" in STP.action(fz, contract, "ST9")
    assert STP.action(fz, contract, "ST13").startswith("IMPLEMENTATION_FAIL;本次 Pilot 全部作废 (E1-V1")
    assert STP.action(fz, contract, "ST19").startswith("停;不运行第 7a 步(L 的配置选择)、第 8 步(主实验)")
    assert STP.action(fz, contract, "ST20").startswith("不开始(或不继续)正式运行;BLOCKED;报告 Owner;不得在同一台机器上重做试跑")
    assert STP.action(fz, contract, "ST21").startswith("停止;不运行段 5、段 6;写选择冻结记录")
    assert STP.action(fz, contract, "ST22").startswith("停止;写选择冻结记录") and "TEST 不生成、不评测" in STP.action(
        fz, contract, "ST22")
    assert STP.action(fz, contract, "ST1") == "停;不训练;IMPLEMENTATION_FAIL。"                   # E1-V1 restates the action
    assert STP.action(fz, contract, "ST12").startswith("停止;BLOCKED。")
    assert STP.action(fz, contract, "ST4").startswith("Style-only 泄漏")              # Pilot row
    assert STP.action(fz, contract, "ST8") == "BLOCKED"


def test_st3_st7_st18_st19_st14(fz, contract):
    with pytest.raises(STP.Stop) as e:
        STP.st3(fz, contract, 0.85, 0.9)
    assert (e.value.stop, e.value.status, e.value.reason) == ("ST3", "PIPELINE_NOT_QUALIFIED", "OPTIMIZATION_FAIL")
    with pytest.raises(STP.Stop) as e:
        STP.st3(fz, contract, 0.95, 0.69)
    assert e.value.reason == "OPTIMIZATION_OR_CAPACITY_UNRESOLVED"
    STP.st3(fz, contract, 0.90, 0.70)
    STP.st7(fz, contract, 12 * 3600.0)
    with pytest.raises(STP.Stop, match="ST7"):
        STP.st7(fz, contract, 12 * 3600.0 - 10, 11)
    with pytest.raises(STP.Stop) as e:
        STP.st18(fz, contract, 2 * 6.88e9 - 1)
    assert (e.value.stop, e.value.status) == ("ST18", "BLOCKED")
    STP.st18(fz, contract, 2 * 6.88e9)
    with pytest.raises(STP.Stop) as e:
        STP.st19(fz, contract, {"gate0_status": "PIPELINE_NOT_QUALIFIED", "reasons": ["IMPLEMENTATION_FAIL"]})
    assert (e.value.stop, e.value.status, e.value.reason) == ("ST19", "PIPELINE_NOT_QUALIFIED", "IMPLEMENTATION_FAIL")
    STP.st19(fz, contract, {"gate0_status": "PASS"})
    with pytest.raises(STP.Stop) as e:                     # test 7: a D1 condition fails -> ST14
        STP.st14(fz, contract, {"st14": True, "reasons": ["G-D3 P+ D1-diff seed-average >= 1"]})
    assert (e.value.stop, e.value.status) == ("ST14", "PIPELINE_NOT_QUALIFIED")
    STP.st14(fz, contract, {"st14": False})


def test_st10_counts_and_agreement(fz, contract):
    from metrix_e1v1b import leakage as LK
    limits = LK.rules(fz.split_manifest)["limits"]
    ex = {"L3a": 0, "L3b": 0, "L4": 0, "L5": 0, "L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}
    STP.st10(fz, contract, ex, {"L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 0}}, limits)
    with pytest.raises(STP.Stop, match="differ on \\['L8'\\]"):
        STP.st10(fz, contract, ex, {"L6": {"D1": 0, "D2": 0}, "L8": {"D1": 0, "D2": 1}}, limits)
    with pytest.raises(STP.Stop, match="over limit \\['L6'\\]"):
        STP.st10(fz, contract, dict(ex, L6={"D1": 1, "D2": 0}), {"L6": {"D1": 1, "D2": 0}, "L8": ex["L8"]}, limits)
    with pytest.raises(STP.Stop):
        STP.st10(fz, contract, ex, None, limits)


def test_st8_device_check(fz, contract):
    with pytest.raises(STP.Stop, match="ST8"):
        CP.check_device(fz, contract, M.FORMAL_MODE, info={"name": "NVIDIA A100-SXM4-40GB", "total_memory": 40 * 2 ** 30})
    assert CP.check_device(fz, contract, M.smoke_mode(2)) == M.SMOKE_DEVICE_NOTE
    with pytest.raises(STP.Stop, match="ST9"):
        STP.st9(fz, contract, "NVIDIA A100-SXM4-80GB", "NVIDIA A100 80GB PCIe")


def test_st17_has_no_status(fz, contract):
    with pytest.raises(STP.Stop) as e:
        STP.st17(fz, contract, {"result": "FAIL", "problems": [1]})
    assert (e.value.stop, e.value.status) == ("ST17", None)


def test_st20_st21_st22(fz, contract):
    """v1b 13: ST20 (GPU trial problems: BLOCKED), ST21 (F not comparable at 0.80 after segment 4), ST22 (A and L both
    not comparable at 0.80; L EXCLUDED included): NOT_REACHED. Each reads only the iso status (from a_q)."""
    STP.st20(fz, contract, [])
    with pytest.raises(STP.Stop) as e:
        STP.st20(fz, contract, ["F: max_memory_reserved 0.85 of total"])
    assert (e.value.stop, e.value.status) == ("ST20", "BLOCKED")
    STP.st21(fz, contract, "COMPARABLE")
    with pytest.raises(STP.Stop) as e:
        STP.st21(fz, contract, "NOT_REACHED")
    assert (e.value.stop, e.value.status) == ("ST21", "NOT_REACHED")
    STP.st22(fz, contract, "COMPARABLE", "NOT_REACHED")
    STP.st22(fz, contract, "NOT_REACHED", "COMPARABLE")
    with pytest.raises(STP.Stop) as e:
        STP.st22(fz, contract, "NOT_REACHED", "NOT_REACHED")
    assert (e.value.stop, e.value.status) == ("ST22", "NOT_REACHED")
