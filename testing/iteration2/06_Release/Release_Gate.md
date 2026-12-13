# Iteration 2 Release Gate

## Current decision

> **`READY - ALL CONTROLLED RELEASE GATES PASSED; CREDENTIAL-LOGGING FIX VERIFIED`**

| Decision field | Value |
|---|---|
| Decision date | 2026-08-21, Asia/Shanghai |
| QA branch | `test/i2-integration` |
| Latest source baseline | `origin/main@8c48821` |
| Tested merge | `6f1cc2f20d5a26af9fbec8eb2910a3c2237571ab` |
| Sandbox execution commit | `27b83ca02578b8e42405d3cce6a499ba04b178e7` |
| Testing Lead | QA Lead |
| Open S1 / S2 records | 0 |

Local real-mode integration, production-build preview, hardened Playwright sandbox deployment and provider-enabled Web-risk retesting passed. The credential-logging defect detected by QA is closed after fix `d65ad14`, automated regression and a clean provider-enabled log inspection. All 101 controlled dataset expectations are reconciled. Public Nginx/TLS hosting is outside the stated local-deployment scope.

## Gate checklist

| Gate | Criterion | Status | Evidence / note |
|---|---|---:|---|
| RG-01 | Release commit frozen and recorded | Pass | Source and tested merge recorded in the final report |
| RG-02 | Frontend, Backend and Agent use Shared Contract v1.0 | Pass | Automated and live contract validation |
| RG-03 | All automated suites pass | Pass | 179 Python tests and 54 Frontend tests |
| RG-04 | Seven payload types pass independent E2E validation | Pass | 92/92 decoded payload types and complete Demo rehearsal |
| RG-05 | Unknown and `QR_NOT_FOUND` independently validated | Pass | HTTP 200 Unknown and nine expected HTTP 422 failures |
| RG-06 | Non-Web payloads trigger no unsafe external actions | Pass | Web tools skipped; no unsafe UI controls |
| RG-07 | Held-out OCR context minimum passes | Pass | Four Evaluation mismatches and three matches; 27/27 relevant cases overall |
| RG-08 | OCR empty/unavailable degrades safely | Pass | Two live empty cases and automated unavailable path |
| RG-09 | Privacy and redaction checks pass | Pass | 92/92 successful responses |
| RG-10 | Consecutive mixed requests show no state leakage | Pass | 101 consecutive requests completed |
| RG-11 | Cache isolation across context fingerprints passes | Pass | observation-scope miss/hit and new analysis IDs |
| RG-12 | Iteration 1 core regression passes | Pass | legacy Agent and `/api/analyze-url` compatibility |
| RG-13 | Frontend production build passes | Pass | 1,587 modules transformed |
| RG-14 | Hardened local sandbox deployment smoke passes | Pass | Docker Desktop, official seccomp, authenticated Chromium and Backend-Agent-sandbox chains passed |
| RG-15 | README setup passes in a fresh clone | **Not Run** | Setup passed in existing QA worktree only |
| RG-16 | Final Demo assets and two rehearsals pass | Pass | Eight Demo inputs passed live API and browser rehearsals |
| RG-17 | No S1 Critical or S2 High defect remains open | **Pass** | I2-BUG-WEB-001 and I2-BUG-SEC-001 are closed after independent retest |
| RG-18 | Limitations and deferred items documented | Pass | Final QA and deployment reports |
| RG-19 | Approved provider credentials produce frozen malicious-URL results | Pass | Five WEB-MAL fixtures independently returned High/85 with confirmed-malicious evidence |
| RG-20 | Provider secrets never appear in logs | **Pass** | Fix `d65ad14`; regression test and provider-enabled WEB-MAL-001 retest showed no credential-bearing transport log |

## Follow-up

Execute the root README setup in a fresh clone when a clean host is available. This is retained as a non-blocking documentation follow-up because the complete local deployment was verified in the existing QA worktree.

## Evidence

- `Iteration2_Final_QA_and_Release_Test_Report.md`
- `Iteration2_Deployment_and_E2E_Report.md`
- `../05_Evidence/command_logs/I2-FINAL-AUTOMATED-2026-08-21.md`
- `../05_Evidence/live_api/`
- `../05_Evidence/screenshots/2026-08-21/`
- `../02_Test_Cases/Iteration2_QA_Tracker.xlsx`
