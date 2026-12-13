# Iteration 2 MVP Definition

**Project:** QR Risk Agent  
**Iteration:** Iteration 2  
**Document status:** Initial draft  
**Date:** 2026-08-21  
**Audience:** Public users who receive QR codes and want to understand the decoded action before they trust or execute it.

## 1. Feedback That Defines This Iteration

Iteration 1 proved the core QR upload and URL-risk workflow. During the Iteration 2 studio discussion, Ray asked whether the project could go beyond Web URL QR codes and recognise other QR actions, such as payment QR codes, WeChat contact cards, and Wi-Fi connection QR codes. This feedback became the main Iteration 2 scope driver.

The Iteration 2 MVP therefore keeps the same upload-first product flow, but expands the decoded-content model from **URL-only** to **multi-type QR payload analysis**. The system should identify the action represented by a QR code, explain it safely, and warn users when the visible image context does not match the decoded action.

## 2. MVP Goal

The Iteration 2 MVP is the smallest useful refinement that responds directly to which preserving the working Iteration 1 system.

The user can upload one QR image. The backend decodes the QR payload, classifies the decoded content into one of seven supported payload types, extracts optional surrounding text through OCR, sends structured facts to the Agent, and returns a redacted, user-readable assessment. The system must not execute payments, open contact cards, launch apps, connect to Wi-Fi, or blindly trust surrounding image text.

## 3. Payload Scope

Iteration 2 supports the original Web URL type plus six newly added or formalised non-Web/unknown QR payload categories.

| Payload type | Iteration 2 support | User value |
|---|---|---|
| `web_url` | Existing URL-risk workflow remains supported. | User can still check website destinations before opening them. |
| `payment` | Detects supported WeChat/Alipay-style payment payload fixtures. | User is warned that the QR represents a payment action. |
| `wechat_contact_card` | Detects supported WeChat contact-card URL patterns. | User can see that the QR may add or open a contact. |
| `app_deep_link` | Detects configured app schemes such as `demoapp` and `weixin`. | User can understand that the QR targets an app action. |
| `plain_text` | Displays decoded text safely. | User can read text content without treating it as a link. |
| `wifi` | Parses `WIFI:` records and redacts passwords. | User can inspect network name/security before connecting. |
| `unknown` | Represents opaque, unsupported, malformed, or unrecognised payloads. | User receives a cautious result instead of a false safe label. |

## 4. In Scope

| Area | MVP capability | Acceptance signal |
|---|---|---|
| QR upload | Accept PNG/JPEG uploads through the existing `/api/analyze-qr` path. | Existing upload workflow remains usable. |
| QR decoding | Use backend OpenCV decoding for QR payload extraction. | Clear Iteration 2 fixtures decode successfully; unreadable images return `QR_NOT_FOUND`. |
| Payload classification | Classify decoded payloads using deterministic backend parsing. | All seven supported payload types have contract-shaped public responses. |
| OCR image context | Run Tesseract OCR as best-effort context extraction. | OCR success, empty, and unavailable states are represented explicitly. |
| Context-payload comparison | Agent compares meaningful OCR claims with decoded actions. | Mismatches are surfaced through `context_assessment` and evidence. |
| Risk assessment | Web URLs use the existing URL Agent path; non-Web actions use static inspection and selected mismatch policy. | Results use `low`, `medium`, `high`, or `unknown` without executing non-Web actions. |
| Redaction | Hide sensitive payment/contact tokens, URL credentials/query strings, and Wi-Fi passwords. | Public response contains safe display fields only. |
| Frontend result display | Render type-specific details for all seven payload types. | UI shows decoded content, risk assessment, evidence, tool runs, and warnings. |
| Compatibility | Keep `/api/health`, `/api/analyze-url`, and `/api/analyze-qr`; do not add external endpoints. | Iteration 1 URL compatibility is preserved. |
| Dataset and testing | Use Iteration 2 dataset, fixtures, contract tests, frontend tests, and backend tests. | Recorded evidence covers seven payload types and V2 response mapping. |

## 5. Out of Scope

| Deferred item | Reason |
|---|---|
| Executing payment, contact, app, or Wi-Fi actions | The MVP is an inspection and warning tool, not an action executor. |
| Real payment account or personal contact data | Test data must remain synthetic or controlled. |
| Automatically opening decoded destinations from the UI | Safety goal is to inspect before action, not to provide a shortcut to risky actions. |
| User accounts, scan history, saved reports, or batch scanning | Not required to validate Ray's multi-type feedback. |
| Full production sandbox reliability for all public Web pages | Sandbox worker exists but still requires controlled deployment and smoke testing. |
| General support for every QR standard variant | The MVP supports the implemented classifier patterns and returns `unknown` for unsupported structures. |
| Calibrated binary classification for non-Web payloads | Non-Web binary prediction remains `null`; binary labels are reserved for URL malicious/benign classification. |

## 6. User Stories and Acceptance Criteria

### US-I2-01: Multi-Type QR Recognition

**User story:** As a user, I want the system to recognise what kind of content a QR code contains so that non-URL QR codes are analysed safely instead of being forced into the URL pipeline.

**Acceptance criteria**

- OpenCV QR decoding returns the decoded raw payload string and does not assume the payload is a URL.
- PNG, JPG and JPEG upload validation and file-size protection remain functional.
- If no QR can be decoded, the backend returns `QR_NOT_FOUND` rather than `payload_type=unknown`.
- The classifier supports exactly seven payload types: `web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, and `unknown`.
- Classification covers boundary cases such as Web URL vs plain text, payment vs app link, contact vs generic vCard, Wi-Fi vs Wi-Fi-like text, and decoded unknown vs QR-not-found.
- Wi-Fi parsing extracts safe structured details such as SSID and security where available and never connects to the network.

### US-I2-02: OCR Image Context Extraction

**User story:** As a user, I want the system to read the visible text around a QR code so that it can detect when the image claims one purpose but the QR performs another action.

**Acceptance criteria**

- The backend uses the original uploaded image for both QR decoding and OCR/context extraction.
- `ImageContext` contains at least `ocr_text`, `extraction_status`, and `source`.
- `extraction_status` is constrained to `success`, `empty`, or `unavailable`.
- OCR failure does not fail the overall QR analysis when the QR payload itself can still be decoded.
- The backend passes factual observations to the Agent and does not set risk level using brand/payment keyword rules.
- OCR text is normalised or truncated safely before downstream use, and secrets or sensitive tokens are not written to logs.

### US-I2-03: Stable Multi-Type API Response

**User story:** As the Frontend, I want a stable typed API response and consistent error schema so that all seven QR types can be rendered without type-specific API hacks.

**Acceptance criteria**

- `POST /api/analyze-qr` remains the canonical QR-image analysis endpoint using multipart upload field `file`.
- Each successful request returns `success=true`, a new `analysis_id`, `payload`, `image_context`, `assessment`, `tool_runs`, and `meta` fields according to the frozen V2 contract.
- Non-Web payloads are not forced to populate meaningless `input_url` or `final_url` fields in the public response.
- `EvidenceItem` fields and severity enum are schema-validated before returning to the frontend.
- `ToolRun` is schema-validated when present and is distinct from security evidence.
- Error responses use the shape `{success:false,error:{code,message,retryable}}`.
- `unknown` payload is a successful semantic-abstention response, not an HTTP error.

### US-I2-04: Safe Multi-Type Agent Routing

**User story:** As a user, I want each QR payload type to receive an appropriate analysis path so that the system can explain risk without automatically executing unsafe actions.

**Acceptance criteria**

- The Agent exposes a multi-type entry point accepting `QRPayload`, optional `ImageContext`, and `analysis_id`.
- The Agent does not reclassify `payload_type`; backend classification remains the source of truth.
- `web_url` routes to the existing URL Agent path.
- `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, and `unknown` each have deterministic safe handler paths.
- Non-Web handlers do not open links, launch apps, connect to Wi-Fi, initiate payment, or add contacts.
- `unknown` explicitly communicates insufficient semantic understanding and does not use safe or benign wording.
- Each handler returns a complete assessment with risk level, summary, evidence, and recommendation.

### US-I2-05: Context-Payload Semantic Comparison

**User story:** As a user, I want the Agent to compare what the surrounding image appears to ask me to do with what the QR code actually does so that deceptive context-payload mismatches are clearly warned about.

**Acceptance criteria**

- The Agent uses OCR-derived `ImageContext` plus `QRPayload` facts; it does not re-run OCR or use dataset expected labels at runtime.
- When `ImageContext` is unavailable, semantic comparison is skipped or marked unavailable rather than guessed.
- Meaningful conflicts generate evidence with `source=image_context` and `code=context_payload_mismatch`.
- Mismatch evidence description states both the image claim and the decoded QR action in user-readable language.
- Sensitive-action mismatch examples such as information to payment are handled as mismatches when supported by observed context.
- Semantically consistent examples such as event details to event webpage and connect Wi-Fi to matching Wi-Fi do not produce false mismatch evidence.
- Mismatch alone does not force one universal risk level; final risk reflects the sensitive action and other available evidence according to the frozen policy.

### US-I2-06: Bounded Web URL Risk Analysis

**User story:** As a user scanning a Web URL QR code, I want the system to inspect the URL using bounded security tools so that I receive evidence-based risk guidance without the browser automatically visiting the destination.

**Acceptance criteria**

- URL structure inspection remains deterministic and returns structured evidence.
- Reputation and Safe Browsing checks are called only for `web_url` payloads and failures are controlled.
- Playwright sandbox inspection is used only for approved HTTP/HTTPS URLs and never for payment, contact, app, Wi-Fi, plain-text, or unknown payloads.
- Sandbox evidence is sanitised before it reaches any model; raw page HTML is not sent directly.
- No clicking, form submission, credential entry, or arbitrary action execution occurs in the sandbox.
- Timeout, network, or tool failure does not crash the Agent and results in controlled degradation or `unknown` where appropriate.
- Existing Iteration 1 Web fixtures continue to pass regression checks after multi-type routing is introduced.

### US-I2-07: Multi-Type Result UI

**User story:** As a user, I want the result page to clearly tell me what kind of QR content was detected and what action it represents so that I can understand the analysis without technical knowledge.

**Acceptance criteria**

- Frontend TypeScript types match the frozen `AnalysisResponseV2` contract and responses are normalised in one API adapter layer.
- Seven response examples render successfully: `web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, and `unknown`.
- The result page uses shared sections for payload type, assessment, evidence, and recommendation, with type-specific detail components where needed.
- Payment/contact/app/Wi-Fi results do not expose automatic Pay, Add, Launch, or Connect buttons.
- `unknown` is displayed as uncertain or unsupported, never as green safe.
- Long payloads, summaries, and evidence wrap correctly on desktop and narrow/mobile widths.
- Existing QR upload flow and `QR_NOT_FOUND` error state continue to work after the result refactor.
- The frontend does not perform security classification or call the Agent/model directly.

### US-I2-08: Context Warning UI

**User story:** As a user, I want a clear warning when the visible image context and QR action do not match so that I can stop before performing a potentially deceptive action.

**Acceptance criteria**

- Context warning is shown only when the production API returns real `context_payload_mismatch` evidence or the agreed context assessment field.
- The frontend never reads evaluation ground-truth fields at runtime.
- Warning text displays the image claim and decoded action in plain language when available.
- Sensitive mismatch examples render a high-visibility warning and do not show action buttons.
- Valid match examples do not display mismatch warnings.
- Context extractor unavailable or empty state does not fabricate a mismatch; the UI can indicate unavailable context evidence when the API provides that state.
- Warning component remains readable on narrow screens and does not push critical recommendation text off-screen.

### US-I2-09: Loading, Error, Unknown, and Retry States

**User story:** As a user, I want clear loading, error, retry, and uncertainty states so that the application remains understandable and usable even when analysis is slow or degraded.

**Acceptance criteria**

- Loading state disables duplicate submission and clearly indicates analysis is in progress.
- Retry is shown only for retryable errors such as service timeout or unavailable service.
- Selected image is preserved after retryable errors so the user does not need to re-upload it.
- Unsupported file, file-too-large, and `QR_NOT_FOUND` errors display clear user-facing messages without stack traces.
- Unknown successful analysis is visually distinct from HTTP/server error states.
- Internal paths, exception text, API keys, or service details are never rendered to the user.
- Existing Iteration 1 upload and validation tests pass after the multi-type UI changes.

### US-I2-10: Data, Evaluation, and Demo Coverage

**User story:** As the development and testing team, we want labelled multi-type QR data, held-out evaluation cases, and safe demo examples so that the system can be developed, tested, and demonstrated against consistent evidence.

**Acceptance criteria**

- Dataset contains all seven payload types with verified expected raw payloads and payload labels.
- Base case IDs are separated from image variants, and held-out evaluation cases do not reuse development base cases through rotated, blurred, or embedded variants.
- QR-not-found/decode-failure negatives remain distinct from decoded `unknown` payloads.
- Non-Web binary labels may remain null where the payload alone cannot support a benign/malicious claim.
- Personal contact, payment, and Wi-Fi information is controlled, masked, or test-only; real credentials or personal payment QR codes are not committed.
- Evaluation covers all seven payload classes and includes both context-match and context-mismatch examples.
- Demo examples cover every payload type and include at least one clear context-payload mismatch.

### US-I2-11: Integration, Release, and Documentation Evidence

**User story:** As the team, we want contract tests, end-to-end validation, release checks, and accurate documentation so that the final Iteration 2 system is robust, usable, and reviewable.

**Acceptance criteria**

- Contract tests validate exact enum values, required fields, nullability, and error shape against the shared API contract.
- At least one end-to-end path is executed for each of the seven payload types.
- `QR_NOT_FOUND` is validated separately from `payload_type=unknown`.
- Non-Web payloads are verified not to enter the Playwright web sandbox or trigger real-world actions.
- Context-payload E2E testing records OCR extraction status, observed OCR text, Agent comparison result, UI warning state, screenshots/logs, and retests.
- Core regression covers upload validation, Web analysis, seven-type routing, unknown, `QR_NOT_FOUND`, context mismatch, tool timeout, and retry behaviour.
- Final documentation reflects the implemented architecture, API, AI/model integration, data/evaluation scope, testing evidence, run sheet, and retrospective.

## 7. MVP Success Criteria

Iteration 2 is successful when:

- The system recognises all seven payload types in the Iteration 2 fixtures.
- A user can upload Iteration 2 demo QR images through the frontend.
- Non-Web payloads are displayed as information/warnings, not executable actions.
- Sensitive QR contents are redacted from the public response.
- Web URL analysis continues to work through the existing URL Agent path.
- The UI distinguishes `unknown` from `QR_NOT_FOUND`.
- Context mismatch warnings are shown when the API provides mismatch evidence.
- The recorded regression evidence covers backend V2 contract behaviour, frontend V2 rendering, Agent multi-type routing, and dataset decode/classification checks.

## 8. Release Gate

The Iteration 2 release gate should check:

| Gate item | Required evidence |
|---|---|
| Seven payload types | Backend/API or dataset checks showing all seven types are classified. |
| V2 contract | Strict schema tests for payload, image context, assessment, tool runs, and metadata. |
| Redaction | Tests or review evidence that secrets/tokens/passwords are not returned publicly. |
| Frontend rendering | V2 UI tests for all seven payload types and mismatch/unknown states. |
| Agent routing | Agent tests proving Web vs non-Web routes and non-execution behaviour. |
| Dataset quality | Iteration 2 dataset counts, decode results, and classification-result skeletons are up to date. |
| Demo readiness | Known demo images work locally with the selected Agent mode. |
| Documentation | MVP definition, technical documentation, and retrospective are updated in the Iteration 2 folder. |
