"""Data streams of METRIX E2 (protocol 5.3; DATA_MANIFEST.json seeds.purposes).

A stream over n rows with m rows per step: the permutations P_k = rng_rule(TRAIN_SEED, purpose with <k> = k).shuffle(
list(range(n))), k = 1, 2, ..., joined; step s (from 1 within the stage) takes the stream positions (s - 1) m .. s m - 1.
When m divides n this is v1b's "one permutation per pass, batches are consecutive slices" (B3); when it does not (F-rep1's
batch-2 part, m = 7) one step may span two permutations and a row may appear twice in one step (two sequences).

The parts of a stage (contract_e2.Stage.parts, ARM_SPACE.json stages per_step) in batch order: the batch-2 / main part
first, the replay part after; together the 8 sequences of the step. Stream keys and rows:
  stage1  batch 1, 'e2:stage1:order:<k>'   (F stage 1 and A-seq stage 1)
  stage2  batch 2, 'e2:stage2:order:<k>'   (every stage 2 and Z)
  replay  batch 1, 'e2:replay:batch1:<k>'  (F-rep4, F-rep1)
  stage3  batch 1, 'e2:stage3:order:<k>'   (F-cons stage 3)
The same seed uses the same purposes in every arm, so the arms' stage-2 batch-2 parts are one stream (taken m at a time).

New module (SUBMISSION_NOTE.md).
"""
import collections

from . import frozen as FZ

STREAM_BATCH = {"stage1": "batch1", "stage2": "batch2", "replay": "batch1", "stage3": "batch1"}


class Stream:
    """The joined permutations of one (seed, purpose template, n)."""

    def __init__(self, seed, purpose_template, n_rows):
        if "<k>" not in purpose_template or n_rows < 1:
            raise ValueError("stream purpose %r with n %r" % (purpose_template, n_rows))
        self.seed, self.purpose, self.n = seed, purpose_template, n_rows
        self._perms = {}

    def permutation(self, k):
        if k not in self._perms:
            order = list(range(self.n))
            FZ.rng_rule(self.seed, self.purpose.replace("<k>", str(k))).shuffle(order)
            self._perms[k] = order
        return self._perms[k]

    def take(self, start, count):
        """The rows at stream positions start .. start + count - 1."""
        return [self.permutation(p // self.n + 1)[p % self.n] for p in range(start, start + count)]

    def step(self, s, m):
        """The m rows of step s (s from 1)."""
        if s < 1:
            raise ValueError("steps are numbered from 1")
        return self.take((s - 1) * m, m)


class StageStreams:
    """The streams of one stage of one seed: parts ((stream key, m), ...) over the stream purposes of the contract."""

    def __init__(self, seed, parts, purposes, n_rows):
        self.parts = tuple(parts)
        self.streams = {key: Stream(seed, purposes[key], n_rows) for key, _ in self.parts}

    def step(self, s):
        """[(batch name, row number in the batch), ...] of step s, in part order (batch-2 / main part first)."""
        out = []
        for key, m in self.parts:
            out += [(STREAM_BATCH[key], i) for i in self.streams[key].step(s, m)]
        return out

    def draws(self, key, steps):
        """{row: number of times stream `key` drew the row in steps 1..steps} (F-rep1 / F-rep4: protocol 5.3)."""
        m = dict(self.parts)[key]
        c = collections.Counter(self.streams[key].take(0, steps * m))
        return {i: c.get(i, 0) for i in range(self.streams[key].n)}


def stage_streams(contract, stage, seed):
    """StageStreams of a contract_e2.Stage for `seed` (formal: n = the 120 rows of a batch)."""
    return StageStreams(seed, stage.parts, contract.streams.purposes, contract.streams.rows)
