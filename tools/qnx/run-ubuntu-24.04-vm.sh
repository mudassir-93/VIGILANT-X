#!/usr/bin/env bash
set -euo pipefail

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
vm_dir="${VIGILANT_QNX_VM_DIR:-$script_dir/ubuntu-24.04}"
iso="${UBUNTU_2404_ISO:-$vm_dir/ubuntu-24.04-desktop-amd64.iso}"
disk="$vm_dir/ubuntu-24.04.qcow2"
mode="${1:-run}"

if [[ "$mode" != "install" && "$mode" != "run" ]]; then
  echo "Usage: $0 [install|run]" >&2
  exit 2
fi
if [[ ! -r "$iso" ]]; then
  echo "Official Ubuntu 24.04 Desktop AMD64 ISO not found: $iso" >&2
  echo "Download it from https://releases.ubuntu.com/24.04/ and verify its SHA256 using the published SHA256SUMS." >&2
  exit 2
fi
mkdir -p "$vm_dir"

if [[ ! -e "$disk" ]]; then
  qemu-img create -f qcow2 "$disk" 64G
fi

boot_args=()
if [[ "$mode" == "install" ]]; then
  boot_args=(-cdrom "$iso" -boot order=d)
else
  boot_args=(-boot order=c)
fi

exec qemu-system-x86_64 \
  -name vigilant-x-qnx-dev-ubuntu-24.04 \
  -machine pc-q35-10.2 \
  -accel tcg,thread=multi \
  -cpu max \
  -smp 2 \
  -m 4096 \
  -vga virtio \
  -drive "file=$disk,if=virtio,format=qcow2" \
  "${boot_args[@]}" \
  -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:2224-:22 \
  -vnc 127.0.0.1:1 \
  -display none \
  -monitor stdio
