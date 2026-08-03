# Frontend Branch Test Evidence

Date: 2026-08-03

Target branch: `origin/feat/frontend-ui`

Target commit: `ef2c98a`

Environment:

- Node.js: `v24.14.0`
- npm: `11.9.0`
- Frontend package: `frontend`
- API base configuration: `VITE_API_BASE_URL=http://localhost:8000`

Commands executed:

```bash
npm ci --cache /private/tmp/npm-cache --no-audit --loglevel=warn
npm run test
npm run build
```

Automated test result:

```text
Test Files  4 passed (4)
Tests       19 passed (19)
```

Production build result:

```text
vite v7.3.6 building client environment for production...
1580 modules transformed.
dist/index.html                   0.47 kB
dist/assets/index-C94hPP-K.css    4.41 kB
dist/assets/index-DI8D5pGN.js   150.70 kB
built in 957ms
```

Covered frontend checks:

- `FE-T01`: URL request contract sends one `POST /api/analyze-url` request with the agreed JSON body.
- `FE-T02`: Empty URL is blocked before API submission.
- `FE-T03`: Unsupported URL protocols are blocked before API submission.
- `FE-T04`: QR image upload uses the agreed multipart `file` field and sends one request.
- `FE-T05`: Unsupported file types and oversized files are blocked before submission.
- `FE-T06`: Loading state disables submit and prevents duplicate requests.

Current frontend gaps:

- `FE-T07` and `FE-T08`: Mock success responses include the required risk fields, but the UI does not yet render the detailed risk result, score, summary, evidence, and recommendation states.
- `FE-T09`: API client preserves retryable timeout errors, but the UI Retry interaction is not implemented yet.
- `FE-T10`: Long URL responsive/browser layout check has not been run yet.

Additional integration note:

`origin/feat/frontend-ui` is behind the latest `origin/main` data changes. Before merge, it should sync from `main` so the updated evaluation/demo dataset changes are not accidentally overwritten.
