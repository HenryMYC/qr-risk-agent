# Iteration 2 Frontend Test Cases

Owner: Yuxiang Pan, Frontend Lead

Contract baseline: Iteration 2 Shared Interface & API Contract v1.0

Status rule: a test remains `Not Run` until the command has actually completed.

## Stage 1 - Contract, Adapter, and Mock Baseline

| Test ID | Requirement | Expected Result | Status | Actual Result / Evidence |
| --- | --- | --- | --- | --- |
| I2-FE-T01 | I2-FE-QR01, FE-I2-PD-01, FE-I2-PD-02, CON-T14 | All seven canonical success responses normalize into a typed view model without schema or type errors. | Pass | Seven parameterized adapter cases passed on 2026-08-20. |
| I2-FE-T02 | I2-FE-QR01, FE-I2-PD-02 | Every payload type maps only its frozen type-specific details in the central adapter. | Pass | All seven details mappings matched the expected ViewModel fields. |
| I2-FE-T03 | I2-FE-QR01 | Nullable non-Web `risk_score` and `binary_prediction` values remain null after normalization. | Pass | Payment null values were preserved. |
| I2-FE-T04 | I2-FE-CTX01, FE-I2-PD-09 | Mismatch derives only from API context/evidence; match and unavailable context do not create false mismatch state. | Pass | Mismatch, match, and unavailable fixtures produced the expected states. |
| I2-FE-T05 | I2-FE-QR01 | Evidence and ToolRun data remain separate and retain their frozen fields. | Pass | Mismatch evidence and skipped Web tool runs normalized separately. |
| I2-FE-T06 | I2-FE-QR01, FE-I2-PD-01 | Mock set contains exactly web_url, payment, wechat_contact_card, app_deep_link, plain_text, wifi, and unknown. | Pass | Exact seven-value set assertion passed. |
| I2-FE-T07 | I2-FE-QR01 | Every success Mock contains the required wrapper objects and non-null arrays. | Pass | Required success objects, arrays, and metadata assertions passed. |
| I2-FE-T08 | I2-FE-QR01, FE-I2-PD-05 | Unknown remains a successful decoded result and is distinct from the QR_NOT_FOUND error. | Pass | Unknown success and QR_NOT_FOUND error were verified separately. |
| I2-FE-T09 | I2-FE-STATE01, FE-I2-PD-06 | Timeout/unavailable errors are retryable; validation/decode errors are not retryable. | Pass | Retryable flags matched the frozen error contract. |
| I2-FE-T10 | I2-FE-QR01, I2-FE-CTX01 | Payment/contact/Wi-Fi public fixtures contain redacted display values and no dataset ground-truth field. | Pass | Public fixtures contained redaction markers and no checked secret/ground-truth values. |
| I2-FE-T11 | I2-FE-QR01, FE-I2-PD-02 | V2 API client sends multipart field `file` to the frozen endpoint and returns the normalized ViewModel. | Pass | Multipart field and normalized Wi-Fi ViewModel assertion passed. |

Stage 1 execution on 2026-08-20: the focused run passed 3 test files and 19 tests; the complete regression run passed 9 test files and 41 tests. Production build also passed with `tsc -b && vite build`.

## Stage 2 - Multi-Type Result UI and Context Feedback

| Test ID | Requirement | Expected Result | Status | Actual Result / Evidence |
| --- | --- | --- | --- | --- |
| I2-FE-T12 | FE-I2-PD-01, FE-I2-PD-02, FE-I2-PD-03, FE-I2-PD-04 | The shared result surface renders all seven payload types with their type-specific, redacted details. | Pass | `AnalysisResultV2.test.tsx`: 7 parameterized payload cases passed on 2026-08-20. |
| I2-FE-T13 | FE-I2-PD-05 | Unknown is labelled as uncertain and is never presented as safe or low risk. | Pass | Unknown result displayed `Unknown` and `Not scored`; the test passed on 2026-08-20. |
| I2-FE-T14 | FE-I2-PD-09, FE-I2-PD-11 | An API-provided context mismatch displays a visible warning with the image claim, decoded action, and reason. | Pass | Mismatch warning test passed on 2026-08-20. |
| I2-FE-T15 | FE-I2-PD-09 | A matching context response does not display a mismatch warning. | Pass | Match response test passed on 2026-08-20. |
| I2-FE-T16 | FE-I2-PD-09 | Unavailable context displays a neutral note and does not create a false mismatch. | Pass | Context-unavailable test passed on 2026-08-20. |
| I2-FE-T17 | FE-I2-PD-07 | Long decoded content remains readable and breakable without horizontal overflow. | Pass | Long-content layout assertion passed on 2026-08-20; CSS uses `overflow-wrap: anywhere`. |
| I2-FE-T18 | FE-I2-UI-01, FE-I2-PD-01 | The application uses the V2 client and renders the V2 result surface after a successful upload. | Pass | `App.test.tsx` V2 client integration test passed on 2026-08-20. |

Stage 2 execution on 2026-08-20: the focused UI run passed 2 test files and 14 tests; the complete frontend regression run passed 10 test files and 54 tests. Production build passed with `tsc -b && vite build`.

## Commands

Run the Stage 1 contract tests:

```bash
npm test -- --run src/services/analysisAdapter.test.ts src/mocks/analysisV2Responses.test.ts src/services/apiClient.test.ts
```

Run the complete frontend regression suite:

```bash
npm test -- --run
```

Run the Stage 2 result UI tests:

```bash
npm test -- --run src/components/AnalysisResultV2.test.tsx src/App.test.tsx
```

The Stage 2 result surface is implemented in `src/components/AnalysisResultV2.tsx`.
`PayloadDetails.tsx` renders the seven contract payload types, while
`ContextWarning.tsx` distinguishes mismatch from unavailable context. Risk is
communicated with a visible label, icon, and styling; Unknown is explicitly
uncertain. Payment, contact, app, and Wi-Fi results provide information only and
do not expose Pay, Add, Launch, or Connect actions.

The current Stage 2 UI verification uses the canonical V2 response fixtures.
Real FastAPI V2 integration remains a separate checkpoint after the backend
implements and exposes the same frozen response contract.

## Stage 3 - Live Frontend and Backend Integration

Integration branch: `feat/i2-frontend-backend-integration`

Backend source: `feat/backend-api-i2` at `7c1d7f9`

| Test ID | Requirement | Expected Result | Status | Actual Result / Evidence |
| --- | --- | --- | --- | --- |
| I2-FE-T19 | I2-FE-QR01, CON-T01, CON-T14 | Seven clear development images return HTTP 200, the expected payload type, and contract-shaped type-specific details. | Pass | Live FastAPI calls passed for `WEB-001`, `PAY-001`, `WC-001`, `APP-001`, `TXT-001`, `WIFI-001`, and `UNK-001` on 2026-08-20. |
| I2-FE-T20 | I2-FE-QR01, CON-T14 | Embedded demo images remain decodable and return the expected payload type. | Pass | Eight `DEMO-01-EMBED` to `DEMO-08-EMBED` live requests passed on 2026-08-20. |
| I2-FE-T21 | FE-I2-PD-01, FE-I2-PD-02 | A real browser upload of a Web QR renders the V2 Low result, normalized URL, score, and recommendation. | Pass | `WEB-001.png` rendered Low risk with score 8 and the Monash URL through the live backend. |
| I2-FE-T22 | FE-I2-PD-01, FE-I2-PD-05 | A real browser upload of a payment QR renders Unknown, redacted details, and no automatic payment action. | Pass | `PAY-001.png` rendered Unknown, `wechat payment payload`, and the no-automatic-action notice. |
| I2-FE-T23 | FE-I2-PD-06, I2-FE-STATE01 | A real image without a readable QR renders a controlled, non-retryable user message. | Pass | `NEG-001.png` returned HTTP 422 `QR_NOT_FOUND`; the browser showed a clear image-quality message with no Retry button. |
| I2-FE-T24 | FE-I2-PD-07 | The live V2 result has no horizontal overflow at the narrow viewport. | Pass | Browser layout inspection at a 416 px effective viewport found no document or element overflow. |
| I2-FE-T25 | I2-FE-CTX01, FE-I2-PD-09, CON-T09 | An OCR-enabled live mismatch sample displays the high-visibility context warning. | Not Run | Optional OCR is not enabled in the current local environment; live responses use `source=none` and `status=not_assessed`. Mock-backed UI coverage remains Pass under I2-FE-T14. |

Stage 3 execution on 2026-08-20: the merged backend suite passed 91 tests,
the frontend suite passed 54 tests, and the frontend production build passed.
The live FastAPI process was exercised in Mock Agent mode; Web URLs use the
compatible URL adapter, while non-Web payloads safely return Unknown when no
semantic Agent assessment is available.

The integration identified and corrected a public-contract mismatch in the
Backend response mapping. Internal parser observations now map to the frozen
P1 `details` fields before reaching the frontend, and sensitive payment,
contact, query, and Wi-Fi values remain redacted.
