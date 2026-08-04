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

For assessment and repeatable local demonstration, use Mock Agent mode unless
valid provider credentials are intentionally configured:

```dotenv
USE_MOCK_AGENT=true
```

Do not copy real API keys into this document, `.env.example`, screenshots, or
submission material. Keep real keys only in ignored local `.env` files or
deployment secrets.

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

### 11.7 Stop Services

Stop the frontend dev server with `Ctrl+C` in the frontend terminal. Stop the
backend and embedded Agent with `Ctrl+C` in the backend terminal.

If a terminal was closed without stopping the process, identify and stop the
listener:

```powershell
Get-NetTCPConnection -LocalPort 5173 -State Listen
Get-NetTCPConnection -LocalPort 8000 -State Listen
Stop-Process -Id <PID>
```
