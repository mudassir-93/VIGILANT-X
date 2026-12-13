# VIGILANT-X — Project Handoff and Resume Prompt

Use this file to resume work in a later Codex session. It records the project decisions, verified state, blockers, and next steps. Read it and `IMPLEMENTATION_PLAN.md` before editing. Preserve existing files and Git history.

## Resume prompt

> Continue the existing VIGILANT-X Automotive & Mobility hackathon project in `/workspace/VIGILANT-X`. Do not start over. Inspect the current workspace and Git status first. Keep QNX 8 as the intended deterministic local safety authority; AI/ML and V2V analysis are advisory, and the system must never command vehicle braking, steering, or actuation. GPS and IMU are primary inputs; vision is supplementary. Use relevant installed skills for architecture, security, backend, frontend, ML, testing, Git, and documentation. Preserve user changes, test each implementation, update this file and `IMPLEMENTATION_PLAN.md`, and push meaningful commits to the existing feature branch without force-pushing. Never claim QNX compilation or execution without verified `qcc` output and target evidence. Never request, store, or commit credentials, QNX license material, or proprietary SDK files.

## Project identity and architecture

- Project: **VIGILANT-X**, QNX Global Hackathon 2026, Automotive & Mobility.
- Workspace: `/workspace/VIGILANT-X`.
- GitHub: <https://github.com/mudassir-93/VIGILANT-X>.
- `main` is the public baseline. Active work is on `feat/qnx-runtime-integration`.
- QNX 8 is the intended final deterministic safety authority. The current portable C engine is only host-tested; do not present it as QNX execution.
- Python/FastAPI provides orchestration, telemetry ingestion, WebSockets, V2V analysis, and advisory risk coordination.
- React/TypeScript provides the engineering dashboard and command center.
- GPS and IMU are primary sensor inputs. YOLO/computer vision is supplementary.
- The hybrid evidence chain and adaptive risk assessment are advisory. No direct brake, steering, or other actuator interface exists.
- V2V protocol and simulation interfaces should remain modular. Current data and thresholds are simulation only.

## Current implementation

- `qnx/`: bounded C collision-risk/TTC safety core, fixed-size inputs, host tests, host self-test, Makefile, guarded QNX build script. It does no network/device I/O or actuation.
- `backend/`: FastAPI health, telemetry, vehicle/event endpoints, WebSocket fleet snapshots, bounded in-memory telemetry registry, GPS/IMU/V2V schemas, closest-approach/TTC risk evidence, mock safety adapter, synthetic advisory model, and two-vehicle crossing demo.
- `frontend/`: React/TypeScript live dashboard, vehicle/sensor/V2V/risk/event displays, snapshot validation, reconnect behavior, and component tests.
- `.github/workflows/ci.yml`: backend tests, frontend test/build/audit, and portable C host checks.
- `LICENSE`: Apache-2.0 applies to VIGILANT-X project source only; it does not license QNX materials.
- `tools/qnx/`: QEMU VM launcher and QNX setup guidance. Machine-specific VM/download artifacts are ignored and are not GitHub deliverables.
- `IMPLEMENTATION_PLAN.md`: original architecture/decisions and chronological execution record.

## Verified state and recovery findings (2026-12-13)

- Current host: Ubuntu 26.04.1 x86_64, 4 vCPU, 8 GiB RAM. This is outside QNX SDP 8.0.6's supported host list; do not install QNX SDP on this host.
- QEMU 10.2.1 is installed. `pc-q35-10.2` and TCG work; `/dev/kvm` is unavailable. The launcher uses TCG, 2 vCPUs, 4 GiB RAM, `-cpu max`, and Virtio display. A QMP startup/shutdown smoke check passed; this did not boot an OS.
- Docker daemon is accessible and has no containers or images.
- No `qcc`, `qnxsdp-env.sh`, `QNX_HOST`, `QNX_TARGET`, QNX Software Center, or QNX target image was found. `make -C qnx qnx-build` fails closed with the explicit SDK-environment-not-found message. No QNX build or runtime has been verified.
- The owner reports a QNX SDP 8.0 Perpetual Developer Non-Commercial Single-User license in their myQNX account. Any authentication or license acceptance must be done by the owner in the official QNX Software Center. Do not ask them to send secrets or license keys.
- This sandbox contains ignored Ubuntu setup/download artifacts. `qemu-img info` showed the 64 GiB qcow2 VM disk is blank (only 196 KiB allocated); no Ubuntu VM has been installed. The Ubuntu server cloud image is only a generic Ubuntu image, not QNX. No SDK or QNX work is inside these artifacts.
- Git branches and reflog were inspected; GitHub has `main` and `feat/qnx-runtime-integration`, with no additional QNX-work branch. No QNX installation/build artifacts or recoverable QNX implementation commits were found in the workspace or Git history. The earlier QNX work the owner remembers from another sandbox is not accessible here; recover it from that still-available sandbox/session or an exported copy if possible. Do not claim it was recovered.
- Latest pushed commit: `ab6ee25` (`chore(qemu): tune Ubuntu guest for TCG`) on `feat/qnx-runtime-integration`. The local branch matched `origin/feat/qnx-runtime-integration` and was clean at the last check. `main` remains at the public baseline; do not merge it without the owner's direction.
- Project milestone commits on the feature branch include `a35a454` (multi-vehicle collision demo), `5635e1d` (documentation/status), and `ab6ee25` (QEMU launcher tuning).

## Tests and demo

- Backend: 24 pytest tests passed; Python compileall passed. One upstream Starlette/httpx deprecation warning was reported.
- Frontend: 2 Vitest tests passed; TypeScript/Vite production build passed; `npm audit --audit-level=moderate` found 0 vulnerabilities.
- Portable C engine: 10 host tests and host self-test passed. Output explicitly labels `runtime=host-simulation` and `qnx_execution=false`.
- End-to-end local demo ran two simulated vehicles through FastAPI WebSocket telemetry for 18 frames. Advisory risk increased as TTC fell to zero; API reported `adapter_mode=mock` and `qnx_execution=false`. No real sensors, QNX target, or vehicle actuation were involved.
- Python dependency audit was not run. CI workflow YAML was not independently parsed in the previous session; GitHub Actions should be checked after its push run.
- Re-run tests after changing code; the above results describe the prior verified commit, not future changes.

## QNX requirements and next actions

1. If the old sandbox/session still exists, retrieve its QNX source, logs, and build artifacts from there; inspect them before merging. Otherwise continue from current tracked code without implying that missing work was recovered.
2. Use an isolated supported Ubuntu 24.04 x86_64 environment. The official Ubuntu ISO/VM artifacts are local ignored files and may disappear when a sandbox ends; the launcher/docs are tracked. Do not commit Ubuntu images, proprietary SDK files, QNX license materials, or credentials.
3. The owner must install/use the official QNX Software Center and complete myQNX authentication/license prompts personally. Use only official QNX downloads.
4. Verify the actual SDP version, `qnxsdp-env.sh`, `QNX_HOST`, `QNX_TARGET`, `qcc -V`, target utilities, headers/libraries, target architecture, and `mkqnximage` before claiming SDK setup.
5. Cross-compile the existing C safety core with QNX `qcc`, then generate and boot an official QNX x86_64 QEMU image where feasible. Keep host simulation separate from QNX evidence. TCG is slow and provides no production timing or safety-certification evidence.
6. Continue backend/dashboard/V2V work with tests. Current backend storage is volatile and local-process only; production authentication, durable storage, secure radio interoperability, real sensor integration, and ML trained/validated on real data remain incomplete.
7. Before hackathon submission, verify the current event rules and obtain written QNX clarification on non-commercial-license compatibility with the event/prizes. A public under-three-minute demo video and genuine QNX build/run evidence are still outstanding.
8. Update this file and `IMPLEMENTATION_PLAN.md`, commit meaningful milestones, and push normally to `feat/qnx-runtime-integration`. Never force-push or include ignored setup artifacts.

## Useful commands

```bash
# Backend
cd backend
.venv/bin/python -m pytest -q tests

# Frontend
cd frontend
npm test && npm run build && npm audit --audit-level=moderate

# Portable C core (host only)
cd ..
make -C qnx clean host-test host-self-test

# QNX build only after verifying a real SDK installation
QNX_ENV_SCRIPT=/absolute/path/to/qnxsdp-env.sh make -C qnx qnx-build

# VM launcher; the owner must complete interactive OS installation and QNX account actions
tools/qnx/run-ubuntu-24.04-vm.sh install
```
