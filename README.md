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

Start the integrated API from the repository root so Python can import both `app` and `agent`:

```bash
PYTHONPATH=.:backend python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

In a second terminal, start the frontend:

```bash
cd frontend
npm ci
npm run dev
```

The backend limits concurrent Agent work with `AGENT_MAX_CONCURRENCY`. The module-level `agent:analyze_url` callable lazily builds one shared Agent instance per backend process and reuses its provider clients across requests.

## Development rules

- Do not push directly to `main`.
- Create a feature branch for each task from the latest `main`.
- Open a Merge Request after module tests pass.
- Ask at least one other team member to review each Merge Request.
- Never commit `.env` files, API keys, tokens, or passwords.
- Update tests and documentation together with code changes.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the complete collaboration workflow.
