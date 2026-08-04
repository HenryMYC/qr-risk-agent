# QR Risk Agent User README

This README is written for assessors, tutors, testers, and first-time users of the QR Risk Agent project. It explains what the product does, what the three core documents contain, how to run the system on another machine, and how to perform a basic demo check.

## 1. Product Overview

QR Risk Agent is a prototype web-based risk analysis tool for QR code destinations. A user uploads a QR code image, and the system decodes the embedded URL, analyzes the URL risk, and presents a clear safety-oriented result.

The core workflow is:

```text
QR image upload
-> FastAPI backend
-> QR decode
-> URL validation
-> Mock or Real Agent
-> Risk result shown in frontend
```

For Iteration 1, the frontend scope is QR-only. Users upload QR images; the frontend does not include manual URL entry.

## 2. What the Three Core Documents Contain

### 2.1 MVP_Definition

File locations:

- Markdown: `docs/md/MVP_Definition.md`
- Word: `docs/docx/MVP_Definition.docx`

This document defines the Iteration 1 Minimum Viable Product.

It includes:

- The target audience: public users who receive QR codes and want to check the destination before opening it.
- The MVP goal: the smallest usable, valuable, and deployable QR risk-checking workflow.
- In-scope features: QR upload, QR decoding, URL validation, Agent analysis, result display, typed error handling, and test evidence.
- Out-of-scope items: manual URL entry in the frontend, production-grade malicious-site browsing, user accounts, scan history, and CI/CD automation.
- Core user stories and acceptance criteria.
- MVP success criteria.
- Release-gate and scope-control evidence.
- Iteration 1 process evidence, including dataset correction, Mock Agent integration, and frontend-backend integration.
- Iteration 2 refinement direction.

Read this document if you want to understand what the first usable product increment delivers and how the MVP aligns with the rubric.

### 2.2 Project_Technical_Documentation

File locations:

- Markdown: `docs/md/Project_Technical_Documentation.md`
- Word: `docs/docx/Project_Technical_Documentation.docx`

This is the main technical documentation for the project.

It includes:

- System architecture: frontend, backend, Agent, optional providers, and optional sandbox worker.
- Repository structure and the responsibility of each major folder.
- Frontend technology and UX design decisions.
- Backend technology, QR decoding, URL validation, API routing, schema validation, error handling, and concurrency control.
- AI model integration, including Mock Agent, Real Agent, DeepSeek, Google Safe Browsing, VirusTotal, and sandbox worker boundaries.
- The fixed Agent output contract.
- API documentation for `/api/health`, `/api/analyze-url`, and `/api/analyze-qr`.
- Error response format and error-code meanings.
- Dataset and validation summary.
- Testing evidence and QA timeline.
- Run sheet and setup commands.
- A checklist for running the product on another system.
- Technical risks and mitigations.

Read this document if you want to run the product, understand the technical architecture, review API contracts, or reproduce the demo/test workflow.

### 2.3 Project_Retrospective

File locations:

- Markdown: `docs/md/Project_Retrospective.md`
- Word: `docs/docx/Project_Retrospective.docx`

This document records the Iteration 1 project retrospective.

It answers:

- What went well?
- What challenges did the team face?
- How can the process improve in the next iteration?

It includes:

- Iteration 1 summary.
- Process evidence from the iteration, including early QA checkpoints, `Not Ready` release decision, blockers, dataset correction, backend regression, and Mock Agent integration strategy.
- What went well, including MVP focus, clear architecture, stable API contract, AI integration boundary, demo readiness, and testing culture.
- Challenges, including Real Agent accuracy, provider uncertainty, sandbox deployment complexity, dataset consistency, release-gate clarity, and Trello process evidence.
- Feedback taken forward.
- Iteration 2 process improvements.
- Iteration 2 priorities.
- Retrospective action items.

Read this document if you want to understand the team's agile process, lessons learned, and next-iteration improvement plan.

## 3. Recommended Reading Order

For a first-time reviewer:

1. Read `docs/md/MVP_Definition.md` to understand the product scope and user value.
2. Read `docs/md/Project_Technical_Documentation.md` to understand system design, APIs, AI integration, and setup.
3. Read `docs/md/Project_Retrospective.md` to understand the iteration process and improvement plan.

For assessment submission or presentation, use the Word versions:

- `docs/docx/MVP_Definition.docx`
- `docs/docx/Project_Technical_Documentation.docx`
- `docs/docx/Project_Retrospective.docx`

The Word documents use a black and grey technical-document style without blue headings or blue decoration.

## 4. How to Run the Product

### 4.1 Environment Requirements

Recommended environment:

- Python 3.11.x
- Node.js 20.x or a newer compatible version
- npm
- Windows PowerShell, macOS terminal, or Linux shell

Python 3.11 is recommended because the project uses pinned Python dependencies. Python 3.13 may cause compatibility issues with some older pinned packages.

### 4.2 Initial Setup on Windows PowerShell

From the project root:

```powershell
cd E:\MONASH\5238\workplace\ass2\qr-risk-agent-main

Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
Copy-Item sandbox_worker\.env.example sandbox_worker\.env

py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install --upgrade pip
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt

npm ci --prefix frontend
```

### 4.3 Use Mock Agent for a Stable Local Demo

For a reliable local demo without external API keys, open `backend/.env` and set:

```dotenv
USE_MOCK_AGENT=true
```

Mock Agent mode does not require DeepSeek, Google Safe Browsing, or VirusTotal credentials.

### 4.4 Start the Backend

Open a PowerShell terminal:

```powershell
cd E:\MONASH\5238\workplace\ass2\qr-risk-agent-main\backend
$env:PYTHONPATH = "..;."
..\.venv\Scripts\python -m uvicorn app.main:app --host localhost --port 8000 --reload
```

Backend URLs:

```text
http://localhost:8000/api/health
http://localhost:8000/docs
```

### 4.5 Start the Frontend

Open another PowerShell terminal:

```powershell
cd E:\MONASH\5238\workplace\ass2\qr-risk-agent-main
npm --prefix frontend run dev -- --host localhost --port 5173
```

Open the application:

```text
http://localhost:5173
```

## 5. How to Test the Demo

Use the built-in demo QR images:

```text
data/qr_images/demo/
```

Recommended demo files:

- `QR_DEMO_001.png`: successful QR upload and analysis path.
- `QR_DEMO_005.png`: no readable QR code error path.

Basic test steps:

1. Open `http://localhost:5173`.
2. Select a QR image from `data/qr_images/demo/`.
3. Click `Analyze QR image`.
4. Check that the result displays risk level, risk score, URL, summary, and recommendation.
5. Try an unsupported file or a no-QR image to confirm error handling.

## 6. Useful Test Commands

Backend tests:

```powershell
.\.venv\Scripts\python -m pytest backend -q
```

Frontend tests:

```powershell
npm --prefix frontend test
```

Agent tests:

```powershell
python -m unittest discover -s agent/test -p "test_*.py" -v
```

Sandbox worker policy tests:

```powershell
python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
```

Python compile check:

```powershell
python -m compileall -q agent backend/app backend/tests sandbox_worker
```

## 7. Real Agent and API Keys

Use Mock Agent mode for local assessment demo unless Real Agent credentials are available.

To enable Real Agent mode, configure `backend/.env`:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
DEEPSEEK_API_KEY=...
GOOGLE_SAFE_BROWSING_API_KEY=...
VIRUSTOTAL_API_KEY=...
```

Important:

- Do not put real API keys in `.env.example`.
- Do not commit `.env` files to Git.
- Real Agent behavior depends on external provider availability, rate limits, stale reports, and network conditions.
- If evidence is insufficient, the system may return `unknown`. This is intentional conservative safety behavior, not necessarily a system failure.

## 8. Common Troubleshooting

### 8.1 Frontend Cannot Connect to Backend

Check backend health:

```text
http://localhost:8000/api/health
```

Check `frontend/.env`:

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

Open the frontend with `http://localhost:5173`, because `localhost` and `127.0.0.1` are different browser origins.

### 8.2 Python Dependency Installation Fails

Check Python 3.11:

```powershell
py -3.11 --version
```

If Python 3.11 is missing, install it and recreate `.venv`.

### 8.3 Real Agent Is Slow or Returns Unknown

This is usually related to external provider availability, API keys, rate limits, or insufficient evidence. For demo stability, use:

```dotenv
USE_MOCK_AGENT=true
```

### 8.4 Upload Returns QR_NOT_FOUND

The backend could not read a valid QR code from the image. Use `data/qr_images/demo/QR_DEMO_001.png` to verify the successful path.

### 8.5 Port Is Already in Use

Default ports:

- Frontend: `5173`
- Backend: `8000`

Check ports in Windows PowerShell:

```powershell
Get-NetTCPConnection -LocalPort 8000
Get-NetTCPConnection -LocalPort 5173
```

Stop a process by PID:

```powershell
Stop-Process -Id <PID>
```

## 9. Submission Notes

For assessment or shared-folder submission, include:

- `docs/docx/MVP_Definition.docx`
- `docs/docx/Project_Technical_Documentation.docx`
- `docs/docx/Project_Retrospective.docx`
- Trello board screenshot or exported board evidence
- Test result screenshots or logs
- Demo run evidence

Use `MVP_Definition` for scope and user stories, `Project_Technical_Documentation` for architecture/setup/APIs, and `Project_Retrospective` for process reflection and next-iteration improvements.
