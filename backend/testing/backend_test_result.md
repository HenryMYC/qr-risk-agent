# Backend Test Result

## Environment

- Date: 2026-08-02
- Platform: Windows
- Python: 3.11.5
- Agent mode: Mock
- Command: `.\.venv\Scripts\python.exe -m pytest -q`

## Result

```text
................................                                         [100%]
32 passed
```

## Coverage Mapping

| Test ID | Covered behaviour |
|---|---|
| BE-T01 | Health status and Agent mode |
| BE-T02 | Valid URL and complete success Schema |
| BE-T03 | Missing URL returns 422 `INVALID_URL` |
| BE-T04 | Invalid and non-http(s) URLs are rejected |
| BE-T05 | Real generated QR image decodes to exact expected URL |
| BE-T06 | Image without QR returns 422 `QR_NOT_FOUND` |
| BE-T07 | PDF/TXT-style upload returns 415 `UNSUPPORTED_FILE_TYPE` |
| BE-T08 | Agent timeout returns 504 `AGENT_TIMEOUT` |
| BE-T09 | Missing Agent field returns 502 `AGENT_INVALID_OUTPUT` |
| BE-T10 | Unknown exception returns safe 500 without internal details |

Additional tests cover file size limits, CORS, OpenAPI paths, strict risk score and risk level validation, all four Mock risk states, Agent unavailability, and the Real Agent callable adapter.

Concurrency tests additionally verify that two QR requests decode in worker threads, Agent execution does not exceed the configured limit, and waiting for Agent capacity is included in the total timeout.
