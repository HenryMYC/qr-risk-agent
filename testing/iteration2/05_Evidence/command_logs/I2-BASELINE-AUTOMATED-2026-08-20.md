# Iteration 2 Baseline Automated Test Evidence

## Execution identity

- Date: 2026-08-20
- QA branch: `test/i2-integration`
- Full commit: `c4c0ad56b7ea6ab891fe11fbb7c88329480e4551`
- Application baseline: Frontend-Backend Iteration 2 integration
- Agent status: Iteration 2 multi-type Agent not integrated
- Operating system: macOS 14.2.1
- Python: 3.11.15 in isolated `/tmp/i2qa-venv`
- Node: 24.14.0
- npm: 11.9.0

Node 24 satisfies the repository declaration `>=20.19.0`, but the project documentation recommends Node 20.x. A clean release environment must still validate the documented 20.x baseline.

## Backend regression

Command:

```text
PYTHONPATH=.:backend /tmp/i2qa-venv/bin/python -m pytest -q backend/tests
```

Result: `PASS - 91 passed in 4.64s`

The first run emitted two non-product warnings because the managed sandbox prevented pytest from writing `.pytest_cache`. Test execution completed successfully. Future evidence commands use `-p no:cacheprovider` where cache output is unnecessary.

## Frontend regression

Command:

```text
npm --prefix frontend test -- --run
```

Result: `PASS - 10 test files passed; 54 tests passed in 2.36s`

The first sandboxed attempt stopped before test collection because Vite could not create `frontend/node_modules/.vite-temp`. The same command was rerun with approved filesystem access and completed successfully. The sandbox restriction is an environment event, not a product defect or failed test case.

## Frontend production build

Command:

```text
npm --prefix frontend run build
```

Result: `PASS`

Build output:

- 1,587 modules transformed.
- `dist/index.html`: 0.47 kB.
- CSS asset: 11.23 kB.
- JavaScript asset: 164.70 kB.
- Vite build duration: 840 ms.

## Iteration 1 Agent regression on the current baseline

Command:

```text
PYTHONPATH=.:backend /tmp/i2qa-venv/bin/python -m pytest -q -p no:cacheprovider agent/test
```

Result: `PASS - 45 passed in 0.13s`

This result protects the existing Iteration 1 Agent baseline. It does not validate the unmerged Iteration 2 multi-type Agent and therefore does not close the Iteration 2 Agent release gate.

## Sandbox policy regression

Command:

```text
PYTHONPATH=.:backend /tmp/i2qa-venv/bin/python -m pytest -q -p no:cacheprovider sandbox_worker/test
```

Result: `PASS - 7 passed in 0.01s`

## Dataset structure and held-out coverage

Command:

```text
python3.11 testing/iteration2/03_Test_Data/validate_iteration2_dataset.py
```

Result: `PASS`

- 101 rows.
- Development: 67; Evaluation: 26; Demo: 8.
- Expected decode success: 92; expected decode failure: 9.
- Evaluation covers all seven payload types.
- Demo covers all seven payload types.
- Evaluation embedded context: four mismatch and three match posters.
- `base_case_id` split leaks: 0.

## Baseline interpretation

The current Frontend-Backend baseline is suitable for continued integration testing. It is not release-ready because the Iteration 2 Agent is not integrated, real OCR context E2E is not executed, deployed smoke is not executed and the final release commit is not frozen.
