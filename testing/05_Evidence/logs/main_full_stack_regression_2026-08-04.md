# Main Full-Stack Regression Evidence

Date: 2026-08-04

Target branch: `origin/main`

Target commit: `2d8786c`

Purpose:

Validate the latest integrated Iteration 1 MVP baseline after frontend, backend, Agent, and dataset changes were merged to `main`.

## Environment

- Python: `3.11.15`
- Node.js: `v24.14.0`
- npm: `11.9.0`
- Backend URL used for local smoke: `http://127.0.0.1:8000`
- Frontend URL used for local smoke: `http://127.0.0.1:5173`
- Agent mode for local service smoke: Mock Agent
- Real external provider keys: not provided to Codex; live DeepSeek / Safe Browsing / VirusTotal smoke must be executed in the user's local or deployment environment after filling `backend/.env`.

## Automated Regression Commands

```bash
python3.11 -m venv /private/tmp/qr-main-venv-20260804
/private/tmp/qr-main-venv-20260804/bin/python -m pip install -r backend/requirements-dev.txt
PYTHONPATH=.:backend /private/tmp/qr-main-venv-20260804/bin/python -m pytest backend/tests -q
PYTHONPATH=. /private/tmp/qr-main-venv-20260804/bin/python -m unittest discover -s agent/test -p "test_*.py" -v
PYTHONPYCACHEPREFIX=/private/tmp/qr-main-pycache-20260804 /private/tmp/qr-main-venv-20260804/bin/python -m compileall -q agent backend

python3.11 -m venv /private/tmp/qr-main-sandbox-venv-20260804
/private/tmp/qr-main-sandbox-venv-20260804/bin/python -m pip install -r sandbox_worker/requirements.txt
PYTHONPATH=. /private/tmp/qr-main-sandbox-venv-20260804/bin/python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v

npm ci --prefix frontend --cache /private/tmp/npm-cache --no-audit --loglevel=warn
npm --prefix frontend run test
npm --prefix frontend run build
```

## Automated Results

| Area | Result |
| --- | --- |
| Backend API and integration tests | `34 passed` |
| Agent unit, contract, provider, and enhanced guardrail tests | `45 tests OK` |
| Sandbox worker network-policy tests | `7 tests OK` |
| Python compile check for `agent` and `backend` | Pass |
| Frontend component, service, mock, and app tests | `7 passed`, `24 tests passed` |
| Frontend production build | Pass |

## Dataset and QR Decode Regression

The full dataset was retested through FastAPI `TestClient` and the backend QR decoding/API path with Mock Agent.

| Check | Result |
| --- | ---: |
| Dataset rows | 46 |
| Image files available | 46/46 |
| Project-relative Linux-style image paths | 46/46 |
| Expected success cases returned HTTP 200 | 24/24 |
| Successful decoded URLs matched `expected_url` exactly | 24/24 |
| Expected failure cases returned `QR_NOT_FOUND` | 22/22 |
| Dataset status matched expected status | 46/46 |
| CSV/path consistency problems | 0 |

Results by split:

| Split | Cases | HTTP 200 successes | Exact URL matches | `QR_NOT_FOUND` failures |
| --- | ---: | ---: | ---: | ---: |
| Development | 20 | 10/10 | 10/10 | 10/10 |
| Evaluation | 20 | 10/10 | 10/10 | 10/10 |
| Demo | 6 | 4/4 | 4/4 | 2/2 |

## Local Service Smoke

Backend was started with Mock Agent:

```bash
PYTHONPATH=.:backend USE_MOCK_AGENT=true REAL_AGENT_CALLABLE=agent:analyze_url ALLOWED_ORIGINS=http://localhost:5173 \
/private/tmp/qr-main-venv-20260804/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Smoke results:

- `GET /api/health`: returned `{"status":"ok","agent_mode":"mock"}`.
- `POST /api/analyze-url` with `https://www.monash.edu`: returned `success=true`, `risk_level=low`, and all success schema fields.
- `POST /api/analyze-url` with `ftp://example.com`: returned `success=false`, `error.code=INVALID_URL`, `retryable=false`.
- `POST /api/analyze-qr` with `data/qr_images/demo/QR_DEMO_001.png`: returned `success=true`, decoded `https://www.onenote.com/`, and all success schema fields.

Frontend was started with:

```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Smoke result:

- `GET /`: returned the Vite HTML page with title `QR Risk Agent`.

## Rubric-Relevant Interpretation

- The integrated `main` branch now contains a runnable frontend, backend, Agent, dataset, and README startup workflow.
- The QR-first MVP path is testable locally with Mock Agent and has automated coverage for result display, unknown handling, timeout retry, invalid files, loading, and duplicate-click prevention.
- Backend and dataset regression validates the complete QR decode path across development, evaluation, and demo samples.
- Real external provider smoke and deployed smoke were not executed in Codex because API keys and deployment URL were not available in this environment.

## Remaining Release Risk

- `E2E-09` deployed smoke test remains blocked until the导师服务器 or another deployment URL is available.
- Live DeepSeek / Google Safe Browsing / VirusTotal provider smoke should be executed after `backend/.env` is filled locally or on the deployment server.
