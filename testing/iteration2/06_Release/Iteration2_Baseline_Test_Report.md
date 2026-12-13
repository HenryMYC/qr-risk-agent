# Iteration 2 Baseline Test Report

## Decision

`NOT READY - CONTINUE INTEGRATION AND TESTING`

## Tested baseline

| Field | Value |
| --- | --- |
| Date | 2026-08-20 |
| QA branch | `test/i2-integration` |
| Commit | `c4c0ad56b7ea6ab891fe11fbb7c88329480e4551` |
| Included modules | Iteration 2 Frontend and Backend integration |
| Missing dependency | Iteration 2 multi-type Agent branch |
| OCR context E2E | Not Run; OCR-enabled environment not verified |

## Independent results

| Area | Result | Interpretation |
| --- | --- | --- |
| Backend regression | 91 passed | Current Backend baseline is stable under its automated suite. |
| Frontend regression | 54 passed across 10 files | Current Frontend baseline is stable under its automated suite. |
| Frontend production build | Pass | TypeScript and Vite production build succeed. |
| Existing Agent regression | 45 passed | Iteration 1 Agent compatibility baseline remains stable; Iteration 2 Agent is not tested here. |
| Sandbox policy regression | 7 passed | Existing sandbox policy tests remain stable. |
| Dataset structural validation | Pass | Paths, split isolation and minimum held-out coverage gates pass. |

## Rubric evidence status

### Refinement and enhancement from feedback

The branch contains Frontend and Backend support for seven payload types and embedded QR fixtures. Dataset structure supports held-out context evaluation. The full refinement claim remains incomplete until the Iteration 2 Agent and real OCR context path are integrated and independently executed.

### Planning

The QA plan freezes 59 independent test cases before full implementation is merged. Each test records a requirement, rubric criterion, priority, release-gate status, preconditions, environment, steps, expected result, actual result, status, evidence and Bug ID.

### Design and implementation

Planned validation covers safe non-web handling, privacy redaction, Unknown abstention, context warnings, failure degradation and prevention of automatic Pay, Add, Launch or Connect actions. Owner-written UI and Backend tests pass, but independent live browser and Agent-path validation remain open.

### Actual build and continuous testing

The current Frontend, Backend, existing Agent and sandbox automated suites pass. The build is not final: full Backend-Agent integration, OCR E2E, deployment smoke, clean setup and final regression remain release blockers.

### Documentation

The English-only QA package contains a test plan, environment matrix, dataset inventory, executable tracker, Bug Log, evidence rules and release gate. Post-development Actual Results must continue to be added without rewriting pre-development expectations.

## Open release blockers

1. Merge the Iteration 2 multi-type Agent through the team integration branch.
2. Rerun the combined Backend, Agent, Frontend and sandbox suites on one commit.
3. Verify the strict Backend-Agent V2 contract and legacy URL compatibility.
4. Enable real OCR and execute held-out context match and mismatch cases.
5. Run independent seven-type browser/API E2E and privacy checks.
6. Run deployed incognito smoke and README clean setup.
7. Close and retest every S1/S2 defect before the final decision.
