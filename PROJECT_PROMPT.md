# VIGILANT-X Project Control Prompt

Use this file to resume work with Codex CLI or another engineering agent. It records the project, operating rules, current state, and next steps so the owner does not need to reconstruct context from chat.

## Resume prompt

> Continue the existing VIGILANT-X project in `/workspace/VIGILANT-X`; do not start over or replace its architecture. Read this file, `IMPLEMENTATION_PLAN.md`, and the relevant source/docs before editing. The project is for the QNX Global Hackathon 2026, Automotive & Mobility. Keep QNX 8 as the deterministic local safety authority; never give AI direct brake, steering, or actuation authority. GPS and IMU are primary, vision is supplementary, and ML/V2V results are advisory. Inspect the actual host, repository, SDK, containers, and tests before acting. Preserve remote history, use a feature branch for each reviewable milestone, run the available tests, document any tests blocked by missing dependencies, and never claim QNX compilation/runtime without verifying it. Do not request credentials or put tokens, QNX licenses, or SDK files in the repository. Update `IMPLEMENTATION_PLAN.md` and this file as work progresses.

## Identity and repository

- Project: **VIGILANT-X**
- Event: **QNX Global Hackathon 2026**
- Category: **Automotive & Mobility**
- Workspace: `/workspace/VIGILANT-X`
- GitHub: <https://github.com/mudassir-93/VIGILANT-X>
- QNX SDP 8.0 Perpetual Developer License, Non-Commercial Single-User: owner reports it is deployed to their myQNX account. Do not ask for credentials or license materials.
- Primary engineer: Codex CLI. Secondary review: Kilo CLI when installed and usable.

## Architecture that must remain in force

1. QNX 8 is the local deterministic safety authority. It owns safety-state decisions and bounded collision-risk/TTC logic.
2. VIGILANT-X does not directly control vehicle braking or steering. AI/ML is advisory and cannot override deterministic QNX decisions.
3. Backend: Python + FastAPI, WebSocket telemetry, orchestration, V2X services, and advisory risk coordination.
4. Dashboard: React + TypeScript command center for vehicle/system state, sensors, risk/TTC, V2X, AI provenance, QNX status, events, and alerts.
5. Primary sensors are GPS and IMU. YOLO/computer vision is supplementary. V2V uses a modular vehicle-message interface suitable for simulated peers and later compatible devices.
6. AI design: hybrid specialized agents, an ordered evidence chain, and bounded adaptive risk assessment. Model output stays advisory.
7. Clearly label host mocks and QEMU as simulation. Do not claim hardware, sensor, real-time, or QNX execution without evidence.

## Current implementation and environment (last inspected: 2026-12-13)

- Existing files include the FastAPI service, bounded sensor/V2V schemas, mock QNX adapter, advisory risk chain, synthetic ML artifact/trainer, multi-vehicle scenario, WebSocket fleet/event registry, React/TypeScript command center, QNX portable C safety core and host tests, CI, official Ubuntu 24.04 VM launcher, docs, and Apache-2.0 project license.
- The backend accepts multiple vehicle frames, publishes fleet snapshots over WebSocket, records bounded in-memory events, calculates V2V closest-approach/TTC evidence, and runs a synthetic two-vehicle intersection demo. Storage is volatile and local to one process. Authentication, production V2X security/protocols, hardware integration, and real trained data remain incomplete.
- The new `qnx/` core performs bounded GPS/IMU/V2V freshness and range checks, CPA/collision-radius TTC analysis, and clear/caution/warning/imminent state classification. It performs no heap allocation, I/O, networking, or vehicle actuation. Its 10 host tests and host self-test pass. The output explicitly says `runtime=host-simulation qnx_execution=false`; this is not a QNX build or run.
- V2V risk analysis filters unauthenticated, stale (>1 s relative to frame time), future-dated, and incomparable timezone-naive/aware peer observations. Freshness/collision thresholds remain provisional simulation values. The synthetic logistic-regression artifact is advisory-only, trained on synthetic data; metrics do not establish road safety performance.
- No `qcc`, `QNX_HOST`, `QNX_TARGET`, `qnxsdp-env.sh`, `mkqnximage`, SDK mount, or QNX image was found in the workspace/common SDK paths. The QNX build script is present and correctly stops when the SDK environment is unavailable.
- Docker daemon access is available, but there are no containers or images, so no SDK container/mount is present.
- Host: x86_64 Ubuntu 26.04.1, 4 vCPU, 8 GiB RAM. QNX SDP 8.0.6 documentation lists Ubuntu 22.04/24.04 and RHEL 9 supported host versions. Do not install onto Ubuntu 26.04.
- QEMU 10.2.1 is installed; `pc-q35-10.2` and TCG were verified. `/dev/kvm` is absent. A QEMU TCG control-process smoke test passed, but no guest image was booted.
- QNX license is owner-reported as deployed. SDK not found locally; no activation was attempted. Do not distribute QNX SDK/images/license materials.
- Python and npm dependencies were installed for validation. Latest local checks: backend 24 passed; frontend 2 passed, production build succeeded, and npm audit reported zero vulnerabilities. The demo was exercised over a local WebSocket. See the latest execution record in IMPLEMENTATION_PLAN.md.
- Git metadata is writable in the workspace. The public GitHub repo has `main` and the active `feat/qnx-runtime-integration` branch. Current implementation changes are local on that feature branch; inspect status and remote before commit/push, preserve history, and never force-push.
- GitHub repository is public. A README initialization commit and full project snapshot are published to `main`; the full snapshot commit is `07212f86f9710132baebf619a8704e0c5859c392`. The snapshot contains LICENSE, project prompt, implementation plan, backend/frontend, QNX C core/build scripts, and QNX setup docs. Key remote files were fetched back and verified. `feat/qnx-runtime-integration` was created from `main` for the next work. Preserve history and recheck refs before every update.
- Kilo CLI 7.8.40 is installed. A read-only review was attempted with temporary state directories but timed out after 45 seconds before returning review findings; record this as unavailable review, not a pass.
- `LICENSE` now contains Apache License 2.0 for VIGILANT-X project contributions, copyright 2026 VIGILANT-X contributors. This license does not cover QNX SDK/runtime materials. The owner authorized choosing a project license; Apache-2.0 was selected for its patent grant. QNX non-commercial licensing versus hackathon prize/submission terms remains unresolved and requires written QNX confirmation before entry or prize acceptance.

## QNX hackathon requirements

- QNX-specific source and build instructions must show a genuine QNX 8.0 target build/run. Host GCC checks are useful but are not QNX evidence.
- Document exact SDP version, compiler/target variant, headers/libs, target image, build command, run target, and logs when verified.
- No target SDK, license files, target image, activation material, or private environment files belong in Git.
- Use the official QNX Software Center / QNX downloads only. If the existing SDK is unavailable, ask the owner to expose its supported-host VM or Docker SDK mount; do not reinstall if a persistent installation is available.
- Official hackathon rules require a public code repo with a detectable open-source license; QNX 8.0 build/run evidence; build instructions; and a public demo video under 3 minutes. Check exact event/category requirements again before submission.

## Branch and commit workflow

- `main`: public baseline. `feat/qnx-runtime-integration`: active reviewable development branch.
- `feat/<milestone>`: active feature work; first planned branch is `feat/qnx-safety-core`.
- Keep commits scoped and meaningful, e.g. `docs: publish project baseline`, `feat(qnx): add bounded collision risk core`, `test(qnx): cover TTC and stale sensor cases`.
- Before creating/updating a remote ref, inspect its current SHA and use a fast-forward/expected-SHA update. Never force-push.
- Local Git is writable. Use normal fast-forward pushes only; never overwrite remote history.

## Run commands

Backend, after dependencies can be installed:

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
uvicorn vigilant_x.main:app --reload
```

Frontend, after npm dependencies are available:

```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

QNX setup notes: `tools/qnx/README.md`. Isolated Ubuntu VM launcher: `tools/qnx/run-ubuntu-24.04-vm.sh`. Run QNX commands only after the SDK and target are detected.

## Next actions

1. Install Ubuntu 24.04 in the isolated QEMU guest if an interactive VNC display is available; owner performs QNX Software Center authentication and license acceptance personally.
2. Verify the actual qnxsdp-env.sh, QNX_HOST, QNX_TARGET, qcc -V, target utilities, and mkqnximage; then cross-compile the existing safety core and record genuine output. No QNX target result is verified yet.
3. Build and boot the generated QNX x86_64 QEMU image if licensed SDK access allows; document TCG limits and retain logs.
4. Add durable storage and authenticated production V2X transport before any non-local deployment.
5. Prepare a sub-3-minute demo video with genuine QNX evidence.
6. Obtain written QNX clarification on non-commercial license compatibility with hackathon submission/prize terms before asserting eligibility.
7. Update this prompt, IMPLEMENTATION_PLAN.md, README, and GitHub commits after each verified milestone.
