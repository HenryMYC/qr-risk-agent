# Backend Interface Handoff

## No New External API Required

The implementation uses exactly the frozen endpoints:

- `GET /api/health`
- `POST /api/analyze-url`
- `POST /api/analyze-qr`

No additional endpoint is required.

## One Integration Detail to Confirm

Member 3 must provide the Python import path of the real `analyze_url(url: str) -> dict` function. Set that path through `REAL_AGENT_CALLABLE` using `package.module:function` format. This is an internal deployment configuration and does not alter the frontend contract.

## Concurrency and Timeout Contract

- `AGENT_MAX_CONCURRENCY` defaults to `2` simultaneous Agent calls per backend process.
- `AGENT_TIMEOUT_SECONDS` defaults to `30` seconds and includes waiting for Agent capacity plus Agent execution.
- Every Agent tool must have its own shorter timeout. For sequential tools, the combined tool timeout budget plus processing time must remain below the backend total.
- A synchronous Agent call cannot be forcibly stopped when the HTTP request times out. Agent tools must therefore honour their own timeouts and return promptly.
- Sandbox concurrency limiting is deferred for this iteration, as agreed by the team.

These are internal runtime rules. No new frontend endpoint or response field is required.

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
