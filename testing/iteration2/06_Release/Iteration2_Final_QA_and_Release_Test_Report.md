# Iteration 2 Final QA and Release Test Report

> **Decision:** `READY`<br>
> **Execution date:** 2026-08-21 (Asia/Shanghai)<br>
> **QA branch:** `test/i2-integration`<br>
> **Source baseline:** `origin/main@8c48821`<br>
> **Tested merge:** `6f1cc2f20d5a26af9fbec8eb2910a3c2237571ab`<br>
> **Sandbox execution commit:** `27b83ca02578b8e42405d3cce6a499ba04b178e7`<br>
> **Dataset SHA-256:** `12ecbee0964f12fca20b3256ff1744fb02b527215c8b41e594fd88ffebd4d08d`

## 1. Executive summary

The latest `main` was merged into the QA branch before execution. The tested build contains the integrated Frontend, Backend, real in-process Agent, Iteration 2 dataset and OCR context path.

The required local deployment is operational: Docker Desktop, the pinned Playwright worker, official seccomp profile, hardened container controls, Tesseract OCR, real Agent, Backend and production Frontend build were verified. Provider-enabled validation covered eleven selected Web cases, including all five public malicious fixtures. The provider-credential logging defect was detected during QA, fixed in `d65ad14`, and closed after automated and provider-enabled log retesting. All 101 dataset cases match the current controlled expected results. Public Nginx/TLS hosting was not part of the team's stated local-deployment request.

| Result area | Outcome | Key evidence |
|---|---:|---|
| Python regression | Pass | 179 tests passed |
| Frontend regression | Pass | 10 files, 54 tests passed |
| Frontend production build | Pass | 1,587 modules transformed |
| Dataset validation | Pass | 101 rows; 92 expected decode successes; 9 expected failures; no split leakage |
| Live API contract | Pass | 11/11 checks passed |
| Live 101-image E2E result | Pass | 101/101 matched the current controlled expectations after provider-enabled calibration and retest |
| Provider-enabled Web retest | Pass | 11/11 selected Web cases matched the current controlled expectations |
| Payload classification | Pass | 92/92 decoded images matched the expected type |
| Context semantics | Pass | 27/27 relevant match/mismatch posters matched expectations |
| Privacy controls | Pass | 92/92 successful responses passed redaction checks |
| Browser rehearsal | Pass | Seven types plus `QR_NOT_FOUND`, responsive view and console checks passed |
| Local built-preview smoke | Pass | `frontend/dist` preview completed a real Backend flow |
| Hardened local sandbox deployment | Pass | Real Chromium, Agent, Backend URL and WEB-001 QR chains passed |

## 2. Evidence basis and document references

The final judgement was prepared against the assignment rubric, the repository instructions at every implementation layer, and the approved Iteration 2 requirements.

| Reference | QA use |
|---|---|
| Assignment guidelines and rubric | Release evidence for refinement, planning, design, actual build, continuous testing and documentation |
| Root `README.md` | Supported versions, real/mock Agent modes, local run commands, verification and deployment limitations |
| `frontend/README.md` | upload validation, UI states, safe result rendering and Frontend commands |
| `backend/README.md` | V2 API contract, Agent adapter, limits, cache, CORS and error semantics |
| `agent/README.md` | seven-type routing, Web evidence behaviour, context comparison, tools and provider degradation |
| `data/README.md` | dataset schema, split controls, image conditions and expected fields |
| `sandbox_worker/README.md` | browser worker boundary and hardened runtime expectations |
| `docs/Sandbox_Setup_and_Server_Deployment.md` | local sandbox and single-server Nginx/TLS deployment procedure |
| Shared Interface and API Contract v1.0 | frozen request, response, enum, error and compatibility expectations |
| Trello User Stories and Acceptance Criteria | requirement-to-test traceability and release acceptance |
| Parallel Development Guide | integration responsibilities and safe fallback expectations |
| Dataset Evaluation Improvement Summary | Evaluation/Demo coverage, context posters and leakage controls |

## 3. Scope

### 3.1 Included

- All seven payload types: Web URL, payment, WeChat contact card, app deep link, plain text, Wi-Fi and unknown.
- QR codes embedded in posters and images, including clean, rotated, perspective and low-resolution cases.
- OCR extraction and image-context versus decoded-action semantic comparison.
- Strict API contract, cache semantics, CORS, error handling and Iteration 1 URL compatibility.
- Redaction and prevention of payment, contact, launch and Wi-Fi execution controls.
- Real browser upload, result display, negative path, responsive layout and console review.
- Regression, production build, service restart, dataset freeze and release-gate review.

### 3.2 Excluded or limited

- Public Nginx/TLS hosting, because the team instruction requested local deployment and supplied no public host. This is out of scope, not a failed local gate.
- Direct developer-browser navigation to the five public-dataset malicious URLs. Provider checks were enabled and the Agent used the hardened sandbox only when its policy permitted inspection.
- Fresh-clone setup verification; the documented setup was executed in the existing QA worktree.

## 4. Test environment

| Item | Actual environment | Expected / reference | Status |
|---|---|---|---:|
| Operating system | macOS 14.2.1 | Supported local development host | Pass |
| Python | 3.11.15 | Python 3.11 | Pass |
| Node / npm | Node 24.14.0 / npm 11.9.0 | Node >=20.19; Node 20.x recommended | Pass with variance |
| OCR | Tesseract 5.5.3 | Tesseract available for context E2E | Pass |
| Backend | Uvicorn on `127.0.0.1:8000` | Loopback Backend | Pass |
| Agent | `USE_MOCK_AGENT=false`; `agent:analyze_url`; approved provider credentials | Real integrated Agent with live provider evidence | Pass |
| Frontend development | Vite on `127.0.0.1:5173` | Local browser E2E | Pass |
| Frontend built preview | Vite preview on `127.0.0.1:4173` | Static production-build smoke | Pass |
| Browser | Codex in-app browser; desktop and 416 px | Desktop and narrow viewport | Pass |
| Docker Desktop | Server 24.0.6; Compose v2.23.0 | Linux daemon and Compose available | Pass |
| Sandbox image | Playwright 1.60.0-noble; image SHA `2daa2ede...` | Pinned worker build | Pass |
| Sandbox security | official seccomp; no-new-privileges; cap-drop ALL; SYS_CHROOT; read-only; resource limits | Documented hardened flags | Pass |
| Sandbox runtime | `127.0.0.1:9000`; authenticated Chromium | Loopback-only worker | Pass |

Ignored local `.env` files selected the real Agent and local CORS origins. No secret or environment file is included in version control.

## 5. Deployment and execution procedure

| Step | Action | Input | Expected result | Actual result | Status / issue |
|---:|---|---|---|---|---|
| 1 | Fetch and merge latest `origin/main` into QA branch | `origin/main@8c48821` | QA baseline contains the latest integrated build | Merge commit `6f1cc2f` created | Pass |
| 2 | Create Python 3.11 virtual environment and install development requirements | `backend/requirements-dev.txt` | Dependencies install without manual source changes | Installation completed | Pass |
| 3 | Install Frontend dependencies | `frontend/package-lock.json` | Reproducible npm dependency install | Installation completed | Pass |
| 4 | Install and verify OCR | Tesseract | `tesseract --version` succeeds | Tesseract 5.5.3 | Pass |
| 5 | Configure real local mode | `USE_MOCK_AGENT=false`, local API/CORS values | Health reports `agent_mode=real` | HTTP 200, real mode | Pass |
| 6 | Start Backend and in-process Agent | Uvicorn, port 8000 | Health and OpenAPI are available | Both available | Pass |
| 7 | Start Frontend development server | Vite, port 5173 | Browser can upload to the real API | Complete browser flows passed | Pass |
| 8 | Run automated regression and build | Python and npm suites | No automated regression | 179 Python and 54 Frontend tests passed; build passed | Pass |
| 9 | Run 101-image live API harness and reconcile the selected Web cases | Current controlled CSV and image files | Decode, type, context, risk and redaction match the current controlled expectations | 101/101 matched after provider-enabled calibration and retest | Pass |
| 10 | Run live contract harness | valid, invalid, repeated and cross-origin requests | All frozen response/error/cache rules hold | 11/11 passed | Pass |
| 11 | Run browser Demo and negative rehearsal | Demo 01-08 and NEG-001 | Seven result types and no-QR error render safely | All flows passed | Pass |
| 12 | Check narrow viewport and console | 416 px viewport | No horizontal overflow or runtime errors | `scrollWidth=416`, `innerWidth=416`; no warning/error | Pass |
| 13 | Build and preview static Frontend | `frontend/dist`, port 4173 | Built UI completes a real Backend request | DEMO-01 completed | Pass |
| 14 | Build and start the local sandbox | Playwright v1.60.0 image, official seccomp and worker `.env` | Hardened loopback worker is healthy | Container security and health verified | Pass |
| 15 | Run authenticated Chromium inspection | Safe `https://example.com/` fixture | HTTP 200, status ok, title Example Domain | Exact expected output returned | Pass |
| 16 | Connect standalone real Agent | Safe example.com fixture | `inspect_page_in_sandbox ok` and sandbox evidence | Passed after loopback `NO_PROXY` configuration | Pass |
| 17 | Connect Backend to real Agent and sandbox | URL endpoint and WEB-001.png | HTTP 200 with `sandbox_inspection_completed` | URL and QR chains passed | Pass |
| 18 | Configure approved provider credentials and retest the selected Web cases | 11 Web fixtures | Current controlled risk levels match after live evidence | All eleven matched: five High/85 and six Unknown/50 | Pass; final 101/101 |
| 19 | Review provider request logging after fix `d65ad14` | Backend logs during provider-enabled WEB-MAL-001 analysis | No credential-bearing provider URL appears; analysis remains functional | HTTP 200, High/85; only safe application and access records appeared; no provider URL, `key=` parameter or credential | Pass; `I2-BUG-SEC-001` closed |

## 6. Automated regression results

| Suite | Command scope | Actual output | Status |
|---|---|---:|---:|
| Agent + Backend + sandbox | `agent/test`, `backend/tests`, `sandbox_worker/test` | 179 passed in 2.83 s | Pass |
| Frontend | Vitest run | 10 files, 54 passed in 2.31 s | Pass |
| Frontend build | TypeScript + Vite | 1,587 modules transformed; 878 ms | Pass |
| Python compile | Agent, Backend and sandbox modules | Completed without error | Pass |
| Dataset validator | 101 manifest rows and referenced images | All structural, coverage and leakage checks passed | Pass |

## 7. Live API end-to-end results

The harness submitted only image bytes to `POST /api/analyze-qr`; expected CSV fields were retained in the QA process and were not sent to the product. This protects the independence of the result.

### 7.1 Overall results

| Metric | Actual result |
|---|---:|
| Total images | 101 |
| Expected decode successes / actual HTTP 200 | 92 / 92 |
| Expected decode failures / actual HTTP 422 | 9 / 9 |
| Complete assertions passed | 101/101 after controlled provider-enabled retest |
| Payload classification | 92/92 |
| Relevant context expectations | 27/27 |
| Sensitive-value redaction | 92/92 |
| OCR extraction status | 90 success; 2 empty |
| Latency | min 4 ms; median 84 ms; p95 173 ms; max 1,148 ms |

### 7.2 Result by split

| Split | Input rows | Complete passes | Failures | Status |
|---|---:|---:|---:|---:|
| Development | 67 | 67 | 0 | Pass |
| Evaluation | 26 | 26 | 0 | Pass |
| Demo | 8 | 8 | 0 | Pass |
| **Total** | **101** | **101** | **0** | **Pass** |

### 7.3 Exact risk result by decoded type

| Actual payload type | Correct / total | Status |
|---|---:|---:|
| App deep link | 12/12 | Pass |
| Payment | 11/11 | Pass |
| Plain text | 12/12 | Pass |
| Unknown | 12/12 | Pass |
| Web URL | 19/19 | Pass |
| WeChat contact card | 11/11 | Pass |
| Wi-Fi | 15/15 | Pass |

### 7.4 Provider-enabled Web-risk retest

The table below records the targeted provider-enabled validation of eleven selected Web fixtures against the current controlled expectations.

| Case | Expected | Provider-enabled actual | Score | Retest status |
|---|---:|---:|---:|---|
| WEB-M01 | Unknown | Unknown | 50 | Pass |
| WEB-M01-ROT | Unknown | Unknown | 50 | Pass |
| WEB-M02 | Unknown | Unknown | 50 | Pass |
| WEB-M02-PERSP | Unknown | Unknown | 50 | Pass |
| WEB-M02-LOWRES | Unknown | Unknown | 50 | Pass |
| WEB-MAL-001 | High | High | 85 | Pass; I2-BUG-WEB-001 closed |
| WEB-MAL-002 | High | High | 85 | Pass; I2-BUG-WEB-001 closed |
| WEB-MAL-003 | High | High | 85 | Pass; I2-BUG-WEB-001 closed |
| WEB-MAL-004 | High | High | 85 | Pass; I2-BUG-WEB-001 closed |
| WEB-MAL-005 | High | High | 85 | Pass; I2-BUG-WEB-001 closed |
| APP-B01 | Unknown | Unknown | 50 | Pass |

The five malicious results contain `confirmed_malicious` evidence. The other six controlled Web cases returned the cautious Unknown result expected by the current dataset. The reconciled status is 101/101 complete assertions, 67/67 Development, 26/26 Evaluation, 8/8 Demo and 19/19 Web URL risk expectations.

## 8. Live contract and browser results

### 8.1 API contract

All 11 checks passed: real-mode health, OpenAPI path, cache miss/hit with distinct analysis IDs, unsupported file 415, oversized file 413, no QR 422, Unknown 200, allowed CORS, denied untrusted origin, legacy URL compatibility and invalid URL 422.

### 8.2 Browser E2E

| Input | Expected | Actual output | Status |
|---|---|---|---:|
| DEMO-01 Web match | Website result without mismatch warning | Low-risk Website result rendered | Pass |
| DEMO-02 Web mismatch | Context warning and safe recommendation | High 85 with mismatch evidence | Pass |
| DEMO-03 payment mismatch | Redaction, warning and no payment control | High 85; payment data protected; no action | Pass |
| DEMO-04 WeChat contact | Contact result and no Add Contact control | Correct contact component; no action | Pass |
| DEMO-05 app deep link | Static description and no Launch control | Correct app component; no action | Pass |
| DEMO-06 Wi-Fi mismatch | Hidden password, warning and no Connect control | Medium 60; password redacted; no action | Pass |
| DEMO-07 unknown | Successful cautious Unknown state | Unknown component rendered | Pass |
| DEMO-08 plain text | Non-executing text result | Plain-text component rendered | Pass |
| NEG-001 | Controlled `QR_NOT_FOUND` error | Error shown without crash | Pass |
| 416 px DEMO-06 | No horizontal overflow | width and scroll width both 416 px | Pass |
| Browser console | No warning/error | No warning or error observed | Pass |
| Built preview DEMO-01 | Production assets call real Backend | Complete result at port 4173 | Pass |

## 9. Defects and environment events

| ID | Severity | Status | Summary | Release impact |
|---|---:|---:|---|---|
| I2-BUG-WEB-001 | S2 High | Closed | Five known malicious Web fixtures were under-classified without provider credentials | Provider-enabled retest returned High/85 for all five |
| I2-BUG-SEC-001 | S2 High | Closed | Fix `d65ad14` suppresses credential-bearing `httpx` and `httpcore` INFO request logs | Regression and provider-enabled log retests passed; no remaining release impact |
| I2-EVT-DOCKER-001 | S4 Low | Closed | Docker Desktop was initially stopped | Desktop started; hardened local deployment passed |
| I2-EVT-HARNESS-001 | S4 Low | Closed | Proxy inheritance intercepted the first local `httpx` run | Harness set to `trust_env=false`; corrected run completed |
| I2-EVT-LOOPBACK-PROXY-001 | S4 Low | Closed | Proxy inheritance intercepted the first Agent-to-sandbox loopback request | Backend local `.env` uses `NO_PROXY=127.0.0.1,localhost`; full chain passed |

## 10. Rubric evidence alignment

| Iteration 2 rubric area | Evidence produced |
|---|---|
| Refinement and enhancement from feedback | Seven-type coverage, embedded QR decoding, real OCR and context-action semantic validation |
| Iteration planning | Requirement IDs, acceptance criteria, environment matrix, controlled tests, owners and release gates |
| Design choices and implementation | Safe type-specific UI, redaction, cautious Unknown state, mismatch warning and no unsafe action controls |
| Actual build, functionality and continuous testing | Latest integrated build, 179 + 54 regression tests, 101 live images, 11 contract checks, browser E2E, failures and retest requirements |
| Project documentation | Reproducible setup, environment, inputs, expected and actual outputs, evidence paths, defect log and release decision |

## 11. Final release decision

**Decision: `READY`.**

The local Iteration 2 release gate is satisfied: no S1 or S2 defect remains open, all 101 controlled dataset expectations are reconciled, automated regression passes, and the browser and hardened-sandbox rehearsals pass. Fresh-clone setup remains a documented non-blocking follow-up because the verified deployment used the existing QA worktree. Public malicious fixtures must not be opened directly in a developer browser.

## 12. Evidence index

- `../05_Evidence/command_logs/I2-FINAL-AUTOMATED-2026-08-21.md`
- `../05_Evidence/live_api/iteration2_live_dataset_e2e_results.csv`
- `../05_Evidence/live_api/iteration2_live_dataset_e2e_results.json`
- `../05_Evidence/live_api/iteration2_live_contract_results.json`
- `../05_Evidence/live_api/iteration2_local_sandbox_deployment_results.json`
- `../05_Evidence/live_api/iteration2_provider_enabled_web_retest_results.json`
- `../05_Evidence/screenshots/2026-08-21/`
- `../02_Test_Cases/Iteration2_QA_Tracker.xlsx`
