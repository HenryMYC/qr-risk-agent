# Iteration 1 Test Plan

## Scope

This plan covers the Iteration 1 MVP test baseline for the QR Risk Agent system:

- Frontend URL input, QR upload, loading, result, error, retry, and layout states.
- FastAPI health check, URL analysis, QR analysis, validation, error mapping, and Agent adapter behavior.
- Agent structured URL risk output, schema validation, timeout/tool failure handling, and repeatability.
- End-to-end manual URL and QR code workflows in local and deployed environments.

## Fixed API Contract

The following endpoints are fixed for Iteration 1 testing:

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Check backend service status and current Agent mode. |
| POST | `/api/analyze-url` | Analyze a manually entered URL. |
| POST | `/api/analyze-qr` | Upload a QR image, decode the embedded URL, and analyze it. |

Allowed `risk_level` values are `low`, `medium`, `high`, and `unknown`.

## Test Assets

- Test cases: `tests/02_Test_Cases/QA_Test_Cases.csv`
- Data notes: `tests/03_Test_Data/sample_index.md`
- Mock responses: `tests/03_Test_Data/mock_responses/`
- Bug log: `tests/04_Bug_Log/Bug_Log.csv`
- Environment matrix: `tests/01_Test_Plan/Test_Environment_Matrix.md`
- Release decision: `tests/06_Release/Release_Decision.md`

## Status Rules

Use only these status values:

- `Not Run`: Test is designed but not executed.
- `Blocked`: Test cannot run because code, data, environment, or deployment is missing.
- `Pass`: Actual result matches the expected result and evidence is recorded.
- `Fail`: Actual result does not match the expected result and a Bug ID is linked.

Do not mark a test as `Pass` before execution.

## Severity Rules

| Severity | Meaning | Handling Rule |
| --- | --- | --- |
| S1 Critical | Core workflow crash, service cannot start, or credential leak. | Must fix immediately; do not release. |
| S2 High | URL/QR core path failure, missing required response fields, or deployment unavailable. | Must fix before submission. |
| S3 Medium | Unclear error message, boundary failure, or visible layout issue. | Fix where possible; document limitation if not fixed. |
| S4 Low | Minor visual or non-critical wording issue. | Can move to Iteration 2 backlog. |

## Release Gates

Before release, all of the following must be true:

- All S1 and S2 bugs are closed and retested.
- `E2E-01`, `E2E-02`, `E2E-03`, `E2E-06`, and `E2E-09` pass.
- Frontend, backend, and Agent use the same response schema.
- Demo cases include at least one benign URL, one malicious or simulated high-risk URL, and one QR decode failure.
- README local setup has been verified from a clean clone.
- Evidence, bug log, environment matrix, and release decision are archived.

