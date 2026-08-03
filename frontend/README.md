# Frontend

The Iteration 1 frontend is a React + TypeScript application built with Vite.
It provides a QR image upload and risk analysis workflow. Manual URL entry is
intentionally not part of the current frontend scope.

## Baseline

- Node.js 20.19+ (or a current supported Node.js release)
- npm only
- Development port: 5173
- Backend URL: configured with `VITE_API_BASE_URL`

## Local setup

From this directory:

```bash
npm install
cp .env.example .env
npm run dev
```

Open `http://localhost:5173` in a browser. The `.env` file is local only and
must not be committed.

## Environment

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

The frontend calls the FastAPI backend only. It does not call the Agent or any
third-party model directly, and it must not contain API keys.

## Commands

```bash
npm run dev       # Start the Vite development server
npm run build     # Type-check and create a production build
npm run test      # Run frontend tests
npm run test:watch # Run tests in watch mode
npm run preview   # Preview the production build locally
```

Frontend test specifications are in `testing/Frontend_Test_Cases.md`. Tests are
next to the relevant source modules in `src/`, with shared setup in
`src/test/setup.ts`. The current automated suite covers QR-only input
validation, Mock response shape, the multipart QR API contract, result mapping,
Unknown handling, user-facing errors, Retry preservation, and long-value
layout guards.

Run the complete suite with:

```bash
npm test
```

The latest test count is recorded in `testing/Frontend_Test_Cases.md`.
Narrow-viewport visual evidence is recorded separately from the unit test
suite.

## API client foundation

The shared client currently targets the frozen endpoints:

- `GET /api/health`
- `POST /api/analyze-qr`

The QR upload request uses the multipart field `file`. Success and error
types are defined in `src/types/api.ts`; the client maps `error.retryable` to
an `ApiClientError` for the UI layer to handle. The response still contains
`input_url` and `final_url` because these fields describe the URL decoded from
the uploaded QR image.

## Local FastAPI integration

The backend implementation is available in `../backend`. From the repository
root, install its development dependencies with Python 3.11 and start Mock
Agent mode without creating a real `.env` file:

```bash
cd backend
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
USE_MOCK_AGENT=true ALLOWED_ORIGINS=http://localhost:5173 \
  .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, start the frontend with `npm run dev`. The default
`VITE_API_BASE_URL` is `http://localhost:8000`; a local `frontend/.env` may
override it, but must not be committed.

The integration path is:

```text
QR image upload -> POST /api/analyze-qr (multipart field: file)
-> QR decode -> Mock/Real Agent -> typed result or typed error
```

The browser smoke check used `data/qr_images/demo/QR_DEMO_001.png` for a
successful Unknown result and `QR_DEMO_005.png` for a `QR_NOT_FOUND` error.
