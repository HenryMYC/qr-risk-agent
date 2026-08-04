# Iteration 1 QA Test Report

## Document Purpose

This report records the QA validation status for the FIT5238 QR Risk Agent Iteration 1 MVP. It is written against the Iteration 1 System Build rubric, which expects a first complete, functional, usable, and deployable prototype with continuous testing evidence.

## Tested Baseline

| Field | Value |
| --- | --- |
| Test date | 2026-08-04 |
| Git baseline | `origin/main@2d8786c` |
| Product baseline | Integrated full-stack MVP |
| Tester | Siyu Liu / QA and integration testing |
| Local frontend | `http://127.0.0.1:5173` |
| Local backend | `http://127.0.0.1:8000` |
| Agent mode for service smoke | Mock Agent |
| Real provider smoke | Passed on deployment server |

## Rubric Alignment

### 1. MVP Definition

The Iteration 1 MVP is a QR-first web diagnostic tool. A user uploads a QR image, the backend decodes the embedded URL with OpenCV, the Agent layer analyses the URL, and the frontend displays a risk result with score, summary, evidence, and recommendation.

The current frontend MVP does not expose a manual URL input. The backend still provides `POST /api/analyze-url` for API-level validation and future UI extension.

MVP value:

- Helps a public user check a QR destination before opening it.
- Uses real dataset images and simulated or real Agent output.
- Provides controlled errors for no-QR images, invalid file types, invalid URLs, Agent timeout, and invalid Agent output.

### 2. Iteration Planning and Test Traceability

QA deliverables are maintained under `testing/`:

- Test plan and environment matrix: `testing/01_Test_Plan/`
- Test cases: `testing/02_Test_Cases/`
- Test data and mock responses: `testing/03_Test_Data/`
- Bug log: `testing/04_Bug_Log/`
- Evidence logs: `testing/05_Evidence/`
- Regression and release decision: `testing/06_Release/`

The test cases are mapped to frontend, backend, Agent, and E2E acceptance criteria:

- `FE-T01` to `FE-T10`
- `BE-T01` to `BE-T10`
- `AG-T01` to `AG-T08`
- `E2E-01` to `E2E-10`

### 3. UX and Technical Design Choices

UX choices validated:

- QR-first workflow keeps the Iteration 1 user journey focused.
- Loading and duplicate-click prevention reduce accidental repeated submissions.
- Result card separates risk level, score, URLs, binary prediction, summary, evidence, and recommendation.
- Unknown risk is presented as unresolved, not safe.
- Timeout errors provide a retry action.

Technical choices validated:

- Frontend and backend use a fixed response schema.
- Backend exposes only the three agreed API endpoints: `/api/health`, `/api/analyze-url`, `/api/analyze-qr`.
- Backend uses OpenCV QR decoding, matching the dataset validation method.
- Backend wraps all controlled errors as `success=false` with `error.code`, `error.message`, and `error.retryable`.
- Agent output is schema-validated and guarded against invalid risk levels, tool failures, and unsafe low-risk downgrades.

### 4. Build, Functionality, and Continuous Testing

Automated and regression testing was executed against `origin/main@2d8786c`.

| Area | Result |
| --- | --- |
| Backend API and integration tests | `34 passed` |
| Agent tests | `45 tests OK` |
| Sandbox worker tests | `7 tests OK` |
| Python compile check | Pass |
| Frontend tests | `24 passed` across 7 test files |
| Frontend production build | Pass |
| Dataset QR/API regression | 46/46 cases matched expected status |

Dataset regression:

- 24/24 expected-success QR images returned HTTP 200.
- 24/24 decoded URLs matched `expected_url` exactly.
- 22/22 expected-failure images returned `QR_NOT_FOUND`.
- Demo image paths now point to `data/qr_images/demo/...`.
- All dataset image paths use project-relative Linux-style paths.

Local service smoke:

- Backend started on port 8000 with Mock Agent.
- Frontend started on port 5173.
- `/api/health` passed.
- `/api/analyze-url` success and invalid URL paths passed.
- `/api/analyze-qr` demo QR upload path passed.

### 5. Project Documentation

Documentation currently available:

- Root README with full-stack setup, start, stop, restart, and Agent lifecycle notes.
- Backend README with API contract and error schema.
- Agent design and validation report under `agent/docs/`.
- Backend testing reports under `backend/testing/`.
- QA test plan, test cases, evidence logs, bug log, regression summary, and release decision under `testing/`.

## Defect Retest Summary

Closed after retest:

- `BLOCK-MAIN-INTEGRATION`: latest `main` now contains runnable frontend, backend, Agent, and dataset.
- `DATA-004`: demo dataset paths now point to the demo directory.
- `FE-001`: frontend result card now renders low, medium, high, and unknown result states.
- `FE-002`: frontend timeout Retry interaction is implemented and tested.
- `BLOCK-REAL-AGENT`: backend can import and call the root Agent callable through the agreed adapter contract.

Still open:

- `DATA-003`: validation result `actual` columns remain blank in the source CSVs; executed results are currently recorded in QA evidence logs instead.

## Current QA Decision

Current decision: `Ready for Iteration 1 system demo`.

Rationale:

- Local integrated MVP, automated tests, build, and dataset regression passed.
- The导师服务器 deployment smoke test passed with backend `agent_mode=real`.
- Benign, malicious, and no-QR demo paths were validated with screenshot and video evidence.
- No open S1/S2 blockers remain. `DATA-003` is a non-blocking documentation follow-up.

Deployment evidence:

- `testing/05_Evidence/logs/deployment_smoke_2026-08-04.md`
- `testing/05_Evidence/videos/deployment_smoke_demo_2026-08-04.webm`
- `testing/05_Evidence/screenshots/deployment_frontend_home_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_001_benign_result_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_003_malicious_result_2026-08-04.png`
- `testing/05_Evidence/screenshots/deployment_demo_005_qr_not_found_2026-08-04.png`

## Next Test Round

Before opening the final QA Merge Request into `main`:

1. Ask one teammate or mentor to verify whether `http://10.193.0.10:5173` is reachable through Monash VPN / FIT network.
2. If external access is required, ask导师/administrator to provide a reverse proxy or public demo URL.
3. Keep backend/frontend tmux sessions running until the system demo is complete.
4. Open the `test/integration -> main` Merge Request for QA deliverables after the team confirms the evidence should be merged.
