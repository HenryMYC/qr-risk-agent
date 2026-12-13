# Iteration 2 Quality Assurance

This directory contains the independent, rubric-aligned QA package for the Iteration 2 refined QR Risk Agent.

## Current controlled baseline

| Item | Value |
|---|---|
| QA branch | `test/i2-integration` |
| Latest source baseline | `origin/main@8c48821` |
| Tested merge | `6f1cc2f20d5a26af9fbec8eb2910a3c2237571ab` |
| Sandbox execution commit | `27b83ca02578b8e42405d3cce6a499ba04b178e7` |
| Shared contract | Iteration 2 Shared Interface and API Contract v1.0 |
| Dataset | `data/dataset_iteration2.csv` |
| Dataset snapshot | 101 rows; 92 expected decode successes; 9 expected failures |
| Final QA decision | `READY` |

The latest integrated build passed regression, seven-type classification, OCR context, privacy, browser, local built-preview and hardened Playwright sandbox checks. An approved-credential retest reconciled all eleven prior Web-risk deviations, including High/85 results for all five public malicious fixtures. QA also detected an S2 provider-credential logging defect; fix `d65ad14` passed automated and provider-enabled log retesting, so the defect is closed. The final local release decision is `READY` with no open S1 or S2 record.

## Rubric alignment

The package provides auditable evidence for:

1. Feedback-driven refinement from the URL-only Iteration 1 flow to seven QR payload types, embedded-image QR detection and context-action comparison.
2. Iteration planning through requirement IDs, acceptance criteria, controlled expected results and release gates.
3. Audience-centred implementation through cautious Unknown handling, redaction, warnings and prevention of unsafe actions.
4. Continuous testing of the actual integrated build through regression, 101 live images, contract tests, browser E2E and deployment checks.
5. Professional documentation with reproducible steps, environments, inputs, expected and actual results, defects and release decisions.

## Directory map

- `01_Test_Plan/`: strategy, environment definitions, entry criteria and exit criteria.
- `02_Test_Cases/Iteration2_Test_Case_Catalog.md`: reviewable catalogue of all 59 controlled tests.
- `02_Test_Cases/Iteration2_QA_Tracker.xlsx`: authoritative dashboard, traceability, results, Bug Log and Release Gate.
- `03_Test_Data/`: dataset inventory, freeze controls and independent validator.
- `04_Bug_Log/`: defect-recording rules; active records are maintained in the QA Tracker.
- `05_Evidence/command_logs/`: exact environment, command and result records.
- `05_Evidence/live_api/`: machine-readable per-case live API and contract evidence.
- `05_Evidence/screenshots/2026-08-21/`: browser result, error and responsive-layout evidence.
- `06_Release/Iteration2_Deployment_and_E2E_Report.md`: reproducible deployment and E2E procedure matrix.
- `06_Release/Iteration2_Final_QA_and_Release_Test_Report.md`: final rubric-aligned test report and release decision.
- `06_Release/Release_Gate.md`: current release criteria, blockers and retest requirements.

## Evidence rule

A test may be marked `Pass` only after execution against a named environment and Git commit. Every executed test records its actual result and evidence reference. Every failure links to a Bug ID and requires an independent retest before closure.

## Expected-result control

Expected results are frozen before execution. They may change only through an approved contract, policy or dataset correction. Testers do not relabel failed results after observing application output.

## Language rule

All files, test records, evidence notes, branch names and commit messages added by QA for Iteration 2 are written in English.
