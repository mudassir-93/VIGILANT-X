# VIGILANT-X

VIGILANT-X is a QNX-oriented Automotive & Mobility prototype for local safety monitoring, multi-vehicle telemetry, V2V collision-risk analysis, and a live engineering dashboard.

The project-owned source is licensed under Apache-2.0. QNX SDP, its SDK, license materials, and target images are not included and remain subject to their own terms. The owner reports a non-commercial QNX single-user license; the non-commercial scope and hackathon participation/prize terms still need confirmation from QNX before a final submission or acceptance of a prize.

## Safety boundary

The QNX 8 engine is intended to remain the deterministic local safety authority. The bounded C safety core has host tests, but this environment has no QNX SDK or target image. The backend uses `MockSafetyEngineAdapter`, reports `qnx_execution: false`, and computes host-side advisory output only. It has no brake or steering command interface. GPS and IMU are primary inputs; computer-vision detections are supplementary. A small logistic model is trained and evaluated on a synthetic feature grid for demonstration; it is not trained or validated on real driving/crash data and has no safety authority.

The backend keeps a bounded in-memory fleet snapshot and event window and fans out snapshots over WebSockets. This is volatile development storage, without authentication or production deployment controls. Bind to localhost; do not expose the service to an untrusted network or connect it to vehicle actuation.

## Local development

Backend (Python 3.11+):

```bash
cd backend
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
pytest
uvicorn vigilant_x.main:app --host 127.0.0.1 --port 8000
```

In another terminal, run the deterministic two-vehicle intersection scenario:

```bash
cd backend
. .venv/bin/activate
python scripts/run_demo.py
```

The scenario streams northbound and eastbound simulated vehicles over the same WebSocket interface used by the dashboard. Their projected separation and TTC change as they approach the intersection. The script labels the run as synthetic and the API reports mock execution. Restart the backend to clear its in-memory fleet/event state.

The model artifact can be reproduced with `python scripts/train_demo_model.py`. This command reports its synthetic training/validation sample counts, accuracy, and Brier score. Those metrics measure agreement with the synthetic label rubric only.

Frontend (Node.js 20.19+ or 22.12+):

```bash
cd frontend
npm install
npm test
npm run build
npm run dev
```

The Vite development server proxies HTTP and WebSocket traffic to the local FastAPI process on port 8000. The API exposes `GET /api/v1/health`, `POST /api/v1/telemetry`, `GET /api/v1/vehicles`, `GET /api/v1/events`, and `WS /ws/telemetry`.

## QNX environment

The portable bounded safety core and QNX cross-build script are in [`qnx/`](qnx/). Run `make -C qnx host-test` for host-only tests. A real target build requires the installed, licensed QNX SDP environment and is run with `QNX_ENV_SCRIPT=/path/to/qnxsdp-env.sh make -C qnx qnx-build`. See [`tools/qnx/README.md`](tools/qnx/README.md) for the supported-host finding and QEMU target setup. No QNX build or target execution is claimed until those commands succeed with the installed SDK and image.
