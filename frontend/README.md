# Frontend

The Frontend is a React single-page application for uploading one QR image and presenting the Backend's Iteration 2 assessment. It does not decode QR codes, run OCR, calculate risk, call DeepSeek, or contact security providers directly.

## Architecture and technology choices

```text
App
  -> AnalysisInput
       -> local MIME/size validation
       -> apiClient POST /api/analyze-qr
  -> analysisAdapter
       -> snake_case API response to typed camelCase view model
  -> AnalysisResultV2
       -> risk summary and score
       -> payload-specific details
       -> context mismatch warning
       -> evidence and recommendation
```

- **React 18** provides the component and state model.
- **TypeScript** models all seven V2 payload variants as discriminated unions, making payload-specific rendering explicit.
- **Vite** supplies the development server and static production build.
- **Vitest, Testing Library, and jsdom** cover rendering, interaction, adapters, validation, and API-client behaviour.
- **Lucide React** supplies interface icons.

There is no global state library or client-side router because the MVP is one upload-and-result workflow. The production output is static files in `frontend/dist`; this repository does not include a production Node server.

## User flow

1. The user selects a PNG, JPG, or JPEG image.
2. `inputValidation.ts` checks its browser-reported MIME type and the 5 MiB UI limit.
3. `apiClient.ts` sends it as multipart form field `file` to `POST /api/analyze-qr`.
4. `analysisAdapter.ts` converts the strict V2 response into the display model.
5. `AnalysisResultV2.tsx` renders risk, redacted decoded content, evidence, optional context mismatch, and recommendation.

Client-side validation improves feedback but is not a security boundary; Backend repeats MIME and size validation. The UI deliberately has no button that opens a URL, starts payment, launches an app, adds a contact, or connects to Wi-Fi.

## Source layout

```text
frontend/
|-- src/
|   |-- components/
|   |   |-- AnalysisInput.tsx       # File selection, submission state, retry UI
|   |   |-- AnalysisResultV2.tsx    # Iteration 2 result and evidence
|   |   |-- PayloadDetails.tsx      # Seven payload-specific public views
|   |   |-- ContextWarning.tsx      # Mismatch or unavailable-context message
|   |   |-- AnalysisError.tsx       # Controlled API error presentation
|   |   `-- AnalysisResultCard.tsx  # Legacy Iteration 1 result compatibility
|   |-- services/
|   |   |-- apiClient.ts            # Fetch wrapper and multipart API calls
|   |   |-- analysisAdapter.ts      # API-to-view-model mapping
|   |   |-- inputValidation.ts      # Local file checks
|   |   `-- errorPresentation.ts    # Public error-code messages
|   |-- types/                      # Legacy and Iteration 2 TypeScript contracts
|   |-- mocks/                      # Test fixtures only
|   |-- App.tsx
|   `-- styles.css
|-- .env.example
|-- package.json
`-- vite.config.ts
```

Files ending in `.test.ts` or `.test.tsx` live beside the code they cover.

## API contract usage

The [shared QR contract](../contracts/README.md) defines the upload response.
Generate the wire types from FastAPI OpenAPI using `npm --prefix frontend run contract:generate` from the repository root.
The adapter and view models stay in the frontend. Tests load the same redacted JSON examples as the backend.

The default application calls only:

```text
POST /api/analyze-qr
```

The client also exposes `health()` and the legacy `analyzeQr()` mapping for compatibility and tests, but `App.tsx` uses `analyzeQrV2()`.

The display layer supports:

- `web_url`
- `payment`
- `wechat_contact_card`
- `app_deep_link`
- `plain_text`
- `wifi`
- `unknown`

It renders Backend-provided redacted fields. For example, Wi-Fi displays whether a password exists but never receives or displays the password value.

`analysisAdapter.ts` marks a result as a context mismatch when either `context_assessment.status` is `mismatch` or evidence contains `context_payload_mismatch`. This is display normalization only; the Frontend does not infer the claim, compare it with the payload, or change the score.

## Configuration

Create the ignored local file:

```bash
cp frontend/.env.example frontend/.env
```

Only one Frontend variable is currently used:

| Variable | Default fallback | Meaning |
|---|---|---|
| `VITE_API_BASE_URL` | `http://localhost:8000` | Backend origin prepended to `/api/...` |

Vite injects this value at build time. Restart the development server after changing `.env`; rebuild production assets after changing the production API origin.

For local development, the Frontend origin must appear in Backend's `ALLOWED_ORIGINS`. `localhost` and `127.0.0.1` are different origins.

For the documented same-origin Nginx deployment, build with an empty base URL:

```bash
VITE_API_BASE_URL= npm --prefix frontend run build
```

This produces requests such as `/api/analyze-qr`, which Nginx proxies to Backend.

## Development

From the repository root:

```bash
npm ci --prefix frontend
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Open `http://127.0.0.1:5173` and keep Backend running at the configured API base URL.

Other commands:

```bash
npm --prefix frontend test
npm --prefix frontend run test:watch
npm --prefix frontend run build
npm --prefix frontend run preview
```

`build` runs the TypeScript project build before Vite emits static assets. `preview` serves the built files for local inspection; it is not the documented production server.

## Error handling

`apiClient.ts` converts network failures, non-success HTTP responses, and structured Backend failures into `ApiClientError`. `errorPresentation.ts` maps the agreed public error codes to user-facing text. Retry is offered for analysis failures, and duplicate submissions are blocked while one request is in flight.

The client expects JSON for both success and error responses. If an intermediary returns HTML or another unexpected response, the UI falls back to a generic controlled error.

## Limitations

- The UI analyses one uploaded image at a time; it has no batch queue or history.
- The 5 MiB display message is fixed to match the current Backend default. If `MAX_UPLOAD_BYTES` changes, the Frontend limit must be updated separately.
- There is no authentication, localization, telemetry, offline mode, or persistent client state.
- Frontend tests mock the network. They do not prove that Backend, Agent, provider APIs, OCR, or the sandbox are available.
- Hosting and TLS are outside the Frontend package. See the repository [deployment guide](../docs/Sandbox_Setup_and_Server_Deployment.md).
