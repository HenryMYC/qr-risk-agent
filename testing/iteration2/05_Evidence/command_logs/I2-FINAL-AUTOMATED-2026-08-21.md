# I2 Final Automated and Live Execution Log

## Execution identity

| Field | Value |
|---|---|
| Date | 2026-08-21, Asia/Shanghai |
| Source baseline | `origin/main@8c48821` |
| Tested merge | `6f1cc2f20d5a26af9fbec8eb2910a3c2237571ab` |
| Sandbox execution commit | `27b83ca02578b8e42405d3cce6a499ba04b178e7` |
| QA branch | `test/i2-integration` |
| Python | 3.11.15 |
| Node / npm | 24.14.0 / 11.9.0 |
| OCR | Tesseract 5.5.3 |
| Agent mode | Real; initial full-dataset baseline without provider credentials, followed by approved-credential targeted retest |

## Baseline preparation

```bash
git fetch origin
git switch test/i2-integration
git merge --no-ff origin/main
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
npm ci --prefix frontend
```

Actual: completed. Latest `main` content was recorded in merge `6f1cc2f`.

## Automated regression

```bash
PYTHONPATH=.:backend .venv/bin/python -m pytest -q \
  agent/test backend/tests sandbox_worker/test
```

Actual: `178 passed in 4.89s`.

```bash
npm --prefix frontend test -- --run
```

Actual: 10 test files, 54 tests passed; test duration 2.31 s.

```bash
npm --prefix frontend run build
```

Actual: passed; 1,587 modules transformed; Vite build completed in 878 ms.

```bash
PYTHONPATH=.:backend .venv/bin/python -m compileall -q \
  agent backend/app backend/tests sandbox_worker
```

Actual: completed without error.

## Dataset validation and freeze

```bash
.venv/bin/python testing/iteration2/03_Test_Data/validate_iteration2_dataset.py
shasum -a 256 data/dataset_iteration2.csv
```

Actual:

- 101 rows: Development 67, Evaluation 26, Demo 8.
- 92 expected decode successes and 9 expected decode failures.
- Evaluation and Demo cover all seven payload types.
- Evaluation contains four mismatch and three match embedded posters.
- No `base_case_id` split leakage.
- SHA-256: `de32dc3798afab934adcc76085d1fca1eb68c15ac804f5f5aff2f4580c32da4a`.

## Real-mode service

```bash
PYTHONPATH=.:backend .venv/bin/python -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port 8000
```

Actual: service started; `GET /api/health` returned HTTP 200 and `agent_mode=real`.

## Live API executions

The committed evidence files contain the per-case request result and assertions. The harness disabled environment-proxy inheritance for loopback requests and uploaded image bytes only.

### Full dataset

- Input: all 101 rows in `data/dataset_iteration2.csv`.
- Actual: 92 HTTP 200, 9 HTTP 422, 90 complete passes and 11 Web-risk mismatches.
- Classification: 92/92 correct.
- Context: 27/27 relevant expectations correct.
- Redaction: 92/92 successful responses correct.
- Latency: min 4 ms, median 84 ms, p95 173 ms, max 1,148 ms.
- Evidence: `../live_api/iteration2_live_dataset_e2e_results.json` and `.csv`.

### Contract checks

- Input: health, OpenAPI, repeated request, unsupported type, oversized image, no QR, unknown payload, allowed and denied CORS, legacy URL and invalid URL.
- Actual: 11/11 passed.
- Evidence: `../live_api/iteration2_live_contract_results.json`.

## Browser executions

```bash
npm --prefix frontend run dev -- --host 127.0.0.1 --port 5173
npm --prefix frontend run preview -- --host 127.0.0.1 --port 4173
```

Actual:

- DEMO-01 through DEMO-08 rendered all seven result types correctly.
- DEMO-02, DEMO-03 and DEMO-06 displayed expected context mismatch warnings.
- Payment and Wi-Fi sensitive values were redacted.
- No Pay, Add Contact, Launch or Connect result action was rendered.
- NEG-001 displayed controlled `QR_NOT_FOUND` handling.
- 416 px viewport: `scrollWidth=416`, `innerWidth=416`.
- Browser console: no warning or error.
- Production-build preview at port 4173 completed DEMO-01 against the real Backend.

## Hardened local sandbox deployment

```bash
docker compose version
docker info
docker compose build sandbox-worker
```

Actual: Docker Desktop Server 24.0.6 and Compose v2.23.0-desktop.1 were available. The pinned Playwright v1.60.0-noble worker built successfully with image SHA-256 `2daa2ede80387a8915479ce8c2473fe6d840a164e79e8b90af22a45696222214`.

```bash
curl -L \
  https://raw.githubusercontent.com/microsoft/playwright/v1.60.0/utils/docker/seccomp_profile.json \
  -o /tmp/qr-risk-agent-playwright-seccomp.json
.venv/bin/python -m json.tool /tmp/qr-risk-agent-playwright-seccomp.json
```

Actual: the matching official 12,997-byte seccomp profile parsed successfully.

The worker was created with `pwuser`, official seccomp, `no-new-privileges`, `cap-drop ALL`, only `SYS_CHROOT`, read-only root, bounded tmpfs, 128 PIDs, 768 MiB, one CPU, init, 1 GiB shared memory and `127.0.0.1:9000:9000`. `docker inspect` confirmed every control.

Actual live checks:

- Worker health: status ok, service sandbox-worker, inspection configured.
- Authenticated Chromium inspection: HTTP 200, status ok, title Example Domain.
- Standalone real Agent: `inspect_page_in_sandbox ok`, evidence `sandbox_inspection_completed`.
- Backend URL chain: HTTP 200, Low, evidence `sandbox_inspection_completed`.
- WEB-001 QR chain: HTTP 200, web_url, Low, sandbox tool success with one evidence item.
- Matching 64-character shared secrets were verified without printing or recording the value.
- The managed proxy initially intercepted loopback Agent traffic. The ignored local Backend environment was corrected with `NO_PROXY=127.0.0.1,localhost`, and the complete chain passed.
- Evidence: `../live_api/iteration2_local_sandbox_deployment_results.json`.

## Provider-enabled Web retest

Approved DeepSeek, Google Safe Browsing and VirusTotal credentials were added only to the ignored local `backend/.env`. The Backend was restarted and `GET /api/health` returned `agent_mode=real`. Secret values were not printed, copied into evidence or committed.

Input: the eleven Web fixtures that differed from frozen expectations in the initial full-dataset run.

Actual:

- `WEB-MAL-001` through `WEB-MAL-005`: High/85; all five passed with `confirmed_malicious` evidence.
- `WEB-M01` and `WEB-M01-ROT`: Unknown/50; both passed.
- `APP-B01`: Unknown/50; passed.
- `WEB-M02`, `WEB-M02-PERSP` and `WEB-M02-LOWRES`: Unknown/50; all three match the current controlled expectation.
- All eleven prior deviations are reconciled. The final risk result is 101/101.
- Evidence: `../live_api/iteration2_provider_enabled_web_retest_results.json`.

During the first credential-enabled run, root INFO logging recorded the Google Safe Browsing key because that provider sends the credential as a query parameter. The affected disposable test key was rotated immediately. The accidentally populated tracked `.env.example` was scrubbed and verified identical to Git; the ignored `backend/.env` retained the replacement credentials. The controlled retest then used a temporary logging configuration that set `httpx` and `httpcore` to WARNING. No credential was included in committed evidence. This product logging defect is recorded as `I2-BUG-SEC-001`.

## Credential-logging fix retest

Fix commit: `d65ad14`.

Implementation: the product logging configuration now sets the `httpx` and `httpcore` logger levels to WARNING. `backend/tests/test_logging_security.py` verifies that simulated provider request URLs containing a query credential cannot enter INFO logs.

Automated command:

```text
PYTHONPATH=.:backend .venv/bin/python -m pytest -q -p no:cacheprovider
```

Actual: `179 passed in 2.83s`.

Live input: `WEB-MAL-001.png`, submitted to a temporary real-mode Backend on `127.0.0.1:8001` with approved provider configuration.

Expected: HTTP 200, High/85, and no provider request URL, `key=` query parameter or credential in Backend output.

Actual: HTTP 200, Web URL, High/85. Backend output contained only the safe application analysis record and Uvicorn access record. No `httpx` or `httpcore` request URL and no credential-bearing query parameter appeared. The temporary Backend was stopped after the check. `I2-BUG-SEC-001` is closed.

## Final outcome

`READY`: the required local deployment, provider-enabled Web-risk retest and credential-logging fix retest passed. `I2-BUG-WEB-001` and `I2-BUG-SEC-001` are closed, and no S1 or S2 defect remains open. Public Nginx/TLS hosting is outside the stated local-deployment scope.
