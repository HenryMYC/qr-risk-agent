# Backend

The Backend is the public FastAPI boundary for the QR Risk Agent. It owns HTTP validation, image handling, QR decoding, OCR observation, payload classification, Agent invocation, response validation, and public-data redaction. The root-level `agent` package owns risk reasoning; the separate `sandbox_worker` owns live browser inspection.

## Architecture and technology choices

```text
POST /api/analyze-qr
  -> validate MIME type and bounded upload size
  -> OpenCV QRCodeDetector --------------------+
  -> Tesseract OCR, best effort ---------------+ run concurrently
  -> deterministic payload classifier
  -> Backend-to-Agent V2 adapter
  -> bounded Agent thread pool and timeout
  -> strict Pydantic V2 response validation
  -> redact sensitive payload fields
  -> JSON response
```

- **FastAPI + Uvicorn** provide the HTTP service, multipart uploads, OpenAPI output, lifecycle hooks, and CORS middleware.
- **Pydantic 1.10** enforces strict public and Backend-to-Agent contracts. Unexpected V2 fields are rejected.
- **OpenCV `QRCodeDetector`** decodes the QR value. Decoding does not infer risk or open the destination.
- **Tesseract CLI** extracts bounded surrounding text. OCR failure is represented as unavailable and does not prevent successful QR decoding.
- **Thread offloading** keeps synchronous QR, OCR, and Agent work off the event loop. Agent capacity is bounded independently.
- **A small process-local TTL cache** avoids repeating QR decode and OCR for identical image bytes. It does not cache final risk decisions.

## Public API

| Method | Path | Current purpose |
|---|---|---|
| `GET` | `/api/health` | Return service status and `mock` or `real` Agent mode |
| `POST` | `/api/analyze-url` | Iteration 1 compatibility endpoint for a JSON HTTP(S) URL |
| `POST` | `/api/analyze-qr` | Iteration 2 multipart QR-image analysis endpoint used by the Frontend |

Interactive OpenAPI documentation is available at `/docs` while Backend is running.

The Iteration 2 response contains these top-level fields:

```text
success
analysis_id
payload
image_context
assessment
tool_runs
meta
```

The exact models are in `app/contracts/models_v2.py`. The Backend did not replace the Iteration 1 URL response: `/api/analyze-url` retains its original eight Agent result fields plus `success` and `analysis_id`; `/api/analyze-qr` returns the additive V2 shape.

## QR request pipeline

### Upload validation and decode

`POST /api/analyze-qr` accepts `image/png` and `image/jpeg`. It reads at most `MAX_UPLOAD_BYTES + 1` bytes so oversized requests are rejected without accepting an unbounded body into application memory. OpenCV returns the decoder's raw payload exactly; classification is a later step.

### OCR context

`app/services/image_context.py` runs:

```text
tesseract stdin stdout --psm 6
```

The current bound is five seconds and 4,096 returned characters. Results are factual observations only:

- `success`: non-empty OCR text was extracted;
- `empty`: Tesseract ran but produced no text;
- `unavailable`: the binary was missing, timed out, returned an error, or could not run.

The Backend does not decide whether OCR text matches the QR action. It passes the observation to the Agent. Install Tesseract on every host where context comparison is required.

### Payload classification

`app/services/payload_classifier.py` uses deterministic, side-effect-free parsing. It recognises:

- HTTP(S) Web URLs;
- WeChat/Alipay payment forms supported by the classifier;
- WeChat contact-card URLs supported by the classifier;
- the configured `demoapp` and `weixin` app schemes;
- `WIFI:` configuration records;
- plain text;
- unsupported, malformed, vCard-like, or opaque values as `unknown` where applicable.

Classification never browses a URL, launches an app, initiates payment, adds a contact, connects to Wi-Fi, or evaluates maliciousness.

### Redaction

Raw decoded content exists only in the internal request object passed to the Agent. The public response is intentionally narrower:

- Web and app URLs omit credentials, query strings, and fragments.
- Wi-Fi passwords are replaced with `<redacted>`; only password presence is exposed in details.
- Payment and contact tokens are not returned.
- Unknown raw payload content is replaced by a generic display value.

### Cache, concurrency, and timeout behaviour

Identical image bytes use a SHA-256 key in a per-process cache with 128 entries and a 300-second TTL. Only the decode result and OCR observation are cached, and an unavailable OCR observation is not cached. `meta.cache_scope` is therefore `tool_observation`, never a cached final Agent verdict.

Agent calls use a dedicated `ThreadPoolExecutor` and an `asyncio.BoundedSemaphore`, both sized by `AGENT_MAX_CONCURRENCY`. `AGENT_TIMEOUT_SECONDS` includes waiting for capacity and executing the Agent. A timed-out synchronous call cannot be forcibly killed; its worker slot is released only when that call actually finishes. Provider-level timeouts must therefore remain shorter than the Backend total timeout.

This state is process-local. Running multiple Uvicorn workers creates separate Agent instances, pools, semaphores, and caches. The documented Iteration 2 MVP deployment uses one Uvicorn process.

## Agent adapter

`app/agent/service.py` supports two modes:

- `USE_MOCK_AGENT=true`: deterministic local responses for UI and API development;
- `USE_MOCK_AGENT=false`: import `REAL_AGENT_CALLABLE`, normally `agent:analyze_url`.

For real Iteration 2 requests, the adapter also discovers `analyze_payload` from the same imported module. The interface was extended additively; no second callable setting or new HTTP endpoint was introduced. Agent output is parsed into strict Pydantic models before it becomes a public response.

## Configuration

Copy the template from the repository root:

```bash
cp backend/.env.example backend/.env
```

The integrated Backend loads this one ignored file for both Backend and Agent settings.

| Variable | Template default | Meaning |
|---|---:|---|
| `USE_MOCK_AGENT` | `false` | Select mock or real Agent adapter |
| `REAL_AGENT_CALLABLE` | `agent:analyze_url` | Import path for the root Agent entry point |
| `AGENT_TIMEOUT_SECONDS` | `60` | Total request-side Agent timeout |
| `AGENT_MAX_CONCURRENCY` | `2` | Per-process simultaneous Agent calls |
| `MAX_UPLOAD_BYTES` | `5242880` | Maximum QR image size |
| `ALLOWED_ORIGINS` | `http://localhost:5173` | Comma-separated browser origins allowed by CORS |
| `DEEPSEEK_API_KEY` | empty | Enable DeepSeek orchestration when populated |
| `GOOGLE_SAFE_BROWSING_API_KEY` | empty | Enable Google Safe Browsing v5 lookup |
| `VIRUSTOTAL_API_KEY` | empty | Enable existing VirusTotal URL-report lookup |
| `SANDBOX_BASE_URL` | empty | Enable the external browser worker when populated |
| `SANDBOX_SHARED_SECRET` | empty | Token shared only with the browser worker |
| `AGENT_REQUIRE_SANDBOX` | `true` | Require completed browser evidence when the worker is configured |

Provider thresholds and timeouts are documented in [Agent configuration](../agent/README.md#configuration) and listed in `.env.example`. Empty keys mean that provider is not constructed; they do not enable a simulated live service.

## Development

From the repository root:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
PYTHONPATH=.:backend python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000 \
  --reload
```

Example health and QR requests:

```bash
curl -sS http://127.0.0.1:8000/api/health | python -m json.tool

curl -sS --max-time 90 \
  -X POST http://127.0.0.1:8000/api/analyze-qr \
  -F "file=@data/qr_images/development/iteration2/WEB-001.png;type=image/png" \
  | python -m json.tool
```

Legacy URL compatibility check:

```bash
curl -sS --max-time 90 \
  -X POST http://127.0.0.1:8000/api/analyze-url \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com/"}' \
  | python -m json.tool
```

## Errors

Controlled failures use:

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

Implemented public codes are `INVALID_URL`, `UNSUPPORTED_FILE_TYPE`, `FILE_TOO_LARGE`, `QR_NOT_FOUND`, `AGENT_TIMEOUT`, `AGENT_INVALID_OUTPUT`, `AGENT_UNAVAILABLE`, and `INTERNAL_ERROR`. Provider exceptions and credentials are not returned to clients.

## Tests

```bash
PYTHONPATH=.:backend python -m pytest backend -q
```

The suite covers route and contract behaviour, real QR fixtures, classifier branches, OCR states, cache scope, redaction, mock/real adapter behaviour, CORS, Agent output validation, concurrency, and timeout handling. It uses controlled dependencies; it is not a live external-provider test.

## Limitations

- OpenCV may fail on damaged, low-resolution, obstructed, or unsupported QR images.
- OCR quality depends on the local Tesseract binary and source image; an empty or unavailable result cannot support a context comparison.
- The cache and concurrency controls are in memory and are not shared across processes or servers.
- The API has no authentication, user accounts, persistent result store, distributed queue, or rate limiter in this MVP.
- Production Backend container and full-stack Compose definitions are not present. See the [manual deployment guide](../docs/Sandbox_Setup_and_Server_Deployment.md).
