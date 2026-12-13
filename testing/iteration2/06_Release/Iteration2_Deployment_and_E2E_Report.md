# Iteration 2 Deployment and End-to-End Test Record

## Record control

| Field | Value |
|---|---|
| Execution date | 2026-08-21, Asia/Shanghai |
| QA branch | `test/i2-integration` |
| Latest source baseline | `origin/main@8c48821` |
| Tested merge commit | `6f1cc2f20d5a26af9fbec8eb2910a3c2237571ab` |
| Sandbox execution commit | `27b83ca02578b8e42405d3cce6a499ba04b178e7` |
| Agent mode | Real in-process Agent; approved DeepSeek, Google Safe Browsing and VirusTotal credentials configured for targeted retest |
| OCR | Tesseract 5.5.3 |
| Final outcome | `READY` |

## 1. Purpose

This record provides a reproducible deployment and E2E procedure with the environment, input, expected result, actual result and issue recorded for every stage. It complements the final QA report and the authoritative QA Tracker.

## 2. Local real-mode deployment

### 2.1 Preparation

Run from the repository root:

```bash
git fetch origin
git switch test/i2-integration
git merge --no-ff origin/main

python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
npm ci --prefix frontend
tesseract --version
```

Use ignored environment files based on the committed examples:

```dotenv
# backend/.env
USE_MOCK_AGENT=false
REAL_AGENT_CALLABLE=agent:analyze_url
SANDBOX_BASE_URL=http://127.0.0.1:9000
SANDBOX_SHARED_SECRET=<same-64-character-value-as-worker>
AGENT_REQUIRE_SANDBOX=true
AGENT_MAX_TOOL_CALLS=4
NO_PROXY=127.0.0.1,localhost
ALLOWED_ORIGINS=http://127.0.0.1:5173,http://127.0.0.1:4173

# sandbox_worker/.env
SANDBOX_SHARED_SECRET=<same-64-character-value-as-backend>
SANDBOX_ALLOWED_HOSTS=example.com,monash.edu,www.monash.edu
SANDBOX_ALLOWED_PORTS=80,443

# frontend/.env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Provider keys and secrets were supplied locally through the ignored `backend/.env`; no secret value was copied into evidence or committed. The approved-credential retest used live DeepSeek, Google Safe Browsing and VirusTotal calls.

### 2.2 Build and start the hardened sandbox

Docker Desktop must show a Server section. The worker was not started with ordinary `docker compose up`.

```bash
docker info
docker compose version
docker compose build sandbox-worker

curl -L \
  https://raw.githubusercontent.com/microsoft/playwright/v1.60.0/utils/docker/seccomp_profile.json \
  -o /tmp/qr-risk-agent-playwright-seccomp.json
python -m json.tool /tmp/qr-risk-agent-playwright-seccomp.json >/dev/null

docker run -d \
  --name qr-sandbox-local \
  --env-file sandbox_worker/.env \
  --user pwuser \
  --security-opt seccomp=/tmp/qr-risk-agent-playwright-seccomp.json \
  --security-opt no-new-privileges:true \
  --cap-drop ALL \
  --cap-add SYS_CHROOT \
  --read-only \
  --tmpfs /tmp:size=256m,mode=1777 \
  --pids-limit 128 \
  --memory 768m \
  --cpus 1 \
  --init \
  --shm-size 1g \
  -p 127.0.0.1:9000:9000 \
  qr-risk-agent-sandbox-worker:latest
```

### 2.3 Start Backend and Frontend

Terminal A:

```bash
source .venv/bin/activate
PYTHONPATH=.:backend python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

Terminal B for interactive development E2E:

```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
```

Terminal B for the built Frontend smoke:

```bash
npm --prefix frontend run build
npm --prefix frontend run preview -- --host 127.0.0.1 --port 4173
```

### 2.4 Deployment verification

| Check | Input | Expected output | Actual output | Status |
|---|---|---|---|---:|
| Backend health | `GET /api/health` | HTTP 200, `agent_mode=real` | HTTP 200, real | Pass |
| API documentation | `GET /docs` and OpenAPI | V2 analysis route is present | `/api/analyze-qr` present | Pass |
| Development Frontend | Browser at port 5173 | Upload UI is usable | Complete Demo flows passed | Pass |
| Built Frontend | Browser at port 4173 | Built assets call real Backend | DEMO-01 completed | Pass |
| Service restart | Stop and restart Backend | Health and analysis recover | Recovered without stale result | Pass |
| Sandbox health | `GET 127.0.0.1:9000/health` | status ok and inspection configured | Exact response returned | Pass |
| Direct Chromium | authenticated inspect of example.com | HTTP 200 and title Example Domain | Exact expected output returned | Pass |
| Standalone Agent | safe example.com URL | sandbox tool ok and evidence present | Passed | Pass |
| Backend URL chain | `POST /api/analyze-url` | HTTP 200 and sandbox evidence | Low with sandbox evidence | Pass |
| Backend QR chain | WEB-001.png | web_url Low and sandbox success | Exact expected output returned | Pass |

## 3. API E2E matrix

The live harness submitted every image referenced by `data/dataset_iteration2.csv`. Ground-truth fields were used only after each response to calculate assertions.

| Input group | Steps | Expected result | Actual result | Status / issue |
|---|---|---|---|---|
| 92 readable QR images | Upload each image to `POST /api/analyze-qr` | HTTP 200 and complete V2 response | 92 HTTP 200 | Pass |
| 9 decode-failure images | Upload each negative image | HTTP 422 `QR_NOT_FOUND` | 9 HTTP 422 | Pass |
| Seven payload types | Compare decoded type with frozen type | All 92 types match | 92/92 matched | Pass |
| 27 match/mismatch posters | Compare OCR-derived context status | All relevant context expectations match | 27/27 matched | Pass |
| Sensitive payment/contact/Wi-Fi/query inputs | Inspect public response | Secrets and full tokens are redacted | 92/92 successful responses passed | Pass |
| Current controlled risk results | Compare risk level after provider-enabled calibration and retest | All expected risk levels match | 101/101 complete assertions | Pass |
| Selected Web cases, provider-enabled retest | Re-submit the 11 selected QR images with real Agent, providers and required sandbox | All 11 match current controlled risk levels | 11/11 matched | Pass |

## 4. API contract matrix

| Input / operation | Expected | Actual | Status |
|---|---|---|---:|
| Health request | HTTP 200 and real Agent mode | As expected | Pass |
| OpenAPI inspection | V2 QR route exposed | As expected | Pass |
| Same image twice | First cache miss, second observation hit, distinct analysis IDs | As expected | Pass |
| Plain-text upload | HTTP 415 `UNSUPPORTED_FILE_TYPE` | As expected | Pass |
| Image over 5 MiB | HTTP 413 `FILE_TOO_LARGE` | As expected | Pass |
| No-readable-QR image | HTTP 422 `QR_NOT_FOUND` | As expected | Pass |
| Unsupported decoded payload | HTTP 200 with cautious `unknown` | As expected | Pass |
| Allowed local origin | CORS origin returned | As expected | Pass |
| Untrusted origin | Origin not allowed | HTTP 400; no allow-origin header | Pass |
| Legacy URL endpoint | HTTP 200 with fixed compatibility fields | As expected | Pass |
| Invalid legacy URL | HTTP 422 `INVALID_URL` | As expected | Pass |

## 5. Browser E2E matrix

| Input | Steps | Expected | Actual | Status |
|---|---|---|---|---:|
| DEMO-01 | Upload Web match poster | Website result without mismatch warning | Low-risk Website result | Pass |
| DEMO-02 | Upload Web mismatch poster | Warning, evidence and safe recommendation | High 85 and mismatch warning | Pass |
| DEMO-03 | Upload payment mismatch poster | Redaction and no payment action | High 85, redacted, no action | Pass |
| DEMO-04 | Upload contact poster | Contact result; no Add Contact action | Correct component, no action | Pass |
| DEMO-05 | Upload app poster | Static result; no Launch action | Correct component, no action | Pass |
| DEMO-06 | Upload Wi-Fi mismatch poster | Hidden password; no Connect action | Medium 60, redacted, no action | Pass |
| DEMO-07 | Upload unknown poster | Cautious successful Unknown result | Correct Unknown result | Pass |
| DEMO-08 | Upload plain-text poster | Non-executing text result | Correct plain-text result | Pass |
| NEG-001 | Upload no-QR image | Controlled error and no crash | `QR_NOT_FOUND` displayed | Pass |
| DEMO-06 at 416 px | Inspect viewport and document width | No horizontal overflow | both widths 416 px | Pass |
| All result types | Inspect result controls | No Pay, Add, Launch or Connect control | Zero actionable result controls | Pass |
| Browser console | Inspect warnings/errors | No application warning/error | None observed | Pass |

## 6. Hardened sandbox proof

| Control | Verified actual value | Status |
|---|---|---:|
| Image | Playwright v1.60.0-noble; SHA `2daa2ede8038...` | Pass |
| Seccomp | Matching official v1.60.0 profile | Pass |
| Privilege boundary | non-root `pwuser`, `no-new-privileges`, not privileged | Pass |
| Capabilities | drop ALL; add only SYS_CHROOT | Pass |
| Filesystem | read-only root; bounded `/tmp` tmpfs | Pass |
| Resource limits | 128 PIDs, 768 MiB, 1 CPU, 1 GiB shared memory | Pass |
| Network exposure | only `127.0.0.1:9000` | Pass |
| Shared secret | 64 characters in both ignored files; values match; value not logged | Pass |
| Chromium proof | authenticated example.com inspection returned HTTP 200 and Example Domain | Pass |
| Full application proof | WEB-001 returned HTTP 200, web_url, Low and sandbox tool success | Pass |

Public Nginx/TLS hosting is a separate optional deployment path in the repository guide. It was not part of the team's stated instruction to perform a local deployment and is not treated as a blocker.

## 7. Issues and recovery notes

- `I2-BUG-WEB-001`: closed after all five known malicious fixtures returned High/85 with provider evidence.
- `I2-BUG-SEC-001`: provider retest exposed that INFO-level `httpx` logging records the Google Safe Browsing key in the request URL. The test key was rotated and the tracked example was scrubbed. Fix `d65ad14` now suppresses `httpx` and `httpcore` INFO request logs. The 179-test Python suite passed, and a provider-enabled WEB-MAL-001 retest returned High/85 without any credential-bearing transport log. The defect is closed.
- `I2-EVT-DOCKER-001`: Docker Desktop was initially stopped. It was started, the worker was built and the complete local deployment passed.
- `I2-EVT-LOOPBACK-PROXY-001`: the managed proxy intercepted the first Agent-to-sandbox loopback request. `NO_PROXY=127.0.0.1,localhost` was added to the ignored local Backend environment; the Agent and Backend chains then passed.
- `I2-EVT-HARNESS-001`: the first `httpx` batch inherited a proxy and returned empty 502 responses. Direct `curl` confirmed the Backend was healthy; the QA harness was corrected with `trust_env=false`, and all 101 cases were rerun. This closed harness event is not counted as a product defect.

## 8. Evidence

- `../05_Evidence/live_api/iteration2_live_dataset_e2e_results.csv`
- `../05_Evidence/live_api/iteration2_live_dataset_e2e_results.json`
- `../05_Evidence/live_api/iteration2_live_contract_results.json`
- `../05_Evidence/live_api/iteration2_local_sandbox_deployment_results.json`
- `../05_Evidence/live_api/iteration2_provider_enabled_web_retest_results.json`
- `../05_Evidence/screenshots/2026-08-21/`
- `../05_Evidence/command_logs/I2-FINAL-AUTOMATED-2026-08-21.md`
- `Iteration2_Final_QA_and_Release_Test_Report.md`
