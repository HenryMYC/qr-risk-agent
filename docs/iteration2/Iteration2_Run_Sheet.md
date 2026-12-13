# QR Risk Agent -Run Sheet

## 1. Team Basic Information

| Item | Details |
|---|---|
| Project name | QR Risk Agent |
| Group number | 5 |
| Tutorial / mentor | Ray Zhang |
| Iteration | Iteration 2 |
| Iteration 2 submission date | 2026-08-21 |

### Team Members

| Name        |
| ----------- |
| Hanrui Li   |
| Yufan Wang  |
| Siyu Liu    |
| Yuxiang Pan |
| Luchen Lin  |
| Yuchen Ma   |

### Team Roles

The work was coordinated across frontend, backend, Agent, data/testing, integration, deployment, and documentation responsibilities. Member-level details are maintained in the official submission material and Trello board.

## 2. System Demo

### Online System

- Deployed system URL: http://35.241.101.206
- Demo video URL: https://drive.google.com/drive/folders/1UeRrMkQVao3zOTnEPNoHsHsggR_XJ2dB

### Local Backup Demo

The system can be run locally from the repository root. Iteration 2 keeps the Iteration 1 upload workflow but extends QR analysis from URL-only to seven payload types.

Recommended local environment:

- Python 3.11.x
- Node.js 20.19 or newer compatible version
- npm
- Tesseract OCR on `PATH` for context-payload comparison
- Docker Desktop / Docker Engine if the optional Playwright sandbox is used
- Windows PowerShell, macOS terminal, or Linux shell

Initial setup from the repository root on Windows PowerShell:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
Copy-Item sandbox_worker\.env.example sandbox_worker\.env

py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm ci --prefix frontend
```

Check Tesseract if the demo includes OCR/context mismatch:

```powershell
tesseract --version
```

If Tesseract is missing, QR decoding and payload classification still work, but live context-payload mismatch may be reported as unavailable or not assessed.

For a stable classroom demo without external API keys, set this in `backend/.env`:

```dotenv
USE_MOCK_AGENT=true
```

For the real Agent path, update the ignored local `backend/.env` file and set:

```dotenv
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
DEEPSEEK_API_KEY=<your DeepSeek API key>
GOOGLE_SAFE_BROWSING_API_KEY=<your Google Safe Browsing API key>
VIRUSTOTAL_API_KEY=<your VirusTotal API key>
```

The real Agent can still degrade safely when provider keys are absent, but tool evidence will be limited. Never commit `.env` files or real keys.

If the optional sandbox worker is used for Web URL inspection, follow `docs/Sandbox_Setup_and_Server_Deployment.md` instead of relying on plain `docker compose up`. The backend and sandbox worker must share the same `SANDBOX_SHARED_SECRET`.

Start the backend and in-process Agent:

```powershell
cd backend
$env:PYTHONPATH = "..;."
..\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Start the frontend in another terminal:

```powershell
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Local URLs:

- Frontend: http://127.0.0.1:5173
- Backend health check: http://127.0.0.1:8000/api/health
- Backend API documentation: http://127.0.0.1:8000/docs

### Demo Scenarios

Use the fixed demo images under `data/qr_images/demo/iteration2/`.

| Demo scenario                                 | Input                                              | Expected result                                                                                 |
| --------------------------------------------- | -------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Matched Web URL                               | `data/qr_images/demo/iteration2/DEMO-01-EMBED.png` | `web_url` result, low risk, Wikipedia URL shown through the Web URL analysis path.                 |
| Deceptive Web URL context                     | `data/qr_images/demo/iteration2/DEMO-02-EMBED.png` | `web_url` result with high-risk context warning when OCR is available.                          |
| Payment QR hidden behind information context  | `data/qr_images/demo/iteration2/DEMO-03-EMBED.png` | `payment` result, high-risk warning, payment details redacted, no pay action.                   |
| Contact-card QR hidden behind support context | `data/qr_images/demo/iteration2/DEMO-04-EMBED.png` | `wechat_contact_card` result, high-risk warning, contact token redacted, no add-contact action. |
| App deep link hidden behind website context   | `data/qr_images/demo/iteration2/DEMO-05-EMBED.png` | `app_deep_link` result, no app launch, static inspection only.                                  |
| Wi-Fi QR with context mismatch                | `data/qr_images/demo/iteration2/DEMO-06-EMBED.png` | `wifi` result, medium-risk warning when supported by OCR, password redacted.                    |
| Opaque / unknown payload                      | `data/qr_images/demo/iteration2/DEMO-07-EMBED.png` | `unknown` successful analysis, cautious recommendation, not shown as safe.                      |
| Plain text QR                                 | `data/qr_images/demo/iteration2/DEMO-08-EMBED.png` | `plain_text` result, decoded text displayed safely, no external action.                         |

Recommended live demo flow:

1. Open the deployed system URL or `http://127.0.0.1:5173`.
2. Upload `DEMO-01-EMBED.png` and show the preserved Web URL workflow.
3. Upload `DEMO-03-EMBED.png` and show payment classification, redaction, and no automatic action.
4. Upload `DEMO-06-EMBED.png` and show Wi-Fi parsing and password redaction.
5. Upload `DEMO-07-EMBED.png` and explain that `unknown` is a successful cautious result, not `QR_NOT_FOUND`.
6. Upload an invalid/no-QR image such as `data/qr_images/development/iteration2/NEG-001.png` if present, or another no-QR image from `data/qr_images/`, and show the controlled `QR_NOT_FOUND` error.
7. If Tesseract is installed, show one context-mismatch warning; if it is not installed, state that context extraction is unavailable in this environment.

Useful direct API smoke request:

```powershell
curl.exe -sS --max-time 90 `
  -X POST http://127.0.0.1:8000/api/analyze-qr `
  -F "file=@data/qr_images/demo/iteration2/DEMO-01-EMBED.png;type=image/png"
```

## 3. Code Repository

- Repository URL: https://git.infotech.monash.edu/fit5238-26t3-team-5/qr-risk-agent
- Branch: `main`
- README location: `README.md`

Clone command:

```bash
git clone https://git.infotech.monash.edu/fit5238-26t3-team-5/qr-risk-agent.git
cd qr-risk-agent
git checkout main
```

Repository access:

- The repository should be accessible to the teaching team through Monash GitLab.
- The submitted branch is `main`.
- Setup, run, and test instructions are included in `README.md`, `docs/README.md`, and component READMEs.

Main repository structure:

```text
qr-risk-agent/
|-- frontend/        React + TypeScript + Vite frontend
|-- backend/         FastAPI backend, upload validation, QR decoding, OCR, V2 API
|-- agent/           URL Agent plus Iteration 2 multi-type payload analysis
|-- sandbox_worker/  Optional isolated Playwright inspection worker for Web URLs
|-- docker/          Sandbox image and supporting deployment assets
|-- data/            Iteration 1 and Iteration 2 QR datasets and validation outputs
|-- docs/            Project documentation, setup guides, and iteration documents
`-- docker-compose.yml
```

## 4. Technical Documentation

Technical documentation is provided in Microsoft Word formats.  
All documents can be found in the shared Google Drive folder (https://drive.google.com/drive/folders/1QEDvST5uIsbnqhVp1brYFcFEYHueM9C5?usp=sharing).

**Iteration 2 MVP Definition**  
Word: `Iteration 2/Documentation/Iteration2_MVP_Definition.docx` 
Purpose: Ray's feedback, Iteration 2 MVP scope, seven payload types, user stories, acceptance criteria, release gate, and out-of-scope decisions.

**Iteration 2 Project Technical Documentation**  
Word: `Iteration 2/Documentation/Iteration2_Project_Technical_Documentation.docx`  
Purpose: System architecture, backend V2 flow, Agent integration, API contract, frontend components, data, tests, run notes, risks, and mitigations.

**Iteration 2 Project Retrospective**  
Word: `Iteration 2/Documentation/Iteration2_Project_Retrospective.docx` 
Purpose: What went well, challenges, process reflection, lessons learned, and improvement actions for the next iteration.

**Iteration 2 Run Sheet**  
Word: `Iteration 2/Documentation/Iteration2_Run_Sheet.docx` 
Purpose: Reviewer entry point for demo, repository, documentation, Trello, shared resources, verification, and known limitations.

**Iteration 2 UI/UX Design Document**  
Word: `Iteration 2/Documentation/UI_UX_Design_Document_Iteration2_final.docx`  
Purpose: Iteration 2 interface design, user workflow, multi-type QR result presentation, context warning display, loading/error states, and visual decisions for the seven-payload-type frontend experience.

**Iteration 2 Dataset Documentation**  
Word: `Iteration 2/Data/Dataset_Documentation.docx`  
Purpose: Iteration 2 dataset structure, multi-type QR case coverage, payload fixtures, development/evaluation/demo splits, context-match labelling rules, validation approach, and safety notes for synthetic payment/contact/Wi-Fi data.

**Iteration 2 Final QA and Release Test Report**  
Word: `Iteration 2/Test/Iteration2_Final_QA_and_Release_Test_Report.docx`  
Purpose: Final Iteration 2 QA evidence, regression checks, release-readiness testing, end-to-end verification, known test gaps, and release decision support for the multi-type QR Risk Agent system.

Supporting technical documents in Gitlab:

- `README.md`
- `docs/README.md`
- `docs/Sandbox_Setup_and_Server_Deployment.md`
- `backend/README.md`
- `frontend/README.md`
- `agent/README.md`
- `sandbox_worker/README.md`
- `data/README.md`
- `agent/docs/Iteration2_Agent_Implementation.md`
- `frontend/testing/Iteration2_Frontend_Test_Cases.md`

## 5. Trello Board

- Trello board URL: https://trello.com/b/aNT0xdbo/fit5238studiogroup5


## 6. Shared Folder

Shared folder URL: https://drive.google.com/drive/folders/1QEDvST5uIsbnqhVp1brYFcFEYHueM9C5?usp=sharing

Suggested Iteration 2 shared folder structure:

```text
5238 Group5/
|-- Iteration 2/
|   |-- Demo/
|   |   |-- system_demo_iteration2.mp4
|   |   |-- DEMO-01-EMBED.png
|   |   |-- DEMO-02-EMBED.png
|   |   |-- DEMO-03-EMBED.png
|   |   |-- DEMO-04-EMBED.png
|   |   |-- DEMO-05-EMBED.png
|   |   |-- DEMO-06-EMBED.png
|   |   |-- DEMO-07-EMBED.png
|   |   `-- DEMO-08-EMBED.png
|   |-- Documentation/
|   |   |-- Iteration2_MVP_Definition.docx
|   |   |-- Iteration2_Project_Technical_Documentation.docx
|   |   |-- Iteration2_Project_Retrospective.docx
|   |   |--	UI_UX_Design_Document_Iteration2_final.docx
|   |   `-- Iteration2_Run_Sheet.docx
|   |-- Test/
|   |   |-- Iteration2_Final_QA_and_Release_Test_Report.docx
|   |   `-- Iteration2_QA_Tracker.xlsx
|   `-- Data/
|       `-- Dataset_Documentation .docx
|-- Iteration 1/
│ 	├── Demo/
│   │   ├── system_demo.mp4
│   │   ├── QR_DEMO_005.png
│   │   ├── QR_DEMO_003.png
│   │   └── QR_DEMO_001.png
│   ├── Test/
│   │   ├──Pre_Development_Testing_Document.docx
|   |   └──Iteration1_QA_and_Release_Test_Report.docx 
│   ├── Project_Technical_Documentation.docx
│   ├── Project_Retrospective.docx
│   ├── MVP_Definition.docx
│   └──UI_UX_Design_Document.docx
`-- Business Report/
```

## 7. Verification Summary

Recorded Iteration 2 verification evidence includes:

| Check | Recorded result |
|---|---|
| Frontend V2 contract, adapter, and UI tests | 54 frontend tests passed on 2026-08-20. |
| Frontend production build | Passed on 2026-08-20. |
| Backend V2 integration suite | 91 backend tests passed during Stage 3 integration. |
| Backend/Agent integrated final evidence | 178 Python tests reported after final integration. |
| Live seven-type API smoke | Seven clear development images returned HTTP 200 and correct payload classification. |
| Embedded demo smoke | Eight embedded demo images decoded and classified correctly. |
| Browser upload smoke | Web URL, payment, and QR-not-found examples rendered correctly through the UI. |
| Narrow viewport check | 416 px viewport had no horizontal overflow in the recorded integration check. |
| OCR live context mismatch | Not run in the local environment where optional Tesseract OCR was unavailable. |

Useful verification commands from the repository root:

```powershell
.\.venv\Scripts\python -m pytest agent\test backend\tests sandbox_worker\test -q
npm --prefix frontend test -- --run
npm --prefix frontend run build
.\.venv\Scripts\python -m compileall -q agent backend\app backend\tests sandbox_worker
```

Useful dataset/decode checks:

```powershell
.\.venv\Scripts\python data\scripts\validate_iteration2_decode.py
```

Useful health and API checks:

```powershell
curl.exe -sS http://127.0.0.1:8000/api/health

curl.exe -sS --max-time 90 `
  -X POST http://127.0.0.1:8000/api/analyze-qr `
  -F "file=@data/qr_images/development/iteration2/WEB-001.png;type=image/png"
```

Before final submission, rerun the full verification suite on the final machine and record the date, command, environment, and output summary.
