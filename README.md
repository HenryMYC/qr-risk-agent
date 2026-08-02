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
cp agent/.env.example agent/.env
cp sandbox_worker/.env.example sandbox_worker/.env
```

On Windows PowerShell, use:

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
Copy-Item agent/.env.example agent/.env
Copy-Item sandbox_worker/.env.example sandbox_worker/.env
```

The copied `.env` files are local only. Never commit real credentials.

## Development rules

- Do not push directly to `main`.
- Create a feature branch for each task from the latest `main`.
- Open a Merge Request after module tests pass.
- Ask at least one other team member to review each Merge Request.
- Never commit `.env` files, API keys, tokens, or passwords.
- Update tests and documentation together with code changes.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the complete collaboration workflow.
