# VIGILANT-X

VIGILANT-X is an early engineering foundation for local safety monitoring, telemetry, V2V collision-risk analysis, and an operator dashboard.

The project-owned source is licensed under Apache-2.0. QNX SDP, its SDK, license materials, and target images are not included and remain subject to their own terms. The owner reports a non-commercial QNX single-user license; the non-commercial scope and hackathon participation/prize terms still need confirmation from QNX before a final submission or acceptance of a prize.

## Safety boundary

The QNX 8 engine is intended to remain the deterministic local safety authority. This repository currently has no QNX SDK or target image. The backend uses `MockSafetyEngineAdapter`, reports `qnx_execution: false`, and computes host-side advisory output only. It has no brake or steering command interface. GPS and IMU are primary inputs; computer-vision detections are supplementary; ML output is advisory and disabled until a reviewed model exists.

The dashboard and backend are development scaffolds without authentication, durable storage, or production deployment controls. Do not expose them to an untrusted network or connect them to vehicle actuation.

## Local development

Backend (Python 3.11+):

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
uvicorn vigilant_x.main:app --reload
```

Frontend (Node.js 20.19+ or 22.12+):

```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

The Vite development server proxies HTTP and WebSocket traffic to the local FastAPI process on port 8000.

## QNX environment

The portable bounded safety core and QNX cross-build script are in [`qnx/`](qnx/). Run `make -C qnx host-test` for host-only tests. A real target build requires the installed, licensed QNX SDP environment and is run with `QNX_ENV_SCRIPT=/path/to/qnxsdp-env.sh make -C qnx qnx-build`. See [`tools/qnx/README.md`](tools/qnx/README.md) for the supported-host finding and QEMU target setup. No QNX build or target execution is claimed until those commands succeed with the installed SDK and image.
