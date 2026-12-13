# QR Risk Agent - Run Sheet

## 1. Team Basic Information

| Item | Details |
|---|---|
| Project name | QR Risk Agent |
| Group number | 5 |
| Tutorial / mentor | Ray Zhang |
| Iteration | Iteration 1 |
| Iteration 1 submission date | 2026-08-04 |

### Team Members

| Name        |
| ----------- |
| Hanrui Li   |
| Yufan Wang  |
| Siyu Liu    |
| Yuxiang Pan |
| Luchen Lin  |
| Yuchen Ma   |

## 2. System Demo

### Online System

- Deployed system URL: http://120.26.35.95/
- Demo video URL: https://drive.google.com/file/d/1cd-RASsgtk9rHkFK9mBXvyO1XwBfHvw6/view?usp=sharing

### Local Backup Demo

If the deployed system is unavailable, the system can be run locally from the repository.

Recommended local environment:

- Python 3.11.x
- Node.js 20.x or newer compatible version
- npm
- Windows PowerShell, macOS terminal, or Linux shell

Initial setup from the repository root:

```powershell
Copy-Item backend\.env.example backend\.env
Copy-Item frontend\.env.example frontend\.env
Copy-Item sandbox_worker\.env.example sandbox_worker\.env

py -3.11 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
npm ci --prefix frontend
```

To run the real Agent with live provider integrations, update the ignored local
`backend/.env` file and set:

```dotenv
USE_MOCK_AGENT=false
DEEPSEEK_API_KEY=<your DeepSeek API key>
GOOGLE_SAFE_BROWSING_API_KEY=<your Google Safe Browsing API key>
VIRUSTOTAL_API_KEY=<your VirusTotal API key>
```

For a stable classroom demo without external API keys, set this in `backend/.env`:

```dotenv
USE_MOCK_AGENT=true
```

Start the backend and embedded Agent:

```powershell
cd backend
$env:PYTHONPATH = "..;."
..\.venv\Scripts\python -m uvicorn app.main:app --host localhost --port 8000 --reload
```

Start the frontend in another terminal:

```powershell
npm --prefix frontend run dev -- --host localhost --port 5173
```

Local URLs:

- Frontend: http://localhost:5173
- Backend health check: http://localhost:8000/api/health
- Backend API documentation: http://localhost:8000/docs

### Demo Scenarios

| Demo scenario | Input | Expected result |
|---|---|---|
| Valid benign QR code | `data/qr_images/demo/QR_DEMO_001.png` | Low-risk result with decoded URL, risk score, evidence summary, and recommendation |
| Another valid QR code | `data/qr_images/demo/QR_DEMO_002.png` | Risk analysis result returned successfully |
| Invalid / unreadable image | `data/qr_images/demo/QR_DEMO_005.png` | Clear `QR_NOT_FOUND` error message |
| No readable QR image | `data/qr_images/demo/QR_DEMO_006.png` | Clear non-crashing error state |

Recommended live demo flow:

1. Open http://120.26.35.95/ or the local frontend URL.
2. Upload a valid QR image from `data/qr_images/demo/`.
3. Click `Analyze QR image`.
4. Show the decoded URL, risk level, risk score, evidence, and recommendation.
5. Upload an invalid or no-QR image.
6. Show the clear error message and confirm the system does not crash.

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
- Setup, run, and test instructions are included in `README.md` and `docs/README.md`.

Main repository structure:

```text
qr-risk-agent/
|-- frontend/        React + TypeScript + Vite frontend
|-- backend/         FastAPI backend, QR decoding, validation, API routes
|-- agent/           URL risk analysis Agent and provider integrations
|-- sandbox_worker/  Optional isolated Playwright inspection worker
|-- data/            QR dataset, demo images, validation results
|-- docs/            Project documentation and screenshots
|-- tests/           Shared test documentation
`-- docker-compose.yml
```

### 4. Technical Documentation

Technical documentation is provided in both Markdown and Word formats.  
All documents can be found in the shared Google Drive folder.

**MVP Definition**  
Markdown: `docs/md/MVP_Definition.md`  
Word: `docs/docx/MVP_Definition.docx`  
Purpose: Iteration 1 scope, user stories, acceptance criteria, and MVP decisions.

**Project Technical Documentation**  
Markdown: `docs/md/Project_Technical_Documentation.md`  
Word: `docs/docx/Project_Technical_Documentation.docx`  
Purpose: Architecture, API contract, AI Agent integration, data requirements, testing plan, deployment instructions, and limitations.

**Project Retrospective**  
Markdown: `docs/md/Project_Retrospective.md`  
Word: `docs/docx/Project_Retrospective.docx`  
Purpose: Iteration process, what went well, challenges, feedback, and Iteration 2 improvements.

**Run Sheet**  
Markdown: `docs/md/Run_Sheet.md`  
Word: `docs/docx/Run_Sheet.docx`  
Purpose: Reviewer entry point for demo, repository, documentation, Trello, and shared resources.

**Test Report**  
Markdown: `docs/md/Iteration1_QA_and_Release_Test_Report.md`  
Word: `docs/docx/Iteration1_QA_and_Release_Test_Report.docx`  
Purpose: Iteration 1 QA evidence, regression results, deployment smoke testing, defect retesting, and release decision for the QR Risk Agent MVP.

The technical documentation covers:

- System design / architecture
- UI/UX design choices
- AI Agent integration
- API documentation
- Data requirements and dataset structure
- Testing plan and test results
- Local and deployed running instructions
- Known limitations and future improvements

## 5. Trello Board

- Trello board URL: https://trello.com/b/aNT0xdbo/fit5238studiogroup5

Board visibility:

- The board should be set so the tutor / teaching team can view it.

Iteration 1 board workflow:

```text
Product Backlog -> Iteration 1 To Do -> Doing -> Testing -> Done
```

Recommended items for marker review:

- User stories for QR upload, QR decoding, URL risk analysis, result display, and error handling.
- Task ownership by team member.
- Acceptance criteria and testing evidence attached to cards where available.
- Final Iteration 1 cards moved to `Done` after implementation and verification.

## 6. Shared Folder

Shared folder URL: https://drive.google.com/drive/folders/1QEDvST5uIsbnqhVp1brYFcFEYHueM9C5?usp=sharing

Shared Folder structure:

```
5238 Group5/
├── Iteration 1/
│   ├── Demo/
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
└── Business Report/
```

## 7. Verification Summary

Observed local verification on 2026-08-04:

| Check | Result |
|---|---|
| Backend pytest suite | 34 passed |
| Frontend Vitest suite | 7 test files passed, 24 tests passed |
| Frontend production build | Passed |
| Agent unittest suite | 45 passed |
| Sandbox worker policy suite | 7 passed |
| Python compile check | Passed |

Useful verification commands:

```powershell
.\.venv\Scripts\python -m pytest backend -q
npm --prefix frontend test
python -m unittest discover -s agent/test -p "test_*.py" -v
python -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
python -m compileall -q agent backend/app backend/tests sandbox_worker
```

## 8. Known Limitations

- The public deployment uses `http://120.26.35.95/`; HTTPS is not configured for the IP-only deployment.
- Real Agent results may depend on external provider availability, rate limits, and API keys.
- Mock Agent mode is recommended for repeatable local assessment demos when provider credentials are unavailable.
- The sandbox worker is outside the Iteration 1 MVP scope and is planned as an Iteration 2 target. It is not available in the current MVP deployment.
- QR decoding in the MVP is sensitive to image quality. Some complete QR codes captured by a phone camera may still return `QR_NOT_FOUND`. Future work should add image preprocessing such as perspective correction, contrast enhancement, and multi-scale decoding.
