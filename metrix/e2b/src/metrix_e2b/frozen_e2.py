"""The frozen E2B protocol (E2B protocol 11.2, ST12 range (2); PROTOCOL_FROZEN of metrix/e2b/).

E2B: copied from metrix/e2/src/metrix_e2/frozen_e2.py (commit 45a0c52); changed only the paths and the version
(E2_REL = metrix/e2b, the protocol file METRIX_E2B_PROTOCOL.md, VERSION e2b) and the file names in the messages; the
structure of PROTOCOL_FROZEN and every check are E2's. E2's text follows ("E2" there reads E2B for the frozen files).

New module of E2 (the v1b view stays in frozen.py, a verbatim copy of metrix/e1-v1b/src/metrix_e1v1b/frozen.py at
b76a77d). load() reads metrix/e2b/PROTOCOL_FROZEN and checks, with git cat-file:
  - the five E2 files (protocol and four JSON) at the E2 freeze commit: their sha256 against PROTOCOL_FROZEN and the
    working-tree copies byte for byte;
  - the v1b part of ST12 (2): frozen.load() of the v1b view (the v1b protocol and its four JSON at the v1b freeze
    commit, the v1 protocol at the v1 freeze commit, each against the v1b PROTOCOL_FROZEN and the working tree); the E2
    PROTOCOL_FROZEN must name the same two commits and the same six sha256, and the E2 DATA_MANIFEST.json
    reused_frozen_files must state them too;
  - every hash row of the E2 PROTOCOL_FROZEN data section against the manifest field its 出处 column names (E2
    manifests at the E2 freeze commit, v1b manifests at the v1b freeze commit).
All E2 numbers are then read from the E2 manifests at the freeze commit (contract_e2.py); v1b values that E2 keeps
("沿用 v1b") from the v1b view (contract.py).
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import frozen as FZ
from .errors import ST12Error

E2_REL = "metrix/e2b"
PROTOCOL_REL = E2_REL + "/METRIX_E2B_PROTOCOL.md"
JSON_NAMES = ("ARM_SPACE.json", "DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json")
JSON_RELS = {name: "%s/%s" % (E2_REL, name) for name in JSON_NAMES}
FROZEN_FILES = (PROTOCOL_REL,) + tuple(JSON_RELS[n] for n in JSON_NAMES)
PROTOCOL_FROZEN_REL = E2_REL + "/PROTOCOL_FROZEN"
VERSION = "e2b"
FILES_SECTION_PREFIX = "## 冻结提交下的协议文件与 JSON"
DATA_SECTION = "## 全部数据与输入文件的哈希"
# The non-TEST files of protocol 2.4 with a reference hash (DATA_MANIFEST.json files; ST12) and the TEST files.
GENERATED_FILES = ("facts.jsonl", "train_F.jsonl", "dev_qa.jsonl", "candidates.json", "anchor_text.jsonl",
                   "general_dev.jsonl", "d2_dev.jsonl")
TEST_FILES = ("test_qa.jsonl", "general_test.jsonl", "d2_test.jsonl")


@dataclass(frozen=True)
class E2Record:
    """What metrix/e2b/PROTOCOL_FROZEN states."""
    version: str
    commit: str                 # full hash of the E2 freeze commit
    file_sha256: dict           # the five E2 files -> sha256 at the E2 freeze commit
    v1b_commit: str
    v1b_file_sha256: dict       # the five v1b files -> sha256 at the v1b freeze commit
    v1_commit: str
    v1_protocol_sha256: str
    data_rows: tuple            # (label, sha256, type, "<manifest>: <field>") per data-section row, file order
    source_sha256: str          # sha256 of the parsed PROTOCOL_FROZEN bytes


def _one(matches, what):
    if len(matches) != 1:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN: expected exactly one %s, found %d" % (what, len(matches)))
    return matches[0]


def _section(lines, start):
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def _code_blocks(lines):
    """The lines of each ``` block of `lines`, in order."""
    blocks, cur = [], None
    for ln in lines:
        if ln.strip() == "```":
            if cur is None:
                cur = []
            else:
                blocks.append(cur)
                cur = None
        elif cur is not None:
            cur.append(ln)
    if cur is not None:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN: an unclosed ``` block")
    return blocks


def _hash_lines(block, what):
    out = {}
    for ln in block:
        m = re.fullmatch(r"([0-9a-f]{64})  (metrix/[A-Za-z0-9_./-]+)", ln)
        if m is None or m.group(2) in out:
            raise ST12Error("metrix/e2b/PROTOCOL_FROZEN %s: line %r is not a single sha256sum line" % (what, ln))
        out[m.group(2)] = m.group(1)
    return out


def parse_protocol_frozen(data):
    """Parse metrix/e2b/PROTOCOL_FROZEN (bytes); ST12Error when its structure is not the generated one
    (reports/freeze/make_protocol_frozen.py)."""
    text = data.decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    version = _one([m.group(1) for m in (re.fullmatch(r"当前有效版本[：:]\s*(e[0-9a-z.]+)\s*", ln) for ln in lines) if m],
                   "line '当前有效版本:<version>'")
    commit = _one([m.group(1) for m in (re.fullmatch(r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|", ln)
                                        for ln in lines) if m], "freeze-commit row")
    fsec = _section(lines, _one([i for i, ln in enumerate(lines) if ln.startswith(FILES_SECTION_PREFIX)],
                                "section '%s…'" % FILES_SECTION_PREFIX))
    blocks = _code_blocks(fsec)
    if len(blocks) != 3:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN: the files section has %d hash blocks, expected 3" % len(blocks))
    e2 = _hash_lines(blocks[0], "E2 files")
    v1b = _hash_lines(blocks[1], "v1b files")
    v1 = _hash_lines(blocks[2], "v1 protocol")
    if sorted(e2) != sorted(FROZEN_FILES):
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN lists %s, expected %s" % (sorted(e2), sorted(FROZEN_FILES)))
    if sorted(v1b) != sorted(FZ.FROZEN_FILES) or list(v1) != [FZ.V1_PROTOCOL_REL]:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN: the v1b / v1 blocks list %s / %s" % (sorted(v1b), list(v1)))
    joined = "\n".join(fsec)
    v1b_commit = _one(re.findall(r"v1b 冻结提交 `([0-9a-f]{40})`", joined), "v1b freeze commit")
    v1_commit = _one(re.findall(r"v1 冻结提交 `([0-9a-f]{40})`", joined), "v1 freeze commit")
    dsec = _section(lines, _one([i for i, ln in enumerate(lines) if ln == DATA_SECTION], "section '%s'" % DATA_SECTION))
    rows = []
    for ln in dsec:
        m = re.fullmatch(r"\| (.+?) \| `([0-9a-f]{64})` \| (.+?) \| `([^`]+)` \|", ln)
        if m:
            rows.append(m.groups())
        elif re.search(r"\| `[0-9a-f]{64}` \|", ln):
            raise ST12Error("metrix/e2b/PROTOCOL_FROZEN: a data row is not in the four-column form: %r" % ln)
    return E2Record(version=version, commit=commit, file_sha256=e2, v1b_commit=v1b_commit, v1b_file_sha256=v1b,
                    v1_commit=v1_commit, v1_protocol_sha256=v1[FZ.V1_PROTOCOL_REL], data_rows=tuple(rows),
                    source_sha256=FZ.sha256_hex(data))


def _field(manifest, ref):
    """manifest[ref] for a 出处 reference such as 'files["d2_dev.jsonl"].reference_canonical_sha256' or
    'model.tokenizer.files_sha256.vocab.json' (the last component may contain dots)."""
    m = re.fullmatch(r'files\["([^"]+)"\]\.(.+)', ref)
    if m:
        path = ["files", m.group(1)] + m.group(2).split(".")
        return _walk(manifest, path, ref)
    parts = ref.split(".")
    for cut in range(len(parts), 0, -1):         # longest key prefix first: keys like "vocab.json"
        head, tail = parts[:cut - 1], ".".join(parts[cut - 1:])
        try:
            node = _walk(manifest, head, ref)
        except ST12Error:
            continue
        if isinstance(node, dict) and tail in node:
            return node[tail]
    raise ST12Error("PROTOCOL_FROZEN data row: field %r not found" % ref)


def _walk(node, path, ref):
    for k in path:
        if isinstance(node, list) and k.isdigit() and int(k) < len(node):
            node = node[int(k)]
        elif isinstance(node, dict) and k in node:
            node = node[k]
        else:
            raise ST12Error("PROTOCOL_FROZEN data row: field %r not found" % ref)
    return node


@dataclass
class E2Frozen:
    """The frozen E2 protocol after the ST12 checks of load()."""
    repo_root: Path
    record: E2Record
    blobs: dict                 # E2 repository path -> bytes at the E2 freeze commit
    protocol_text: str
    arm_space: dict
    data_manifest: dict
    split_manifest: dict
    damage_manifest: dict
    v1b: object                 # frozen.Frozen: the v1b view (v1b manifests, templates, input hashes)

    @property
    def seeds(self):
        return self.data_manifest["seeds"]

    @property
    def branch(self):
        return self.data_manifest["origin"]["authoring_branch"]

    @property
    def repository(self):
        return self.data_manifest["origin"]["repository"]

    def reference(self, name):
        """The reference canonical sha256 of a generated non-TEST file (protocol 2.4; DATA_MANIFEST.json files)."""
        if name not in GENERATED_FILES:
            raise KeyError(name)
        return self.data_manifest["files"][name]["reference_canonical_sha256"]

    def check_generated(self, name, got):
        """ST12 (1): the canonical sha256 of a generated non-TEST file against its reference hash."""
        if got != self.reference(name):
            raise ST12Error("%s: canonical sha256 %s, reference hash %s" % (name, got, self.reference(name)))
        return got

    def check_file(self, path, key):
        """ST12 (1) for an input file: the v1b frozen value (the inputs are v1b's, protocol 0)."""
        return self.v1b.check_file(path, key)

    def check_data_dir(self, data_dir):
        """ST12 (1) for a data directory written by step 1: each generated non-TEST file against its reference."""
        d = Path(data_dir)
        out = {}
        try:
            for name in GENERATED_FILES:
                out["file:%s" % name] = self.check_generated(name, FZ.canonical_file_sha256(d / name))
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise ST12Error("cannot read the generated data in %s: %r" % (data_dir, e)) from e
        return out


def load(repo_root=None):
    """Read metrix/e2b/PROTOCOL_FROZEN and run the ST12 (2) checks of E2 protocol 11.2 (the docstring of this module).
    Returns E2Frozen; raises ST12Error on any difference."""
    root = Path(repo_root) if repo_root is not None else FZ.default_repo_root()
    v1b = FZ.load(root)
    try:
        pf = (root / PROTOCOL_FROZEN_REL).read_bytes()
    except OSError as e:
        raise ST12Error("cannot read %s: %r" % (PROTOCOL_FROZEN_REL, e)) from e
    rec = parse_protocol_frozen(pf)
    if rec.version != VERSION:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN 当前有效版本 is %r, this implementation is for %s" % (rec.version, VERSION))
    if (rec.v1b_commit, rec.v1b_file_sha256, rec.v1_commit, rec.v1_protocol_sha256) != (
            v1b.record.commit, v1b.record.file_sha256, v1b.record.v1_commit, v1b.record.v1_protocol_sha256):
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN names v1b / v1 commits or sha256 other than metrix/e1-v1b/PROTOCOL_FROZEN")
    FZ._commit_exists(root, rec.commit, "E2 freeze commit")
    blobs = {}
    for rel in FROZEN_FILES:
        b = FZ.git_blob(root, rec.commit, rel)
        if FZ.sha256_hex(b) != rec.file_sha256[rel]:
            raise ST12Error("%s at the E2 freeze commit %s has sha256 %s, PROTOCOL_FROZEN %s" % (
                rel, rec.commit, FZ.sha256_hex(b), rec.file_sha256[rel]))
        FZ._working_tree_equal(root, rel, b, rec.commit)
        blobs[rel] = b
    try:
        manifests = {n: json.loads(blobs[JSON_RELS[n]]) for n in JSON_NAMES}
        protocol_text = blobs[PROTOCOL_REL].decode("utf-8")
    except ValueError as e:
        raise ST12Error("an E2 frozen file does not parse: %r" % (e,)) from e
    for n, m in manifests.items():
        if m.get("version") != VERSION or m.get("status") != "PROTOCOL_FROZEN":
            raise ST12Error("%s at the freeze commit: version %r / status %r" % (n, m.get("version"), m.get("status")))
    reused = manifests["DATA_MANIFEST.json"]["reused_frozen_files"]
    if (reused["v1b_freeze_commit"], reused["v1b_files_sha256"], reused["v1_freeze_commit"],
            reused["v1_protocol_sha256"]) != (v1b.record.commit, v1b.record.file_sha256, v1b.record.v1_commit,
                                              v1b.record.v1_protocol_sha256):
        raise ST12Error("DATA_MANIFEST.json reused_frozen_files differs from metrix/e1-v1b/PROTOCOL_FROZEN")
    v1b_manifests = {"%s/%s" % (FZ.V1B_REL, n): json.loads(v1b.blobs["%s/%s" % (FZ.V1B_REL, n)])
                     for n in ("DATA_MANIFEST.json", "SPLIT_MANIFEST.json", "DAMAGE_MANIFEST.json", "TARGET_SPACE.json")}
    by_rel = dict({JSON_RELS[n]: manifests[n] for n in JSON_NAMES}, **v1b_manifests)
    if not rec.data_rows:
        raise ST12Error("metrix/e2b/PROTOCOL_FROZEN has no data rows")
    for label, value, kind, where in rec.data_rows:
        m = re.fullmatch(r"(metrix/[A-Za-z0-9_./-]+\.json): (.+)", where)
        if m is None or m.group(1) not in by_rel:
            raise ST12Error("PROTOCOL_FROZEN data row %r: source %r is not a frozen manifest" % (label, where))
        stated = _field(by_rel[m.group(1)], m.group(2))
        if not isinstance(stated, str) or value not in re.findall(r"[0-9a-f]{64}", stated):
            raise ST12Error("PROTOCOL_FROZEN data row %r: %s is not the value of %s" % (label, value, where))
    return E2Frozen(repo_root=root, record=rec, blobs=blobs, protocol_text=protocol_text,
                    arm_space=manifests["ARM_SPACE.json"], data_manifest=manifests["DATA_MANIFEST.json"],
                    split_manifest=manifests["SPLIT_MANIFEST.json"], damage_manifest=manifests["DAMAGE_MANIFEST.json"],
                    v1b=v1b)
