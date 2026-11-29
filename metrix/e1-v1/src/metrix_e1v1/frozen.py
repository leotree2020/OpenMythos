"""Frozen constants of METRIX E1-V1 and the ST12 checks that need no generated data.

Protocol v1: section 0 (identity, seeds, rng_rule, hashing rules, library versions), section 2.4 / Pilot section 3
(template freeze), section 13 ST12; metrix/e1-v1/PROTOCOL_FROZEN; Implementation Task Order V1.0 section 5 (frozen).

  ST12 range (2): the protocol file and the four JSON are read from the freeze commit named by PROTOCOL_FROZEN with
      `git cat-file`; their SHA-256 must equal the values PROTOCOL_FROZEN lists, and the working-tree copies must be
      byte-for-byte equal to the freeze-commit blobs ("逐字节比对"; execution rewrites no field of these files, so
      there is no exemption, not even for line endings).
  ST12 range (1): every hash of the PROTOCOL_FROZEN section "全部数据与输入文件的哈希" (input files: file-byte
      SHA-256; generated non-TEST files: canonical SHA-256 reference hashes; content hashes). Each value is compared
      here with the field of the freeze-commit manifest that its 出处 column names; the comparisons with the actual
      input files and generated data are made by data.py / damage_data.py through check_file, check_generated and
      check_content. Rows marked "只作记录" (the not adopted D2 alternative) are cross-checked with their field and
      not used otherwise (ST12: "D2 只比对 Owner 选定的数据集").

Every protocol value used by the package comes from the bytes of the freeze commit, never from the working tree.
Any difference raises ST12Error (stop; BLOCKED). Section 0 library versions (torch, transformers; "不一致即 BLOCKED")
are checked by check_library_versions() (ST8).

Ported from metrix/e1-pilot/src/metrix_e1/frozen.py (PROVENANCE.md); the PROTOCOL_FROZEN layout, the file set, the
data table and the working-tree rule are those of E1-V1.
"""
import hashlib
import importlib.metadata
import json
import random
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from .errors import ImplementationFail, ST8Error, ST12Error

V1_REL = "metrix/e1-v1"
PROTOCOL_REL = V1_REL + "/METRIX_E1V1_PROTOCOL.md"
DATA_MANIFEST_REL = V1_REL + "/DATA_MANIFEST.json"
SPLIT_MANIFEST_REL = V1_REL + "/SPLIT_MANIFEST.json"
DOSE_SPACE_REL = V1_REL + "/DOSE_SPACE.json"
DAMAGE_MANIFEST_REL = V1_REL + "/DAMAGE_MANIFEST.json"
FROZEN_FILES = (PROTOCOL_REL, DATA_MANIFEST_REL, SPLIT_MANIFEST_REL, DOSE_SPACE_REL, DAMAGE_MANIFEST_REL)
JSON_FILES = {"DATA_MANIFEST.json": DATA_MANIFEST_REL, "SPLIT_MANIFEST.json": SPLIT_MANIFEST_REL,
              "DOSE_SPACE.json": DOSE_SPACE_REL, "DAMAGE_MANIFEST.json": DAMAGE_MANIFEST_REL}
PROTOCOL_FROZEN_REL = V1_REL + "/PROTOCOL_FROZEN"

# The implementation below must be exactly what the frozen manifests state; load() compares these strings with the
# freeze-commit DATA_MANIFEST.json and SPLIT_MANIFEST.json and raises ST12Error if they differ.
SERIALIZATION_SPEC = "json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False)"
JSONL_SPEC = "one canonical object per line, joined by '\\n', one final '\\n'"
RNG_RULE_SPEC = "random.Random(int.from_bytes(sha256(f'{SEED}:{purpose}'.encode('utf-8')).digest()[:8], 'big'))"
TEMPLATE_NORMALIZATION_SPEC = ("replace {E} by <ENTITY> and {A} by <ANSWER>, lowercase, replace every character "
                               "outside [a-z0-9<> ] by a space, collapse spaces")

# The PROTOCOL_FROZEN data section, keyed by the 出处 column (the manifest field that holds each value; the row labels
# are prose). Value: (package key, 类型 column). "{d2}" is the D2 dataset the Owner selected
# (DAMAGE_MANIFEST.json d2.selected). Rows of type RECORD_ONLY_TYPE are not listed: each must name a field of the not
# adopted alternative (d2.alternative_not_adopted) and is only cross-checked with that field.
FILE_TYPE = "文件 SHA-256"
GENERATED_TYPE = "规范化 SHA-256(参考哈希;ST12)"
CONTENT_TYPE = "规范化 SHA-256"
RECORD_ONLY_MARK = "只作记录"
QWEN_TOKENIZER_FILES = ("tokenizer.json", "tokenizer_config.json", "vocab.json", "merges.txt")
GENERATED_FILES = ("facts.jsonl", "train_F.jsonl", "train_S.jsonl", "train_Y.jsonl", "dev_qa.jsonl", "candidates.json",
                   "anchor_text.jsonl", "general_dev.jsonl", "d2_dev.jsonl")
CONTENT_KEYS = ("facts", "pilot_facts", "anchor_texts", "template_set")
DATA_ROWS = {}
for _f in QWEN_TOKENIZER_FILES:
    DATA_ROWS["DATA_MANIFEST.json: model.tokenizer.files_sha256.%s" % _f] = ("qwen:%s" % _f, FILE_TYPE)
DATA_ROWS.update({
    "DATA_MANIFEST.json: anchor_text.source": ("anchor_parquet", FILE_TYPE),
    "DAMAGE_MANIFEST.json: d1.source_file_sha256": ("eval_sets", FILE_TYPE),
    "DAMAGE_MANIFEST.json: d1.decode_tokenizer_json_sha256": ("parcae_tokenizer", FILE_TYPE),
    "DAMAGE_MANIFEST.json: d2.datasets.{d2}.dev_source.sha256": ("d2_dev_source", FILE_TYPE),
    "DAMAGE_MANIFEST.json: d2.datasets.{d2}.test_source.sha256": ("d2_test_source", FILE_TYPE),
    "DATA_MANIFEST.json: name_generation.expected_facts_canonical_sha256": ("facts", CONTENT_TYPE),
    "DATA_MANIFEST.json: name_generation.preseed.pilot_facts_canonical_sha256": ("pilot_facts", CONTENT_TYPE),
    "DATA_MANIFEST.json: anchor_text.decoded_texts_canonical_sha256": ("anchor_texts", CONTENT_TYPE),
    "SPLIT_MANIFEST.json: template_freeze.template_set_sha256": ("template_set", CONTENT_TYPE),
})
for _f in GENERATED_FILES:
    DATA_ROWS['DATA_MANIFEST.json: files["%s"].reference_canonical_sha256' % _f] = ("file:%s" % _f, GENERATED_TYPE)
INPUT_KEYS = tuple(k for k, t in DATA_ROWS.values() if t == FILE_TYPE)
DATA_SECTION = "## 全部数据与输入文件的哈希"
FILES_SECTION_PREFIX = "## 冻结提交下的协议文件与四个 JSON"

HEX64 = re.compile(r"[0-9a-f]{64}")


# ---------------------------------------------------------------------------------------------- hashing (section 0)

def canonical_bytes(obj):
    """Protocol section 0 (Pilot section 0): the canonical serialization of a JSON value, UTF-8."""
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def jsonl_bytes(rows):
    """Protocol section 0: JSONL = one canonical object per line, joined by '\\n', one final '\\n'."""
    return b"".join(canonical_bytes(r) + b"\n" for r in rows)


def sha256_hex(data):
    return hashlib.sha256(data).hexdigest()


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_jsonl(raw):
    """Parse JSONL bytes written by jsonl_bytes(): split on b"\\n" only (not on other Unicode line breaks, which
    json.dumps(ensure_ascii=False) leaves unescaped), one final b"\\n" required for a non-empty file."""
    if raw == b"":
        return []
    if not raw.endswith(b"\n"):
        raise ValueError("JSONL data does not end with a newline")
    return [json.loads(line) for line in raw[:-1].split(b"\n")]


def read_jsonl(path):
    """Parse a JSONL file (file order of the lines)."""
    with open(path, "rb") as fh:
        return parse_jsonl(fh.read())


def canonical_file_sha256(path):
    """Protocol section 0 canonical_sha256 of a data file: SHA-256 of the canonical serialization of the parsed
    content (.jsonl: the JSONL rule over the parsed rows; otherwise the canonical form of the parsed JSON value)."""
    raw = Path(path).read_bytes()
    if str(path).endswith(".jsonl"):
        return sha256_hex(jsonl_bytes(parse_jsonl(raw)))
    return sha256_hex(canonical_bytes(json.loads(raw)))


def rng_rule(seed, purpose):
    """Protocol section 0: random.Random(int.from_bytes(sha256(f"{SEED}:{purpose}".encode("utf-8")).digest()[:8], "big"))."""
    return random.Random(int.from_bytes(hashlib.sha256(f"{seed}:{purpose}".encode("utf-8")).digest()[:8], "big"))


def normalize_template(text):
    """Pilot section 3 (template freeze; protocol 2.4): {E} -> <ENTITY>, {A} -> <ANSWER>, lowercase, every character
    outside [a-z0-9<> ] -> space, collapse spaces."""
    t = text.replace("{E}", "<ENTITY>").replace("{A}", "<ANSWER>").lower()
    t = re.sub(r"[^a-z0-9<> ]", " ", t)
    return " ".join(t.split())


# ------------------------------------------------------------------------------------- manifest field references

def _path_tokens(path):
    """'a.b["x.y"].c.0' -> ['a', 'b', ('key', 'x.y'), 'c', '0'] (bracketed keys kept whole)."""
    out = []
    for m in re.finditer(r'\["([^"]*)"\]|([^.\[\]]+)', path):
        out.append(("key", m.group(1)) if m.group(1) is not None else m.group(2))
    return out


def resolve(obj, path):
    """Value of a dotted field reference of PROTOCOL_FROZEN (e.g. 'model.tokenizer.files_sha256.tokenizer.json',
    'files["facts.jsonl"].reference_canonical_sha256', 'd2.datasets.arc.dev_source.0.sha256'). A dict key may
    contain dots: at a dict, the longest run of the remaining tokens that is a key is taken. KeyError if absent."""
    toks = _path_tokens(path)
    i = 0
    while i < len(toks):
        t = toks[i]
        if isinstance(t, tuple):
            obj, i = obj[t[1]], i + 1
        elif isinstance(obj, list):
            obj, i = obj[int(t)], i + 1
        elif isinstance(obj, dict):
            for j in range(len(toks), i, -1):
                run = toks[i:j]
                if all(isinstance(x, str) for x in run) and ".".join(run) in obj:
                    obj, i = obj[".".join(run)], j
                    break
            else:
                raise KeyError(path)
        else:
            raise KeyError(path)
    return obj


# ------------------------------------------------------------------------------------------ PROTOCOL_FROZEN parsing

@dataclass(frozen=True)
class FrozenRecord:
    """What PROTOCOL_FROZEN states."""
    version: str            # "v1"
    commit: str             # full hash of the freeze commit
    file_sha256: dict       # repository path -> SHA-256 of the file bytes at the freeze commit (5 entries)
    data_rows: tuple        # (label, sha256, type, source) of every row of the data section, file order
    source_sha256: str      # SHA-256 of the PROTOCOL_FROZEN bytes that were parsed (written into the records, stage B)


def _one(matches, what):
    if len(matches) != 1:
        raise ST12Error("PROTOCOL_FROZEN: expected exactly one %s, found %d" % (what, len(matches)))
    return matches[0]


def _section(lines, start):
    """Lines from `start` (a '## ' heading) to the next '## ' heading."""
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return lines[start:end]


def parse_protocol_frozen(data):
    """Parse PROTOCOL_FROZEN (bytes). Raises ST12Error when the structure is not the one of the frozen file.
    CRLF line endings of a checkout are read as LF (the file is read from the working tree; it is not one of the five
    files of ST12 range (2))."""
    text = data.decode("utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    version = _one([m.group(1) for m in (re.fullmatch(r"当前有效版本[：:]\s*(v[0-9.]+)\s*", ln) for ln in lines) if m],
                   "line '当前有效版本:<version>'")
    commit = _one([m.group(1) for m in (re.fullmatch(r"\| 冻结提交\(完整 hash\) \| `([0-9a-f]{40})` \|", ln)
                                        for ln in lines) if m], "freeze-commit row")
    fsec = _section(lines, _one([i for i, ln in enumerate(lines) if ln.startswith(FILES_SECTION_PREFIX)],
                                "section '%s…'" % FILES_SECTION_PREFIX))
    files = {}
    for ln in fsec:
        m = re.fullmatch(r"([0-9a-f]{64})  (%s/[A-Za-z0-9_.-]+)" % re.escape(V1_REL), ln)
        if m:
            if m.group(2) in files:
                raise ST12Error("PROTOCOL_FROZEN: %s listed twice" % m.group(2))
            files[m.group(2)] = m.group(1)
    if sorted(files) != sorted(FROZEN_FILES):
        raise ST12Error("PROTOCOL_FROZEN lists the files %s, expected %s" % (sorted(files), sorted(FROZEN_FILES)))
    dsec = _section(lines, _one([i for i, ln in enumerate(lines) if ln == DATA_SECTION], "section '%s'" % DATA_SECTION))
    rows = []
    for ln in dsec:
        m = re.fullmatch(r"\| (.+?) \| `([0-9a-f]{64})` \| (.+?) \| `([^`]+)` \|", ln)
        if m:
            rows.append(m.groups())
        elif re.search(r"\| `[0-9a-f]{64}` \|", ln):
            raise ST12Error("PROTOCOL_FROZEN: a data row is not in the four-column form: %r" % ln)
    return FrozenRecord(version=version, commit=commit, file_sha256=files, data_rows=tuple(rows),
                        source_sha256=sha256_hex(data))


# ------------------------------------------------------------------------------------------------- git and loading

def default_repo_root():
    """metrix/e1-v1/src/metrix_e1v1/frozen.py -> repository root."""
    return Path(__file__).resolve().parents[4]


def git_blob(repo_root, commit, rel):
    """Bytes of <commit>:<rel> read with `git cat-file blob` (protocol section 13, ST12 range (2))."""
    r = subprocess.run(["git", "-C", str(repo_root), "cat-file", "blob", "%s:%s" % (commit, rel)],
                       capture_output=True, check=False)
    if r.returncode != 0:
        raise ST12Error("cannot read %s:%s with git cat-file (%s)" % (commit, rel, r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout


LOCK_NOTE = r"versions of (\S+/requirements\.lock) \(protocol section 0\)"


def check_library_versions(data_manifest, installed=None):
    """Protocol section 0: the library versions of DATA_MANIFEST.json model.libraries (torch, transformers) must be
    the installed ones (distribution metadata; a local build tag such as "+cu130" is not part of the version);
    otherwise BLOCKED (ST8). The entry "lock" of that object is not a library: it names the lock file whose versions
    the protocol adopts (interpretation V1-I6); it must have the form LOCK_NOTE. `installed` overrides the lookup
    (tests). Returns ({library: installed version}, lock path named by the manifest)."""
    libs = dict(data_manifest["model"]["libraries"])
    m = re.fullmatch(LOCK_NOTE, libs.pop("lock", ""))
    if m is None:
        raise ImplementationFail("DATA_MANIFEST.json model.libraries.lock is not of the form %r" % LOCK_NOTE)
    got = {}
    for lib, want in libs.items():
        try:
            v = installed[lib] if installed is not None else importlib.metadata.version(lib)
        except (KeyError, importlib.metadata.PackageNotFoundError):
            raise ST8Error("library %s is not installed; protocol section 0 requires %s" % (lib, want)) from None
        got[lib] = v
        if v.split("+")[0] != want:
            raise ST8Error("library %s is %s; protocol section 0 requires %s" % (lib, v, want))
    return got, m.group(1)


@dataclass
class Frozen:
    """The frozen protocol: everything read from the freeze commit after the ST12 checks of load()."""
    repo_root: Path
    record: FrozenRecord
    blobs: dict             # repository path -> bytes at the freeze commit
    protocol_text: str      # protocol bytes at the freeze commit, decoded (stage B reads thresholds from it)
    data_manifest: dict
    split_manifest: dict
    dose_space: dict
    damage_manifest: dict
    hashes: dict            # package key (DATA_ROWS) -> SHA-256 of PROTOCOL_FROZEN, record-only rows excluded

    # -- frozen values used by the package
    @property
    def seeds(self):
        return self.data_manifest["seeds"]

    @property
    def templates(self):
        return self.split_manifest["templates"]

    @property
    def branch(self):
        """The E1-V1 branch (DATA_MANIFEST.json origin.authoring_branch; PROTOCOL_FROZEN 仓库 / 分支)."""
        return self.data_manifest["origin"]["authoring_branch"]

    @property
    def d2_dataset(self):
        """The D2 dataset the Owner selected (DAMAGE_MANIFEST.json d2.selected, C2) and its manifest entry."""
        sel = self.damage_manifest["d2"]["selected"]
        return sel, self.damage_manifest["d2"]["datasets"][sel]

    def pilot_frozen(self):
        """(commit, DATA_MANIFEST.json, SPLIT_MANIFEST.json) of the E1-PILOT freeze commit named by DATA_MANIFEST.json
        origin.pilot_protocol (protocol 2.2 change 3: the Pilot facts are regenerated with the Pilot rules). Read with
        git cat-file from that commit, not from the working tree; no Pilot code is used."""
        pp = self.data_manifest["origin"]["pilot_protocol"]
        m = re.fullmatch(r"(metrix/e1-pilot)/METRIX_E1_PROTOCOL\.md v[0-9.]+, frozen commit ([0-9a-f]{40})", pp)
        if m is None:
            raise ImplementationFail("DATA_MANIFEST.json origin.pilot_protocol %r is not of the expected form" % pp)
        commit = m.group(2)
        try:
            dm = json.loads(git_blob(self.repo_root, commit, m.group(1) + "/DATA_MANIFEST.json"))
            sm = json.loads(git_blob(self.repo_root, commit, m.group(1) + "/SPLIT_MANIFEST.json"))
        except ValueError as e:
            raise ST12Error("a Pilot frozen manifest does not parse: %r" % (e,)) from e
        return commit, dm, sm

    # -- ST12 range (1)
    def check_file(self, path, key):
        """File-byte SHA-256 of `path` against the PROTOCOL_FROZEN input value `key` (INPUT_KEYS). Returns the hash;
        raises ST12Error on a mismatch or a missing file."""
        if key not in INPUT_KEYS:
            raise KeyError(key)
        path = Path(path)
        if not path.is_file():
            raise ST12Error("%s: file %s not found" % (key, path))
        got = file_sha256(path)
        if got != self.hashes[key]:
            raise ST12Error("%s: file %s has sha256 %s, frozen value %s" % (key, path, got, self.hashes[key]))
        return got

    def check_content(self, key, got):
        """A content hash (CONTENT_KEYS) computed by the caller against the PROTOCOL_FROZEN value."""
        if key not in CONTENT_KEYS:
            raise KeyError(key)
        if got != self.hashes[key]:
            raise ST12Error("%s: content sha256 %s, frozen value %s" % (key, got, self.hashes[key]))
        return got

    def check_generated(self, name, got):
        """The canonical SHA-256 of a generated non-TEST file (GENERATED_FILES) against its reference hash."""
        key = "file:%s" % name
        if key not in self.hashes:
            raise KeyError(name)
        if got != self.hashes[key]:
            raise ST12Error("%s: canonical sha256 %s, reference hash %s" % (name, got, self.hashes[key]))
        return got

    def check_data_dir(self, data_dir):
        """ST12 range (1) for a data directory written by step 1: the canonical SHA-256 of each of the nine generated
        non-TEST files against its reference hash, and the content hashes computed from the files (facts: protocol
        2.2 comparison method; anchor texts: DATA_MANIFEST anchor_text.decoded_texts_hash_rule; Pilot facts: the
        auxiliary file PILOT_FACTS_FILE, interpretation V1-I3). Returns {"file:<name>" or content key: sha256}."""
        d = Path(data_dir)
        out = {}
        try:
            for name in GENERATED_FILES:
                out["file:%s" % name] = self.check_generated(name, canonical_file_sha256(d / name))
            for key, build in CONTENT_HASH_BYTES.items():
                out[key] = self.check_content(key, sha256_hex(build(d)))
        except (OSError, ValueError, KeyError, TypeError) as e:
            raise ST12Error("cannot read the generated data in %s: %r" % (data_dir, e)) from e
        return out


# Auxiliary file of step 1 (interpretation V1-I3): the regenerated Pilot facts, whose strings pre-seed the V1 names
# (protocol 2.2 change 3) and are compared with the V1 strings by L7. Its content hash is the frozen pilot_facts value.
PILOT_FACTS_FILE = "pilot_facts.jsonl"
# The serialized content behind each content hash that is computed from the data directory (template_set is computed
# from the frozen SPLIT_MANIFEST.json by load()).
CONTENT_HASH_BYTES = {
    "facts": lambda d: canonical_bytes(read_jsonl(d / "facts.jsonl")),
    "pilot_facts": lambda d: canonical_bytes(read_jsonl(d / PILOT_FACTS_FILE)),
    "anchor_texts": lambda d: canonical_bytes([r["text"] for r in read_jsonl(d / "anchor_text.jsonl")]),
}


def _check_templates(split_manifest, hashes):
    """Protocol 2.4 / Pilot section 3: every normalized_sha256 reproduces from its template text, and
    template_set_sha256 (sorted normalized_sha256 joined by '\\n') equals the PROTOCOL_FROZEN value."""
    tf = split_manifest["template_freeze"]
    if tf["normalization"] != TEMPLATE_NORMALIZATION_SPEC:
        raise ST12Error("template normalization rule of the frozen manifest differs from the implemented rule")
    out = []
    for t in split_manifest["templates"]:
        norm = normalize_template(t["text"])
        h = sha256_hex(norm.encode("utf-8"))
        if norm != t["normalized"] or h != t["normalized_sha256"]:
            raise ST12Error("template %s: normalized form or normalized_sha256 does not reproduce" % t["template_id"])
        out.append(h)
    got = sha256_hex("\n".join(sorted(out)).encode("utf-8"))
    if got != hashes["template_set"]:
        raise ST12Error("template_set_sha256 %s differs from the frozen value %s" % (got, hashes["template_set"]))


def _data_hashes(record, manifests, d2_selected, d2_alternative):
    """The PROTOCOL_FROZEN data rows against the freeze-commit manifests (ST12 range (1) reference values).
    Returns {package key: sha256} without the record-only rows."""
    expected = {src.replace("{d2}", d2_selected): v for src, v in DATA_ROWS.items()}
    hashes = {}
    for label, sha, typ, source in record.data_rows:
        m = re.fullmatch(r"([A-Z_]+\.json): (.+)", source)
        if m is None or m.group(1) not in manifests:
            raise ST12Error("PROTOCOL_FROZEN row %r: source %r names no frozen manifest" % (label, source))
        try:
            held = resolve(manifests[m.group(1)], m.group(2))
        except (KeyError, IndexError, ValueError, TypeError):
            raise ST12Error("PROTOCOL_FROZEN row %r: source %r is not a field of the freeze commit" % (label, source)) from None
        if not isinstance(held, str) or HEX64.findall(held) != [sha]:
            raise ST12Error("PROTOCOL_FROZEN row %r (%s) differs from %s at the freeze commit (%r)" % (label, sha, source, held))
        if RECORD_ONLY_MARK in typ:
            alt = ("d2.datasets.%s." % d2_alternative, ".not_adopted_alternative.%s." % d2_alternative)
            if not any(a in m.group(2) for a in alt):
                raise ST12Error("PROTOCOL_FROZEN row %r is record-only but names %r" % (label, source))
            continue
        if source not in expected:
            raise ST12Error("PROTOCOL_FROZEN row %r: unexpected source %r" % (label, source))
        key, want_type = expected[source]
        if typ != want_type:
            raise ST12Error("PROTOCOL_FROZEN row %r: type %r, expected %r" % (label, typ, want_type))
        if key in hashes:
            raise ST12Error("PROTOCOL_FROZEN: %s listed twice" % source)
        hashes[key] = sha
    missing = sorted(set(k for k, _ in expected.values()) - set(hashes))
    if missing:
        raise ST12Error("PROTOCOL_FROZEN: no data row for %s" % missing)
    return hashes


def load(repo_root=None):
    """Read PROTOCOL_FROZEN, read the five frozen files from the freeze commit with git cat-file and run the ST12
    checks that need no generated data, the byte-for-byte comparison of the working-tree copies included (ST12 (2)).
    Returns Frozen; raises ST12Error on any difference. (Stage C: the parameters protocol_frozen_path and
    check_working_tree, which no caller used, were removed; Review Gate ruling on stage B, item 9, IA-1.)"""
    root = Path(repo_root) if repo_root is not None else default_repo_root()
    pf_path = root / PROTOCOL_FROZEN_REL
    try:
        pf_bytes = pf_path.read_bytes()
    except OSError as e:
        raise ST12Error("cannot read PROTOCOL_FROZEN at %s: %r" % (pf_path, e)) from e
    record = parse_protocol_frozen(pf_bytes)
    r = subprocess.run(["git", "-C", str(root), "cat-file", "-t", record.commit], capture_output=True, check=False)
    if r.returncode != 0 or r.stdout.strip() != b"commit":
        raise ST12Error("freeze commit %s is not a commit of the repository at %s" % (record.commit, root))
    blobs = {}
    for rel in FROZEN_FILES:
        b = git_blob(root, record.commit, rel)
        got = sha256_hex(b)
        if got != record.file_sha256[rel]:
            raise ST12Error("%s at the freeze commit %s has sha256 %s, PROTOCOL_FROZEN %s" % (
                rel, record.commit, got, record.file_sha256[rel]))
        blobs[rel] = b
    try:
        manifests = {name: json.loads(blobs[rel]) for name, rel in JSON_FILES.items()}
        protocol_text = blobs[PROTOCOL_REL].decode("utf-8")
    except ValueError as e:
        raise ST12Error("a frozen file does not parse: %r" % (e,)) from e
    for name, m in manifests.items():
        if m.get("version") != record.version or m.get("status") != "PROTOCOL_FROZEN":
            raise ST12Error("%s at the freeze commit: version %r / status %r, PROTOCOL_FROZEN version %s" % (
                name, m.get("version"), m.get("status"), record.version))
    dm, sm = manifests["DATA_MANIFEST.json"], manifests["SPLIT_MANIFEST.json"]
    for spec, got in ((SERIALIZATION_SPEC, dm["hashing"]["serialization"]), (JSONL_SPEC, dm["hashing"]["jsonl"]),
                      (SERIALIZATION_SPEC, sm["hashing"]["serialization"]), (JSONL_SPEC, sm["hashing"]["jsonl"]),
                      (RNG_RULE_SPEC, dm["seeds"]["rng_rule"])):
        if spec != got:
            raise ST12Error("frozen rule %r differs from the implemented rule %r" % (got, spec))
    d2 = manifests["DAMAGE_MANIFEST.json"]["d2"]
    hashes = _data_hashes(record, manifests, d2["selected"], d2["alternative_not_adopted"])
    _check_templates(sm, hashes)
    if sm["candidates"]["candidate_mapping_sha256"] != hashes["file:candidates.json"]:
        raise ST12Error("SPLIT_MANIFEST.json candidates.candidate_mapping_sha256 differs from the candidates.json "
                        "reference hash (PROTOCOL_FROZEN: the two values are the same)")
    for rel in FROZEN_FILES:
        try:
            wt = (root / rel).read_bytes()
        except OSError as e:
            raise ST12Error("cannot read working-tree %s: %r" % (rel, e)) from e
        if wt != blobs[rel]:
            raise ST12Error("working-tree %s differs from the freeze commit %s (byte-for-byte, ST12 (2))" % (
                rel, record.commit))
    return Frozen(repo_root=root, record=record, blobs=blobs, protocol_text=protocol_text,
                  data_manifest=dm, split_manifest=sm, dose_space=manifests["DOSE_SPACE.json"],
                  damage_manifest=manifests["DAMAGE_MANIFEST.json"], hashes=hashes)
