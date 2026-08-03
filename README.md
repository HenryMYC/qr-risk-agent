# QR Risk Agent

FIT5238 2026 T3 Team 5 - Iteration 1

## Repository

https://git.infotech.monash.edu/fit5238-26t3-team-5/qr-risk-agent

## Architecture

Frontend -> FastAPI Backend -> Python Agent

## Environment baseline

- Python 3.11.x
- Node.js 20.x
- npm
- Frontend port: 5173
- Backend port: 8000

## Repository structure

```text
qr-risk-agent/
|-- frontend/     # Frontend application
|-- backend/      # FastAPI backend and QR decoding
|-- agent/        # URL risk analysis Agent
|-- sandbox_worker/ # Isolated Playwright inspection service
|-- docker/       # Container definitions
|-- data/         # Dataset documentation and approved data assets
|-- tests/        # Shared and integration tests
|-- docs/         # Architecture and project documentation
|-- docker-compose.yml
|-- CONTRIBUTING.md
|-- README.md
`-- .gitignore
```

## Local setup

Clone the URL displayed by GitLab under **Code**, then prepare local environment files:

```bash
git clone <GitLab clone URL>
cd qr-risk-agent
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
cp sandbox_worker/.env.example sandbox_worker/.env
```

On Windows PowerShell, use:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
Copy-Item sandbox_worker/.env.example sandbox_worker/.env
```

The copied `.env` files are local only. Never commit real credentials. `agent/.env.example` is available only for standalone Agent development; the integrated backend uses `backend/.env` for Agent provider settings.

## Full-stack development

The backend development requirements include the root-level Agent requirements. From the repository root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
```

Put `USE_MOCK_AGENT=false`, `REAL_AGENT_CALLABLE=agent:analyze_url`, and any optional DeepSeek or reputation-provider keys in the ignored `backend/.env` file. The backend loads that environment for both the API and Agent; real keys must never be copied into tracked example files.

Install the frontend dependencies from the repository root:

```bash
npm ci --prefix frontend
```

If Node.js was installed into `.local/node-v20.20.2-darwin-arm64` on macOS instead of system-wide, add it to the current terminal before running npm commands:

```bash
export PATH="$PWD/.local/node-v20.20.2-darwin-arm64/bin:$PATH"
```

The backend limits concurrent Agent work with `AGENT_MAX_CONCURRENCY`. The module-level `agent:analyze_url` callable lazily builds one shared Agent instance per backend process and reuses its provider clients across requests.

## Start, stop, and restart services

All commands below are run from the repository root. The Agent is not a separate HTTP server or background process. It is loaded by the FastAPI backend, so starting, stopping, or restarting the backend performs the same operation for the Agent.

### Start the backend and Agent

Open terminal 1:

```bash
source .venv/bin/activate
PYTHONPATH=.:backend python -m uvicorn app.main:app --host localhost --port 8000
```

The API is then available at:

- Health check: `http://localhost:8000/api/health`
- OpenAPI documentation: `http://localhost:8000/docs`

For automatic backend and Agent reloads after Python source changes, add `--reload`:

```bash
PYTHONPATH=.:backend python -m uvicorn app.main:app --host localhost --port 8000 --reload
```

Restart the backend after changing `backend/.env`, installing Python dependencies, or changing provider configuration. Environment-file changes are not guaranteed to trigger automatic reloads.

### Start the frontend

Open terminal 2. If this machine uses the repository-local Node.js installation, set its path first; otherwise skip the `export` command:

```bash
export PATH="$PWD/.local/node-v20.20.2-darwin-arm64/bin:$PATH"
npm --prefix frontend run dev -- --host localhost --port 5173
```

The application is then available at `http://localhost:5173`. Use this exact hostname because the default frontend API URL and backend CORS configuration also use `localhost`. Vite automatically refreshes normal React, TypeScript, and CSS source changes.

`localhost` and `127.0.0.1` are different browser origins. If the frontend must also be opened at `http://127.0.0.1:5173`, add both origins to the ignored `backend/.env` file and restart the backend:

```dotenv
ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

### Stop the frontend, backend, and Agent

Press `Ctrl+C` once in terminal 2 to stop the frontend. Press `Ctrl+C` once in terminal 1 to stop the backend and its embedded Agent.

If a terminal was closed without stopping its process, identify the listener before terminating it:

```bash
# Backend and Agent
lsof -nP -iTCP:8000 -sTCP:LISTEN
kill <BACKEND_PID>

# Frontend
lsof -nP -iTCP:5173 -sTCP:LISTEN
kill <FRONTEND_PID>
```

Use the PID printed by `lsof`. Do not use `kill -9` unless a normal `kill` has failed and the process cannot exit cleanly.

On Windows PowerShell, use `Get-NetTCPConnection -LocalPort 8000` or `Get-NetTCPConnection -LocalPort 5173` to find the owning process, then run `Stop-Process -Id <PID>`.

### Restart a service

Stop the relevant service with `Ctrl+C`, then rerun its start command:

- Restarting the backend also restarts the Agent and rebuilds its shared singleton.
- Restart only the frontend after changing frontend dependencies, `.env`, or Vite configuration.
- Restart both services if the backend URL, port, or CORS configuration changes.

### Run the Agent once without the backend

The Agent can be invoked directly for a one-off development check. This command loads the integrated provider settings from `backend/.env`, prints one result, and exits; it does not start a persistent Agent service:

```bash
source .venv/bin/activate
PYTHONPATH=. python -c "from dotenv import load_dotenv; load_dotenv('backend/.env'); from agent import analyze_url; print(analyze_url('https://www.monash.edu'))"
```

## Development rules

- Do not push directly to `main`.
- Create a feature branch for each task from the latest `main`.
- Open a Merge Request after module tests pass.
- Ask at least one other team member to review each Merge Request.
- Never commit `.env` files, API keys, tokens, or passwords.
- Update tests and documentation together with code changes.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the complete collaboration workflow.
