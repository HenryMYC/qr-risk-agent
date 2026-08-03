# Release Decision

## Release Status

Current decision: `Ready for staging deployment testing; not final release until deployed smoke passes`

## Gate Checklist

- [x] All local S1 and S2 bugs found before 2026-08-04 are closed and retested.
- [x] `E2E-01` backend manual URL API smoke passed.
- [x] `E2E-02` QR normal path passed in local Mock environment.
- [x] `E2E-03` no-QR image failure path passed.
- [x] `E2E-06` Agent timeout retry path passed in automated frontend/backend tests.
- [ ] `E2E-09` deployed smoke test passed.
- [x] Frontend, backend, and Agent response schemas match in automated tests.
- [x] Frontend result states and timeout retry interaction passed.
- [x] Demo data is fixed and verified.
- [x] README local setup and service lifecycle verified in a fresh worktree using Mock Agent.
- [x] Evidence is archived under `testing/05_Evidence/`.

## Open Blockers

- `BLOCK-LIVE-PROVIDER-KEYS`: Live DeepSeek, Google Safe Browsing, and VirusTotal smoke testing still requires `backend/.env` keys in the local or deployment environment.
- `BLOCK-DEPLOYMENT`: Deployment smoke test cannot run yet.
- `DATA-003`: Validation result `actual` columns are still blank in source CSVs; executed results are currently recorded in QA evidence logs.

## Final Notes

Latest local regression baseline: `origin/main@2d8786c`, recorded in `testing/05_Evidence/logs/main_full_stack_regression_2026-08-04.md`.

Update this file again after导师服务器 deployment smoke testing. Only mark final release ready when `E2E-09` passes.
