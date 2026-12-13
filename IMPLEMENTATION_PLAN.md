# VIGILANT-X Implementation Plan

**Status:** Active implementation. Backend, dashboard, synthetic demo/ML, CI, and host-side QNX core are implemented and locally verified. QNX SDP compilation/guest boot remain blocked at the supported-host and QNX Software Center access gate. See the latest execution record in Section 14.

## 1. Discovery findings and constraints

### Project state

- At initial discovery, the workspace had no source files, README, AGENTS.md, ADRs, package manifests, or other architecture records. `.git` exists as an empty directory rather than a Git repository, and is not writable in this environment.
- The user has now established the project architecture principles in the Execution Phase 1 request. Those explicit requirements supersede open choices in this plan; other unapproved decisions remain labeled for confirmation.
- The installed catalog contains 277 global skills. Their names were enumerated; the relevant subset inspected and applied includes architecture patterns/ADRs, API/interface design, Python project structure/types/testing, FastAPI templates, React state/design, JavaScript testing, ML pipeline workflow, security hardening, verification, and planning. No installed QNX, QEMU, automotive, or V2V-specific skill was found.

### Environment

| Capability | Observed | Planning consequence |
| --- | --- | --- |
| Host | x86_64 Ubuntu 26.04 LTS | QNX SDP 8.0.6 release notes list Ubuntu 22.04/24.04 and RHEL 9 as supported development hosts; this host version is outside that list. Use a supported host/CI image for authoritative QNX builds. |
| QNX toolchain | `qcc`, QNX IDE/tooling, and SDK not found on `PATH` | QNX compilation, target linking, and safety evidence cannot currently be produced here. Obtain licensed SDP 8.0, the selected BSP, and the applicable safety product/toolchain. |
| QEMU | QEMU x86_64 10.2.1 installed; TCG available; `/dev/kvm` absent | Functional guest simulation may run under TCG after obtaining a compatible QNX image/BSP. Expect slower, non-real-time execution. Do not use timing results as hardware evidence. |
| Containers | Docker CLI installed; daemon socket access denied | Docker-based local builds are unavailable in this session. CI or an enabled runtime may be used after environment access is arranged. |
| Native build/runtime tools | GCC, Python 3.14.4, pip 25.1.1, Node 26.15.0, npm 11.21.3 available | Host-side prototypes and tooling are possible, but pin supported versions in project configuration and CI. |
| Git | No usable Git repository | Branch history, prior commits, and repository-level decisions cannot be recovered from this checkout. |

QNX’s QNX SDP 8.0 installation guide identifies QEMU as a possible virtual target and calls out a supported host, virtual/embedded target, and QNX license as prerequisites. The current QNX SDP 8.0.6 release notes list supported host OS versions. References: [QNX SDP 8.0 installation](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.qnxsdp.quickstart/topic/install_host.html), [QNX SDP 8.0.6 release notes](https://developers.qnx.com/developers/docs/relnotes8.0/com.qnx.doc.release_notes/topic/8.0.6_prod_release_notes/8.0.6_rn.html).

## 2. System architecture

### Proposed component boundaries

```mermaid
flowchart LR
  Sensors[Vehicle sensors / simulator] --> QNX[QNX 8 safety engine]
  V2V[V2V adapter] --> QNX
  QNX --> Act[Local safety state and alerts; no brake/steering control]
  QNX --> Events[Validated telemetry and event stream]
  Events --> API[FastAPI backend]
  API --> Store[(Operational/event storage)]
  API --> UI[React / TypeScript dashboard]
  Sim[QEMU + scenario harness] --> QNX
  Sim --> API
  ML[Offline ML training and evaluation] --> Artifact[Versioned model artifact]
  Artifact -. advisory inference only .-> API
```

### Safety and trust boundaries

- The QNX safety engine is the deterministic local safety authority. It must not depend on Python, web services, cloud connectivity, ML availability, or V2V availability. VIGILANT-X does not directly control vehicle brakes or steering.
- Backend, dashboard, ML, and V2V inputs are untrusted at the safety boundary. Each message must be schema checked, range checked, freshness checked, and rejected safely when invalid.
- ML output is advisory and may raise an alert or provide a bounded risk score. It must not suppress a deterministic safety action or directly command actuation. Define behavior for timeout, missing model, invalid output, and distribution drift.
- QEMU establishes functional integration and fault-injection coverage only. It does not establish target timing, hardware behavior, ISO 26262 compliance, or production readiness.
- Use explicit interfaces and versioned schemas between components. Start with a modular system and clear process/service boundaries; deploy separate processes only where isolation, availability, or operations require it.

### Decisions to confirm before implementation

1. Safety scope, hazard analysis, ASIL target, safety goals, degraded modes, and who owns the safety case.
2. Target CPU/board, QNX 8.0 product edition and update, BSP, licensing, compiler policy, and supported build host.
3. Interface between QNX and the backend (transport, topology, telemetry frequency, buffering, and disconnect behavior).
4. Persistence/database, deployment topology, identity/authentication, retention, and operational requirements.
5. V2V profile/standard, radio and network stack, message set, security credential source, regional deployment, and interoperability target.
6. Risk label definition, data rights/lineage, model class, operating thresholds, update approval, and monitoring policy.

Record accepted choices as short ADRs before they become implementation assumptions.

## 3. QNX 8 safety engine

### Responsibilities

- Acquire or receive safety-relevant state with source, sequence, timestamp, and quality metadata.
- Validate input ranges, freshness, consistency, and plausibility; represent invalid or missing data explicitly.
- Run a small, deterministic risk/safety state machine at a defined period and bounded execution time.
- Produce a local safety state/alert and safe degraded mode on stale data, overload, communication loss, or internal error according to the hazard analysis. Do not directly command braking or steering.
- Emit bounded telemetry/diagnostics through a non-blocking interface that cannot delay the safety loop.

### Design and implementation sequence

1. Establish safety requirements, assumptions, hazard analysis, timing budget, fault model, and traceability before code.
2. Define fixed-width wire types, units, ranges, endianness, versioning, and explicit validity/freshness flags. Avoid heap allocation and unbounded work in the safety-critical cycle where project constraints require it.
3. Separate pure safety logic from QNX I/O adapters. Keep the rule/state-machine core small and independently host-testable while ensuring the target build uses only approved QNX APIs/libraries.
4. Assign process/thread priorities, CPU affinity if applicable, scheduling policy, memory/resource limits, watchdog strategy, and IPC behavior from the target and safety requirements—not from QEMU timing.
5. Define safe startup, shutdown, restart, and communication-loss behavior. A backend restart must not affect local safe behavior.
6. Maintain requirement-to-code-to-test traceability, static analysis, coding-standard checks, review records, and target qualification evidence required by the selected QNX product and safety process.

### Acceptance evidence

- Requirements traceability and reviewed safety architecture.
- Host unit tests for pure decision logic plus QNX target build evidence from a supported, licensed toolchain.
- Fault-injection results for stale, malformed, missing, contradictory, and out-of-range inputs; overload; restart; and IPC loss.
- On-target WCET/latency and resource measurements on the selected hardware. QEMU measurements do not satisfy this gate.

## 4. QEMU simulation

- Use QEMU as a reproducible functional target after selecting the QNX BSP/guest image and target machine configuration. Confirm image boot and available device/driver support before committing to the simulation design.
- Keep the scenario harness host-side. It should control simulated sensor values, vehicle state, network messages, clock/step behavior where feasible, and fault injection through a documented interface.
- Use deterministic scenario seeds and capture input streams, build/image identifiers, configuration, and output traces for every run.
- Cover normal driving scenarios and boundary/fault scenarios: sensor dropout, delayed/reordered/duplicate messages, disconnects, invalid payloads, backend loss, and process restart.
- Separate functional test results from performance claims. TCG timing is not representative of production hardware; no KVM device is exposed in this environment.
- If QNX images or licensing cannot be made available to CI, run the portable decision core and simulator-side contract tests there, and make QNX image boot/integration a controlled gated job on an approved runner.

## 5. Python / FastAPI backend

### Boundaries

- Organize by domain/use case with inward dependency flow: API adapters, application services, domain types/rules, and infrastructure adapters.
- Keep HTTP handlers limited to request validation, authorization, use-case invocation, and response mapping.
- Provide endpoints for health/readiness, vehicle/session state, telemetry/event ingestion and query, risk assessment status, and operator-facing alert acknowledgement/audit as requirements dictate.
- Define OpenAPI contracts and versioned event/message schemas early. Use explicit timestamps, units, IDs, quality flags, and correlation/sequence identifiers.
- Use asynchronous I/O for network/database paths where it helps, with bounded queues, timeouts, backpressure, idempotency, and retry rules. Do not let persistence or analytics block the QNX control loop.
- Store only data required by the product and safety/operations requirements. Choose a database after data volume, retention, consistency, and deployment constraints are known.

### Security and operations

- Authenticate and authorize operators and device identities; use TLS and managed secrets. Define enrollment, revocation, and key rotation.
- Enforce size/rate limits, schema validation, replay protection where required, input sanitization, audit trails, and privacy/retention controls.
- Add structured logs, metrics, traces, correlation IDs, readiness/liveness checks, and dashboards without logging credentials or unnecessary sensitive data.
- Pin dependencies and produce a lockfile/SBOM; add vulnerability review to CI after dependency selection.

## 6. React / TypeScript dashboard

- Build a typed client from the backend OpenAPI schema or a reviewed shared contract; do not recreate protocol semantics in UI code.
- Provide operator views for current vehicle/session health, latest risk/alert state, data age/quality, communication status, and event history. Clearly distinguish stale, unavailable, and valid-zero states.
- Treat the dashboard as monitoring/operations UI; it is not a safety control surface unless separately specified and safety assessed.
- Define loading, offline, reconnecting, stale data, empty, error, and permission-denied states. Show timestamps and freshness prominently.
- Apply role-based access, secure session handling, auditability for operator actions, keyboard access, and WCAG-oriented accessibility.
- Keep feature modules and API/state handling separated; avoid introducing a large state-management dependency until interaction complexity justifies it.

## 7. ML risk assessment

### Lifecycle

1. Define the risk target and intended use with domain/safety owners, including what decisions the score may and may not influence.
2. Establish data provenance, permissions, label quality, representativeness, privacy controls, and train/validation/test splits that prevent vehicle/time leakage.
3. Begin with interpretable baselines and a documented feature pipeline. Compare against deterministic rules and a simple statistical baseline before considering more complex models.
4. Evaluate calibration, class-specific recall/precision, false-negative cost, false-positive load, subgroup performance, robustness to missing/stale inputs, and out-of-distribution behavior. Set acceptance thresholds with safety and product owners.
5. Package model, preprocessing, schema, version, training data snapshot/lineage, evaluation report, and threshold configuration as one immutable release artifact.
6. Run inference in an isolated non-safety service or backend module with strict timeouts and output bounds. Record model version and score provenance for auditability.
7. Monitor input drift, prediction distributions, delayed labels, and service health. Retraining or model promotion requires review, reproducible evaluation, rollback path, and approval.

### Safety gate

No ML result is used as a safety mechanism until the hazard analysis explicitly covers it and the model’s role, failure behavior, validation, change control, and target deployment are accepted by the safety authority. The initial implementation should remain advisory.

## 8. V2V communication

- First select the intended interoperability profile and deployment region; candidate families include cellular V2X and IEEE 802.11-based ITS/DSRC profiles. Do not choose a wire format or radio stack before requirements settle.
- Create a V2V adapter boundary that converts authenticated, decoded messages into the internal validated vehicle-state/event schema. Keep protocol parsing and credentials out of the decision core.
- Specify message types, units, coordinate reference, timestamp source, sequence/replay rules, freshness limits, identity, signature/certificate handling, and supported protocol versions.
- Threat model spoofing, replay, tampering, malformed/oversized packets, denial of service, key compromise, GPS/time manipulation, and privacy/location leakage.
- Apply least privilege and resource bounds to parsing; validate before use, expire stale peers, and define behavior when trust or connectivity is unavailable.
- Test with recorded/generated message vectors, malformed inputs, replay, delay/loss/reordering, credential failure, and multi-node simulation. Validate interoperability on representative radio hardware before field use.

## 9. Testing and validation

### Test layers

1. **Requirements and design:** hazard analysis, interface review, threat model, timing/resource budgets, and traceability review.
2. **Unit:** pure QNX decision functions, backend domain/use cases, schema validation, ML preprocessing/scoring, and frontend view/state logic.
3. **Contract:** QNX/backend message contracts, OpenAPI clients, V2V message vectors, schema compatibility, and producer-consumer version skew.
4. **Integration:** backend storage and auth adapters, API/UI flows, QEMU-to-simulator interfaces, and telemetry/event path.
5. **Scenario/system:** deterministic end-to-end scenarios including normal operation and injected faults across QEMU, backend, and dashboard.
6. **Security/quality:** static analysis, dependency/SBOM checks, fuzzing of parsers and network boundaries, authorization tests, secrets scanning, and audit review.
7. **Target validation:** QNX build/boot, hardware-in-the-loop, timing/WCET, resource limits, watchdog and fault response, and relevant safety-process evidence on selected hardware.
8. **ML validation:** reproducibility, data leakage checks, calibration, threshold acceptance, robustness, drift/rollback rehearsal, and model artifact verification.

### Release gates

- No safety requirement ships without linked verification evidence and an approved disposition for deviations.
- No interface change ships without schema compatibility and producer/consumer tests.
- No model promotion ships without signed/versioned artifact, evaluation report, approver, and tested rollback.
- No V2V release ships without security review and interoperability evidence for the selected profile.
- Simulation is a prerequisite for system integration; hardware validation remains a separate release gate.

## 10. Development milestones

| Milestone | Scope | Exit criteria |
| --- | --- | --- |
| M0 — Architecture and environment baseline | Recover/approve requirements and existing decisions; select safety scope, target, QNX product/BSP, supported build host, V2V profile, backend persistence/deployment, and data policy. Create ADRs and interface glossary. | Decision owners and open risks documented; supported/licensed QNX build environment and simulation path identified. |
| M1 — Contracts and skeletons | Define internal telemetry/event schemas, API contract, QNX/backend boundary, V2V adapter contract, repository layout, CI conventions, and threat model. Create minimal service/UI/QNX build skeletons without behavior. | Schemas reviewed; CI can run host-side formatting/type/static checks; QNX toolchain job provisioned or explicitly gated. |
| M2 — QNX safety core | Implement deterministic state/risk logic, input validation, safe states, diagnostics boundary, and traceable unit/target tests. | Safety requirements mapped to tests; target build and initial timing/resource evidence available on approved hardware. |
| M3 — QEMU functional simulation | Boot QNX image under selected QEMU machine/BSP; connect scenario harness; implement reproducible nominal and fault scenarios. | Repeatable runs and archived traces; fault behaviors match requirements; limitations clearly separated from hardware evidence. |
| M4 — Backend and dashboard vertical slice | Ingest validated simulated telemetry; persist/query required events; expose authenticated API; show freshness, status, alerts, and history in React UI. | End-to-end flow works with auth, observability, stale/offline states, and contract tests. |
| M5 — V2V integration | Implement selected V2V profile adapter, authentication/security handling, validation, expiry, and simulation vectors. | Security review passed; malformed/replay/loss cases handled; interoperability tested against selected peers or equipment. |
| M6 — ML risk assessment | Establish dataset/labels and baseline; evaluate model; serve advisory inference with versioning, monitoring, and rollback. | Domain-approved thresholds and evaluation report; failure behavior proven; no unauthorized safety authority. |
| M7 — System validation and release readiness | Run full scenarios, fuzz/security checks, HIL, target performance, recovery, and safety evidence review. | Release gates met; requirements traceability, operational runbooks, deployment/rollback plan, and safety sign-off complete. |

Milestones are ordered by dependency, not calendar duration. Estimate after M0 establishes team capacity, target access, dataset availability, and safety-process obligations.

## 11. Immediate next actions

1. Locate the authoritative requirements and any external ADRs/design decisions; this checkout has none.
2. Hold an architecture/safety review to confirm the decisions listed in Section 2.
3. Provision licensed QNX SDP 8.0.x and the target BSP on a supported x86_64 host; confirm whether a managed CI host or VM is available.
4. Prove the selected QNX image boots on the exact QEMU machine configuration and document the host-vs-target limitations.
5. Approve contracts and safety boundary before implementation begins.

## 12. Execution Phase 1 record

### User-confirmed architecture requirements

- QNX 8 remains the deterministic local safety authority; no direct vehicle brake or steering control is in scope.
- Python/FastAPI backend exposes WebSocket telemetry; React/TypeScript provides the engineering dashboard and command center.
- GPS and IMU are primary sensor inputs. YOLO/computer vision is supplementary.
- ML risk assessment and V2V collision-risk analysis are part of the system. Hybrid specialized agents feed an ordered advisory evidence chain and a bounded adaptive temporal policy.
- A host-only QNX adapter mock is permitted while the licensed QNX SDK is unavailable, but must identify itself as mock execution.

### QNX and simulation investigation

- Confirmed the current host is Ubuntu 26.04.1 x86_64, 4 vCPU, 8 GiB RAM. QNX tools and environment are absent: no `qcc`, `QNX_HOST`, `QNX_TARGET`, QNX Software Center, SDK, or existing installation in checked common locations was found.
- No authenticated myQNX session or license-management integration is available, so license entitlement/acceptance cannot be checked. QNX documentation requires myQNX access, a valid deployed QNX SDP 8 license, and QNX Software Center. Stop at this manual authentication/license gate; exact instructions are in [`tools/qnx/README.md`](tools/qnx/README.md).
- Official QNX documentation confirms `mkqnximage` supports QEMU + x86_64 guests on Ubuntu. SDP 8.0.6 release notes list Ubuntu Desktop 22.04/24.04 and RHEL 9 host versions, so no attempt was made to install on Ubuntu 26.04.
- QEMU 10.2.1 is installed; `pc-q35-10.2` exists and TCG is available. `/dev/kvm` is absent. A reproducible isolated Ubuntu 24.04 VM launcher is in `tools/qnx/run-ubuntu-24.04-vm.sh`. No Ubuntu ISO was present/downloaded, so the VM was not booted. No QNX target image was obtained or fabricated.
- QNX x86_64 target recipe uses official `mkqnximage --type=qemu --arch=x86_64`; it must be executed inside the supported Ubuntu 24.04 environment after the user completes licensed installation. Confirm its generated QEMU launch selects TCG and review its output logs.

### Foundation implemented

- `backend/`: FastAPI application skeleton, bounded Pydantic GPS/IMU/vision/V2V schemas, HTTP telemetry endpoint, WebSocket telemetry endpoint, malformed/oversized WebSocket frame rejection, specialized advisory risk agents, preliminary V2V time-to-contact estimate, bounded temporal adaptation, ML model protocol with disabled default, and explicitly host-only `MockSafetyEngineAdapter`.
- `frontend/`: React/TypeScript command-center scaffold, typed telemetry contract, WebSocket client with payload checks, Vite backend proxy, and a component test.
- `tools/qnx/`: QNX compatibility findings, QNX official install/target steps, and isolated Ubuntu 24.04 QEMU VM launcher.
- `README.md` and `.gitignore` added. No actuator command interface or real QNX adapter was created.

### Verification and blockers

- Verified Python 3.14.4 and Node 26.15.0 availability, QEMU 10.2.1/versioned Q35 machine support, TCG availability, and absence of `/dev/kvm`.
- Python bytecode compilation and JSON/TOML parsing passed; `bash -n` passed for the Ubuntu VM launcher. QEMU 10.2.1 launched an x86_64 `pc-q35-10.2` machine using explicit TCG and responded over QMP (`prelaunch` state). No guest OS image was loaded in that smoke check.
- Full Python and frontend test/build suites cannot yet be run: no required packages are preinstalled, pip has no cached wheels and external package resolution failed (DNS), and npm has no cached project dependencies. Backend pytest, frontend Vitest, and frontend TypeScript build commands were attempted and reported missing packages/tools. Do not report those suites as passing.
- The Ubuntu VM launcher syntax check passed, but its install mode correctly stopped because no official Ubuntu 24.04 ISO is present. No VM was installed or booted.
- Git operations cannot be performed: `.git` is an empty, read-only directory, not a repository. No commit was created. Preserve workspace changes and initialize/use Git only in a writable repository checkout.
- The risk thresholds, provisional smoothing constants, V2V time-to-contact model, timestamps/freshness limits, data labels, authentication, persistent storage, and production deployment remain prototypes/open decisions. The backend/dashboard are local development scaffolds only.

## 13. Master directive execution update (2026-12-13)

### Preserved decisions and project licensing

- The established architecture and safety boundary above remain in force. QNX is the final deterministic safety authority; AI/ML stays advisory; no brake, steering, or actuation interface is provided.
- Added the project `LICENSE` using Apache License 2.0, selected after the owner authorized a suitable project license. This covers VIGILANT-X project contributions only; it does not grant rights to QNX SDK/runtime materials.
- Added [`PROJECT_PROMPT.md`](PROJECT_PROMPT.md) as a portable resume/control prompt so the owner can continue work without copying chat content.
- Hackathon rules require a public repository with detectable open-source licensing and a genuine QNX 8.0 build/run demonstration. The owner reports a QNX SDP 8.0 Perpetual Developer Non-Commercial Single-User License is deployed to their myQNX account, but it has not been independently verified in this environment. The non-commercial license terms and monetary hackathon prize make compatibility unclear; obtain written QNX confirmation before claiming eligibility or accepting a prize. Do not include SDK, license, activation, or runtime files in the repo.

### QNX safety core milestone

- Added `qnx/include/vigilant_x/safety_engine.h`, `qnx/src/safety_engine.c`, `qnx/src/qnx_safety_engine_main.c`, `qnx/tests/test_safety_engine.c`, `qnx/Makefile`, and executable `qnx/tools/build-qnx.sh`.
- The C core uses fixed-size inputs and bounded processing for GPS/IMU validity/freshness, up to 16 V2V peer records, relative-motion collision-radius crossing time, and clear/caution/warning/imminent status. It reports assessment data only and has no heap allocation, network or device I/O, or vehicle-actuation output.
- `make -C qnx host-test`: passed 10 tests using host GCC.
- `make -C qnx host-self-test`: passed; output identified `runtime=host-simulation qnx_execution=false` and `direct_actuation=false`.
- `bash -n qnx/tools/build-qnx.sh`: passed. The script's actual QNX build was attempted and stopped with exit 2 because no installed `qnxsdp-env.sh`/QNX SDK is available. No `qcc` invocation, QNX target binary, image, or guest execution is claimed.
- Kilo CLI 7.8.40 was invoked for a read-only review with isolated temporary state paths, but it timed out after 45 seconds without findings. Treat review as unavailable, not passed.

### Current integration blockers and repository workflow

- Host remains Ubuntu 26.04.1 x86_64, which is outside the SDP 8.0.6 documented Ubuntu host list. QNX installation was not forced here. No QNX SDK/compiler/environment/image was found. Docker daemon/API access is denied, so any existing container SDK cannot be inspected from this session. Expose the already-installed supported-host SDK/container mount; do not reinstall or request credentials.
- QEMU 10.2.1 works in TCG without `/dev/kvm`; only the QMP machine smoke check has run. No legal QNX image is available, so there is no QNX guest boot evidence.
- Backend and frontend dependency suites remain blocked by unavailable packages and failed external package/DNS resolution. Existing attempted pytest/Vitest/TypeScript commands failed for missing tools/dependencies; they are not passing tests.
- The workspace `.git` path is empty and read-only, so local commits are unavailable. Through the connected GitHub integration, confirmed `mudassir-93/VIGILANT-X` was public and empty before publishing. Created a README initialization commit, then fast-forwarded `main` with a full project snapshot at `07212f86f9710132baebf619a8704e0c5859c392`; no existing remote history was overwritten. The snapshot includes the project license, plans, source, tests, and setup docs. Fetched back and verified the key files (`LICENSE`, `PROJECT_PROMPT.md`, `IMPLEMENTATION_PLAN.md`, `qnx/src/safety_engine.c`, `qnx/tools/build-qnx.sh`, `README.md`).
- Created `feat/qnx-runtime-integration` from `main` for the next milestone. Continue to inspect remote refs and use expected-SHA, non-force updates. Do not claim the branch contains distinct implementation commits until those are made.
- Apache-2.0 is present locally and on `main`; repository visibility is public. QNX license compatibility for event prizes remains unresolved and is documented.

### Next executable work

1. Continue development on `feat/qnx-runtime-integration`; use meaningful milestone commits and fast-forward updates.
2. Resume backend/frontend testing once dependencies are available; do not mask failures.
3. Integrate multi-vehicle scenario state through backend, WebSocket, and dashboard; keep runtime/provenance labels explicit.
4. Compile with real QNX SDP 8.0 and boot a legally obtained generated QEMU image only after SDK access is exposed; capture compiler/version, target, image, and runtime evidence.

### Follow-on V2V freshness change

- On `feat/qnx-runtime-integration`, the advisory FastAPI V2V agent now excludes unauthenticated peers, peer timestamps more than one second behind the frame timestamp, future timestamps, and timestamps that cannot be compared because one is timezone-aware and the other is naive. The one-second limit is a provisional simulation policy, not a production or safety-certified threshold.
- Added backend tests for stale and future peer timestamps. `python3 -m compileall -q backend/src backend/tests` passed. `python3 -m pytest` was attempted but could not start because pytest is not installed (`No module named pytest`); prior package/DNS access remains unavailable. The tests are authored, not passing evidence.
- This backend filter is advisory. The QNX C core separately has fixed-size age limits for V2V records. Production protocol authentication, clock trust/synchronization, and safety-approved freshness limits remain open.

## 14. Execution Phase 2 — integrated development prototype (2026-12-13)

This record supersedes environment and test availability statements in the earlier phase notes; those remain as historical context for the initial session.

### Architecture and source work

- Preserved the established architecture and safety boundary. `MockSafetyEngineAdapter` reports `qnx_execution=false`; QNX execution is now an explicit adapter/runtime field so a future verified adapter can report its mode without treating the mock as QNX.
- Backend now has a bounded in-memory fleet registry (64 latest vehicles, 256 retained events), monotonic sequence/replay rejection, REST fleet and event endpoints, timezone-aware timestamps, sensor freshness checks, and bounded fan-out queues that discard old snapshots for slow dashboard consumers.
- WebSocket telemetry broadcasts fleet snapshots to all dashboard clients. V2V advisory risk now projects relative motion through a collision radius and reports distance, TTC, and miss distance. It filters unauthenticated, stale, future-dated, and malformed-age peer data; provisional timing/radius limits remain non-safety thresholds.
- Added deterministic `VX-NORTH` / `VX-EAST` crossing scenario at `backend/src/vigilant_x/demo.py` and runnable producer at `backend/scripts/run_demo.py`. In the live local run, both vehicles' TTC fell from 3.89 seconds to 0.00 seconds as advisory risk increased. The scenario is synthetic and reported `qnx_execution=false` throughout.
- Added an offline, reproducible pure-Python logistic trainer and tracked artifact at `backend/models/synthetic-risk-v1.json`. It has 480 synthetic training and 120 synthetic validation examples (0.883 validation accuracy; 0.090 Brier score against the synthetic threshold rubric). It uses no real vehicle or crash dataset and remains advisory; these metrics do not indicate real-world collision prediction quality.
- Expanded the React command center to show fleet count, trusted V2V links, per-vehicle position/speed/direction, GPS/IMU age and quality, V2V distance, risk/TTC, system/QNX runtime label, recent telemetry event window, and risk evidence. WebSocket reconnect uses bounded exponential backoff.
- Added GitHub Actions jobs for backend tests, dashboard tests/build/audit, and portable C host tests. Updated Vitest from vulnerable 3.x to 5.1.2 and added `frontend/package-lock.json`.
- Added/updated the following verification coverage: V2V CPA false-positive case, stale sensor and timestamp behavior, bounded fleet registry/sequence rejection, multi-client WebSocket broadcast, deterministic crossing scenario, synthetic model training, dashboard rendering/reconnect.

### Environment and QNX boundary

- Current host is still Ubuntu 26.04.1 x86_64, 4 vCPU, 8 GiB RAM; it is not a QNX SDP 8.0.6 supported host. `qcc`, `QNX_HOST`, `QNX_TARGET`, `qnxsdp-env.sh`, `mkqnximage`, SDK files, and QNX target images are absent. Docker daemon is now reachable but reports zero containers and zero images, so no SDK container is available to inspect.
- QEMU 10.2.1 supports `pc-q35-10.2` and software TCG here; `/dev/kvm` is absent. The official Ubuntu 24.04.5.1 Desktop AMD64 ISO was downloaded to the ignored VM directory and its SHA256 matched Ubuntu's published `SHA256SUMS`. It is **not yet installed or booted**. The Ubuntu 24.04 VM launcher remains the isolated supported-host path; no QNX installation was attempted on Ubuntu 26.04.
- Official QNX SDP 8.0.6 notes list Ubuntu Desktop 24.04 and 22.04 / RHEL 9 as supported hosts, require QNX Software Center 2.0.4 or later, and say 8.0.6 must be installed as a new baseline. Official `mkqnximage` supports QEMU x86_64 on Ubuntu. QNX Software Center access requires the owner's registered account and manual license/account action; no password, token, key, or license file is requested or stored. After the owner completes that step inside the supported environment, verify `qcc`, target variants, headers, environment, compiler version, generated image, and guest self-test. Until then, QNX build/runtime remains unverified.
- Owner reports a QNX SDP 8.0 perpetual non-commercial single-user license is deployed. Current QNX terms describe non-commercial development/demonstrations, while event rules require third-party license compliance and explicitly instruct entrants to request written clarification when a term may be ambiguous. Because the hackathon advertises cash prizes, get written clarification from the organizer/QNX before representing eligibility or accepting a prize. No legal conclusion is asserted.

### Fresh verification results

- Backend: `.venv/bin/python -m pytest -q` — **24 passed**, one upstream Starlette/httpx deprecation warning. `compileall` passed for source, tests, and scripts.
- Frontend: `npm test` — **2 passed**; `npm run build` — passed (TypeScript + Vite); `npm audit --audit-level=moderate` — **0 vulnerabilities** after Vitest upgrade.
- QNX portable core: `make -C qnx clean host-test host-self-test` — **10 C tests passed**; self-test explicitly reported host simulation and no QNX execution/actuation. QNX cross-build attempt still stops because `qnxsdp-env.sh` and qcc are absent.
- Local integration: FastAPI health worked directly and through Vite's `/api` proxy; the WebSocket demo streamed 18 frames across two vehicles, fleet/event snapshots were retrievable, risk rose and TTC fell as expected. This was Linux/mock execution, not QEMU or QNX execution.
- npm dependency audit and CI workflow are present. No Python dependency security audit has been run. Backend currently has no auth or durable storage and is localhost development only.

### Git and remaining scope

- Restored the actual Git metadata by cloning the public repository's feature branch and attaching that metadata to the matching workspace tree. Current local branch is `feat/qnx-runtime-integration`; upstream branch exists and has previous V2V freshness commits. Work from this phase is still uncommitted/unpushed at this record. Use scoped commits and normal fast-forward pushes after fresh tests; never force-push.
- Actual QNX target compilation/runtime, target-specific QNX IPC and sensor adapter, radio-backed V2X interoperability/security, validated real-driving ML data, real YOLO inference, auth, durable event storage, HIL/timing/safety-case evidence, and the public under-three-minute demonstration video are not complete.
- Next: finish repository docs and final tests; commit and push this milestone; then prepare/launch the Ubuntu 24.04 VM as far as possible before the owner's manual QNX Software Center sign-in/license step. Do not claim a full QNX hackathon submission until genuine QNX build/run evidence and a public demo video exist.

## 15. Execution Phase 3 — verification and handoff refresh (2026-12-13)

- Refreshed `PROJECT_PROMPT.md` to reflect the actual multi-vehicle, WebSocket, synthetic-model, test, Git, and QNX status. Updated `tools/qnx/README.md` with the Docker inspection result, official ISO download/hash, slow TCG VM limitation, and owner's manual QNX Software Center step. Fixed the backend CI editable-install path to `./backend[dev]`.
- Backend verification was rerun from the checked-in project environment: **24 tests passed** and Python compileall passed. Frontend: **2 tests passed**, TypeScript/Vite production build passed, and npm audit reported **0 vulnerabilities**. `git diff --check`, launcher/build-script shell syntax, and portable C host tests passed.
- End-to-end local check: started FastAPI on localhost, confirmed `/api/v1/health` reported `adapter_mode=mock` and `qnx_execution=false`, and ran the synthetic two-vehicle WebSocket producer. It emitted 18 vehicle frames; advisory risk increased and TTC reached 0.00 s as simulated paths intersected. The server was stopped after the check.
- `make qnx-build` was attempted and exited with the documented SDK-not-found error. This confirms the guarded build script fails closed; it is not a QNX compilation result. Local Ubuntu setup images are ignored, machine-specific sandbox artifacts; the VM is not installed or booted. The owner must use VNC/official QNX Software Center and personally complete account/license prompts; do not send credentials to the agent.
- CI workflow syntax was not independently parsed because no YAML parser is installed; the install path was reviewed and corrected. No Python dependency vulnerability audit has been run. GitHub Actions will provide the configured CI run after push.
- Committed and pushed as `a35a454` (`feat: add multi-vehicle collision warning demo`) to `origin/feat/qnx-runtime-integration` with a normal fast-forward push. QNX-target build/runtime, production V2X security, authenticated service, durable storage, real-world ML validation, real sensors/camera, HIL/safety evidence, and public demo video are outstanding. This is an integrated host simulation prototype, not a completed QNX hackathon submission.

## 16. Sandbox handoff and artifact recovery check (2026-12-13)

- Rewrote `PROJECT_PROMPT.md` as the next-session handoff: architecture, implemented modules, test evidence, branch/commit state, safety boundaries, QNX blockers, and next steps are recorded there.
- Removed machine-specific Ubuntu download names and checksums from the operational QNX setup instructions. The docs now explain that VM/download artifacts are ignored, local to a sandbox, and must be obtained/verified from official sources when needed. The tracked launcher and reproducible setup instructions remain.
- Recovery inspection found only `main` and `feat/qnx-runtime-integration` on GitHub, no additional QNX-work commits in local refs/reflog, no `qcc`/QNX SDK, and no QNX image. The local Ubuntu VM disk is blank; the VM is not installed or booted. The prior session's reported QNX work is not accessible from this sandbox and is not claimed as recovered.
- Project files remain tracked on the feature branch. Ubuntu images and VM disks are ignored local artifacts and are not uploaded to GitHub.
