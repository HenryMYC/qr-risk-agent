# QR Risk Agent

FIT5238 Team 5 QR-content analysis MVP, covering the Iteration 1 URL workflow and the Iteration 2 multi-type QR workflow.

## Local contract and evaluation tools

The post-course refactor keeps the original upload API and adds two workflows for contributors.

- [Change a QR response](contracts/README.md) with seven discriminated payload models, generated TypeScript and 15 shared examples.
- [Verify the dataset and evaluate locally](docs/local-evaluation.md) with versioned image and label fingerprints, per-split results and a run comparison. The built-in offline profile does not contact URL reputation providers or navigate to decoded destinations.

[Worked example · 同一张付款码的两种判断](reports/qr-eval/i2-public-1/README.md) compares two runs on the same 101 images. With Tesseract enabled, 27/27 poster assessments matched their context labels. The local Web rules still returned low risk for 9 of 13 positively labelled Web images.

A low score from local URL rules alone is insufficient to establish safety. The evaluation split has no labelled malicious Web examples. Report the sample counts and provider settings with results.

## What is implemented

The application accepts a PNG or JPEG QR image, decodes it, extracts optional surrounding text, classifies the decoded payload, and returns a structured risk assessment. Seven payload types are supported: Web URL, payment, WeChat contact card, app deep link, plain text, Wi-Fi configuration, and unknown.

```text
Browser
  -> React + TypeScript frontend (:5173 in development)
  -> FastAPI backend (:8000)
       -> OpenCV QR decode
       -> Tesseract OCR (best effort)
       -> deterministic payload classification and response redaction
       -> in-process Python Agent
            -> static non-Web inspection and context rules
            -> Web URL tools
                 -> DeepSeek (optional orchestration and explanation)
                 -> Google Safe Browsing (optional)
                 -> VirusTotal existing reports (optional)
                 -> isolated Playwright worker (:9000, optional)
```

The Agent is a Python package loaded by the Backend. It is not a fourth HTTP server. The Playwright worker is separate because browsing untrusted destinations needs a stronger isolation boundary than the Backend process.

## Repository layout

```text
qr-risk-agent/
|-- agent/             # Multi-type risk logic, URL tools, providers, and Agent tests
|-- backend/           # FastAPI API, QR decode, OCR, classification, and Backend tests
|-- frontend/          # React/Vite user interface and Frontend tests
|-- sandbox_worker/    # Authenticated Playwright inspection service and policy tests
|-- docker/sandbox/    # Pinned sandbox-worker image
|-- contracts/         # Upload OpenAPI snapshot and shared redacted fixtures
|-- data/              # QR fixtures, annotations and version manifests
|-- tools/             # Local contract export and dataset evaluation
|-- docs/              # Cross-component setup and deployment guides
|-- docker-compose.yml # Sandbox worker only; not a full-stack production stack
|-- CONTRIBUTING.md
`-- README.md
```

Component details are documented in [Agent](agent/README.md), [Backend](backend/README.md), [Frontend](frontend/README.md), and [Sandbox Worker](sandbox_worker/README.md).

## Prerequisites

- Python 3.11
- Node.js 20.19 or newer and npm
- Tesseract available on `PATH` for image-context OCR
- Docker Desktop or Docker Engine for live Playwright inspection

Tesseract is optional at runtime in the sense that the API continues without it, but image context is then reported as unavailable and no OCR comparison can be made. Verify it with:

```bash
tesseract --version
```

Common installations are `brew install tesseract` on macOS and `sudo apt install tesseract-ocr` on Ubuntu.

## Local setup

Run these commands from the repository root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python --version
python -m pip install -r backend/requirements-dev.txt
npm ci --prefix frontend

cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cp sandbox_worker/.env.example sandbox_worker/.env
```

PowerShell activation is `.venv\Scripts\Activate.ps1`; use `Copy-Item` instead of `cp` when copying the environment templates.

The version check must report Python 3.11. A virtual environment keeps the
interpreter with which it was created; activating an older existing `.venv`
does not upgrade it. Create a new Python 3.11 environment before installing
dependencies if the check reports another version.

The Backend requirements include the root Agent requirements. `agent/.env.example` is a standalone Agent reference; the integrated application loads Agent provider settings from the ignored `backend/.env` file. Never commit an `.env` file, API key, token, or sandbox shared secret.

### Choose an Agent mode

For deterministic UI/API development without external services:

```dotenv
USE_MOCK_AGENT=true
```

For the real Agent implementation:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
```

The real Agent still runs without API keys, using only configured local checks and guarded fallbacks. DeepSeek, Google Safe Browsing, VirusTotal, and the browser worker are enabled independently by their environment variables. A full Web inspection requires their credentials and a running sandbox. See [Agent configuration](agent/README.md#configuration) and the [sandbox and deployment guide](docs/Sandbox_Setup_and_Server_Deployment.md).

## Run the application locally

### 1. Start the optional sandbox

The validated macOS and Linux commands require the matching official Playwright seccomp profile and Chromium capability. Follow [Local sandbox setup](docs/Sandbox_Setup_and_Server_Deployment.md#part-a-local-macos-sandbox-setup). A successful worker health check is:

```bash
curl http://127.0.0.1:9000/health
```

Configure the same `SANDBOX_SHARED_SECRET` in `sandbox_worker/.env` and `backend/.env`, then set this in `backend/.env`:

```dotenv
SANDBOX_BASE_URL=http://127.0.0.1:9000
AGENT_REQUIRE_SANDBOX=true
```

The repository's `docker-compose.yml` builds and defines only the sandbox worker. Its `expose` entry does not publish port 9000 to the host, so use the documented hardened `docker run` command for host-run Backend development.

### 2. Start Backend and Agent

Open a terminal in the repository root:

```bash
source .venv/bin/activate
PYTHONPATH=.:backend python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

Add `--reload` for source-code reloads during development. Restart the process after changing `backend/.env` or Python dependencies.

- Health: `http://127.0.0.1:8000/api/health`
- OpenAPI: `http://127.0.0.1:8000/docs`

### 3. Start the Frontend

Open another terminal:

```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173`. Because browser origins include the hostname, use matching values in `frontend/.env` and `backend/.env`:

```dotenv
# frontend/.env
VITE_API_BASE_URL=http://127.0.0.1:8000

# backend/.env
ALLOWED_ORIGINS=http://127.0.0.1:5173
```

Restart both services after changing these values.

### Service lifecycle

- Stop Frontend: press `Ctrl+C` in its terminal.
- Stop Backend and Agent: press `Ctrl+C` in the Backend terminal.
- Stop sandbox: `docker stop qr-sandbox-local`.
- Start the existing sandbox container: `docker start qr-sandbox-local`.
- Restart sandbox: `docker restart qr-sandbox-local`.
- Inspect sandbox logs: `docker logs --tail 50 qr-sandbox-local`.

The Agent starts and stops with the Backend. Recreate the sandbox container after changing its environment file or container security flags; restarting an existing container does not apply new creation settings.

## Verify the system

Backend health:

```bash
curl -sS http://127.0.0.1:8000/api/health | python -m json.tool
```

This endpoint confirms that FastAPI is running and reports mock or real Agent
mode. It does not test DeepSeek, reputation providers, OCR, or a real browser
navigation.

End-to-end QR request:

```bash
curl -sS --max-time 90 \
  -X POST http://127.0.0.1:8000/api/analyze-qr \
  -F "file=@data/qr_images/development/iteration2/WEB-001.png;type=image/png" \
  | python -m json.tool
```

Use an existing filename from `data/qr_images/` if that example is not present in the checked-out dataset. For a real Web run, `tool_runs` and `evidence` show whether reputation and sandbox checks succeeded, failed, were unavailable, or were skipped. `unknown` means insufficient evidence; it is not a safe verdict.

Run automated checks from the repository root:

```bash
PYTHONPATH=.:backend python -m pytest -q \
  agent/test backend/tests sandbox_worker/test tests
python tools/export_contract.py --check
npm --prefix frontend run contract:check
python -m tools.qr_eval check
npm --prefix frontend test
npm --prefix frontend run build
python -m compileall -q agent backend/app backend/tests sandbox_worker
```

Tests include local image decoding, controlled fakes and in-process API requests. No live provider credentials are needed. A passing unit suite does not prove that external APIs, DNS, Chromium, or deployment firewall rules are available.

## Deployment

The currently documented deployment is a manual single-server MVP:

```text
Internet -> Nginx/TLS
              |-- static frontend files
              `-- /api -> 127.0.0.1:8000 FastAPI + in-process Agent
                                      `-> 127.0.0.1:9000 Docker sandbox
```

Follow [Sandbox Setup, GitHub Publishing, and Server Deployment](docs/Sandbox_Setup_and_Server_Deployment.md) for the exact validated sandbox flags, GitHub remote workflow, systemd unit, Nginx reverse proxy, update procedure, and smoke tests.

Production prerequisites not supplied by this repository include the server, domain, DNS record, TLS certificate, deployment secrets, and infrastructure egress filtering. The repository also does not currently include production Backend/Frontend Dockerfiles, a full-stack production Compose file, a committed Nginx configuration, CI/CD automation, or multi-host orchestration. Therefore `docker compose up` does not deploy the complete product.

Install `tesseract-ocr` on the server before starting Backend if OCR context comparison is required. Run one Uvicorn process for the current MVP; each additional worker would create a separate Agent singleton, concurrency limiter, and in-memory observation cache.

## Collaboration and security

- Work on feature branches and merge through review; do not push directly to `main`.
- Update implementation, tests, dataset expectations, and documentation together.
- Keep raw sensitive QR fields inside the request boundary and return only the Backend's redacted public view.
- Rotate any key that has appeared in chat, screenshots, logs, or commit history.
- Never expose sandbox port 9000 publicly or mount the Docker socket into the worker.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the repository workflow.
