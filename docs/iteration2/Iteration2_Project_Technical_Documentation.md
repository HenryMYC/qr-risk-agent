# Iteration 2 Project Technical Documentation

**Project:** QR Risk Agent  
**Iteration:** Iteration 2  
**Document status:** Initial draft  
**Runtime baseline:** Python 3.11, FastAPI, Pydantic 1.10, OpenCV, Tesseract, React 18, TypeScript, Vite  
**Main change from Iteration 1:** QR analysis now supports seven payload types, not only Web URLs.

## 1. System Overview

QR Risk Agent is a web application that analyses the content and risk of QR codes. Iteration 1 focused on QR codes that decode to HTTP/HTTPS URLs. Iteration 2 extends the system to recognise multiple QR payload types and to compare the decoded action with visible image context.

```text
Browser
  -> React + TypeScript frontend
  -> FastAPI backend
       -> upload validation
       -> OpenCV QR decode
       -> Tesseract OCR observation
       -> deterministic payload classification
       -> redacted public payload view
       -> Backend-to-Agent V2 adapter
       -> Agent assessment
            -> Web URL path: URL Agent + optional providers/sandbox/DeepSeek
            -> Non-Web path: static inspection + context policy
  <- V2 analysis response
```

The backend owns image handling, decoding, OCR, classification, response wrapping, redaction, and HTTP errors. The Agent owns risk reasoning after the backend has produced structured facts. The frontend owns upload interaction and result display only.

## 2. Repository Structure

| Path | Iteration 2 responsibility |
|---|---|
| `frontend/` | React/Vite UI for QR upload, V2 result rendering, payload-specific details, context warnings, and frontend tests. |
| `backend/` | FastAPI API, image upload validation, QR decoding, OCR extraction, payload classification, V2 schemas, redaction, cache, Agent adapter, and backend tests. |
| `agent/` | Iteration 1 URL Agent plus Iteration 2 `analyze_payload` multi-type dispatcher, context comparison, risk policy, and Agent tests. |
| `sandbox_worker/` | Optional authenticated Playwright service for Web URL page inspection only. |
| `data/` | Iteration 1 dataset plus Iteration 2 101-row multi-type dataset, fixtures, generated QR images, and validation results. |
| `docs/` | Project-level setup, deployment, Iteration 1 docs, and this new Iteration 2 documentation folder. |

## 3. Backend Design

### 3.1 Public API Surface

Iteration 2 does not add external endpoints. The backend exposes:

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/health` | Return service status and Agent mode. |
| `POST` | `/api/analyze-url` | Iteration 1 compatibility endpoint for manual HTTP(S) URL analysis. |
| `POST` | `/api/analyze-qr` | Main Iteration 2 endpoint for QR image analysis. |

`/api/analyze-qr` returns the V2 response shape:

```text
success
analysis_id
payload
image_context
assessment
tool_runs
meta
```

Errors retain the controlled shape:

```json
{
  "success": false,
  "error": {
    "code": "QR_NOT_FOUND",
    "message": "No readable QR code was found in the image.",
    "retryable": false
  }
}
```

Implemented public error codes include `INVALID_URL`, `UNSUPPORTED_FILE_TYPE`, `FILE_TOO_LARGE`, `QR_NOT_FOUND`, `AGENT_TIMEOUT`, `AGENT_INVALID_OUTPUT`, `AGENT_UNAVAILABLE`, and `INTERNAL_ERROR`.

### 3.2 QR Request Pipeline

`POST /api/analyze-qr` performs these steps:

1. Validate MIME type as `image/png` or `image/jpeg`.
2. Read at most `MAX_UPLOAD_BYTES + 1` bytes and reject oversized files.
3. Generate a UUID `analysis_id`.
4. Check the process-local observation cache by SHA-256 image hash.
5. If not cached, run OpenCV QR decoding and Tesseract OCR concurrently in worker threads.
6. Classify the decoded payload with deterministic backend rules.
7. Call `run_agent_v2` with the classified payload and factual image context.
8. Construct `AnalysisResponseV2`, including redacted payload details and metadata.

### 3.3 Payload Classification

`backend/app/services/payload_classifier.py` classifies only the decoded string. It is side-effect free and does not browse, open, connect, or execute anything.

| Payload type | Current classifier rule |
|---|---|
| `web_url` | Valid HTTP/HTTPS URL not matched by special payment/contact patterns. |
| `payment` | Supported WeChat `wxp:` / `weixin://wxpay` patterns and `qr.alipay.com` payment URLs. |
| `wechat_contact_card` | Supported `https://u.wechat.com/...` contact-card pattern. |
| `app_deep_link` | Configured supported schemes: `demoapp`, `weixin`. |
| `wifi` | `WIFI:` payload records with parsed SSID, security, hidden flag, and password presence. |
| `plain_text` | Non-URI readable text that is not an opaque/unsupported structure. |
| `unknown` | Unsupported schemes, malformed URI values, vCard-like structures, or opaque tokens. |

### 3.4 OCR Image Context

The backend uses Tesseract as a best-effort observation source. It records:

| Field | Meaning |
|---|---|
| `ocr_text` | Bounded extracted text, or empty string. |
| `extraction_status` | `success`, `empty`, or `unavailable`. |
| `source` | `ocr`, `mock`, or `none`. |

OCR failure does not block QR analysis. When Tesseract is missing, times out, or fails, the response records context as unavailable and the Agent treats context comparison as not assessed.

### 3.5 Redaction Policy

The public response must not expose raw sensitive payloads:

- Web/app URLs omit credentials, query strings, and fragments.
- Wi-Fi passwords are replaced with `<redacted>`; only `password_present` is exposed.
- Payment and contact tokens are replaced by generic display values.
- Unknown raw payload values are replaced by `unrecognised QR payload`.

The raw decoded content is retained only in the internal request object passed to the Agent.

### 3.6 Cache, Concurrency, and Timeouts

The backend keeps a process-local TTL cache for QR decode and OCR observations only. It does not cache final risk decisions. Cache metadata uses `cache_scope=tool_observation` for hits.

Agent calls run in a bounded thread pool controlled by `AGENT_MAX_CONCURRENCY`. `AGENT_TIMEOUT_SECONDS` includes time waiting for a slot and time executing the Agent call. A synchronous Agent call cannot be forcibly killed after timeout, so provider-level timeouts must remain shorter than the backend total timeout.

## 4. Agent Design and AI Model Integration

### 4.1 Interfaces

Iteration 1 remains:

```python
from agent import analyze_url

result = analyze_url("https://example.com/")
```

Iteration 2 adds:

```python
from agent import analyze_payload

result = analyze_payload(payload, image_context, analysis_id)
```

The backend still configures the real Agent through:

```dotenv
REAL_AGENT_CALLABLE=agent:analyze_url
```

When real mode is enabled, the backend imports that callable and discovers the companion `agent.analyze_payload` function from the same module. This keeps the deployment configuration compatible with Iteration 1.

### 4.2 Web URL Path

For `web_url`, the Agent routes to the existing URL-risk workflow. Depending on configuration, it can use:

- deterministic URL structure inspection;
- Google Safe Browsing lookup;
- VirusTotal existing URL report lookup;
- optional isolated Playwright sandbox inspection;
- DeepSeek orchestration and explanation;
- deterministic guardrails and fallback scoring.

DeepSeek is not treated as the final authority. Tool calls are allow-listed, evidence is bounded, and deterministic guardrails can correct malformed, unsupported, or unsafe model proposals.

### 4.3 Non-Web Path

For `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, and `unknown`, the Agent performs static inspection only.

| Payload type | Agent behaviour |
|---|---|
| `payment` | Detect payment action evidence; never initiates or submits payment. |
| `wechat_contact_card` | Detect contact action evidence; never opens WeChat or adds a contact. |
| `app_deep_link` | Inspect action hints; never launches an app. |
| `plain_text` | Inspect text for caution signals such as urgency or payment language. |
| `wifi` | Inspect Wi-Fi configuration; never connects to the network. |
| `unknown` | Return cautious opaque-payload handling. |

Non-Web `binary_prediction` remains `null`, because binary malicious/benign classification is reserved for Web URLs.

### 4.4 Context-Payload Consistency

The Agent compares OCR text with decoded action using deterministic rules. Context status is:

| Status | Meaning |
|---|---|
| `match` | The visible image claim is consistent with the decoded action. |
| `mismatch` | The image claims one action but the QR decodes to another. |
| `not_assessed` | OCR is unavailable, empty, ambiguous, or insufficient for comparison. |

Selected mismatch policies are calibrated for the MVP:

| Mismatch condition | Result |
|---|---|
| Hidden payment action | `high`, score 85 |
| Apparent official support leading to personal WeChat contact | `high`, score 80 |
| Sensitive app action hidden behind different image claim | `medium`, score 60 |
| Wi-Fi identity or purpose mismatch | `medium`, score 60 |
| Other non-Web mismatch or uncalibrated case | `unknown`, null score |

For Web URLs, context mismatch can raise the existing URL result. A Monash brand/domain mismatch with an account-verification or credential signal becomes high risk with a score floor of 85.

## 5. Frontend Design

The frontend is a React single-page application with one upload-and-result workflow. It does not decode QR images, run OCR, call DeepSeek, contact providers, or calculate risk.

Important components:

| File | Responsibility |
|---|---|
| `AnalysisInput.tsx` | File selection, local MIME/size validation, submission, and retry state. |
| `AnalysisResultV2.tsx` | Main Iteration 2 result surface. |
| `PayloadDetails.tsx` | Type-specific decoded-content display for seven payload types. |
| `ContextWarning.tsx` | Visible mismatch or unavailable-context messaging. |
| `AnalysisError.tsx` | Controlled public error display. |
| `analysisAdapter.ts` | Converts snake_case API response to typed camelCase view model. |
| `apiClient.ts` | Sends multipart field `file` to `/api/analyze-qr`. |

The UI includes no action buttons that open a URL, pay, add contacts, launch apps, or connect to Wi-Fi. For payment/contact/app/Wi-Fi payloads, it shows a "No automatic action" note.

## 6. V2 Contract Summary

The strict backend and frontend contract uses:

| Object | Key fields |
|---|---|
| `payload` | `payload_type`, `platform`, `scheme`, `display_content`, `classification_confidence`, `details`. |
| `image_context` | `ocr_text`, `extraction_status`, `source`. |
| `assessment` | `risk_level`, `risk_score`, `binary_prediction`, `summary`, `recommendation`, `context_assessment`, `evidence`. |
| `tool_runs` | `tool_name`, `status`, `duration_ms`, `evidence_count`, `error_code`. |
| `meta` | `cache_hit`, `cache_scope`, `total_duration_ms`, `analysis_version`. |

Strict Pydantic models reject extra fields, invalid enum values, invalid nullability, and out-of-range scores.

## 7. Data and Validation

The Iteration 2 dataset contains 101 image rows across 55 base cases:

| Split | Base cases | Images |
|---|---:|---:|
| Development | 28 | 67 |
| Evaluation | 19 | 26 |
| Demo | 8 | 8 |
| **Total** | **55** | **101** |

Payload-type coverage includes:

- `web_url`
- `payment`
- `wechat_contact_card`
- `app_deep_link`
- `plain_text`
- `wifi`
- `unknown`
- QR-not-found negative cases

The dataset records expected raw payload, expected payload type, platform, scheme, decode expectation, classification expectation, visual context, expected context match, expected action, and risk labels where applicable. Safety notes specify that payment, contact, Wi-Fi, unknown, and demo poster values are synthetic or controlled fixtures.

## 8. Testing Evidence

Recorded Iteration 2 evidence includes:

| Area | Evidence source |
|---|---|
| Frontend V2 adapter and UI | `frontend/testing/Iteration2_Frontend_Test_Cases.md` records 54 frontend tests passed and production build passed on 2026-08-20. |
| Backend V2 integration | The same frontend test document records merged backend suite passed 91 tests during Stage 3 integration. |
| Agent multi-type implementation | `agent/docs/Iteration2_Agent_Implementation.md` records coverage for all seven payload routes, V2 validation, context comparison, mismatch scoring, and dataset checks. |
| Dataset | `data/README.md` records 101 Iteration 2 images, 92 decode-success rows, 9 decode-failure rows, and the approved non-Web risk policy. |
| Iteration 1 regression baseline | `backend/testing/backend_test_result.md`, `backend/testing/qr_decode_result.md`, and `agent/docs/Agent_Design_and_Validation_Report.md` provide the earlier URL-only baseline. |

These are recorded project results. They should be rerun on the final submission machine before the Iteration 2 release decision.

## 9. Configuration and Run Notes

Main local steps remain:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
npm ci --prefix frontend
```

Start backend:

```bash
PYTHONPATH=.:backend python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Start frontend:

```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Useful QR request:

```bash
curl -sS --max-time 90 \
  -X POST http://127.0.0.1:8000/api/analyze-qr \
  -F "file=@data/qr_images/development/iteration2/WEB-001.png;type=image/png"
```

Tesseract is required for OCR context comparison. Without it, QR decoding and payload classification still run, but context status may be unavailable or not assessed.

## 10. Technical Risks and Mitigations

| Risk | Mitigation |
|---|---|
| OCR may be missing or inaccurate. | Treat context as unavailable/not assessed rather than guessing. |
| Payload classifier supports only implemented patterns. | Return `unknown` for unsupported structures. |
| Non-Web actions could be dangerous if executed. | Never execute; inspect statically and show no action buttons. |
| Sensitive payload content could leak. | Redact public display fields and keep raw payload internal. |
| External providers may timeout or be unavailable. | Return controlled tool-run statuses and conservative `unknown`. |
| Sandbox inspection has deployment complexity. | Keep sandbox optional and isolated; require controlled smoke tests before live use. |
| Dataset fixtures may not represent all real QR codes. | Expand held-out real-world phone/poster samples in the next iteration. |

## 11. References Used

This draft was prepared from:

- `README.md`
- `docs/README.md`
- `docs/md/Project_Technical_Documentation.md`
- `backend/README.md`
- `frontend/README.md`
- `agent/README.md`
- `sandbox_worker/README.md`
- `data/README.md`
- `agent/docs/Iteration2_Agent_Implementation.md`
- `agent/docs/Agent_Design_and_Validation_Report.md`
- `frontend/testing/Iteration2_Frontend_Test_Cases.md`
- `backend/testing/backend_test_result.md`
- `backend/testing/qr_decode_result.md`
- `backend/INTERFACE_HANDOFF.md`
- `backend/app/contracts/models_v2.py`
- `backend/app/api/routes.py`
- `backend/app/services/payload_classifier.py`
- `backend/app/agent/service.py`
- `agent/models_v2.py`
- `agent/multitype.py`
- `frontend/src/types/analysis.ts`
- `frontend/src/components/PayloadDetails.tsx`

