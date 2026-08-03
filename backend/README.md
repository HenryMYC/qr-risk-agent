# FIT5238 Iteration 1 FastAPI Backend

This directory contains the Member 2 backend deliverable for the QR and URL risk analysis MVP. It implements BE-00 to BE-07 and backend tests BE-T01 to BE-T10 from the frozen Iteration 1 requirements.

## Fixed API Contract

The backend exposes only the three agreed endpoints:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Return backend status and current Agent mode |
| `POST` | `/api/analyze-url` | Validate and analyse a manually entered URL |
| `POST` | `/api/analyze-qr` | Validate an image, decode its QR URL, then analyse it |

API documentation is available at `http://localhost:8000/docs` while the service is running.

## Environment

- Python 3.11.x
- FastAPI and Uvicorn
- Pydantic 1.10
- OpenCV QRCodeDetector
- pytest

Create an isolated environment from the repository root and install both backend and Agent dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
cp backend/.env.example backend/.env
```

On Windows PowerShell, activate the environment with `.\.venv\Scripts\Activate.ps1` and copy the example with `Copy-Item backend/.env.example backend/.env`.

Start the integrated API from the repository root so both `backend/app` and the root-level `agent` package are importable:

```bash
PYTHONPATH=.:backend python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

For Windows PowerShell, set `$env:PYTHONPATH = ".;backend"` before running the same `python -m uvicorn` command.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `USE_MOCK_AGENT` | `false` in `.env.example` | Select Mock or Real Agent mode |
| `AGENT_TIMEOUT_SECONDS` | `60` | Total budget for waiting for capacity and running the Agent |
| `AGENT_MAX_CONCURRENCY` | `2` | Maximum simultaneous Agent calls per backend process |
| `MAX_UPLOAD_BYTES` | `5242880` | Maximum QR image size |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated allowed frontend origins |
| `REAL_AGENT_CALLABLE` | `agent:analyze_url` | Root-level Agent callable in `package.module:function` format |
| `DEEPSEEK_API_KEY` | empty | Enables DeepSeek orchestration when set through a local secret |
| `GOOGLE_SAFE_BROWSING_API_KEY` | empty | Enables Google Safe Browsing reputation lookup |
| `VIRUSTOTAL_API_KEY` | empty | Enables existing VirusTotal URL-report lookup |
| `SANDBOX_BASE_URL` | empty | Enables the separately deployed Playwright sandbox |

The full integration uses:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
```

The callable is exported by the root-level `agent` package and implements `analyze_url(url: str) -> dict`. It returns the frozen eight-field Agent result. QR validation and decoding remain backend responsibilities; the Agent receives only the normalized HTTP(S) URL.

Keep all provider keys in the ignored `backend/.env` file or deployment secrets. Do not copy real keys into `.env.example` or Git.

OpenCV decoding runs in a worker thread so QR requests do not block the FastAPI event loop. Agent calls use a dedicated bounded thread pool. A timed-out synchronous Agent can continue running in its worker thread, so the slot remains occupied until that call finishes.

`AGENT_TIMEOUT_SECONDS` covers both waiting for an Agent slot and executing the Agent. Every network, LLM, or other tool used by the real Agent must enforce its own shorter timeout. If tools run sequentially, their combined timeout budget plus Agent processing time must remain below the backend total timeout. The current deployment uses one backend process; additional Uvicorn workers would each have their own concurrency pool.

## Request Examples

Health check:

```powershell
Invoke-RestMethod -Method Get -Uri http://localhost:8000/api/health
```

Manual URL analysis:

```powershell
$body = @{ url = "https://www.monash.edu"; source = "manual_input" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/analyze-url -ContentType "application/json" -Body $body
```

QR image analysis:

```powershell
curl.exe -X POST http://localhost:8000/api/analyze-qr -F "file=@sample.png;type=image/png"
```

## Success Response

```json
{
  "success": true,
  "analysis_id": "a-example",
  "input_url": "https://www.monash.edu",
  "final_url": "https://www.monash.edu",
  "binary_prediction": 0,
  "risk_level": "low",
  "risk_score": 8,
  "summary": "No strong malicious indicators were detected.",
  "evidence": [],
  "recommendation": "The link appears low risk. Continue to use normal caution."
}
```

`risk_level` is restricted to `low`, `medium`, `high`, or `unknown`. `risk_score` is an integer from 0 to 100. `binary_prediction` is `0`, `1`, or `null`.

## Error Response

```json
{
  "success": false,
  "error": {
    "code": "QR_NOT_FOUND",
    "message": "No readable QR code was found in the image.",
    "retryable": false
  }
}
```

Implemented error codes: `INVALID_URL`, `UNSUPPORTED_FILE_TYPE`, `FILE_TOO_LARGE`, `QR_NOT_FOUND`, `AGENT_TIMEOUT`, `AGENT_INVALID_OUTPUT`, `AGENT_UNAVAILABLE`, and `INTERNAL_ERROR`.

## Tests

Run all backend unit and API tests:

```powershell
python -m pytest -q
```

The tests cover BE-T01 to BE-T10, real QR image decoding, file size limits, schema boundaries, CORS, OpenAPI paths, Mock/Real Agent contracts, prevention of internal error leakage, QR thread offloading, Agent concurrency limits, and timeout behaviour while waiting for Agent capacity.

## Repository Rules

Course code must be hosted in the private Faculty of IT GitLab Enterprise repository using HTTPS authentication. Do not commit `.env`, API keys, tokens, virtual environments, caches, or generated logs. This backend does not configure an automated CI/CD pipeline because the unit instructions state that FIT GitLab CI/CD performance is heavily limited.
