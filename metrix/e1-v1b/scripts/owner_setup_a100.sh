#!/usr/bin/env bash
# METRIX E1-V1B: the Owner's one-paste setup on a freshly rented A100 machine (RUNBOOK_A100_V1B.md, sections 1, 3.0
# and 3.1; Implementation Task Order V1.0 (E1-V1B), part 1, item 4).
#
# Use: run it as a file, `bash owner_setup_a100.sh`. The Owner pastes one ASCII line (RUNBOOK_A100_V1B.md section
# 3.0) that downloads this file from the branch and runs it so. Do not paste this file's text into a terminal: an
# interactive bash reads pasted text through readline, which in a non-UTF-8 locale without bracketed paste takes the
# bytes of Chinese text for editing keys, so the shell can run other text than the file; whether it does depends on
# the bytes (reports/impl/setup_dryrun.txt: D6e, the round-1 text of this file, was damaged so; D6d, this text, was
# not). For the same reason the command lines printed at the end are ASCII only.
# It: installs tmux, git and curl (only the missing ones); prints nvidia-smi and df -h /; exits non-zero with a Chinese
# message when the CUDA Version is below 13.0 or / has less than 300 GB free; clones the repository (not shallow) and
# checks out the branch; puts ~/.local/bin on PATH (~/.bashrc); installs Claude Code (the official installer).
# It holds and asks for no token, e-mail or key. The git identity and the push credential are entered by the Owner
# after the script ends; the script prints those commands verbatim at the end.
#
# The work runs in a subshell (metrix_setup), so a failure exits only the subshell: when the file is pasted into an
# interactive shell, that shell stays open. Run as a file, the script exits with the subshell's status. Its stdin is
# /dev/null, so no step can read the rest of a pasted text.
# Exit codes: 0 done; 2 no usable NVIDIA driver or CUDA Version < 13.0; 3 less than 300 GB free on /; 4 clone or
# checkout; 5 Claude Code installation; 10 tmux, git or curl cannot be installed.

metrix_setup() (
  set -euo pipefail
  REPO_URL="https://github.com/leotree2020/OpenMythos.git"
  BRANCH="metrix-e1-v1b-protocol-v1"
  DEST="$HOME/OpenMythos"
  MIN_CUDA_MAJOR=13          # CUDA Version >= 13.0 (torch 2.11.0 of requirements.lock is built on CUDA 13.0)
  MIN_FREE_GB=300            # free space on / in GB (10^9 bytes); RUNBOOK_A100_V1B.md section 1
  MARK="# METRIX E1-V1B (owner_setup_a100.sh): Claude Code on PATH"

  say() { printf '\n== %s\n' "$*"; }
  fail() { printf '\n错误：%s\n' "$1" >&2; exit "$2"; }

  say "开始：$(date -u '+%Y-%m-%dT%H:%M:%SZ')，主机 $(hostname)，用户 $(id -un)"

  say "1/6 安装 tmux、git、curl（只装缺少的）"
  missing=()
  for p in tmux git curl; do command -v "$p" >/dev/null 2>&1 || missing+=("$p"); done
  if [ "${#missing[@]}" -gt 0 ]; then
    command -v apt-get >/dev/null 2>&1 \
      || fail "找不到 apt-get，无法安装 ${missing[*]}。请换用 Ubuntu 或 Debian 的镜像，或报告 Owner。" 10
    sudo_cmd=()
    [ "$(id -u)" -eq 0 ] || sudo_cmd=(sudo)
    "${sudo_cmd[@]}" env DEBIAN_FRONTEND=noninteractive apt-get update -y \
      || fail "apt-get update 失败（见上）。报告 Owner。" 10
    "${sudo_cmd[@]}" env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates "${missing[@]}" || fail "apt-get install ${missing[*]} 失败（见上）。报告 Owner。" 10
  else
    echo "都已安装"
  fi
  for p in tmux git curl; do
    command -v "$p" >/dev/null 2>&1 || fail "安装之后仍找不到 $p。报告 Owner。" 10
  done
  tmux -V
  git --version
  curl --version | sed -n 1p

  say "2/6 GPU 与驱动：nvidia-smi"
  command -v nvidia-smi >/dev/null 2>&1 \
    || fail "找不到 nvidia-smi：这台机器没有可用的 NVIDIA 驱动。不要自行安装驱动：停止，退租，报告 Owner。" 2
  smi="$(nvidia-smi 2>&1)" \
    || { printf '%s\n' "$smi"; fail "nvidia-smi 运行失败（见上）。停止，退租，报告 Owner。" 2; }
  printf '%s\n' "$smi"
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv || true
  cuda="$(printf '%s\n' "$smi" | sed -n 's/.*CUDA Version: *\([0-9][0-9]*\.[0-9][0-9]*\).*/\1/p' | sed -n 1p)"
  [ -n "$cuda" ] || fail "无法从 nvidia-smi 的输出中读出 CUDA Version。停止，退租，报告 Owner。" 2
  if [ "${cuda%%.*}" -lt "$MIN_CUDA_MAJOR" ]; then
    fail "nvidia-smi 显示的 CUDA Version 为 ${cuda}，低于 ${MIN_CUDA_MAJOR}.0（requirements.lock 中的 torch 2.11.0 需要支持 CUDA 13.0 的驱动）。不要自行安装驱动或 CUDA：停止，退租，换一台 CUDA Version >= 13.0 的机器，报告 Owner。" 2
  fi
  echo "CUDA Version ${cuda} >= ${MIN_CUDA_MAJOR}.0：通过"

  say "3/6 根分区的可用空间：df -h /"
  df -h /
  avail_kb="$(df -Pk / | awk 'NR == 2 {print $4}')"
  case "$avail_kb" in ''|*[!0-9]*) fail "无法从 df 的输出中读出根分区的可用空间。报告 Owner。" 3 ;; esac
  avail_bytes=$((avail_kb * 1024))
  avail_gb=$((avail_bytes / 1000000000))
  if [ "$avail_bytes" -lt $((MIN_FREE_GB * 1000000000)) ]; then
    fail "根分区 / 的可用空间约 ${avail_gb} GB（${avail_bytes} 字节），少于 ${MIN_FREE_GB} GB（RUNBOOK_A100_V1B.md 第 1 节）。停止，退租，换一台 Container disk 更大的机器（镜像本身也占用空间，建议 Container disk >= 350 GB），报告 Owner。" 3
  fi
  echo "根分区可用约 ${avail_gb} GB >= ${MIN_FREE_GB} GB：通过"

  say "4/6 克隆仓库（非浅克隆）并检出 ${BRANCH}"
  if [ -e "$DEST" ]; then
    fail "${DEST} 已存在：本脚本不覆盖已有的目录或克隆。确认它是否为本次要用的克隆后报告 Owner。" 4
  fi
  git clone "$REPO_URL" "$DEST" || fail "git clone ${REPO_URL} 失败（见上）。报告 Owner。" 4
  git -C "$DEST" checkout "$BRANCH" || fail "git checkout ${BRANCH} 失败（见上）。报告 Owner。" 4
  [ "$(git -C "$DEST" rev-parse --is-shallow-repository)" = "false" ] || fail "${DEST} 是浅克隆。报告 Owner。" 4
  echo "分支 $(git -C "$DEST" branch --show-current)；HEAD $(git -C "$DEST" rev-parse HEAD)"
  git -C "$DEST" log -1 --format='%cd %s' --date=iso-strict

  say "5/6 把 ~/.local/bin 写入 PATH（~/.bashrc）"
  touch "$HOME/.bashrc"
  if grep -qxF "$MARK" "$HOME/.bashrc"; then
    echo "${HOME}/.bashrc 中已有这一行，不重复写入"
  else
    # shellcheck disable=SC2016  # $HOME and $PATH are expanded when ~/.bashrc is read, not here
    printf '\n%s\nexport PATH="$HOME/.local/bin:$PATH"\n' "$MARK" >> "$HOME/.bashrc"
    echo "已写入 ${HOME}/.bashrc"
  fi
  # shellcheck disable=SC2030  # PATH is meant for this subshell (the install check); ~/.bashrc carries it on
  export PATH="$HOME/.local/bin:$PATH"

  say "6/6 安装 Claude Code（官方安装脚本 https://claude.ai/install.sh）"
  if command -v claude >/dev/null 2>&1; then
    echo "已安装：$(command -v claude)"
  else
    installer="$(mktemp)"
    curl -fsSL https://claude.ai/install.sh -o "$installer" \
      || fail "下载 Claude Code 的安装脚本失败（见上；需要能访问 claude.ai 与 downloads.claude.ai）。报告 Owner。" 5
    bash "$installer" || fail "Claude Code 的安装脚本以非 0 退出（见上）。报告 Owner。" 5
    rm -f "$installer"
  fi
  command -v claude >/dev/null 2>&1 || fail "安装之后在 PATH 中找不到 claude。报告 Owner。" 5
  claude --version || fail "claude --version 失败（见上）。报告 Owner。" 5

  say "完成。接下来由 Owner 自己输入下面四组命令（本脚本不保存、不要求任何 token、邮箱或密钥）"
  cat <<EOF

(说明) 命令行都只含 ASCII 字符；以 "(" 或空格开头的行是说明，不要粘贴。四组分四次粘贴，上一组结束之后再粘贴下一组。

(1) git 身份与凭据缓存。先把尖括号中的占位改成 GitHub 用户名与提交用的邮箱；凭据只缓存在内存中 7 天，机器终止后即消失。

cd ~/OpenMythos
git config user.name "<github-user-name>"
git config user.email "<commit-email>"
git config --global credential.helper 'cache --timeout=604800'

(2) 推送凭据。这一行单独粘贴，后面不要接着粘贴别的行（提示出现时，接着粘贴的行会被当作用户名或密码读走）。
    提示 Username 时输入 GitHub 用户名；提示 Password 时粘贴对 leotree2020/OpenMythos 有 Contents 写权限的
    personal access token（屏幕上不显示）。最后一行应为 "Everything up-to-date" 或列出将推送的分支，且没有 error。

git push --dry-run origin ${BRANCH}

(3) 进入 tmux。

source ~/.bashrc
tmux new -s metrix

(4) 在 tmux 中启动 Claude Code（第一次启动时按提示登录）。

cd ~/OpenMythos && claude

(5) 然后把本次的运行指令交给 Claude Code（Executor），从 RUNBOOK_A100_V1B.md 第 3.0 节的变量文件与第 3.1 节的核对开始。
EOF
)

metrix_setup </dev/null     # stdin closed: no step reads the rest of a pasted text or waits for input
metrix_setup_rc=$?
if [ "$metrix_setup_rc" -eq 0 ]; then
  echo "owner_setup_a100.sh: 完成"
  # shellcheck disable=SC2031  # this is the caller's own PATH (pasted into a shell), not the subshell's
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH" ;; esac
else
  echo "owner_setup_a100.sh: 未完成（退出码 ${metrix_setup_rc}）；见上面的「错误：」一行" >&2
fi
# Run as a file (bash owner_setup_a100.sh) or from a pipe: exit with the setup's status. Pasted into an interactive
# shell: do not exit (that would close the Owner's terminal); the status is in metrix_setup_rc.
if [ "${BASH_SOURCE[0]:-}" = "$0" ] || [[ $- != *i* ]]; then
  exit "$metrix_setup_rc"
fi
