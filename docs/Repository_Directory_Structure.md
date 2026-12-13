# Repository Directory Structure

Source snapshot: `main@3c85b24`
Generated: 2026-08-04
Scope: files and directories tracked by the source snapshot, plus this generated structure document. Ignored local files such as `.env`, `.venv`, `.local`, `node_modules`, build output, and caches are not included.

## Hierarchy

```text
qr-risk-agent/
|-- .gitignore
|-- CONTRIBUTING.md
|-- README.md
|-- docker-compose.yml
|-- agent/
|   |-- .env.example
|   |-- README.md
|   |-- __init__.py
|   |-- deepseek.py
|   |-- factory.py
|   |-- models.py
|   |-- providers.py
|   |-- requirements.txt
|   |-- service.py
|   |-- tools.py
|   |-- docs/
|   |   `-- Agent_Design_and_Validation_Report.md
|   `-- test/
|       |-- __init__.py
|       |-- test_agent.py
|       `-- test_enhanced_agent.py
|-- backend/
|   |-- .env.example
|   |-- .gitignore
|   |-- INTERFACE_HANDOFF.md
|   |-- README.md
|   |-- pytest.ini
|   |-- requirements-dev.txt
|   |-- requirements.txt
|   |-- app/
|   |   |-- __init__.py
|   |   |-- config.py
|   |   |-- exceptions.py
|   |   |-- main.py
|   |   |-- schemas.py
|   |   |-- agent/
|   |   |   |-- __init__.py
|   |   |   `-- service.py
|   |   |-- api/
|   |   |   |-- __init__.py
|   |   |   `-- routes.py
|   |   `-- services/
|   |       |-- __init__.py
|   |       |-- qr_decoder.py
|   |       `-- url_validation.py
|   |-- testing/
|   |   |-- backend_test_result.md
|   |   `-- qr_decode_result.md
|   `-- tests/
|       |-- __init__.py
|       |-- conftest.py
|       |-- test_agent_adapter.py
|       |-- test_agent_failures.py
|       |-- test_concurrency.py
|       |-- test_health_and_url_api.py
|       |-- test_qr_api.py
|       `-- test_schemas.py
|-- data/
|   |-- README.md
|   |-- dataset.csv
|   |-- qr_images/
|   |   |-- demo/             # 6 QR images
|   |   |-- development/      # 20 QR images
|   |   `-- evaluation/       # 20 QR images
|   `-- validation_results/
|       |-- agent_classification_results.csv
|       `-- qr_decode_results.csv
|-- docker/
|   `-- sandbox/
|       `-- Dockerfile
|-- docs/
|   |-- README.md
|   |-- Repository_Directory_Structure.md
|   |-- docx/
|   |   |-- MVP_Definition.docx
|   |   |-- Project_Retrospective.docx
|   |   |-- Project_Technical_Documentation.docx
|   |   `-- Run_Sheet.docx
|   |-- md/
|   |   |-- MVP_Definition.md
|   |   |-- Project_Retrospective.md
|   |   |-- Project_Technical_Documentation.md
|   |   `-- Run_Sheet.md
|   `-- screenshots/
|       |-- run-sheet-frontend-home.png
|       |-- run-sheet-qr-not-found-error.png
|       `-- run-sheet-success-analysis.png
|-- frontend/
|   |-- .env.example
|   |-- README.md
|   |-- index.html
|   |-- package-lock.json
|   |-- package.json
|   |-- tsconfig.app.json
|   |-- tsconfig.json
|   |-- tsconfig.node.json
|   |-- vite.config.ts
|   |-- vitest.config.ts
|   |-- src/
|   |   |-- App.test.tsx
|   |   |-- App.tsx
|   |   |-- main.tsx
|   |   |-- styles.css
|   |   |-- vite-env.d.ts
|   |   |-- components/
|   |   |   |-- AnalysisError.test.tsx
|   |   |   |-- AnalysisError.tsx
|   |   |   |-- AnalysisInput.test.tsx
|   |   |   |-- AnalysisInput.tsx
|   |   |   |-- AnalysisResultCard.test.tsx
|   |   |   `-- AnalysisResultCard.tsx
|   |   |-- mocks/
|   |   |   |-- apiResponses.test.ts
|   |   |   `-- apiResponses.ts
|   |   |-- services/
|   |   |   |-- apiClient.test.ts
|   |   |   |-- apiClient.ts
|   |   |   |-- errorPresentation.ts
|   |   |   |-- inputValidation.test.ts
|   |   |   `-- inputValidation.ts
|   |   |-- test/
|   |   |   `-- setup.ts
|   |   `-- types/
|   |       `-- api.ts
|   `-- testing/
|       `-- Frontend_Test_Cases.md
|-- sandbox_worker/
|   |-- .env.example
|   |-- __init__.py
|   |-- app.py
|   |-- browser.py
|   |-- models.py
|   |-- network_policy.py
|   |-- requirements.txt
|   `-- test/
|       |-- __init__.py
|       `-- test_network_policy.py
`-- tests/
    `-- README.md
```

## Top-Level Responsibility Table

| Path | Component | Responsibility | Main entry points or artifacts |
|---|---|---|---|
| `/agent` | URL risk Agent | Orchestrates URL evidence tools, optional DeepSeek reasoning, provider lookups, guarded scoring, and the stable Agent result contract. | `service.py`, `deepseek.py`, `factory.py`, `providers.py`, `tools.py` |
| `/backend` | FastAPI API | Accepts QR images and URLs, decodes QR images, validates inputs, applies concurrency limits, and invokes the root Agent. | `app/main.py`, `app/api/routes.py`, `app/agent/service.py` |
| `/frontend` | React/Vite UI | Provides QR image selection, client-side validation, API requests, error handling, and risk-result presentation. | `src/main.tsx`, `src/App.tsx`, `src/services/apiClient.ts` |
| `/sandbox_worker` | Playwright sandbox service | Performs optional isolated page inspection with network-policy controls and returns structured evidence to the Agent. | `app.py`, `browser.py`, `network_policy.py` |
| `/data` | Dataset and validation evidence | Stores labelled URL data, QR images for development/evaluation/demo use, and recorded classification and decode results. | `dataset.csv`, `qr_images/`, `validation_results/` |
| `/docker` | Container definitions | Defines the isolated sandbox worker container. | `sandbox/Dockerfile` |
| `/docs` | Project documentation | Stores the Iteration 1 documentation package in Markdown and Word formats, run-sheet screenshots, and this structure reference. | `md/`, `docx/`, `screenshots/` |
| `/tests` | Shared test guidance | Reserves the repository-level location for cross-component and integration-test documentation. Component tests remain inside their owning directories. | `README.md` |

## Detailed Directory Table

| Directory | Purpose |
|---|---|
| `/agent/docs` | Agent design, workflow, and validation reporting. |
| `/agent/test` | Agent unit, contract, orchestration, provider, safety, and fallback tests. |
| `/backend/app/agent` | Backend adapter that imports and invokes the root-level Agent callable. |
| `/backend/app/api` | FastAPI route definitions for health, manual URL analysis, and QR analysis. |
| `/backend/app/services` | Backend-owned QR decoding and URL validation services. |
| `/backend/testing` | Recorded backend and QR regression outcomes. |
| `/backend/tests` | Backend API, schema, concurrency, adapter, and failure-path tests. |
| `/data/qr_images/demo` | Six QR images used for demonstrations. |
| `/data/qr_images/development` | Twenty QR images used during development. |
| `/data/qr_images/evaluation` | Twenty QR images reserved for evaluation. |
| `/data/validation_results` | CSV outputs from Agent classification and QR decoding validation. |
| `/docker/sandbox` | Docker build definition for the Playwright sandbox worker. |
| `/docs/docx` | Word versions of the formal Iteration 1 documents. |
| `/docs/md` | Markdown source versions of the formal Iteration 1 documents. |
| `/docs/screenshots` | UI evidence used by the run sheet. |
| `/frontend/src/components` | QR input, error display, and analysis result React components with colocated tests. |
| `/frontend/src/mocks` | Typed example API responses and their tests. |
| `/frontend/src/services` | HTTP client, input validation, and error-presentation logic with tests. |
| `/frontend/src/test` | Vitest and Testing Library setup. |
| `/frontend/src/types` | Shared frontend TypeScript API types. |
| `/frontend/testing` | Frontend manual and acceptance test cases. |
| `/sandbox_worker/test` | Sandbox network-policy tests. |

## Runtime Ownership

| Runtime process | Owned code | Default local port | Notes |
|---|---|---:|---|
| Vite frontend | `/frontend` | `5173` | Calls the FastAPI backend through `VITE_API_BASE_URL`. |
| FastAPI backend | `/backend` and `/agent` | `8000` | Loads one shared Agent instance per backend process; the Agent is not a separate server. |
| Playwright sandbox worker | `/sandbox_worker` | `9000` | Optional isolated service configured through `SANDBOX_BASE_URL`. |
