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
