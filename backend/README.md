# Backend

This directory contains the FastAPI backend area for Iteration 1.

## Baseline

- Python 3.11.x
- Development port: 8000
- Frontend origin: configured with `ALLOWED_ORIGINS`
- Mock agent mode: configured with `USE_MOCK_AGENT`

Copy `.env.example` to `.env` before local development. Add the real API key only to the local `.env` file or a protected deployment environment.

## Agent module

The URL-only Agent MVP is a separate root-level package documented in [`../agent/`](../agent/README.md). It exposes `analyze_url(url: str) -> dict` for the future FastAPI `AgentService` adapter. QR image parsing remains a backend responsibility and is intentionally not included in the Agent package.
