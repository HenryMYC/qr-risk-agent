# Frontend Test Cases - Iteration 1

This test plan is derived from FE-01 to FE-10 and US-03 / US-07. The cases
must be designed before the corresponding UI is implemented. Until the UI
workflow exists, the acceptance status remains `Not Run`.

| Test ID | Requirement | Scenario | Expected result | Status |
| --- | --- | --- | --- | --- |
| FE-T01 | FE-01 | Submit a valid HTTP or HTTPS URL | One `/api/analyze-url` request is sent and the success result is displayed | Pass |
| FE-T02 | FE-01 | Submit an empty URL | No API request is sent; a required-field message is shown | Pass |
| FE-T03 | FE-01 | Submit `ftp://` or another unsupported protocol | No API request is sent; only HTTP/HTTPS is accepted | Pass |
| FE-T04 | FE-02 | Upload a valid PNG or JPEG QR image | File name and size are shown; one `/api/analyze-qr` request is sent | Pass |
| FE-T05 | FE-02 | Upload a PDF or another unsupported file | Upload is rejected with a readable file-format message | Pass |
| FE-T06 | FE-03 | Click Analyze repeatedly while a request is pending | Button is disabled and only one request is sent | Pass |
| FE-T07 | FE-04 | Render Low, Medium and High Mock responses | Risk text, score, summary and recommendation map correctly | Pass |
| FE-T08 | FE-04 | Render an Unknown Mock response | Unknown is not shown as safe; cautious recommendation is shown | Pass |
| FE-T09 | FE-05 | Receive an Agent timeout response | A readable error is shown; Retry is available; original input is preserved | Pass |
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

## Stage 4 execution record

- Date: 2026-08-03
- Runtime: Node.js 20.20.2
- Automated tests: Vitest - 7 test files and 29 tests passed
- Production check: TypeScript and Vite build passed
- Browser checks: Low result, Unknown caution state, Agent Timeout and Retry passed
- Responsive check: 375 px viewport with a 434-character URL; no horizontal overflow
- Browser console: no error-level messages during the responsive result check
