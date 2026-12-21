"""SANDBOX：不是证据

The one entry of the three modes of SKEL-1 (metrix/skeleton/OWNER_MESSAGE.md part A4) and the one evaluation code
they share.

  open_mode("base", base)                                  N as it is (no module may be attached);
  open_mode("module", base, module_file=PATH)              N with the module of the file hung on. The file is
                                                           read once and its "kind" field decides the form
                                                           (LOADERS; SKEL-2, OWNER_MESSAGE_2.md A4): a LoRA file
                                                           ("skel_lora_module": skel_module.load_module) or a
                                                           full-parameter difference ("delta_bits": skel_delta
                                                           .load_delta); both are refused unless N's state_sha256
                                                           is the file's; any other kind is refused. Or module=
                                                           <LoraModule | DeltaModule> for one made in this process;
  open_mode("rag", base, train_f=ROWS, rag=contract.rag)   N as it is, plus E2B's retrieval (metrix_e2b.rag): the
                                                           library is the train_F rows, and every DEV-QA question
                                                           is replaced by rag.Library.content (the 4 retrieved
                                                           sentences, a blank line, the question) -- rag.py's own
                                                           rag_questions; no parameter changes.
open_mode returns a Session (a context manager): session.model is the model object every evaluation function is
given (N itself in all three modes: the LoRA module acts through its hooks, the difference module by writing N's
parameter tensors in place for as long as it is hung on, RAG through the questions);
session.eval_rows(rows) the data rows the evaluation reads (rag: dev_qa.jsonl replaced; else unchanged);
session.close() takes the module off (mode module) so that N is left as it was.

The evaluation (measure; the same code for the three modes): E2B's full DEV evaluation (evaluate.evaluate_model,
pipeline.EVAL_PARTS: DEV-QA, D1, D2; the summary against N's DEV units), D2' (SB4's method 4 plain,
run_sb4.part_d2prime), GSM8K 200 and IFEval 150 (run_sb4.part_generation) -- run_sb6.measure's four rulers, with the
session's model and rows. What "rag" changes: only the DEV-QA questions get the retrieved sentences (E2B protocol 8:
RAG is defined on the fact questions); D1 (plain text), D2, D2', GSM8K and IFEval inputs are not changed, so in
mode rag they are N's own inputs (E2B records RAG's D1 / D2 damage as 0 by definition; here they are computed by
the same code as for the other modes). part_evaluation with parts=("qa",) is the QA-only evaluation (the MODES
unit of run_skel.py: Acq1, Acq2 and the unread accuracy of base and rag against E2B's N and RAG DEV records).
"""
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_SANDBOX = _HERE.parent / "sandbox"
for _p in (_HERE, _SANDBOX / "sb6"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import sb6_data as SDD                       # noqa: E402  (puts sb4, sb3 and metrix/e2b/src on sys.path)
import run_sb4 as R4                         # noqa: E402
import skel_delta as DL                      # noqa: E402
import skel_module as SM                     # noqa: E402
from metrix_e2b import evaluate as E         # noqa: E402
from metrix_e2b import pipeline as P         # noqa: E402
from metrix_e2b import rag as RG             # noqa: E402
from metrix_e2b.errors import ImplementationFail  # noqa: E402

SD = SDD.SD
BASE, MODULE, RAG = "base", "module", "rag"
MODES = (BASE, MODULE, RAG)
QA_FILE = "dev_qa.jsonl"
QA_ONLY = ("qa",)
# mode=module: the loader of a module file by the file's "kind" field (load(path, base, payload) -> (module, record))
LOADERS = {SM.FILE_KIND: SM.load_module, DL.FILE_KIND: DL.load_delta}


def load_module_file(path, base):
    """(module, record, kind) of a module file of either form for `base`: the file is read once, its kind picks the
    loader (LOADERS); a file of another kind is refused (ModuleRefused), and so is one whose N is not `base`."""
    payload = SM.read_payload(path)
    kind = payload.get("kind")
    if kind not in LOADERS:
        raise SM.ModuleRefused("%s has kind %r: not one of the module kinds %s" % (path, kind, ", ".join(LOADERS)))
    module, rec = LOADERS[kind](path, base, payload)
    return module, rec, kind


class Session:
    """One mode of the base model, open (module docstring). Use as a context manager or call close()."""

    def __init__(self, mode, base, module=None, module_record=None, library=None):
        self.mode, self.model, self.module, self.module_record, self.library = mode, base, module, module_record, \
            library
        self.closed = False

    def eval_rows(self, rows):
        """(the data rows the evaluation reads, the retrieval record or None)."""
        if self.mode != RAG:
            return rows, None
        qs, retrieval = RG.rag_questions(self.library, rows[QA_FILE])
        return dict(rows, **{QA_FILE: qs}), retrieval

    def record(self):
        out = {"mode": self.mode}
        if self.mode == MODULE:
            out["module"] = {k: (self.module_record or {}).get(k) for k in (
                "path", "sha256", "bytes", "base_state_sha256", "module_state_sha256")}
            out["module"]["parameters"] = self.module.n_parameters()
            if isinstance(self.module, DL.DeltaModule):         # the LoRA record stays as SKEL-1 wrote it
                out["module"]["kind"] = DL.FILE_KIND
                out["module"]["trained_state_sha256"] = (self.module_record or {}).get("trained_state_sha256")
        if self.mode == RAG:
            out["rag"] = {"top_k": self.library.k, "words": self.library.pattern,
                          "library_rows": len(self.library.rows)}
        return out

    def close(self):
        if self.closed:
            return
        if self.mode == MODULE and self.module.attached:
            self.module.detach()
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


def open_mode(mode, base, module_file=None, module=None, train_f=None, rag=None):
    """Open `base` in `mode` (module docstring). The base model must come without a module attached."""
    if mode not in MODES:
        raise ImplementationFail("mode %r is not one of %r" % (mode, MODES))
    if SM.attached_module(base) is not None:
        raise ImplementationFail("the base model already has a module attached (close that session first)")
    if mode != MODULE and (module_file is not None or module is not None):
        raise ImplementationFail("mode %s takes no module" % mode)
    if mode != RAG and (train_f is not None or rag is not None):
        raise ImplementationFail("mode %s takes no retrieval library" % mode)
    if mode == BASE:
        return Session(BASE, base)
    if mode == MODULE:
        if (module_file is None) == (module is None):
            raise ImplementationFail("mode module takes exactly one of module_file and module")
        rec = None
        if module_file is not None:
            module, rec, _ = load_module_file(module_file, base)    # refused unless the base is the file's N
        module.attach(base)
        return Session(MODULE, base, module=module, module_record=rec)
    if train_f is None or rag is None:
        raise ImplementationFail("mode rag needs the train_F rows and the frozen retrieval rule")
    return Session(RAG, base, library=RG.Library(train_f, rag))


def part_evaluation(ctx, session, out, op, parts=P.EVAL_PARTS, kind="evaluation"):
    """E2B's DEV evaluation of the session's model (run_sb6.part_evaluation with the session's rows): the summary
    relative to N's units (ctx.n_units), the per-unit rows, the retrieval of mode rag."""
    rows, retrieval = session.eval_rows(ctx.rows)
    with op(kind, "%s: DEV evaluation %s (mode %s)" % (out["name"], "/".join(parts), session.mode)) as t:
        ev = E.evaluate_model(session.model, ctx.tok, rows, ctx.templates, ctx.ev, ctx.mode, ctx.device, parts=parts)
    if retrieval is not None:
        keep = {(q["fact_id"], q["template_id"]) for q in ev["qa"]}
        ev["retrieval"] = [r for r in retrieval if (r["fact_id"], r["template_id"]) in keep]
    full = tuple(parts) == tuple(P.EVAL_PARTS)
    summ, _ = P.eval_summary(ctx.contract, ctx.facts, ctx.eval_batches, ev, n=ctx.n_units if full else None)
    out["evaluation"] = {"step": out.get("stop_step"), "mode": session.mode, "parts": list(parts), "summary": summ,
                         "units": P.unit_rows(ev), "seconds": t["seconds"]}
    out["parts_done"].append("evaluation")
    ctx.log_part(out, "DEV evaluation %s (mode %s)" % ("/".join(parts), session.mode), t, "Acq1 %s, Acq2 %s%s" % (
        summ["acq1"], summ["acq2"], "" if "damage" not in summ else ", D1-diff %.4f" %
        summ["damage"]["D1-diff"]["dnll"]))
    return ev


def measure(ctx, session, out, op):
    """The four rulers of a session (module docstring), in run_sb6.measure's order. A time limit in the middle
    leaves the finished parts in `out`."""
    session.model.eval()
    out["mode"] = session.record()
    part_evaluation(ctx, session, out, op)
    R4.part_d2prime(ctx, session.model, out, op)
    R4.part_generation(ctx, session.model, out, op, "gsm8k")
    R4.part_generation(ctx, session.model, out, op, "ifeval")
