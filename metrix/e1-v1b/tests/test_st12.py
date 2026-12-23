"""Change one byte of any frozen file or data file and the run stops at once with ST12 (v1b protocol section 13 ST12;
PROTOCOL_FROZEN; Implementation Task Order V1.0 (E1-V1B) section 1.2 (a): the five v1b files and the v1 protocol at the
v1 freeze commit).

Covered, each with the message of the check that must fire:
  - the five frozen files at the freeze commit (range (2)): a one-byte change in the commit named by PROTOCOL_FROZEN;
  - the v1 protocol at the v1 freeze commit (v1b range (2)): working tree, listed hash, v1 commit; the three copied
    JSON equal to the v1 files at the v1 freeze commit (v1b section 0);
  - the working-tree copies of the five frozen files (range (2), byte for byte, line endings included);
  - PROTOCOL_FROZEN: one hex digit of a listed file hash, of an input row, of a generated-file row and of a content row
    of the data section (no longer the value of the freeze-commit manifest field named by the row);
  - the input files (range (1)): eval_sets.jsonl, the four Qwen tokenizer files, the parcae tokenizer.json, the anchor
    parquet, the two D2 parquets; the two TEST sources (eval_sets.jsonl holds the D1 TEST rows; the D2 TEST parquet)
    are replaced by an artificial file instead of being changed: test code opens no TEST source file except for its
    whole-file sha256 and footer row count (Review Gate ruling on stage A, 2026-11-29, item 4); besides, the session
    fixture `generated` (data.generate) reads eval_sets.jsonl line by line, decodes its DEV rows and matches the
    test rows on their row-prefix bytes only, counting them (protocol 0; whether this falls under item 4 is asked of
    Review Gate, reports/impl/IMPL_B_REPORT.md);
  - the nine generated data files and the auxiliary Pilot facts (range (1)).
Frozen files are tampered inside a throw-away git repository built in a temporary directory from the bytes of the real
freeze commit, so the real repository is never touched. Input files and data files are tampered in temporary copies.

Copied from metrix/e1-v1/tests/test_st12.py (commit a8de7a43) and adapted to v1b.
"""
import os
import shutil
import subprocess
import sys

import pytest

from metrix_e1v1b import damage_data as DD
from metrix_e1v1b import data as D
from metrix_e1v1b import frozen as FZ
from metrix_e1v1b.errors import ST12Error

from conftest import SRC, V1

GIT_ID = ["-c", "user.name=metrix-test", "-c", "user.email=metrix-test@invalid", "-c", "commit.gpgsign=false"]


def flip(path, pos=None):
    """Change one byte of a file (the middle byte by default) to a different value; return the position."""
    b = bytearray(path.read_bytes())
    pos = len(b) // 2 if pos is None else pos
    b[pos] = b[pos] + 1 if b[pos] < 0x7e else b[pos] - 1
    path.write_bytes(bytes(b))
    return pos


def git(repo, *args):
    r = subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True)
    return r.stdout.strip()


@pytest.fixture
def mini_repo(fz, tmp_path):
    """A git repository holding the five frozen files (bytes of the real freeze commit) in one commit, the real
    eval_sets.jsonl in the working tree, and a PROTOCOL_FROZEN whose freeze commit is the mini repository's commit
    (every listed hash unchanged). The v1 freeze commit (v1b ST12 (2): the v1 protocol and the three copied JSON at that
    commit) and the Pilot freeze commit are the real ones: the mini repository borrows the objects of this repository
    (objects/info/alternates; read only), so their hashes are the real ones and TARGET_SPACE.json (frozen bytes) still
    names them. The working tree also holds the v1 protocol (bytes of the v1 freeze commit). Returns
    (root, commit, protocol_frozen_text)."""
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    objects = git(fz.repo_root, "rev-parse", "--path-format=absolute", "--git-common-dir") + "/objects"
    (root / ".git" / "objects" / "info" / "alternates").write_text(objects + "\n", encoding="utf-8")
    for rel in FZ.FROZEN_FILES:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(fz.blobs[rel])
    (root / FZ.V1_PROTOCOL_REL).parent.mkdir(parents=True, exist_ok=True)
    (root / FZ.V1_PROTOCOL_REL).write_bytes(fz.blobs[FZ.V1_PROTOCOL_REL])
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "frozen files")
    commit = git(root, "rev-parse", "HEAD")
    src = (fz.repo_root / FZ.PROTOCOL_FROZEN_REL).read_text(encoding="utf-8")
    assert src.count(fz.record.commit) >= 1 and fz.record.commit != fz.record.v1_commit
    text = src.replace(fz.record.commit, commit)
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text, encoding="utf-8")
    ev = fz.damage_manifest["d1"]["source_file"]
    (root / ev).parent.mkdir(parents=True, exist_ok=True)
    os.symlink(fz.repo_root / ev, root / ev)          # not copied: a TEST source is only hashed (Review Gate item 4)
    return root, commit, text


def test_mini_repo_positive_control(mini_repo, fz):
    root, commit, _ = mini_repo
    m = FZ.load(repo_root=root)
    assert m.record.commit == commit and m.hashes == fz.hashes


@pytest.mark.parametrize("rel", FZ.FROZEN_FILES)
def test_freeze_commit_file_one_byte(mini_repo, rel):
    """Range (2): the file at the commit named by PROTOCOL_FROZEN differs by one byte from the listed hash."""
    root, commit, text = mini_repo
    flip(root / rel)
    git(root, "commit", "-q", "-am", "one byte changed")
    tampered = git(root, "rev-parse", "HEAD")
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(commit, tampered), encoding="utf-8")
    with pytest.raises(ST12Error, match="ST12 -> BLOCKED: %s at the freeze commit %s has sha256" % (rel, tampered)):
        FZ.load(repo_root=root)


@pytest.mark.parametrize("rel", FZ.FROZEN_FILES)
def test_working_tree_file_one_byte(mini_repo, rel):
    """Range (2): the working-tree copy differs by one byte from the freeze commit."""
    root, _, _ = mini_repo
    flip(root / rel)
    with pytest.raises(ST12Error, match="ST12 -> BLOCKED: working-tree %s differs from the freeze commit" % rel):
        FZ.load(repo_root=root)


@pytest.mark.parametrize("rel", FZ.FROZEN_FILES)
def test_working_tree_line_endings_are_a_change(mini_repo, fz, rel):
    """'逐字节比对', no exemption: CRLF line endings of a frozen file in the checkout stop the run. CRLF in
    PROTOCOL_FROZEN itself (not one of the five files) does not."""
    root, _, _ = mini_repo
    pf = root / FZ.PROTOCOL_FROZEN_REL
    pf.write_bytes(pf.read_bytes().replace(b"\n", b"\r\n"))
    FZ.load(repo_root=root)
    (root / rel).write_bytes(fz.blobs[rel].replace(b"\n", b"\r\n"))
    with pytest.raises(ST12Error, match="working-tree %s differs" % rel):
        FZ.load(repo_root=root)


def _other(sha):
    return sha[:10] + ("0" if sha[10] != "0" else "1") + sha[11:]


@pytest.mark.parametrize("key", ["qwen:vocab.json", "d2_test_source", "file:general_dev.jsonl", "facts", "template_set"])
def test_protocol_frozen_data_row_one_digit(mini_repo, fz, key):
    """One hex digit of a data-section value changed: the value no longer equals the freeze-commit manifest field
    named in its 出处 column."""
    root, _, text = mini_repo
    sha = fz.hashes[key]
    row = [ln for ln in text.split("\n") if "`%s`" % sha in ln and ln.startswith("| ")]
    assert len(row) == 1
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(row[0], row[0].replace(sha, _other(sha))), encoding="utf-8")
    with pytest.raises(ST12Error, match="PROTOCOL_FROZEN row .* \\(%s\\) differs from" % _other(sha)):
        FZ.load(repo_root=root)


def test_protocol_frozen_file_hash_one_digit(mini_repo, fz):
    root, commit, text = mini_repo
    sha = fz.record.file_sha256[FZ.DAMAGE_MANIFEST_REL]
    assert text.count(sha) == 1
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(sha, _other(sha)), encoding="utf-8")
    with pytest.raises(ST12Error, match="%s at the freeze commit %s has sha256 %s, PROTOCOL_FROZEN %s" % (
            FZ.DAMAGE_MANIFEST_REL, commit, sha, _other(sha))):
        FZ.load(repo_root=root)


def test_protocol_frozen_row_source_changed(mini_repo):
    """A data row whose 出处 column names another field: the value is not that field's."""
    root, _, text = mini_repo
    old = "`DATA_MANIFEST.json: model.tokenizer.files_sha256.vocab.json`"
    assert text.count(old) == 1
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(old, old.replace("vocab.json", "merges.txt")), encoding="utf-8")
    with pytest.raises(ST12Error, match="differs from DATA_MANIFEST.json: model.tokenizer.files_sha256.merges.txt"):
        FZ.load(repo_root=root)


def test_v1_protocol_working_tree_one_byte(mini_repo, fz):
    """v1b ST12 (2): the v1 protocol whose clauses v1b keeps is compared byte for byte too (working tree against the
    v1 freeze commit)."""
    root, _, _ = mini_repo
    flip(root / FZ.V1_PROTOCOL_REL)
    with pytest.raises(ST12Error, match="working-tree %s differs from the freeze commit %s" % (
            FZ.V1_PROTOCOL_REL, fz.record.v1_commit)):
        FZ.load(repo_root=root)


def test_v1_protocol_hash_one_digit(mini_repo, fz):
    """The v1 protocol's sha256 listed in PROTOCOL_FROZEN, one hex digit changed: the blob at the v1 freeze commit no
    longer has the listed hash."""
    root, _, text = mini_repo
    sha = fz.record.v1_protocol_sha256
    assert text.count(sha) == 1
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(sha, _other(sha)), encoding="utf-8")
    with pytest.raises(ST12Error, match="%s at the v1 freeze commit %s has sha256 %s, PROTOCOL_FROZEN %s" % (
            FZ.V1_PROTOCOL_REL, fz.record.v1_commit, sha, _other(sha))):
        FZ.load(repo_root=root)


def test_v1_commit_one_digit(mini_repo, fz):
    """The v1 freeze commit named in PROTOCOL_FROZEN, one hex digit changed: no such commit."""
    root, _, text = mini_repo
    v1 = fz.record.v1_commit
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(text.replace(v1, _other(v1)), encoding="utf-8")
    with pytest.raises(ST12Error, match="v1 freeze commit %s is not a commit" % _other(v1)):
        FZ.load(repo_root=root)


@pytest.mark.parametrize("name", sorted(FZ.COPIED_JSON))
def test_copied_json_differs_from_v1(mini_repo, fz, name):
    """v1b section 0: the three copied JSON are byte for byte the v1 files at the v1 freeze commit. A v1b freeze commit
    whose copy differs by one byte (still valid JSON; PROTOCOL_FROZEN lists the new hash, so only this check can
    fire) stops the run."""
    root, commit, text = mini_repo
    rel = FZ.COPIED_JSON[name]
    raw = fz.blobs[rel]
    i = raw.index(b'"version"')                       # a key's first letter: the JSON still parses
    changed = raw[:i + 1] + b"V" + raw[i + 2:]
    (root / rel).write_bytes(changed)
    git(root, "commit", "-q", "-am", "copied JSON changed")
    tampered = git(root, "rev-parse", "HEAD")
    old = fz.record.file_sha256[rel]
    (root / FZ.PROTOCOL_FROZEN_REL).write_text(
        text.replace(commit, tampered).replace(old, FZ.sha256_hex(changed)), encoding="utf-8")
    with pytest.raises(ST12Error, match="%s at the freeze commit is not byte-for-byte the v1 file %s/%s at the v1 freeze "
                                        "commit %s" % (rel, FZ.V1_REL, name, fz.record.v1_commit)):
        FZ.load(repo_root=root)


def test_target_space_names_the_v1_commit(fz):
    """TARGET_SPACE.json origin.revised_protocol (frozen bytes) names the v1 protocol, the v1 freeze commit and the
    v1 protocol's sha256 of PROTOCOL_FROZEN."""
    assert FZ._revised_protocol(fz.target_space) == (FZ.V1_PROTOCOL_REL, fz.record.v1_commit,
                                                     fz.record.v1_protocol_sha256)
    assert fz.record.v1_commit == "9a19e70e1bc16130368caa00bd1bf6fbc126bc8c"
    assert fz.record.commit == "cad9de8e594c400083cabffcd99830c94b81f486"


def artificial_source(path, stand_in):
    """Replace the input at `path` (a symlink to a TEST source, see inputs_copy and mini_repo) by an artificial file:
    the bytes of the non-TEST file `stand_in` with one byte changed. The TEST source itself is never opened: Review
    Gate ruling on stage A (2026-11-29) item 4, test code opens no TEST source file except for its whole-file sha256
    and its footer row count."""
    assert path.is_symlink()
    path.unlink()
    shutil.copyfile(stand_in, path)
    flip(path)


def test_eval_sets_one_byte(mini_repo, fz, inputs_dir):
    """eval_sets.jsonl lives in the repository; its file-byte hash (whole file, protocol 0) is checked. It holds the D1
    TEST rows, so the tampered file is artificial: the bytes of the frozen SPLIT_MANIFEST.json with one byte changed
    (any other bytes have another hash)."""
    root, _, _ = mini_repo
    fzm = FZ.load(repo_root=root)
    p, dp = D.params(fz), DD.damage_params(fz)
    D.check_inputs(fzm, p, dp, inputs_dir)                         # positive control
    artificial_source(root / dp.d1_source, fz.repo_root / FZ.SPLIT_MANIFEST_REL)
    with pytest.raises(ST12Error, match="ST12 -> BLOCKED: eval_sets: file .* has sha256"):
        D.check_inputs(fzm, p, dp, inputs_dir)


TEST_SOURCE_KEYS = ("d2_test_source",)


@pytest.fixture
def inputs_copy(fz, inputs_dir, tmp_path):
    """Copies of the downloaded inputs; the D2 TEST parquet is a symlink to the original (only its whole-file sha256
    and its footer row count are read; Review Gate ruling 2026-11-29 item 4)."""
    dst = tmp_path / "inputs"
    for key, path in D.input_paths(D.params(fz), DD.damage_params(fz), inputs_dir).items():
        target = dst / path.relative_to(inputs_dir)
        target.parent.mkdir(parents=True, exist_ok=True)
        if key in TEST_SOURCE_KEYS:
            os.symlink(path, target)
        else:
            shutil.copyfile(path, target)
    return dst


INPUT_KEYS = [k for k in FZ.INPUT_KEYS if k != "eval_sets"]


def test_input_keys_cover_protocol_frozen():
    assert sorted(INPUT_KEYS + ["eval_sets"]) == sorted(FZ.INPUT_KEYS) and len(FZ.INPUT_KEYS) == 9


@pytest.mark.parametrize("key", INPUT_KEYS)
def test_input_file_one_byte(fz, inputs_copy, key, generated):
    p, dp = D.params(fz), DD.damage_params(fz)
    D.check_inputs(fz, p, dp, inputs_copy)                         # positive control
    paths = D.input_paths(p, dp, inputs_copy)
    if key in TEST_SOURCE_KEYS:
        artificial_source(paths[key], paths["d2_dev_source"])     # the DEV parquet, one byte changed
    else:
        flip(paths[key])
    expected = "ST12 -> BLOCKED: %s: file .* has sha256" % key
    with pytest.raises(ST12Error, match=expected):
        D.check_inputs(fz, p, dp, inputs_copy)
    with pytest.raises(ST12Error, match=expected):
        D.verify(fz, inputs_copy, generated["dir"])


@pytest.fixture
def data_copy(generated, tmp_path):
    dst = tmp_path / "data"
    shutil.copytree(generated["dir"], dst)
    return dst


def _message(name):
    if name == FZ.PILOT_FACTS_FILE:
        return "pilot_facts: content sha256|cannot read the generated data"
    return "%s: canonical sha256|cannot read the generated data" % name.replace(".", "\\.")


@pytest.mark.parametrize("name", D.OUTPUT_FILES)
@pytest.mark.parametrize("where", ["middle", "first", "last"])
def test_data_file_one_byte(fz, inputs_dir, data_copy, name, where):
    path = data_copy / name
    pos = {"middle": None, "first": 0, "last": len(path.read_bytes()) - 1}[where]
    flip(path, pos)
    with pytest.raises(ST12Error, match="ST12 -> BLOCKED: (%s)" % _message(name)):
        D.verify(fz, inputs_dir, data_copy)


def test_verify_positive_control(fz, inputs_dir, generated):
    got = D.verify(fz, inputs_dir, generated["dir"])
    assert got == {k: v for k, v in fz.hashes.items() if k.startswith("file:") or k in ("facts", "pilot_facts", "anchor_texts")}


def _cli(*args):
    env = dict(os.environ, PYTHONPATH=str(SRC))
    return subprocess.run([sys.executable, "-m", "metrix_e1v1b.data", *map(str, args)], capture_output=True, text=True,
                          env=env, cwd=V1)


def test_cli_stops_on_tampered_data(inputs_dir, data_copy):
    """At the command level: `data verify` prints RESULT: FAIL and exits non-zero after a one-byte change."""
    ok = _cli("verify", "--inputs", inputs_dir, "--data", data_copy)
    assert ok.returncode == 0 and ok.stdout.rstrip().endswith("RESULT: PASS"), ok.stdout + ok.stderr
    flip(data_copy / "dev_qa.jsonl")
    bad = _cli("verify", "--inputs", inputs_dir, "--data", data_copy)
    assert bad.returncode != 0 and bad.stdout.rstrip().endswith("RESULT: FAIL"), bad.stdout + bad.stderr
    assert "ST12 -> BLOCKED: " in bad.stderr and "dev_qa.jsonl" in bad.stderr


def test_cli_stops_on_tampered_input(inputs_copy, generated):
    flip(inputs_copy / "qwen_tokenizer" / "tokenizer_config.json")
    bad = _cli("verify", "--inputs", inputs_copy, "--data", generated["dir"])
    assert bad.returncode != 0 and bad.stdout.rstrip().endswith("RESULT: FAIL"), bad.stdout + bad.stderr
    assert "ST12 -> BLOCKED: qwen:tokenizer_config.json: file" in bad.stderr


def test_parse_jsonl_splits_on_newline_only():
    """JSONL is split on b"\\n" only; U+2028, U+2029 and U+0085 inside a value (unescaped by
    json.dumps(ensure_ascii=False)) do not break a line."""
    rows = [{"text": "a b c\u0085d"}, {"text": "e"}]
    raw = FZ.jsonl_bytes(rows)
    assert all(ch in raw.decode("utf-8") for ch in (" ", " ", "\u0085"))
    assert FZ.parse_jsonl(raw) == rows
    with pytest.raises(ValueError):
        FZ.parse_jsonl(raw[:-1])


def test_resolve_field_references(fz):
    """frozen.resolve reads the 出处 references of PROTOCOL_FROZEN: dotted keys that contain dots, bracketed keys and
    list indices."""
    dm, dmg = fz.data_manifest, fz.damage_manifest
    assert FZ.resolve(dm, "model.tokenizer.files_sha256.tokenizer.json") == dm["model"]["tokenizer"]["files_sha256"]["tokenizer.json"]
    assert FZ.resolve(dm, 'files["d2_dev.jsonl"].not_adopted_alternative.arc.reference_canonical_sha256') == \
        dm["files"]["d2_dev.jsonl"]["not_adopted_alternative"]["arc"]["reference_canonical_sha256"]
    assert FZ.resolve(dmg, "d2.datasets.arc.dev_source.1.sha256") == dmg["d2"]["datasets"]["arc"]["dev_source"][1]["sha256"]
    with pytest.raises(KeyError):
        FZ.resolve(dm, "model.tokenizer.files_sha256.tokenizer")


def test_load_takes_only_the_repository_root():
    """Review Gate ruling on stage B item 9 (IA-1): frozen.load has no protocol_frozen_path / check_working_tree
    parameters; the working-tree comparison of ST12 (2) always runs."""
    import inspect
    assert list(inspect.signature(FZ.load).parameters) == ["repo_root"]
