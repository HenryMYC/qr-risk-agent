# Iteration 1 QA and Release Test Report

_FIT5238 Assignment 2 System Build | QR Risk Agent | Complete QA evidence and release decision_

Project: QR Risk Agent

Tester: Siyu Liu

Role: QA, integration testing, deployment verification, evidence owner

Test baseline: origin/main@2d8786c, integrated full-stack MVP

Test date: 2026-08-04

Release decision: Ready for Iteration 1 system demo

# 1. Executive Summary

This report consolidates the Iteration 1 QA baseline, automated regression, end-to-end testing, deployment smoke testing, defect retesting, and release gate decision for QR Risk Agent. It is intended to be the main QA document for rubric review, while the Excel workbooks, Markdown logs, screenshots, and video remain as supporting evidence in the repository.

| Metric | Result | Evidence |
| --- | --- | --- |
| Designed QA test cases | 38 | Frontend 10, Backend 10, Agent 8, E2E 10 |
| Regression status | 38 Pass, 0 Fail, 0 Blocked, 0 Not Run | Regression_Result.xlsx |
| Automated backend result | 34 passed | Main regression log |
| Automated frontend result | 24 passed across 7 test files | Main regression log |
| Agent and sandbox result | 45 Agent tests OK; 7 sandbox worker tests OK | Main regression log |
| Dataset QR/API regression | 46/46 cases matched expected status | Main regression log |
| Deployment smoke | Pass with real Agent mode | Deployment smoke log |
| Open S1/S2 blockers | None | Bug_Log.xlsx |

# 2. Tested Baseline and Environment

| Field | Value |
| --- | --- |
| Git baseline | origin/main@2d8786c |
| Product baseline | Integrated frontend, backend, Agent, and dataset MVP |
| Local frontend | http://localhost:5173 |
| Local backend | http://localhost:8000 |
| Deployment smoke frontend | http://localhost:5173 |
| Deployment smoke backend | http://localhost:8000 |
| Local deterministic mode | Mock Agent |
| Deployment smoke mode | Real Agent |
| Dataset scope | 46 QR samples across development, evaluation, and demo datasets |
| Evidence branch | test/integration |

# 3. QA Deliverables and Traceability

The repository keeps machine-readable test evidence separate from this narrative report. This avoids losing detailed test case status while giving reviewers one concise document to read.

| Deliverable | Purpose |
| --- | --- |
| testing/01_Test_Plan/Iteration1_Test_Plan.md | Iteration 1 QA approach, scope, and release gate. |
| testing/01_Test_Plan/Test_Environment_Matrix.md | Environment baseline for local and deployment smoke testing. |
| testing/02_Test_Cases/*.xlsx | Executable frontend, backend, Agent, and E2E test case workbooks. |
| testing/03_Test_Data/mock_responses/*.json | Repeatable mock Agent responses for low, high, unknown, timeout, and invalid output. |
| testing/04_Bug_Log/Bug_Log.xlsx | Defect tracking, ownership, retest result, and residual risk. |
| testing/05_Evidence/ | Logs, screenshots, and smoke demo video. |
| testing/06_Release/Regression_Result.xlsx | Regression summary counts and blocker state. |
| testing/06_Release/Release_Decision.md | Final release decision and gate checklist. |

# 4. Test Case Coverage

| Area | Test ID range | Cases | Passed | Status |
| --- | --- | --- | --- | --- |
| Frontend | FE-T01 to FE-T10 | 10 | 10 | Pass |
| Backend | BE-T01 to BE-T10 | 10 | 10 | Pass |
| Agent | AG-T01 to AG-T08 | 8 | 8 | Pass |
| E2E | E2E-01 to E2E-10 | 10 | 10 | Pass |

All 38 designed Iteration 1 QA test cases are currently recorded as Pass. The table below provides a compact traceability index; detailed steps, expected results, actual results, and bug links remain in the four module workbooks.

| Area | Test ID | Scope | Status | Evidence |
| --- | --- | --- | --- | --- |
| Frontend | FE-T01 | Upload valid QR and click Analyze | Pass | Main regression log |
| Frontend | FE-T02 | Click Analyze QR image without choosing a file | Pass | Main regression log |
| Frontend | FE-T03 | Inspect available input workflow | Pass | Main regression log |
| Frontend | FE-T04 | Upload PNG/JPEG QR image | Pass | Main regression log |
| Frontend | FE-T05 | Upload unsupported or oversized file | Pass | Main regression log |
| Frontend | FE-T06 | Submit and click repeatedly during loading | Pass | Main regression log |
| Frontend | FE-T07 | Render low, medium, and high mock cases | Pass | Main regression log |
| Frontend | FE-T08 | Render unknown mock case | Pass | Main regression log |
| Frontend | FE-T09 | Trigger timeout response and click Retry | Pass | Main regression log |
| Frontend | FE-T10 | Render very long URL/result content | Pass | Main regression log |
| Backend | BE-T01 | GET /api/health | Pass | Main regression log |
| Backend | BE-T02 | POST /api/analyze-url with valid JSON | Pass | Main regression log |
| Backend | BE-T03 | POST /api/analyze-url with empty JSON | Pass | Main regression log |
| Backend | BE-T04 | POST invalid URL values | Pass | Main regression log |
| Backend | BE-T05 | POST /api/analyze-qr with valid QR image | Pass | Main regression log |
| Backend | BE-T06 | POST /api/analyze-qr with no-QR image | Pass | Main regression log |
| Backend | BE-T07 | POST /api/analyze-qr with unsupported file | Pass | Main regression log |
| Backend | BE-T08 | Trigger Agent timeout path | Pass | Main regression log |
| Backend | BE-T09 | Trigger invalid Agent output path | Pass | Main regression log |
| Backend | BE-T10 | Trigger unknown exception path | Pass | Main regression log |
| Agent | AG-T01 | Run analyze_url on benign development cases | Pass | Main regression log |
| Agent | AG-T02 | Run analyze_url on malicious development cases | Pass | Main regression log |
| Agent | AG-T03 | Run analyze_url on inaccessible URL | Pass | Main regression log |
| Agent | AG-T04 | Trigger tool timeout | Pass | Main regression log |
| Agent | AG-T05 | Trigger empty tool result | Pass | Main regression log |
| Agent | AG-T06 | Validate Agent outputs against schema | Pass | Main regression log |
| Agent | AG-T07 | Run analyze_url three times | Pass | Main regression log |
| Agent | AG-T08 | Run analyze_url on prompt-injection-like URL | Pass | Main regression log |
| E2E | E2E-01 | Run backend manual URL API smoke; frontend MVP is QR-only | Pass | Main regression log |
| E2E | E2E-02 | Upload valid QR through backend API and run dataset regression | Pass | Main regression log |
| E2E | E2E-03 | Run failure cases through backend QR API | Pass | Main regression log |
| E2E | E2E-04 | Upload unsupported file or oversized image | Pass | Main regression log |
| E2E | E2E-05 | Submit invalid URL to backend API | Pass | Main regression log |
| E2E | E2E-06 | Trigger timeout and retry from UI tests | Pass | Main regression log |
| E2E | E2E-07 | Trigger invalid Agent output | Pass | Main regression log |
| E2E | E2E-08 | Run full dataset QR/API regression | Pass | Main regression log |
| E2E | E2E-09 | Open deployed app and run benign, malicious, and no-QR demo paths | Pass | Deployment smoke log |
| E2E | E2E-10 | Install dependencies and start/stop backend and frontend using README-equivalent commands | Pass | Main regression log |

# 5. Automated and Regression Results

| Area | Result |
| --- | --- |
| Backend API and integration tests | 34 passed |
| Agent tests | 45 tests OK |
| Sandbox worker tests | 7 tests OK |
| Python compile check | Pass |
| Frontend tests | 24 passed across 7 test files |
| Frontend production build | Pass |
| Dataset QR/API regression | 46/46 cases matched expected status |

- 24/24 expected-success QR images returned HTTP 200.

- 24/24 decoded URLs matched expected_url exactly.

- 22/22 expected-failure QR images returned QR_NOT_FOUND.

- All dataset image paths use project-relative Linux-style paths.

- Demo image paths point to data/qr_images/demo and are valid from repository root.

# 6. Functional Area Validation

## 6.1 Frontend

Frontend validation confirms that the QR-first user interface handles upload validation, unsupported file types, loading state, duplicate-click prevention, risk result rendering, unknown state, timeout error, and Retry interaction.

## 6.2 Backend

Backend validation confirms health checks, URL validation, QR upload validation, OpenCV decoding, no-QR controlled errors, Agent timeout handling, invalid Agent output handling, and API schema consistency.

## 6.3 Agent

Agent validation confirms output field completeness, score range, risk-level enumeration, tool timeout handling, empty result behavior, repeated-run stability, and service contract compatibility with the backend.

## 6.4 End-to-End

End-to-end validation confirms the API-level manual URL path, QR image normal path, no-QR path, schema agreement, risk states, timeout Retry, invalid Agent output handling, dataset compatibility, deployment smoke, and README setup path.

# 7. Deployment Smoke Test

Deployment smoke testing was executed on the deployment server using the latest main branch. The backend health endpoint returned status ok with agent_mode=real, and the frontend completed representative benign, malicious, and no-QR user journeys.

| Smoke item | Observed result |
| --- | --- |
| Frontend loads | QR Risk Agent interface rendered successfully. |
| Backend health | GET /api/health returned status ok and agent_mode=real. |
| Benign demo sample | QR_DEMO_001 produced Low risk with score 10/100. |
| Malicious demo sample | QR_DEMO_003 produced High risk with score 85/100 and visible evidence. |
| No-QR demo sample | QR_DEMO_005 produced a controlled QR_NOT_FOUND error state. |
| Evidence capture | Screenshots and an MP4 smoke demo video were archived under testing/05_Evidence. |

Figure 1. Deployment smoke - QR Risk Agent frontend loaded.

Figure 2. Deployment smoke - benign QR sample returned Low risk.

Figure 3. Deployment smoke - malicious QR sample returned High risk.

Figure 4. Deployment smoke - no-QR sample returned a controlled error.

# 8. Defect Retest and Residual Risk

| Bug ID | Severity | Status | Retest | Title |
| --- | --- | --- | --- | --- |
| DATA-001 | S2 High | Closed | Pass | dataset.csv image paths do not match repository data directory |
| BLOCK-REAL-AGENT | S2 High | Closed | Pass | Agent branch is not merged and integrated with backend yet |
| BLOCK-DEPLOYMENT | S2 High | Closed | Pass | Deployment URL is not available yet |
| BLOCK-README | S3 Medium | Closed | Pass | README clean clone verification is not complete |
| DATA-002 | S2 High | Closed | Pass with separate DATA-004 path defect opened | Evaluation and demo datasets are missing |
| DATA-003 | S3 Medium | Open | - | Validation result actual columns are not filled |
| DATA-004 | S2 High | Closed | Pass | Demo CSV image paths point to evaluation directory |
| FE-001 | S2 High | Closed | Pass | Frontend detailed risk result states are not rendered or verified yet |
| FE-002 | S2 High | Closed | Pass | Frontend timeout Retry interaction is not implemented or verified yet |
| BLOCK-MAIN-INTEGRATION | S2 High | Closed | Pass | main does not contain runnable frontend backend and Agent implementation |
| BLOCK-LIVE-PROVIDER-KEYS | S2 High | Closed | Pass | Live provider smoke requires backend environment API keys |

No open S1 or S2 blockers remain. DATA-003 remains open as an S3 documentation follow-up because source validation CSV actual columns are blank, while executed actual results are captured in QA evidence logs.

# 9. Release Gate Result

| Gate | Status | Evidence |
| --- | --- | --- |
| All local S1/S2 defects closed and retested | Pass | Bug Log shows no open S1/S2 blockers. |
| Manual URL normal path passed | Pass | E2E-01 backend API smoke passed. |
| QR image path matches expected_url | Pass | E2E-02 and dataset regression passed. |
| No-QR image does not crash system | Pass | E2E-03 and deployment no-QR smoke passed. |
| Agent timeout and unavailable states are controlled | Pass | E2E-06 and automated error tests passed. |
| Frontend, backend, and Agent schemas are consistent | Pass | Automated frontend, backend, and Agent tests passed. |
| Demo fixed cases are stable | Pass | Benign, malicious, and no-QR demo samples passed. |
| Deployment environment completes core flow | Pass | Deployment smoke completed with real Agent mode. |
| README clone/start path verified | Pass | Fresh setup and local service lifecycle were verified. |
| Test tables, bug log, screenshots, logs, videos, and release decision archived | Pass | Evidence is stored under testing/. |

# 10. Evidence Index

| Evidence type | Repository path |
| --- | --- |
| QA narrative source | testing/06_Release/Iteration1_QA_Test_Report.md |
| Release decision source | testing/06_Release/Release_Decision.md |
| Regression workbook | testing/06_Release/Regression_Result.xlsx |
| Frontend test cases | testing/02_Test_Cases/Frontend_Test_Cases.xlsx |
| Backend test cases | testing/02_Test_Cases/Backend_Test_Cases.xlsx |
| Agent test cases | testing/02_Test_Cases/Agent_Test_Cases.xlsx |
| E2E test cases | testing/02_Test_Cases/E2E_Test_Cases.xlsx |
| Bug log | testing/04_Bug_Log/Bug_Log.xlsx |
| Main regression log | testing/05_Evidence/logs/main_full_stack_regression_2026-08-04.md |
| Deployment smoke log | testing/05_Evidence/logs/deployment_smoke_2026-08-04.md |
| Smoke demo video | testing/05_Evidence/videos/deployment_smoke_demo_2026-08-04.mp4 |
| Deployment screenshots | testing/05_Evidence/screenshots/*.png |

# 11. Final Release Decision

Decision: Ready for Iteration 1 system demo.

Rationale: the integrated MVP passed all designed QA test cases, local automated regression, dataset regression, frontend build verification, and deployment smoke testing with real Agent mode. No open S1 or S2 blockers remain. The only open item is DATA-003, which is non-blocking and limited to documentation completion in source validation CSVs.

Recommendation: use this complete Word report as the main QA release document. Keep the Markdown files, Excel workbooks, logs, screenshots, and video as supporting evidence rather than replacing them.
