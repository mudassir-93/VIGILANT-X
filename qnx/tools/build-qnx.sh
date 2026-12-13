#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
repo_root="$(cd -- "$script_dir/.." && pwd)"
env_script="${QNX_ENV_SCRIPT:-}"
target="${QNX_TARGET_TRIPLET:-gcc_ntox86_64}"

if [[ -z "$env_script" ]]; then
  for candidate in \
    /opt/qnx800/qnxsdp-env.sh \
    /opt/qnx/qnxsdp-env.sh \
    /home/*/qnx800/qnxsdp-env.sh \
    /root/qnx800/qnxsdp-env.sh; do
    if [[ -r "$candidate" ]]; then
      env_script="$candidate"
      break
    fi
  done
fi
if [[ -z "$env_script" || ! -r "$env_script" ]]; then
  echo "QNX SDK environment not found. Set QNX_ENV_SCRIPT to the installed qnxsdp-env.sh." >&2
  exit 2
fi

# shellcheck source=/dev/null
source "$env_script"
if ! command -v qcc >/dev/null 2>&1; then
  echo "qnxsdp-env.sh was sourced but qcc is still unavailable." >&2
  exit 2
fi
if [[ -z "${QNX_HOST:-}" || -z "${QNX_TARGET:-}" ]]; then
  echo "QNX_HOST and QNX_TARGET must be set by qnxsdp-env.sh." >&2
  exit 2
fi

echo "QNX_HOST=$QNX_HOST"
echo "QNX_TARGET=$QNX_TARGET"
qcc -V
mkdir -p "$script_dir/build/qnx"
qcc -V"$target" -std=c11 -O2 -Wall -Wextra -Werror -pedantic \
  -I"$script_dir/include" \
  "$script_dir/src/safety_engine.c" \
  "$script_dir/src/qnx_safety_engine_main.c" \
  -lm -o "$script_dir/build/qnx/vigilantx_safety_engine"
echo "Built QNX target $target: $script_dir/build/qnx/vigilantx_safety_engine"
echo "Run this binary with --self-test on an actual QNX 8.0 target to verify QNX execution."

