# Test Cases Index

The executable test case table is maintained in `QA_Test_Cases.csv`.

## Coverage

| Area | Test IDs | Purpose |
| --- | --- | --- |
| Frontend | FE-T01 to FE-T10 | Validate input, upload, loading, result, error, retry, and layout states. |
| Backend | BE-T01 to BE-T10 | Validate health, URL/QR endpoints, validation, error schema, and Agent adapter failures. |
| Agent | AG-T01 to AG-T08 | Validate structured output, schema compliance, failure handling, repeatability, and prompt-injection resistance. |
| End-to-end | E2E-01 to E2E-10 | Validate complete workflows in local and deployed environments. |

## Release Gate Tests

The core release gate tests are:

- `E2E-01`: Manual URL normal path.
- `E2E-02`: QR normal path.
- `E2E-03`: No-QR image failure path.
- `E2E-06`: Agent timeout and retry path.
- `E2E-09`: Deployed smoke test.

