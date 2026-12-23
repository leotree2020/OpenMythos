#!/usr/bin/env bash
# Dry runs of metrix/e1-v1b/scripts/owner_setup_a100.sh in the CPU container (Implementation Task Order V1.0
# (E1-V1B), part 1, item 4: "在容器里对不需要 GPU 的分支做一次试运行并记录输出"). Host vm (Claude Code cloud container,
# CPU only, no GPU, no nvidia-smi). Every run uses a fresh throw-away HOME under $1, so ~/.bashrc and ~/OpenMythos of
# this container are not touched. Where a branch needs what this container does not have, a test stub is put first
# on PATH (each stub prints that it is a stub):
#   nvidia-smi  prints a header with the given "CUDA Version" (the container has no NVIDIA driver);
#   df          reports 400,000,000 KiB free on / (this container's / has about 54 GB free);
#   claude      prints a version (the container's network refuses downloads.claude.ai, so the real installer cannot
#               run here; run D4 shows that refusal and the script's message).
# The script itself is not changed for the dry runs.
# D1-D5 and D7 run the script as a file (bash owner_setup_a100.sh), as RUNBOOK_A100_V1B.md section 3.0 does. D6 pastes
# into an interactive bash on a real pseudo-terminal (reports/impl/paste_pty.py; readline active; LANG=LC_ALL C or
# C.UTF-8; bracketed paste off or on), after work commit 2 round 1 (code-reviewer MAJOR 1: the earlier D6 fed the text
# from a file without a tty): D6a the one line of RUNBOOK section 3.0 (its URL replaced by a file:// URL of this
# working tree's script: the branch holds the script only once work commit 2 is pushed; the real URL is fetched after
# the push, reports/pushes/impl_wc2_push.txt), 4 combinations, no stub -> the received command equals the line, exit 2;
# D6c the same line with the D7 stubs (LANG=C, no bracketed paste) -> exit 0; D6d the script's full text pasted (not
# the documented way), 4 combinations: is the function bash defined the file's? D6e, for comparison, the round-1
# text of the script (the text of code-reviewer round 1 MAJOR 1, tree 318b3318; never committed, so kept as
# reports/impl/d6e_round1_owner_setup_a100.sh.txt), pasted the same way: with LANG=C and no bracketed paste bash
# defined another function (readline took the bytes of a line that begins with Chinese text for editing keys).
# Whether a pasted text is damaged depends on its bytes; the documented way pastes only the ASCII line of D6a.
# paste_pty.py exits 1 when a check is DIFFERENT. A checks that what the Owner pastes is ASCII only
# (reports/impl/owner_paste_ascii.py).
#   bash setup_dryrun.sh SCRATCH_DIR OUTFILE
set -u
scratch="$1"; out="$2"
here="$(cd "$(dirname "$0")" && pwd)"
script="$here/../../scripts/owner_setup_a100.sh"
logrun="$here/../../../e1-pilot/reports/round5/logrun.sh"
# This container has its own Claude Code on PATH; every run uses PATH without the directories that hold an
# executable "claude", so the install step runs as on a new machine (D4) or finds only the stub (D7).
base_path=""
IFS=: read -r -a dirs <<< "$PATH"
for x in "${dirs[@]}"; do [ -x "$x/claude" ] || base_path="${base_path:+$base_path:}$x"; done

stub_dir() {   # stub_dir NAME CUDA_VERSION|"" BIG_DF(0/1) CLAUDE(0/1)
  local d="$scratch/$1/stubs"; mkdir -p "$d"
  if [ -n "$2" ]; then
    cat > "$d/nvidia-smi" <<EOF
#!/bin/sh
echo "[test stub nvidia-smi: CUDA Version $2]"
case "\$1" in
  --query-gpu=*) echo "name, memory.total [MiB], driver_version"; echo "NVIDIA A100-SXM4-80GB (stub), 81920 MiB, 580.00 (stub)";;
  *) echo "| NVIDIA-SMI 580.00 (stub)     Driver Version: 580.00 (stub)     CUDA Version: $2     |";;
esac
EOF
  fi
  if [ "$3" = 1 ]; then
    cat > "$d/df" <<'EOF'
#!/bin/sh
echo "[test stub df: 400000000 KiB free on /]" >&2
case "$1" in
  -Pk) printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\noverlay 500000000 100000000 400000000 20%% /\n';;
  *) printf 'Filesystem      Size  Used Avail Use%% Mounted on\noverlay         477G   96G  382G  20%% /\n';;
esac
EOF
  fi
  if [ "$4" = 1 ]; then
    printf '#!/bin/sh\necho "0.0.0 (Claude Code) [test stub claude]"\n' > "$d/claude"
  fi
  chmod +x "$d"/* 2>/dev/null || true
  echo "$d"
}

run() {   # run NAME DESCRIPTION STUB_ARGS...
  local name="$1" desc="$2"; shift 2
  local home="$scratch/$name/home"; mkdir -p "$home"
  local d; d="$(stub_dir "$name" "$@")"
  printf '\n### %s: %s\n# HOME=%s; stubs on PATH: %s\n' "$name" "$desc" "$home" "$(ls "$d" | tr '\n' ' ')" >> "$out"
  bash "$logrun" "$out" env HOME="$home" PATH="$d:$base_path" bash "$script"
  printf '# %s: exit=%s\n' "$name" "$?" >> "$out"
}

run D1 "no stub: this container (no nvidia-smi) -> exit 2" "" 0 0
run D2 "stub nvidia-smi with CUDA Version 12.4 -> exit 2" "12.4" 0 0
run D3 "stub nvidia-smi with CUDA Version 13.0; the real df of / (about 54 GB free) -> exit 3" "13.0" 0 0
run D4 "stubs nvidia-smi 13.0 and df 400000000 KiB; real clone, checkout and PATH; real installer download -> exit 5 here (downloads.claude.ai refused by this container's network)" "13.0" 1 0
printf '\n### D5: HOME of D4 again: ~/OpenMythos exists -> exit 4 (no overwrite); PATH line not written twice is shown by D7\n' >> "$out"
bash "$logrun" "$out" env HOME="$scratch/D4/home" PATH="$scratch/D4/stubs:$base_path" bash "$script"
printf '# D5: exit=%s\n' "$?" >> "$out"
run D7 "stubs nvidia-smi 13.0, df 400000000 KiB and claude; real clone, checkout and PATH -> exit 0, the final instructions" "13.0" 1 1
printf '\n### D7b: ~/.bashrc of D7 after the run (the PATH line, written once)\n' >> "$out"
bash "$logrun" "$out" cat "$scratch/D7/home/.bashrc"

v1b="$(cd "$here/../.." && pwd)"
pty_py="$here/paste_pty.py"
printf '\n### A: what the Owner pastes is ASCII only (RUNBOOK section 3.0 code blocks; the command lines the script prints at the end)\n' >> "$out"
bash "$logrun" "$out" python3 "$here/owner_paste_ascii.py" "$v1b"
printf '# A: exit=%s\n' "$?" >> "$out"
mkdir -p "$scratch/D6"
awk '/^### 3\.0 /{s=1} s && /^```/{n++; next} s && n==1' "$v1b/RUNBOOK_A100_V1B.md" > "$scratch/D6/runbook_line.txt"
sed "s#https://raw.githubusercontent.com/leotree2020/OpenMythos/metrix-e1-v1b-protocol-v1/metrix/e1-v1b/#file://$v1b/#" \
  "$scratch/D6/runbook_line.txt" > "$scratch/D6/line.txt"
printf '\n### D6: the line of RUNBOOK section 3.0 (first code block of the section) and the line pasted here (URL -> file://)\n' >> "$out"
bash "$logrun" "$out" cat "$scratch/D6/runbook_line.txt" "$scratch/D6/line.txt"
bash "$logrun" "$out" diff "$scratch/D6/runbook_line.txt" "$scratch/D6/line.txt"
for lang in C C.UTF-8; do
  for br in off on; do
    n="D6a_${lang}_bracketed_${br}"; mkdir -p "$scratch/$n/home"
    printf '\n### %s: the one line pasted on a pty (LANG=%s, bracketed paste %s), no stub -> received == the line; nvidia-smi missing: exit 2; the shell stays open\n' "$n" "$lang" "$br" >> "$out"
    bash "$logrun" "$out" python3 "$pty_py" --lang "$lang" --bracketed "$br" --paste "$scratch/D6/line.txt" \
      --expect-line "$scratch/D6/line.txt" --env HOME="$scratch/$n/home" --env PATH="$base_path"
    printf '# %s: exit=%s\n' "$n" "$?" >> "$out"
  done
done
n=D6c; mkdir -p "$scratch/$n/home"; d="$(stub_dir "$n" "13.0" 1 1)"
printf '\n### D6c: the one line pasted on a pty (LANG=C, bracketed paste off), stubs nvidia-smi 13.0, df 400000000 KiB and claude; real clone, checkout and PATH -> exit 0, the four groups printed\n' >> "$out"
bash "$logrun" "$out" python3 "$pty_py" --lang C --bracketed off --paste "$scratch/D6/line.txt" \
  --expect-line "$scratch/D6/line.txt" --env HOME="$scratch/$n/home" --env PATH="$d:$base_path"
printf '# D6c: exit=%s\n' "$?" >> "$out"
for lang in C C.UTF-8; do
  for br in off on; do
    n="D6d_${lang}_bracketed_${br}"; mkdir -p "$scratch/$n/home"
    printf '\n### %s: the script'"'"'s full text pasted on a pty (LANG=%s, bracketed paste %s; not the documented way), no stub: is the function bash defined the one in the file?\n' "$n" "$lang" "$br" >> "$out"
    bash "$logrun" "$out" python3 "$pty_py" --lang "$lang" --bracketed "$br" --paste "$script" \
      --function metrix_setup --source "$script" --env HOME="$scratch/$n/home" --env PATH="$base_path"
    printf '# %s: exit=%s\n' "$n" "$?" >> "$out"
  done
done
r1="$here/d6e_round1_owner_setup_a100.sh.txt"
printf '\n### D6e: the round-1 text of the script (tree 318b33187b827baefac7b24d9ab53f69ce578357, blob sha256 4d8f2ffe8c21ffb52580bc2acd38b465fcdb1f442dc473822a1815bf9377567c), for comparison\n' >> "$out"
bash "$logrun" "$out" sha256sum "$r1"
for lang in C C.UTF-8; do
  for br in off on; do
    n="D6e_${lang}_bracketed_${br}"; mkdir -p "$scratch/$n/home"
    printf '\n### %s: the round-1 text pasted on a pty (LANG=%s, bracketed paste %s), no stub: is the function bash defined the one in that text?\n' "$n" "$lang" "$br" >> "$out"
    bash "$logrun" "$out" python3 "$pty_py" --lang "$lang" --bracketed "$br" --paste "$r1" \
      --function metrix_setup --source "$r1" --env HOME="$scratch/$n/home" --env PATH="$base_path"
    printf '# %s: exit=%s\n' "$n" "$?" >> "$out"
  done
done
