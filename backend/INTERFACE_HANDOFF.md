# Backend Interface Handoff

## No New External API Required

The implementation uses exactly the frozen endpoints:

- `GET /api/health`
- `POST /api/analyze-url`
- `POST /api/analyze-qr`

No additional endpoint is required.

## One Integration Detail to Confirm

Member 3 must provide the Python import path of the real `analyze_url(url: str) -> dict` function. Set that path through `REAL_AGENT_CALLABLE` using `package.module:function` format. This is an internal deployment configuration and does not alter the frontend contract.

## Frontend Contract

- `/api/analyze-url` receives JSON containing `url` and optional fixed `source=manual_input`.
- `/api/analyze-qr` receives multipart field `file` containing PNG or JPEG.
- Both endpoints return the same success or error Schema.
- Retry UI should follow `error.retryable`.

## Agent Contract

Required result keys:

- `input_url`
- `final_url`
- `binary_prediction`
- `risk_level`
- `risk_score`
- `summary`
- `evidence`
- `recommendation`

The backend rejects missing fields, extra fields, invalid risk enums, and scores outside 0-100 as `AGENT_INVALID_OUTPUT`.

