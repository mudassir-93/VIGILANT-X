# QNX 8.0.6 developer environment

## Current status

- This host is Ubuntu 26.04.1 x86_64, which is outside the QNX SDP 8.0.6 supported host list.
- No `qcc`, `QNX_HOST`, `QNX_TARGET`, `qnxsdp-env.sh`, `mkqnximage`, SDK directory, or target image was found in the workspace or common SDK paths.
- The owner reports that the QNX SDP 8.0 Perpetual Developer License (Non-Commercial Single-User) is deployed to their myQNX account. This environment cannot inspect that account, and no activation was attempted.
- The Docker CLI is installed, but its daemon API is inaccessible; existing containers, images, and SDK mounts cannot be inspected from this session.
- Official QNX documentation says QEMU + x86_64 is supported for generated virtual images on Ubuntu hosts. It uses `mkqnximage`; QNX images must come from a licensed QNX installation.
- Do not reinstall or duplicate an existing SDK. First expose the existing supported-host install or SDK container to this workspace. No credentials or license materials are needed in source control.

## VIGILANT-X C core

The prototype C core now lives in [`../../qnx/`](../../qnx/), with host tests and a guarded QNX build script. Run `make -C qnx host-test` for host-only verification. To build the QNX x86_64 executable when the existing SDK is available, set `QNX_ENV_SCRIPT=/absolute/path/to/qnxsdp-env.sh` and run `make -C qnx qnx-build`. That build has not yet been run here.

## Isolated Ubuntu 24.04 VM

The launcher uses QEMU 10.2.1's versioned `pc-q35-10.2` machine, TCG software emulation, 2 vCPUs, 4 GiB RAM, a sparse 64 GiB qcow2 disk, user networking, and localhost-only VNC/SSH forwarding. It does not require KVM. The VM itself is not created or booted until an ISO is provided.

1. Download the Ubuntu 24.04 Desktop AMD64 ISO from [Ubuntu's official 24.04 release page](https://releases.ubuntu.com/24.04/).
2. Verify its SHA256 against the official `SHA256SUMS` file on that release page.
3. Place it at `tools/qnx/ubuntu-24.04/ubuntu-24.04-desktop-amd64.iso` or set `UBUNTU_2404_ISO`.
4. Start the installer with `tools/qnx/run-ubuntu-24.04-vm.sh install`.
5. Connect a VNC client to `127.0.0.1:5901` on the QEMU host, install Ubuntu Desktop, and shut the guest down after installation.
6. Start the installed guest with `tools/qnx/run-ubuntu-24.04-vm.sh run`. The guest SSH port is forwarded to `127.0.0.1:2224` after OpenSSH Server is installed in the guest.
7. In the guest, download the Linux QNX Software Center only from the official [QNX Download Center](https://www.qnx.com/download/), then install it according to QNX's installation note. Sign in using the authorized user's myQNX account, confirm the valid SDP 8 license has been deployed/accepted, and install QNX SDP 8.0.6 as a new baseline with the Conservative update policy.

QEMU runs with TCG here and will be substantially slower than hardware acceleration. The QNX Software Center and toolchain workload may be slow within the 4 GiB/2-vCPU guest. If the guest is unusable, use an approved dedicated Ubuntu 24.04 x86_64 host; do not move the SDK install to the unsupported Ubuntu 26.04 host.

## QNX x86_64 QEMU target recipe

After SDP 8.0.6 is licensed and installed inside Ubuntu 24.04:

```bash
source /path/to/qnx-install/qnxsdp-env.sh
mkdir -p "$HOME/vigilant-x-qnx-image"
cd "$HOME/vigilant-x-qnx-image"
mkqnximage --type=qemu --arch=x86_64
mkqnximage --build
mkqnximage --run
```

The first command generates a QNX image using the official installed SDK; the later commands build and run it. The QNX documentation's QEMU target table lists Ubuntu + x86-64 as a supported combination. This workspace currently has neither that SDK nor a QNX image, so this recipe has not been run. Confirm the generated launch command uses TCG (`-accel tcg`) on a host without `/dev/kvm`; retain `output/qemu.out` for headless boot diagnostics. The QEMU virtual target is for functional development only, not safety certification or real-time timing evidence.

## Environment access needed

The engineer environment must expose the already installed SDK without copying its proprietary files into this public repository. Preferred options:

1. Start the existing QNX-enabled container or supported-host VM with the SDK installation persistent and the workspace mounted. Grant this session access to its Docker socket/mount, or run the QNX build there.
2. Set `QNX_ENV_SCRIPT` to the installed `qnxsdp-env.sh` and make the QNX compiler/tool utilities available to the build script.
3. Provide only the non-secret build evidence: SDP version, `QNX_HOST`, `QNX_TARGET`, `qcc -V`, `mkqnximage --help=brief`, the QNX target architecture, and build output. Do not send credentials, activation keys, license files, or tokens.

The isolated Ubuntu 24.04 VM section above remains a fallback only if inspection confirms no persistent SDK installation exists; do not use it to duplicate an existing installation.

Until a QNX build and target run are verified, the backend's `MockSafetyEngineAdapter` remains host-only. The API explicitly reports `qnx_execution: false` and `adapter_mode: mock`; host GCC output is not QNX evidence.
