# Release Decision

## Release Status

Current decision: `Not Ready`

## Gate Checklist

- [ ] All S1 and S2 bugs are closed and retested.
- [ ] `E2E-01` manual URL normal path passed.
- [ ] `E2E-02` QR normal path passed.
- [ ] `E2E-03` no-QR image failure path passed.
- [ ] `E2E-06` Agent timeout retry path passed.
- [ ] `E2E-09` deployed smoke test passed.
- [ ] Frontend, backend, and Agent response schemas match.
- [ ] Frontend result states and timeout retry interaction passed.
- [ ] Demo data is fixed and verified.
- [ ] README clean clone verification passed.
- [ ] Evidence is archived under `testing/05_Evidence/`.

## Open Blockers

- `BLOCK-MAIN-INTEGRATION`: Team confirmed `main` as the integration baseline, but `main@3067de1` does not contain runnable frontend, backend, or Agent implementation yet.
- `DATA-004`: Demo CSV image paths point to the evaluation folder instead of the demo folder.
- `DATA-003`: Validation result `actual` columns are not filled yet.
- `FE-001`: Frontend detailed result display for low, medium, high, and unknown states is not verified yet.
- `FE-002`: Frontend timeout Retry interaction is not implemented or verified yet.
- `BLOCK-REAL-AGENT`: Agent branch tests pass, but full backend integration and E2E Real Agent flow are not verified yet.
- `BLOCK-DEPLOYMENT`: Deployment smoke test cannot run yet.
- `BLOCK-README`: README recovery test cannot run yet.

## Final Notes

Update this file after the final regression round and record the final commit hash used for submission.
