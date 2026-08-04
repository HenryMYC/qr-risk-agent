# Release Decision

## Release Status

Current decision: `Ready for Iteration 1 system demo`

## Gate Checklist

- [x] All local S1 and S2 bugs found before 2026-08-04 are closed and retested.
- [x] `E2E-01` backend manual URL API smoke passed.
- [x] `E2E-02` QR normal path passed in local Mock environment.
- [x] `E2E-03` no-QR image failure path passed.
- [x] `E2E-06` Agent timeout retry path passed in automated frontend/backend tests.
- [x] `E2E-09` deployed smoke test passed.
- [x] Frontend, backend, and Agent response schemas match in automated tests.
- [x] Frontend result states and timeout retry interaction passed.
- [x] Demo data is fixed and verified.
- [x] README local setup and service lifecycle verified in a fresh worktree using Mock Agent.
- [x] Evidence is archived under `testing/05_Evidence/`.

## Open Blockers

- No open S1/S2 blockers remain after deployed smoke testing.
- `DATA-003` remains as a non-blocking S3 documentation follow-up: validation result `actual` columns are still blank in source CSVs, while executed actual results are recorded in QA evidence logs.

## Final Notes

Latest local regression baseline: `origin/main@2d8786c`, recorded in `testing/05_Evidence/logs/main_full_stack_regression_2026-08-04.md`.

Deployment smoke baseline: `main@2d8786c`, recorded in `testing/05_Evidence/logs/deployment_smoke_2026-08-04.md`.

The deployment URL `http://10.193.0.10:5173` appears to be an internal server address. Team members may need Monash VPN / FIT network access, or administrator support for a public reverse proxy, to access it outside the server network.
