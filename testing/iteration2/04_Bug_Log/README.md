# Iteration 2 Bug Log Rules

The live Bug Log is maintained in `Iteration2_QA_Tracker.xlsx`.

Every failed acceptance, contract, integration, E2E, regression or release test must create a defect record containing:

- Unique Bug ID.
- Related Test ID and requirement.
- Detected date, environment and commit.
- Reproduction steps.
- Expected and actual result.
- Severity: S1, S2, S3 or S4.
- Single owner.
- Status and target fix date.
- Fix branch, commit or Merge Request.
- Independent retest date, result and evidence.

S1 and S2 defects prohibit release until they are closed and independently retested.

## Current provider-enabled retest status

| Bug ID | Severity | Status | Current result | Required action |
|---|---:|---:|---|---|
| I2-BUG-WEB-001 | S2 High | Closed | All five public malicious fixtures returned High/85 with confirmed-malicious evidence | Preserve the provider-enabled regression coverage |
| I2-BUG-SEC-001 | S2 High | Closed | Fix `d65ad14` suppresses `httpx` and `httpcore` INFO request logs; the 179-test suite and a provider-enabled WEB-MAL-001 retest produced no credential-bearing log entry | Preserve `test_logging_security.py` and repeat log inspection after transport or logging changes |

Provider-enabled machine-readable evidence is stored in `../05_Evidence/live_api/iteration2_provider_enabled_web_retest_results.json`.
