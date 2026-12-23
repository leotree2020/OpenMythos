"""SANDBOX：不是证据

SKEL-1b (metrix/skeleton/OWNER_MESSAGE_1B.md item 3): the table of three rows side by side that the summary of
SKEL-1b's merged result gets in addition: DIRECT (SB16, all parameters), the module of SKEL-1 (learning rate 10 x
F's) and the module of SKEL-1b (3 x F's); columns Acq1, Acq2, the four rulers (the two-seed means of
skel_analysis.analyze: the same numbers as the verdict table's) and the training steps of each seed.

skel_analysis.py is not changed for SKEL-1b (the rules and the thresholds are SKEL-1's), so the table is not
written by its --merge: this script reads the two merged results (read only), checks that they are one comparison
(the same SB16 result, N, rulers, plan stages and module shape; learning-rate multiples 10 and 3; SKEL-1b's
configuration file module_config_1b.json) and appends the table as one more section at the end of SKEL-1b's merged
summary (metrix/skeleton/results/1b/merged/skel_summary.md), once: a summary that already has the section is
refused. The first line of the summary (the label and the verdict word) and everything --merge wrote stay as they
are; nothing of SKEL-1's results is written. The verdict is not recomputed here in any other way than
skel_analysis.analyze does.

  python metrix/skeleton/skel_1b_table.py             appends to results/1b/merged/skel_summary.md, prints the table
  python metrix/skeleton/skel_1b_table.py --smoke     the same on smoke/merged and smoke/1b/merged (CPU smoke)
  python metrix/skeleton/skel_1b_table.py --print     prints only
"""
import hashlib
import json
import sys
from fractions import Fraction
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import skel_analysis as AN                  # noqa: E402

SD = AN.SD
REPO = AN.REPO
SEEDS = AN.SEEDS
HEADING = "## 三行并排：DIRECT、SKEL-1 的模块（lr 10×）、SKEL-1b 的模块（lr 3×）"
CONFIG_1B = "metrix/skeleton/module_config_1b.json"
MULTIPLES = {"SKEL-1": 10, "SKEL-1b": 3}
SAME_KEYS = ("rulers", "train_data", "frozen_e2b", "model", "mode")
SAME_CONFIG = ("rank", "alpha_per_rank", "alpha", "scaling", "targets", "dropout", "matrices", "parameters")
RULERS = tuple((k, label) for k, _, label in AN.DAMAGE)


class TableRefused(Exception):
    """The two results are not SKEL-1 and SKEL-1b of one comparison, or the summary already has the table."""


def paths(smoke=False):
    """(SKEL-1's merged result, SKEL-1b's merged result, SKEL-1b's merged summary)."""
    root = _HERE / ("smoke" if smoke else "results")
    return (root / AN.MERGED_DIR / AN.RESULT_JSON, root / "1b" / AN.MERGED_DIR / AN.RESULT_JSON,
            root / "1b" / AN.MERGED_DIR / AN.SUMMARY_MD)


def read(path):
    raw = Path(path).read_bytes()
    res = json.loads(raw.decode("utf-8"))
    res.pop("analysis", None)
    return res, hashlib.sha256(raw).hexdigest()


def check_pair(skel1, skel1b):
    """Refuses unless the two results are SKEL-1's (10 x) and SKEL-1b's (3 x) of the same comparison."""
    for name, r in (("SKEL-1", skel1), ("SKEL-1b", skel1b)):
        cfg = r.get("module_config") or {}
        if r.get("label") != SD.SANDBOX_LABEL or cfg.get("learning_rate_multiple_of_F") != MULTIPLES[name]:
            raise TableRefused("the %s result is not a run_skel.py result with the learning rate %d x F's" % (
                name, MULTIPLES[name]))
    if skel1b["module_config"].get("file") != CONFIG_1B:
        raise TableRefused("the SKEL-1b result was not run with %s" % CONFIG_1B)
    if bool(skel1.get("smoke")) != bool(skel1b.get("smoke")):
        raise TableRefused("a smoke output and an A100 result are not put side by side")
    if (skel1.get("sb16") or {}).get("sha256") != (skel1b.get("sb16") or {}).get("sha256"):
        raise TableRefused("the two results read different SB16 results")
    plain = AN.AN6._plain
    if plain((skel1.get("n_reference") or {}).get("sha256")) != plain((skel1b.get("n_reference") or {}).get(
            "sha256")) or (skel1.get("n") or {}).get("state_sha256") != (skel1b.get("n") or {}).get("state_sha256"):
        raise TableRefused("the two results have different N")
    for k in SAME_KEYS:
        if k == "model" and skel1.get("smoke"):     # a smoke's record holds its session's input path; N is checked
            continue                                # above by its state_sha256
        if plain(skel1.get(k)) != plain(skel1b.get(k)):
            raise TableRefused("the two results differ in %s" % k)
    if plain(skel1["plan"].get("stages")) != plain(skel1b["plan"].get("stages")) or \
            plain(skel1["plan"].get("checks")) != plain(skel1b["plan"].get("checks")):
        raise TableRefused("the two results differ in the stages or the check rule")
    for k in SAME_CONFIG:
        if skel1["module_config"].get(k) != skel1b["module_config"].get(k):
            raise TableRefused("the two module configurations differ in %s (only the learning rate may)" % k)
    return True


def _acq(v):
    return "缺失" if v is None else "%.4f" % float(Fraction(v))


def _dmg(v):
    return "缺失" if v is None else "%+.4f" % float(Fraction(v) if isinstance(v, str) else v)


def _steps(tr):
    """'101：178（87 + 91）；202：270（96 + 174）' of an analysis' training[procedure]."""
    out = []
    for s in SEEDS:
        t = tr.get(str(s))
        if not t or not t.get("stage_steps"):
            out.append("%d：缺失" % s)
            continue
        note = "" if t.get("status") == AN.DONE and t.get("trained_to_end", True) else "，未做完（%s）" % t.get("status")
        out.append("%d：%s（%s）%s" % (s, t["steps"], " + ".join(str(x) for x in t["stage_steps"]), note))
    return "；".join(out)


def rows(skel1, skel1b, rec16):
    """[(label, means, steps text, verdict word or None)]: DIRECT, SKEL-1's module, SKEL-1b's module."""
    a1, a1b = AN.analyze(skel1, rec16), AN.analyze(skel1b, rec16)
    plain = AN.AN6._plain
    if plain(a1["means"]["DIRECT"]) != plain(a1b["means"]["DIRECT"]):
        raise TableRefused("DIRECT's means differ between the two results")
    return [("DIRECT（全参数；SB16）", a1b["means"]["DIRECT"], _steps(a1b["training"]["DIRECT"]), None),
            ("SKEL-1 的模块（lr 10×）", a1["means"]["MODULE"], _steps(a1["training"]["MODULE"]),
             a1["verdict"]["word"]),
            ("SKEL-1b 的模块（lr 3×）", a1b["means"]["MODULE"], _steps(a1b["training"]["MODULE"]),
             a1b["verdict"]["word"])]


def section(skel1, skel1b, rec16, shown1, sha1):
    """The lines of the section (HEADING first)."""
    check_pair(skel1, skel1b)
    c1, c1b = skel1["module_config"], skel1b["module_config"]
    L = [HEADING, "",
         "SKEL-1b（OWNER_MESSAGE_1B.md 第 3 项）另加的表，由 skel_1b_table.py 追加在 `skel_analysis.py --merge` 写出的摘要"
         "之后；判定规则与阈值没有改动。Acq 与四把尺子是两个种子的平均（与上面判定表的「平均」相同；损伤相对 SB4 的 N，"
         "正数为变差）；步数为各种子的训练步数（阶段 1 + 阶段 2）。", "",
         "- SKEL-1 的结果：`%s`（sha256 `%s…`；学习率 %s = %s × F；配置文件 sha256 `%s…`）" % (
             shown1, sha1[:16], c1.get("learning_rate"), c1.get("learning_rate_multiple_of_F"),
             (c1.get("file_sha256") or "")[:16]),
         "- SKEL-1b 的配置：`%s`（sha256 `%s…`；学习率 %s = %s × F；**未验证的尝试值**）" % (
             c1b.get("file"), (c1b.get("file_sha256") or "")[:16], c1b.get("learning_rate"),
             c1b.get("learning_rate_multiple_of_F")), "",
         "| 做法 | Acq1 | Acq2 | %s | 步数（种子：合计（阶段 1 + 阶段 2）） | 判定 |" % " | ".join(lab for _, lab in RULERS),
         "|---|---|---|" + "---|" * len(RULERS) + "---|---|"]
    for label, mm, steps, word in rows(skel1, skel1b, rec16):
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            label, _acq(mm["acq1"]), _acq(mm["acq2"]), " | ".join(_dmg(mm[k]) for k, _ in RULERS), steps,
            word or "—（对照）"))
    return L


def main(argv=None):
    SD.install_test_guard()
    argv = sys.argv[1:] if argv is None else argv
    print(SD.SANDBOX_LABEL)
    if set(argv) - {"--smoke", "--print"}:
        print("usage: skel_1b_table.py [--smoke] [--print]")
        return 1
    p1, p1b, summary = paths("--smoke" in argv)
    try:
        for p in (p1, p1b, summary):
            if not p.exists():
                raise TableRefused("%s does not exist" % p)
        (skel1, sha1), (skel1b, _) = read(p1), read(p1b)
        text = summary.read_text(encoding="utf-8")
        if HEADING in text:
            raise TableRefused("%s already has the table" % summary)
        rec16 = AN.read_sb16_recorded(skel1b)
        L = section(skel1, skel1b, rec16, str(p1.relative_to(REPO)), sha1)
    except TableRefused as e:
        print("REFUSED: %s" % e)
        return 1
    print("\n".join(L))
    if "--print" not in argv:
        AN.write_atomic(summary, text + "\n" + "\n".join(L) + "\n")
        print("appended to %s" % summary.relative_to(REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main())
