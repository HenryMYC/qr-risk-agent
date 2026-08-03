# Frontend Test Cases - Iteration 1

This test plan is derived from FE-01 to FE-10 and US-03 / US-07. The current
frontend scope is QR-only: users upload a PNG, JPG, or JPEG QR image and do
not manually enter a URL. The cases must be designed before the corresponding
UI is implemented. Until the UI workflow exists, the acceptance status
remains `Not Run`.

| Test ID | Requirement | Scenario | Expected result | Status |
| --- | --- | --- | --- | --- |
| FE-T01 | QR-only scope | Upload a valid QR image and complete analysis | One `/api/analyze-qr` request is sent and the success result is displayed | Pass |
| FE-T02 | QR-only scope | Submit without selecting a QR image | No API request is sent; a required-image message is shown | Pass |
| FE-T03 | QR-only scope | Render the input workspace | QR upload controls are shown; URL field, URL mode and URL submit action are absent | Pass |
| FE-T04 | FE-02 | Upload a valid PNG or JPEG QR image | File name and size are shown; one `/api/analyze-qr` request is sent | Pass |
| FE-T05 | FE-02 | Upload a PDF or another unsupported file | Upload is rejected with a readable file-format message | Pass |
| FE-T06 | FE-03 | Click Analyze repeatedly while a request is pending | Button is disabled and only one request is sent | Pass |
| FE-T07 | FE-04 | Render Low, Medium and High Mock responses | Risk text, score, summary and recommendation map correctly | Pass |
| FE-T08 | FE-04 | Render an Unknown Mock response | Unknown is not shown as safe; cautious recommendation is shown | Pass |
| FE-T09 | FE-05 | Receive an Agent timeout response for a QR upload | A readable error is shown; Retry is available; the selected QR file is preserved | Pass |
| FE-T10 | FE-06 | Render a long URL and long summary on a narrow viewport | No horizontal overflow or broken layout occurs | Pass |

## Preconditions

- Node.js 20.19+ or another supported Node.js release
- `npm install` completed in `frontend/`
- Mock responses are available in `src/mocks/apiResponses.ts`
- The UI workflow is implemented before acceptance tests are marked Pass

## Status rules

- `Not Run`: test design exists but the relevant UI has not been executed.
- `Pass`: actual steps were executed and evidence was recorded.
- `Fail`: actual behaviour differs from the expected result and a Bug ID is linked.
- `Blocked`: execution cannot proceed because of a dependency or environment issue.

## Evidence to add later

- Browser screenshot or recording
- Test runner output
- Network request evidence where relevant
- Related commit or Merge Request
- Bug ID and retest evidence for failures

## QR-only scope change execution record

- Date: 2026-08-03
- Runtime: Node.js 20.20.2
- Scope change: removed manual URL input, URL validation, and frontend URL submission
- Automated tests: Vitest - 7 test files and 24 tests passed
- Production check: TypeScript and Vite build passed
- Browser smoke check: QR-only input rendered, URL controls were absent, and a selected PNG filename was shown
- Result regression coverage: Low / Medium / High / Unknown and Agent Timeout / Retry tests passed
- Responsive check: decoded long URL and long summary remain within the viewport
- Browser console: no error-level messages during the responsive result check
- Live FastAPI integration: `QR_DEMO_001.png` returned HTTP 200 with a decoded URL and Unknown result
- Live FastAPI error integration: `QR_DEMO_005.png` returned `QR_NOT_FOUND` with no Retry action
- Backend regression suite: 32 tests passed on Python 3.11.15
