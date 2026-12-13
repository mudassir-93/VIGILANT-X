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

- Existing files: `backend/` FastAPI scaffold, schemas, mock QNX adapter, advisory risk chain, disabled ML port, tests; `frontend/` React/TypeScript dashboard and test; `qnx/` bounded C safety core, host tests, self-test executable, Makefile, and QNX build script; `tools/qnx/` Ubuntu 24.04 VM launcher and official setup notes; `README.md`; `IMPLEMENTATION_PLAN.md`; `LICENSE` (Apache-2.0).
- The backend currently handles a single vehicle frame at a time. Multi-vehicle scenario orchestration, durable event storage, authentication, production V2X security/protocols, and actual model inference are incomplete.
- The new `qnx/` core performs bounded GPS/IMU/V2V freshness and range checks, CPA/collision-radius TTC analysis, and clear/caution/warning/imminent state classification. It performs no heap allocation, I/O, networking, or vehicle actuation. Its 10 host tests and host self-test pass. The output explicitly says `runtime=host-simulation qnx_execution=false`; this is not a QNX build or run.
- On `feat/qnx-runtime-integration`, the FastAPI advisory V2V agent now filters unauthenticated, stale (>1 s relative to frame time), future-dated, and incomparable timezone-naive/aware peer observations. This is a provisional simulation freshness limit; production clock trust and threshold approval remain open. Added stale/future tests; `compileall` passed, but pytest is unavailable so these tests have not run.
- No `qcc`, `QNX_HOST`, `QNX_TARGET`, `qnxsdp-env.sh`, `mkqnximage`, SDK mount, or QNX image was found in the workspace/common SDK paths. The QNX build script is present and correctly stops when the SDK environment is unavailable.
- Docker CLI exists, but Docker API access is denied in this session. QNX-in-Docker inspection/build is blocked until the daemon or SDK mount is exposed.
- Host: x86_64 Ubuntu 26.04.1, 4 vCPU, 8 GiB RAM. QNX SDP 8.0.6 documentation lists Ubuntu 22.04/24.04 and RHEL 9 supported host versions. Do not install onto Ubuntu 26.04.
- QEMU 10.2.1 is installed; `pc-q35-10.2` and TCG were verified. `/dev/kvm` is absent. A QEMU TCG control-process smoke test passed, but no guest image was booted.
- QNX license is owner-reported as deployed. SDK not found locally; no activation was attempted. Do not distribute QNX SDK/images/license materials.
- Python/npm dependencies are not installed and external DNS/package access failed on the last attempt. Backend/frontend full tests and frontend build are authored but were not runnable.
- `.git` in the workspace is an empty, read-only directory. GitHub integration is available through the connected GitHub tools; use it if local Git cannot write here. Never force-push or replace remote history.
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

- `main`: public, reviewable milestone baseline only.
- `feat/<milestone>`: active feature work; first planned branch is `feat/qnx-safety-core`.
- Keep commits scoped and meaningful, e.g. `docs: publish project baseline`, `feat(qnx): add bounded collision risk core`, `test(qnx): cover TTC and stale sensor cases`.
- Before creating/updating a remote ref, inspect its current SHA and use a fast-forward/expected-SHA update. Never force-push.
- `.git` is not writable in the current mounted workspace; connected GitHub API commit/tree/ref operations are an acceptable route until the repo is remounted with writable Git metadata.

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

1. Continue on `feat/qnx-runtime-integration` for V2V/scenario work and SDK/target integration when the existing licensed environment is exposed; use expected-SHA non-force updates.
2. The current public main snapshot includes the bounded C engine and its host verification. The feature branch includes follow-on V2V freshness filtering. Do not claim target success until QNX cross-compilation is verified.
3. Ask the owner to expose the existing supported-host SDK/container mount if it remains unavailable; do not reinstall or request credentials.
4. Build with QNX SDP 8.0 and run on an official QNX x86_64 QEMU image once the SDK and license-approved image are accessible. Record exact evidence.
5. Add multi-vehicle simulation, backend/display fields for peer distance/direction/TTC/QNX runtime mode, then a 3-minute demo plan/video.
6. Retry backend/frontend tests only once dependencies are available; record blocked test commands accurately.
7. Obtain written QNX clarification on non-commercial license compatibility with hackathon submission/prize terms before asserting eligibility.
8. Update the implementation plan, this prompt, README, and GitHub commits after each milestone.
