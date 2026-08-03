# Backend Branch Pytest Evidence

## Test Round

- Date: 2026-08-03
- Tested branch: `origin/feat/backend-api`
- Tested commit: `46293f8`
- Local worktree: `/private/tmp/qr-risk-agent-backend-test`
- Environment: Local Mock
- Python: 3.11.15
- Virtual environment: `/private/tmp/qr-backend-venv311`
- Command: `/private/tmp/qr-backend-venv311/bin/python -m pytest -q`

## Result

```text
.............................                                            [100%]
29 passed in 3.74s
```

## Coverage Recorded

This test run is recorded as evidence for:

- `BE-T01`: `GET /api/health`
- `BE-T02`: valid URL API success schema
- `BE-T03`: missing URL error
- `BE-T04`: invalid URL error
- `BE-T05`: valid QR image path
- `BE-T06`: no-QR image error
- `BE-T07`: unsupported file type error
- `BE-T08`: Agent timeout
- `BE-T09`: invalid Agent output
- `BE-T10`: unknown backend exception handling

## Notes

An initial attempt using Python 3.12 failed before test execution because the backend branch pins FastAPI 0.103.2 and Pydantic 1.10.13, which are documented for Python 3.11.x in the backend README. The passing result above uses the documented Python 3.11 environment.

