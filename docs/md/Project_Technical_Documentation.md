# Project Technical Documentation

**Project:** QR Risk Agent  
**Iteration:** Iteration 1 MVP  
**Audience:** Public users checking QR code destinations before opening them  
**Runtime baseline:** Python 3.11.x, Node.js 20.x, npm, FastAPI, React, Vite

## 1. System Overview

QR Risk Agent is a web-based diagnostic tool. It accepts a QR code image, decodes the embedded URL, analyzes the URL through a Python Agent, and returns a risk assessment to the user.

```mermaid
flowchart TD
    U["Public user"] --> FE["React + Vite frontend"]
    FE -->|multipart file upload| BE["FastAPI backend"]
    BE --> QR["OpenCV QR decoder"]
    QR --> VAL["HTTP/HTTPS URL validation"]
    VAL --> AG["Python URL Risk Agent"]
    AG --> MODEL["DeepSeek orchestrator, optional"]
    AG --> REP["Safe Browsing / VirusTotal, optional"]
    AG --> BE
    BE --> FE
```

**Figure 1. System workflow.**

The Agent is not a separate long-running HTTP service in the default local setup. It is imported and executed by the backend through a stable Python callable.

## 2. Repository Structure

| Path | Responsibility |
|---|---|
| `frontend/` | React + TypeScript + Vite user interface for QR upload and result display. |
| `backend/` | FastAPI API layer, QR decoding, URL validation, Agent adapter, response schemas, and API tests. |
| `agent/` | URL risk analysis Agent, DeepSeek orchestration, provider integrations, deterministic guardrails, and Agent tests. |
| `sandbox_worker/` | Optional isolated Playwright inspection service used by the Agent when configured. |
| `docker/` | Container definition for the sandbox worker. |
| `data/` | QR image dataset, metadata, demo samples, development/evaluation splits, and validation results. |
| `tests/` | Shared test documentation and integration-test placeholder area. |
| `docs/` | Project documentation for MVP scope, system design, API contracts, testing evidence, and retrospective material. |

## 3. Frontend Design

### Technology

- React 18
- TypeScript
- Vite
- Vitest
- Testing Library
- Lucide React icons

### UX Decisions

| UX decision | Justification |
|---|---|
| QR-only first screen | Keeps the MVP focused on the main use case: checking a QR code before opening it. |
| File picker with file name and size | Confirms to users that the correct QR image has been selected. |
| Disabled analyze button while loading | Prevents duplicate submissions and accidental repeated API requests. |
| Risk color/state mapping | Makes low, medium, high, and unknown outcomes easy to scan. |
| Unknown is a distinct outcome | Prevents insufficient evidence from being mistaken for safety. |
| Retry for retryable errors | Helps users recover from transient Agent failures without reselecting the image. |
| Responsive long-value handling | Long URLs and summaries remain readable on narrow screens. |

### Frontend API Usage

The frontend calls only the backend:

- `GET /api/health`
- `POST /api/analyze-qr`

The frontend does not call the Agent, DeepSeek, Google Safe Browsing, VirusTotal, or sandbox worker directly. This keeps secrets out of browser code and preserves the backend as the integration boundary.

## 4. Backend Design

### Technology

- Python 3.11.x
- FastAPI
- Uvicorn
- Pydantic 1.10
- OpenCV QRCodeDetector
- python-multipart
- pytest

### Backend Responsibilities

| Responsibility | Implementation |
|---|---|
| API routing | `backend/app/api/routes.py` exposes the fixed `/api` endpoints. |
| Schema validation | `backend/app/schemas.py` defines strict request, success, error, and Agent result models. |
| QR decoding | `backend/app/services/qr_decoder.py` decodes image bytes using OpenCV. |
| URL validation | `backend/app/services/url_validation.py` validates and normalizes HTTP(S) URLs. |
| Agent execution | `backend/app/agent/service.py` adapts Mock or Real Agent into the FastAPI flow. |
| Error mapping | `backend/app/exceptions.py` returns controlled typed errors. |
| Configuration | `backend/app/config.py` reads Agent mode, timeouts, concurrency, upload limits, and CORS origins. |

### Concurrency and Stability

- QR decoding runs in a worker thread so image processing does not block the FastAPI event loop.
- Agent calls run in a bounded thread pool.
- `AGENT_MAX_CONCURRENCY` defaults to 2 simultaneous Agent calls per backend process.
- `AGENT_TIMEOUT_SECONDS` covers waiting for an Agent slot plus Agent execution.
- Agent output is validated before returning to the frontend.
- Unexpected exceptions are converted into safe error responses without leaking internal details.

## 5. AI Model Integration

### Agent Boundary

The Agent accepts exactly one normalized HTTP or HTTPS URL. It does not decode QR images, handle uploads, or format HTTP responses. Its public callable is:

```python
from agent import analyze_url

result = analyze_url("https://example.com/")
```

The backend imports the real Agent through:

```dotenv
REAL_AGENT_CALLABLE=agent:analyze_url
```

### Required Agent Output

Every Agent result must contain exactly these fields:

| Field | Meaning |
|---|---|
| `input_url` | URL received from the backend. |
| `final_url` | Sanitized final URL when available. |
| `binary_prediction` | `0` for low risk, `1` for high risk, `null` for medium or unknown. |
| `risk_level` | One of `low`, `medium`, `high`, or `unknown`. |
| `risk_score` | Integer from 0 to 100. |
| `summary` | Human-readable explanation of the result. |
| `evidence` | Bounded evidence list. |
| `recommendation` | Safety-oriented next action. |

### Mock Agent Mode

Mock Agent mode supports local testing and classroom demonstration without external credentials. It classifies URLs using deterministic keyword and host rules, which allows the frontend and backend to be tested reliably.

Example signals:

- High: `phishing`, `verify-account`, `login-secure`, `.test`
- Medium: `suspicious`, `xn--`, `redirect`, `short-link`
- Low: `monash.edu`, `example.com`
- Unknown: insufficient information

### Real Agent Mode

Real Agent mode uses `agent/` and can combine:

- URL structure inspection
- DeepSeek function-calling orchestration
- Google Safe Browsing v5 lookup
- VirusTotal existing URL report lookup
- Optional isolated Playwright sandbox inspection
- Deterministic fallback scoring and final guardrails

DeepSeek is treated as a bounded investigator and explanation generator, not as the final authority. Deterministic Python guardrails validate tool evidence, correct unsupported decisions, align risk score bands, and replace unsafe or ungrounded recommendations with safe templates.

### Provider Configuration

Provider credentials belong in ignored environment files or deployment secrets:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
DEEPSEEK_API_KEY=
GOOGLE_SAFE_BROWSING_API_KEY=
VIRUSTOTAL_API_KEY=
SANDBOX_BASE_URL=
SANDBOX_SHARED_SECRET=
```

No API keys should be committed to the repository or placed in frontend code.

## 6. Sandbox Worker

The optional `sandbox_worker` service owns Playwright-based page inspection. It is separated from the Agent process so that live page inspection does not run inside the main backend process.

Security controls documented in the project include:

- Non-root container user
- Read-only filesystem
- Dropped Linux capabilities
- Resource limits
- No host mounts or Docker socket
- Network policy checks against private, loopback, link-local, reserved, metadata, and disallowed-port targets
- No link clicking, form submission, credential entry, or persistent browser profile
- Sanitized and bounded output, not raw HTML

The sandbox is optional for Iteration 1 local development. A production-style deployment should add infrastructure egress filtering because application-level DNS/IP checks cannot fully eliminate DNS rebinding risk.

## 7. API Documentation

The backend exposes exactly three fixed endpoints.

### GET `/api/health`

Returns backend status and Agent mode.

Example response:

```json
{
  "status": "ok",
  "agent_mode": "mock"
}
```

### POST `/api/analyze-url`

Validates and analyzes a manually supplied URL. This endpoint exists in the backend contract, although the Iteration 1 frontend is QR-only.

Request:

```json
{
  "url": "https://www.monash.edu",
  "source": "manual_input"
}
```

Success response:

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

### POST `/api/analyze-qr`

Accepts a QR image upload, decodes the URL, validates it, and analyzes the decoded URL.

Request:

- Content type: `multipart/form-data`
- Field name: `file`
- Supported file types: PNG, JPG, JPEG
- Maximum size: 5 MB by default

Example PowerShell request:

```powershell
curl.exe -X POST http://localhost:8000/api/analyze-qr -F "file=@sample.png;type=image/png"
```

### Error Response Shape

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

Implemented error codes:

| Code | Meaning |
|---|---|
| `INVALID_URL` | URL is missing, malformed, or not HTTP(S). |
| `UNSUPPORTED_FILE_TYPE` | Uploaded file is not an allowed image type. |
| `FILE_TOO_LARGE` | Uploaded image exceeds the configured size limit. |
| `QR_NOT_FOUND` | No readable QR code was found. |
| `AGENT_TIMEOUT` | Agent did not complete within the configured timeout. |
| `AGENT_INVALID_OUTPUT` | Agent returned a response that failed schema validation. |
| `AGENT_UNAVAILABLE` | Real Agent callable or provider path was unavailable. |
| `INTERNAL_ERROR` | Unexpected backend error mapped without leaking details. |

## 8. Data and Validation

The `data/` directory contains 46 QR cases:

| Split | Total cases | Decode success | Decode failure |
|---|---:|---:|---:|
| Development | 20 | 10 | 10 |
| Evaluation | 20 | 10 | 10 |
| Demo | 6 | 4 | 2 |
| Total | 46 | 24 | 22 |

The dataset covers legitimate URLs, phishing URLs, blurred QR images, and no-QR images. Validation files track QR decode results and Agent classification results.

## 9. Testing Evidence

| Area | Evidence recorded |
|---|---|
| Backend | `backend/testing/backend_test_result.md` records 32 tests passed on Python 3.11.5 in Mock mode. |
| Frontend | `frontend/testing/Frontend_Test_Cases.md` records 7 test files and 24 tests passed, plus build and browser smoke checks. |
| Agent | `agent/docs/Agent_Design_and_Validation_Report.md` records 45/45 Agent tests passed, 7/7 sandbox policy tests passed, and backend integration checks for Real Agent mode. |
| Dataset | `data/README.md` documents dataset composition, labels, source, and validation approach. |

The testing approach covers:

- QR-only frontend scope
- File validation
- API contract mapping
- Low, medium, high, and unknown risk states
- Agent timeout and retry behavior
- Long URL layout handling
- Backend schema validation
- QR decode success and failure
- Unsupported file type and file size limits
- Agent invalid output and unavailable states
- Concurrency limits and timeout behavior
- Agent guardrails and provider fallback behavior
- Sandbox network-policy unit tests

## 10. QA and Integration Timeline

The team maintained concrete QA and integration records during Iteration 1. These records are important because the rubric requires continuous testing and validation, not only a final demo.

### First QA Checkpoint

The first recorded integration checkpoint showed strong module-level progress but did not yet meet the release gate:

| Area | Recorded status | Interpretation |
|---|---|---|
| Backend branch `feat/backend-api` | 29 backend automated tests passed. | Backend API foundation was stable at branch level. |
| Agent branch `feat/agent-core` | 26 Agent tests passed, 7 sandbox worker tests passed, and compile check passed. | Agent core and sandbox policy checks were passing before full integration. |
| Data on `main` | Development, evaluation, and demo splits were present. | Dataset structure was available for integration and regression testing. |
| Frontend branch `feat/frontend-ui` | Dependencies installed, 4 frontend test files and 19 tests passed, and build passed. | Frontend QR workflow was partly validated before final result-state work. |
| QA records | Test case table, Bug Log, Regression Result, Release Decision, and Evidence logs were updated under `test/integration`. | Testing evidence was tracked as project-control material. |

At this checkpoint, the release decision remained `Not Ready` because several issues were still open:

- `DATA-004`: demo image paths in `dataset.csv` still pointed to the evaluation folder.
- `DATA-003`: validation-result `actual` columns still needed to be filled after backend and Agent dataset runs.
- `FE-001`: low, medium, high, and unknown result-state rendering was not complete.
- `FE-002`: retryable timeout errors were preserved in the API client, but UI retry interaction still needed implementation and verification.
- `FE-T10`: long-URL responsive browser check had not yet been executed.
- `E2E-01` to `E2E-08`: full frontend-backend-Agent integration had not yet been executed.
- Deployment smoke testing was blocked because no deployment address was available.
- Clean-clone README verification was deferred until frontend, backend, and Agent integration was complete.

### Dataset Correction and Regression

The data branch was later updated and merged to `main`. The fixes included:

- Switching QR decoding validation to OpenCV so dataset expectations matched the backend implementation.
- Correcting demo image paths in `dataset.csv`.
- Normalising image paths across CSV files to Linux-style relative paths.
- Replacing `QR_EVAL_014` because the old image was decodable by OpenCV even though it was labelled as a decode-failure case.

After the data update, the backend and dataset regression pass recorded:

- 32 unit and concurrency tests passed.
- All 46 QR sample states matched expectation.
- All 24 successful samples matched the expected URL exactly.
- All 22 failure samples returned `QR_NOT_FOUND`.
- CSV path and field consistency checks passed.

### Integration Decision

When frontend and backend completion became high but Agent classification accuracy was still being improved, the team chose to use Mock Agent mode to complete frontend-backend integration first. This was a deliberate technical decision because the backend-Agent contract was stable: the real Agent could later be connected through `REAL_AGENT_CALLABLE=agent:analyze_url` without changing the frontend API.

Frontend-backend integration was completed and pushed to `feat/frontend-backend-integration`.

## 11. Run Sheet

This run sheet records the commands needed to reproduce the local demo and the
evidence captured during the 2026-08-04 Windows verification run.

### 11.1 Environment and Safety Notes

Validated local environment:

- OS shell: Windows PowerShell
- Python: 3.11.9
- Node.js: v22.18.0
- npm: 10.9.3
- Frontend URL: `http://localhost:5173`
- Backend URL: `http://localhost:8000`

For assessment and repeatable local demonstration, Mock Agent mode can be used
when no provider credentials are available:

```dotenv
USE_MOCK_AGENT=true
```

To run the real Agent with live provider integrations, update the ignored local
`backend/.env` file and set:

```dotenv
USE_MOCK_AGENT=false
DEEPSEEK_API_KEY=<your DeepSeek API key>
GOOGLE_SAFE_BROWSING_API_KEY=<your Google Safe Browsing API key>
VIRUSTOTAL_API_KEY=<your VirusTotal API key>
```

### 11.2 Initial Setup

Replace `<project-root>` with the folder where this repository was cloned or
extracted.

```powershell
cd <project-root>
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
Copy-Item sandbox_worker\.env.example sandbox_worker\.env
py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm ci --prefix frontend
```

If `npm ci` fails on Windows with an `EPERM` lock on `esbuild.exe` or a Rollup
native binary, stop the running frontend dev server first and rerun the command.
The lock usually means Vite is still using the binary.

### 11.3 Start Backend and Agent

```powershell
cd <project-root>\backend
$env:PYTHONPATH = "..;."
..\.venv\Scripts\python -m uvicorn app.main:app --host localhost --port 8000 --reload
```

Verify backend health:

```powershell
curl.exe http://localhost:8000/api/health
```

Expected response in Mock Agent mode:

```json
{"status":"ok","agent_mode":"mock"}
```

The 2026-08-04 local verification machine returned `status: ok` with
`agent_mode: real`, because local provider credentials were configured. The
secrets were not recorded in this run sheet.

### 11.4 Start Frontend

```powershell
cd <project-root>
npm --prefix frontend run dev -- --host localhost --port 5173
```

Open:

```text
http://localhost:5173
```

Backend docs:

```text
http://localhost:8000/docs
```

Screenshot evidence:

![Frontend home screen](../screenshots/run-sheet-frontend-home.png)

**Figure 2. Frontend home screen.**

### 11.5 End-to-End Demo Steps

Successful QR analysis path:

1. Open `http://localhost:5173`.
2. Upload `data/qr_images/demo/QR_DEMO_001.png`.
3. Click `Analyze QR image`.
4. Confirm that the selected filename remains visible.
5. Confirm that the result displays risk level, risk score, input URL, final
   URL, binary prediction, summary, and recommendation.

API evidence from the 2026-08-04 local run:

```powershell
curl.exe -s -S -X POST "http://localhost:8000/api/analyze-qr" -F "file=@data/qr_images/demo/QR_DEMO_001.png"
```

Observed response summary:

```text
success=true
input_url=https://www.onenote.com/
final_url=https://www.onenote.com/
risk_level=low
risk_score=10
binary_prediction=0
```

Screenshot evidence:

![Successful QR analysis result](../screenshots/run-sheet-success-analysis.png)

**Figure 3. Successful QR analysis result.**

QR decode error path:

1. Upload `data/qr_images/demo/QR_DEMO_005.png`.
2. Click `Analyze QR image`.
3. Confirm that the app shows a readable `QR_NOT_FOUND` message and does not
   display a retry button for this non-retryable validation error.

API evidence from the 2026-08-04 local run:

```powershell
curl.exe -s -S -X POST "http://localhost:8000/api/analyze-qr" -F "file=@data/qr_images/demo/QR_DEMO_005.png"
```

Observed response:

```json
{"success":false,"error":{"code":"QR_NOT_FOUND","message":"No readable QR code was found in the image.","retryable":false}}
```

Screenshot evidence:

![QR not found error state](../screenshots/run-sheet-qr-not-found-error.png)

**Figure 4. QR not found error state.**

### 11.6 Test Verification Commands

```powershell
.\.venv\Scripts\python -m pytest backend -q
npm --prefix frontend test
python -m unittest discover -s agent/test -p "test_*.py" -v
python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
python -m compileall -q agent backend/app backend/tests sandbox_worker
```

Observed local verification results on 2026-08-04:

| Check | Result |
|---|---|
| Backend pytest suite | 34 passed |
| Frontend Vitest suite | 7 test files passed, 24 tests passed |
| Frontend production build | TypeScript and Vite build passed |
| Agent unittest suite | 45 tests passed |
| Sandbox worker policy suite | 7 tests passed |
| Python compile check | Passed |


### 11.7 Public Deployment Verification

The project was also verified on a public Ubuntu deployment on 2026-08-04.
Do not record SSH passwords, API keys, or provider secrets in this run sheet.

Public application URL:

```text
http://120.26.35.95/
```

Deployment layout:

```text
/opt/qr-risk-agent/current -> /opt/qr-risk-agent/releases/20260804140603
/var/www/qr-risk-agent -> /opt/qr-risk-agent/releases/20260804140603/frontend/dist
/etc/nginx/sites-available/qr-risk-agent
/etc/systemd/system/qr-risk-agent-backend.service
```

Runtime routing:

```text
Browser -> http://120.26.35.95/
Frontend /api requests -> Nginx -> http://127.0.0.1:8000/api
Backend systemd service -> FastAPI + embedded Agent
```

The production frontend must use same-origin API requests. The frontend client
defaults to an empty API base URL, and local development uses the Vite `/api`
proxy:

```text
Production: /api/analyze-qr -> Nginx -> 127.0.0.1:8000
Local dev:  /api/analyze-qr -> Vite proxy -> localhost:8000
```

Remote service checks:

```bash
systemctl status qr-risk-agent-backend
systemctl status nginx
curl http://127.0.0.1/api/health
curl http://120.26.35.95/api/health
```

Expected health response:

```json
{"status":"ok","agent_mode":"real"}
```

Public QR analysis verification:

```bash
curl -X POST "http://120.26.35.95/api/analyze-qr" \
  -F "file=@data/qr_images/demo/QR_DEMO_001.png;type=image/png"
```

Observed response summary from the public deployment:

```text
success=true
input_url=https://www.onenote.com/
risk_level=low
binary_prediction=0
```

Production troubleshooting notes:

- Use `http://120.26.35.95/`, not `https://120.26.35.95/`; HTTPS was not
  configured for the IP-only deployment.
- If the browser still shows `Analysis could not be completed`, force refresh
  with `Ctrl+F5` so it loads the latest built JavaScript bundle.
- If API requests fail only in the browser, inspect the built frontend bundle
  and confirm it does not contain `localhost:8000`.
- If the backend service is active but analysis fails, check recent logs with
  `journalctl -u qr-risk-agent-backend.service -n 80 --no-pager`, without
  copying secrets into documentation.


### 11.8 Stop Services

Stop the frontend dev server with `Ctrl+C` in the frontend terminal. Stop the
backend and embedded Agent with `Ctrl+C` in the backend terminal.

If a terminal was closed without stopping the process, identify and stop the
listener:

```powershell
Get-NetTCPConnection -LocalPort 5173 -State Listen
Get-NetTCPConnection -LocalPort 8000 -State Listen
Stop-Process -Id <PID>
```

## 12. Run on Another System Checklist

Use this checklist when the product needs to be run on another laptop, lab machine, or assessment environment.

### Required Software

- Python 3.11.x is installed and available as `py -3.11` on Windows or `python3.11` on macOS/Linux.
- Node.js 20.x or a newer compatible Node.js release is installed.
- npm is installed.
- Git or a ZIP copy of the repository is available.
- A browser is available for opening the frontend.
- Docker Desktop is optional and is needed only for live `sandbox_worker` validation.

### Repository and Environment Files

- The repository has been cloned or copied locally.
- `backend/.env` has been created from `backend/.env.example`.
- `frontend/.env` has been created from `frontend/.env.example`.
- `sandbox_worker/.env` has been created from `sandbox_worker/.env.example` if sandbox testing is needed.
- No real secrets are committed to Git.
- For a stable demo without external credentials, `backend/.env` contains `USE_MOCK_AGENT=true`.

### Python Backend Setup

- A Python virtual environment has been created in the project root.
- Backend and Agent dependencies have been installed with `backend/requirements-dev.txt`.
- The backend is started from the `backend/` directory or with a correct `PYTHONPATH`.
- The backend health endpoint returns status:

```text
http://localhost:8000/api/health
```

Expected result:

```json
{
  "status": "ok",
  "agent_mode": "mock"
}
```

### Frontend Setup

- Frontend dependencies have been installed with `npm ci --prefix frontend`.
- `frontend/.env` contains:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

- The frontend starts successfully on:

```text
http://localhost:5173
```

### End-to-End Demo Check

- Open `http://localhost:5173`.
- Upload a known demo image such as `data/qr_images/demo/QR_DEMO_001.png`.
- Confirm that the frontend sends one QR analysis request.
- Confirm that the result displays risk level, risk score, input URL, final URL, summary, and recommendation.
- Upload a no-QR or unreadable image such as `QR_DEMO_005.png`.
- Confirm that the system returns a readable `QR_NOT_FOUND` error instead of crashing.

### Test Verification

Run these checks before marking the setup as working:

```powershell
.\.venv\Scripts\python -m pytest backend -q
npm --prefix frontend test
python -m unittest discover -s agent/test -p "test_*.py" -v
python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
python -m compileall -q agent backend/app backend/tests sandbox_worker
```

If Node.js, Python, or Docker versions differ from the project baseline, record the actual versions in the test evidence.

### Real Agent Checklist

Use this only when external provider credentials are available:

- `USE_MOCK_AGENT=false` is set in `backend/.env`.
- `REAL_AGENT_CALLABLE=agent:analyze_url` is set.
- Required provider API keys are available as local secrets or deployment secrets.
- API keys are not stored in frontend code.
- API keys are not copied into `.env.example`.
- Provider timeouts and rate limits are considered before demo.
- `unknown` results are treated as conservative insufficient-evidence outcomes.

### Common Setup Issues

| Issue | Check |
|---|---|
| Python dependencies fail to install | Confirm Python 3.11.x is being used, not Python 3.13. |
| Frontend cannot call backend | Confirm backend is running on `localhost:8000` and `VITE_API_BASE_URL` matches. |
| CORS error appears | Confirm frontend is opened at `http://localhost:5173`, not a different origin. |
| Backend cannot import Agent | Confirm `PYTHONPATH` includes both `..` and `.` when started from `backend/`. |
| Real Agent returns unknown | Check provider keys, network access, rate limits, and whether reputation evidence is stale or missing. |
| Port is already in use | Check listeners on ports `8000` and `5173`, then stop the owning process or use another port. |

## 13. Technical Risks and Mitigations

| Risk | Mitigation |
|---|---|
| Live reputation providers may timeout or have stale reports. | Agent returns conservative `unknown` and supports retry/backoff as an Iteration 2 improvement. |
| Model output may be malformed or ungrounded. | Backend validates the fixed schema; Agent applies deterministic guardrails and fallback. |
| QR decoding may fail on blurred or non-QR images. | Typed `QR_NOT_FOUND` response and dataset cases cover these failures. |
| Browser inspection of malicious URLs can be unsafe. | Playwright is isolated in `sandbox_worker`; production requires infrastructure network controls. |
| Python version mismatch can break pinned dependencies. | Project baseline specifies Python 3.11.x. |
| Trello evidence may become stale if not updated continuously. | Every user story should include owner, acceptance criteria, status, test evidence, and related files. |
