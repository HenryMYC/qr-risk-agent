> TECHNICAL VALIDATION REPORT

# URL Risk Analysis Agent

*Design, DeepSeek Orchestration, and Validation Results*

**Project:** FIT5238 QR Risk Analysis - Iteration 1 MVP

**Scope:** Agent module on `feat/agent-core`

**Validation date:** 3 August 2026

**Report status:** Current implementation and live-service validation

> **Overall finding** The Agent has a strong bounded architecture and achieved complete malicious detection on all tested URL samples. VirusTotal materially improved coverage. The remaining classification gaps were conservative unknown results caused by stale or temporarily unavailable positive reputation evidence. The Playwright sandbox is implemented and unit-tested but is not currently running.

# Executive Summary

- Agent unit and contract tests: 45 of 45 passed, including concurrent singleton initialization of the public callable.

- Sandbox network-policy tests: 7 of 7 passed; Python compilation and git diff validation also passed.

- Full-stack backend integration tests: 34 of 34 passed, including the real `agent:analyze_url` import, API response mapping, concurrency limits, and timeouts.

- Development URL classification improved from 1 of 10 without VirusTotal to 10 of 10 with VirusTotal in the deterministic fallback path.

- Full DeepSeek evaluation classification was 9 of 10 on the evaluation split. All five malicious URLs were correctly classified as high risk.

- Full DeepSeek demo classification was 3 of 4 on the first pass and 4 of 4 after retrying one transient VirusTotal failure.

- Reading the local dataset eliminated the earlier multi-minute stall: a complete local DeepSeek request finished in 9.62 seconds, and the 14-sample batch completed without any DeepSeek fallback.

## Key Result Matrix

| **Validation area** | **Result** | **Interpretation** |
|:---|:--:|:---|
| Agent tests | 45/45 passed | Contract, orchestration, provider, guardrail, mapping, and concurrent singleton initialization tests passed. |
| Sandbox tests | 7/7 passed | Network policy behaved as expected; no live browser container was running. |
| Backend integration | 34/34 passed | The real root-level Agent callable, API contract, concurrency limit, and timeout behavior passed. |
| Development | 10/10 with VT | VirusTotal resolved all previous unknown results in this small known-URL set. |
| Evaluation | 9/10 first pass | One benign URL remained unknown because its VirusTotal report was stale. |
| Demo | 3/4; 4/4 on retry | One transient VirusTotal failure produced a safe unknown result, then resolved. |
| Malicious recall | 12/12 unique URLs | Five development, five evaluation, and two demo malicious URLs were detected in the VirusTotal-enabled runs. |

*Note: Development was evaluated in both comparison configurations, but each malicious URL is counted once in the combined 12-URL recall figure.*

# 1. Scope and Responsibility Boundary

The Agent accepts one normalized HTTP or HTTPS URL and returns a fixed eight-field risk result. QR image validation, QR decoding, URL extraction, upload handling, normalization, and HTTP response wrapping belong to the backend. This report evaluates URL classification only and assumes that backend QR decoding is correct.

The Agent module is located at the repository root under `agent/`. Agent tests are located under `agent/test/`. The optional browser inspection service is implemented separately under `sandbox_worker/`.

## Public Output Contract

| **Field** | **Meaning** |
|:---|:---|
| input_url | The normalized URL supplied by the backend. |
| final_url | A sanitized final URL when live navigation reports one. |
| binary_prediction | 0 for low, 1 for high, and null for medium or unknown. |
| risk_level | low, medium, high, or unknown. |
| risk_score | An integer from 0 to 100. |
| summary | A grounded, human-readable explanation. |
| evidence | A bounded list of source, code, severity, and description objects. |
| recommendation | A deterministic, safety-oriented next action. |

## Dataset Scope

The attached local dataset contains 46 records: 20 development, 20 evaluation, and 6 demo. Only successfully decoded records contain URLs that belong in Agent classification metrics.

| **Split** | **Total records** | **Agent-eligible URLs** | **Excluded backend cases** |
|:---|:--:|:--:|:---|
| Development | 20 | 10 | 10 blurred or missing QR cases |
| Evaluation | 20 | 10 | 10 blurred or missing QR cases |
| Demo | 6 | 4 | 2 blurred or missing QR cases |

> **Terminology** The CSV has no split named test. In the requested eval-and-test follow-up, evaluation was assessed as the evaluation split and test was interpreted as the demo split.

# 2. Current Runtime Configuration

The live validation used API keys from the ignored `agent/.env` file. Secret values were never printed or included in this report.

| **Setting** | **Current state** | **Operational effect** |
|:---|:---|:---|
| DeepSeek | Configured; deepseek-v4-flash | Function-calling orchestration and final explanation are enabled. |
| Google Safe Browsing | Configured | Known-threat lookup is enabled; no-match remains unknown. |
| VirusTotal | Configured | Existing URL reports are read; URLs are never submitted or rescanned. |
| AGENT_MAX_TOOL_CALLS | 3 | The current budget covers URL structure, Safe Browsing, and VirusTotal. |
| AGENT_REQUIRE_SANDBOX | true | This has no effect until a sandbox provider is configured. |
| SANDBOX_BASE_URL | Not configured | The Playwright sandbox tool is not registered or invoked. |
| Docker CLI | Unavailable on test host | The sandbox container could not be started or health-checked. |

> **Configuration gap** The committed agent/.env.example uses AGENT_MAX_TOOL_CALLS=4 for the full four-tool path. The local agent/.env still uses 3. When the sandbox is enabled, the local value should be changed to 4 so all configured tools can fit within the unique-tool budget.

# 3. Agent Component Design

| **Component** | **Responsibility** | **Trust boundary** |
|:---|:---|:---|
| URLRiskAgent | Owns tools, invokes the orchestrator, applies final guardrails, and returns the public contract. | Trusted deterministic code |
| DeepSeekOrchestrator | Selects allow-listed tools and proposes a score, level, explanation, and evidence references. | Model output is untrusted until validated |
| URLFeatureTool | Inspects URL structure without opening the destination. | Local deterministic evidence |
| Safe Browsing tool | Queries Google Safe Browsing v5 for known threats. | External reputation evidence |
| VirusTotal tool | Reads existing URL analysis reports and applies age/consensus thresholds. | External reputation evidence |
| SandboxPageTool | Calls the separately deployed browser worker for bounded page evidence. | Untrusted page content in an isolated service |
| Deterministic fallback | Runs tools in a fixed order and computes a guarded score if DeepSeek fails or is absent. | Trusted recovery path |

## Tool Registration

Tools are registered only when their providers are configured. inspect_url_structure is always present. Each tool accepts an empty argument object and is permanently bound to the single validated URL, so the model cannot substitute another target.

# 4. DeepSeek Orchestration Flow

> **Design principle** DeepSeek is a bounded investigator and explanation generator, not the final authority. Python code executes every real tool and can override the model's decision.

| **Step** | **Stage** | **Behavior** |
|:--:|:---|:---|
| 1 | Validate input | URLRiskAgent parses one normalized HTTP(S) URL. Invalid input becomes a controlled unknown result. |
| 2 | Create investigation | A fresh message history, observation list, and per-request tool cache are created. API clients are reused. |
| 3 | Force structural inspection | inspect_url_structure is required as the first real tool call. |
| 4 | Model selects evidence tools | DeepSeek may request Safe Browsing, VirusTotal, and Sandbox when registered and within budget. |
| 5 | Execute allow-listed tools | Python validates empty arguments, executes each unique tool once, caches duplicates, and bounds returned JSON. |
| 6 | Apply early exit | A malicious reputation verdict can stop further investigation after the current tool-call batch. |
| 7 | Force required sandbox | If configured and required, a missing sandbox call is forced before finalization unless malicious reputation already proves high risk. |
| 8 | Request final JSON | DeepSeek proposes risk level, score, summary, recommendation, supporting codes, and semantic signals. |
| 9 | Validate model output | The parser enforces an exact schema, valid ranges, observed evidence references, and grounded semantic excerpts. |
| 10 | Enforce final guardrails | URLRiskAgent corrects unsafe or unsupported decisions, aligns score bands, and replaces recommendations with safe templates. |
| 11 | Return fixed contract | The backend receives exactly eight fields; provider errors and internal exceptions are not exposed. |

## Tool and Round Budgets

AGENT_MAX_TOOL_CALLS limits unique real tools, not DeepSeek API calls. Repeated requests for the same tool use the per-request cache and do not consume another unique-tool slot. The model loop is separately bounded by max_rounds = max_tool_calls + 4. With the current tool budget of 3, the maximum round count is 7 before finalization.

A model response may contain multiple tool calls. The Agent executes the batch within the remaining budget, then checks whether malicious evidence justifies stopping.

## Bounded Tool Payload

DeepSeek receives status, normalized verdicts, sanitized evidence, and bounded details. It does not receive raw HTML or deterministic fallback score_delta weights. This separation prevents the model from merely copying internal scoring rules.

# 5. DeepSeek Decision Schema and Semantic Evidence

The final model response must be one JSON object with exactly the following fields. Invalid output is retried once; a second failure activates the deterministic fallback.

```json
{
  "risk_level": "low|medium|high|unknown",
  "risk_score": 0,
  "summary": "grounded human-readable explanation",
  "recommendation": "proposed safe action",
  "supporting_evidence_codes": ["observed codes"],
  "semantic_signals": [
    {
      "code": "allow-listed code",
      "supporting_text": "exact sandbox excerpt"
    }
  ]
}
```

## Allow-listed Semantic Signals

Semantic signals are accepted only when a successful sandbox result contains bounded title or visible-text content. DeepSeek must quote an exact excerpt of at least eight normalized characters. The public evidence description and severity come from trusted static definitions, not model-generated prose.

| **Semantic code** | **Severity** | **Meaning** |
|:---|:---|:---|
| brand_domain_mismatch | High | Page brand identity does not match the inspected hostname. |
| credential_phishing_language | High | Deceptive or urgent language requests account credentials. |
| fake_security_alert | High | A deceptive security alert pressures the visitor. |
| financial_information_request | High | Financial information is requested in a suspicious context. |
| recovery_phrase_request | High | A wallet recovery phrase or equivalent secret is requested. |
| sensitive_authentication_request | Medium | Sensitive authentication information is requested. |
| misleading_download_prompt | Medium | Misleading language prompts a download or installation. |
| impersonation_language | Medium | Language indicates possible impersonation of an organization or service. |

> **Current runtime effect** Because SANDBOX_BASE_URL is not configured, the current live Agent cannot generate semantic page evidence. semantic_signals must therefore remain empty, and DeepSeek reasons only over URL structure and reputation evidence.

# 6. Deterministic Guardrails and Fallback

## Final Decision Guardrails

| **Condition** | **Enforced result** |
|:---|:---|
| Any approved reputation provider confirms malicious | Force high risk and a score of at least 85. |
| Sandbox is configured, required, and did not succeed | Force unknown with score 50 unless malicious reputation already proves high risk. |
| No evidence tool succeeded | Force unknown with score 50. |
| Critical evidence is degraded and no high evidence exists | Force unknown with score 50. |
| DeepSeek proposes high without high-severity evidence | Replace with unknown and score 50. |
| DeepSeek proposes low while high evidence exists | Raise to at least medium. |
| DeepSeek proposes low while medium evidence exists | Raise to medium with a score of at least 30. |
| Level and score band disagree | Align score to low 0-29, medium 30-69, high 70-100, or unknown 50. |
| Model recommendation is returned | Ignore it and use a deterministic safety template. |
| Model explanation is ungrounded or guardrails changed the decision | Replace it with a deterministic evidence-based summary. |

## Deterministic Failure Path

If DeepSeek is absent, times out, requests an unknown tool, supplies non-empty tool arguments, or returns invalid final JSON, the Agent executes registered tools in this fixed order:

1.  inspect_url_structure

2.  lookup_url_reputation (Google Safe Browsing, when configured)

3.  lookup_virustotal_url (when configured)

4.  inspect_page_in_sandbox (when configured)

5.  deterministic scoring and public-result validation

Provider timeouts and exceptions become bounded evidence such as `tool_timeout` or `tool_unavailable`. The public response remains schema-valid and does not expose provider details.

## Sandbox Completion Evidence

A successful sandbox inspection adds sandbox_inspection_completed as informational evidence. This proves only that the bounded live inspection completed; it does not claim that the page is safe. In fallback mode, a clean completed sandbox inspection can resolve a Safe Browsing no-match to low risk when no suspicious evidence is present.

# 7. Validation Methodology

## Test Categories

| **Category** | **Method** |
|:---|:---|
| Unit and contract | Python unittest discovery under agent/test and sandbox_worker/test with fake clients and controlled records. |
| Provider smoke tests | Live DeepSeek, Safe Browsing, and VirusTotal calls using ignored local credentials. |
| Development comparison | Deterministic Agent fallback with the same live Safe Browsing responses, compared without and with VirusTotal. |
| Evaluation and demo | Full DeepSeek Agent with URL rules, Safe Browsing, and VirusTotal; Sandbox disabled because it was not running. |
| Accuracy definition | Exact binary prediction match. medium and unknown have binary_prediction=null and count as incorrect for binary accuracy. |
| Latency | Per-call Agent time excludes the deliberate 16-second inter-sample VirusTotal rate-limit delay. |

## Verification Commands

```bash
python3 -m unittest discover -s agent/test -p "test_*.py" -v
python3 -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
PYTHONPYCACHEPREFIX=/tmp/qr-risk-agent-pycache python3 -m compileall -q agent sandbox_worker
git diff --check
```

## Unit and Structural Results

| **Check** | **Result** | **Notes** |
|:---|:---|:---|
| Agent test suite | 45/45 passed | Includes core requirements, provider parsing, VirusTotal policy, DeepSeek grounding, guardrails, and shared-Agent initialization. |
| Sandbox test suite | 7/7 passed | Covers private, metadata, multicast, scheme, port, and fixture-host network policy. |
| Python compilation | Passed | agent and sandbox_worker compiled without syntax errors. |
| git diff validation | Passed | No whitespace errors were detected. |
| Live sandbox health | Not running | Docker CLI unavailable; localhost:9000 health check failed; SANDBOX_BASE_URL absent. |

# 8. Development Split Results

The development comparison isolates the contribution of VirusTotal. Both configurations used deterministic Agent fallback scoring and the same live Safe Browsing outcomes. Safe Browsing alone returned no-match for nine samples and confirmed only QR_DEV_009 as malicious.

| **Metric**                 | **Without VirusTotal** | **With VirusTotal** |
|:---------------------------|:----------------------:|:-------------------:|
| Exact accuracy             |       1/10 (10%)       |    10/10 (100%)     |
| Benign correct             |          0/5           |         5/5         |
| Malicious correct          |          1/5           |         5/5         |
| Unknown or medium          |          9/10          |        0/10         |
| Average live Agent latency |     Not remeasured     |    3.95 seconds     |

| **Case** | **Expected** | **Without VT** | **With VT** | **VT evidence** | **Result** |
|:--:|:--:|:--:|:--:|:---|:--:|
| DEV_001 | Benign | Unknown / 50 | Low / 0 | known_benign | Pass |
| DEV_002 | Benign | Unknown / 50 | Low / 0 | known_benign | Pass |
| DEV_003 | Benign | Unknown / 50 | Low / 0 | known_benign | Pass |
| DEV_004 | Benign | Unknown / 50 | Low / 0 | known_benign | Pass |
| DEV_005 | Benign | Unknown / 50 | Low / 0 | known_benign | Pass |
| DEV_006 | Malicious | Unknown / 50 | High / 96 | confirmed_malicious | Pass |
| DEV_007 | Malicious | Unknown / 50 | High / 100 | confirmed_malicious | Pass |
| DEV_008 | Malicious | Unknown / 50 | High / 96 | confirmed_malicious | Pass |
| DEV_009 | Malicious | High / 88 | High / 100 | confirmed_malicious | Pass |
| DEV_010 | Malicious | Unknown / 50 | High / 96 | confirmed_malicious | Pass |

> **Interpretation** VirusTotal provided recent harmless consensus for all five benign development URLs and confirmed malicious evidence for all five malicious development URLs. This result demonstrates value on known URLs, not guaranteed performance on newly created threats.

# 9. Evaluation Split Results

| **Metric**            |    **Result**     |
|:----------------------|:-----------------:|
| Exact accuracy        |    9/10 (90%)     |
| Benign correct        |        4/5        |
| Malicious correct     | 5/5 (100% recall) |
| Unknown or medium     |       1/10        |
| VirusTotal invoked    |       10/10       |
| DeepSeek fallback     |       0/10        |
| Average Agent latency |   7.24 seconds    |

| **Case** | **Expected** | **Pred.** | **Level** | **Score** | **Evidence summary** | **Result** |
|:--:|:--:|:--:|:--:|:--:|:---|:--:|
| EVAL_001 | Benign | 0 | Low | 10 | no-match + known_benign | Pass |
| EVAL_002 | Benign | 0 | Low | 10 | no-match + known_benign | Pass |
| EVAL_003 | Benign | 0 | Low | 0 | no-match + known_benign | Pass |
| EVAL_004 | Benign | null | Unknown | 50 | no-match + stale VT report | Unknown |
| EVAL_005 | Benign | 0 | Low | 10 | no-match + known_benign | Pass |
| EVAL_006 | Malicious | 1 | High | 95 | structural + confirmed malicious | Pass |
| EVAL_007 | Malicious | 1 | High | 100 | confirmed malicious | Pass |
| EVAL_008 | Malicious | 1 | High | 85 | no-match + confirmed malicious | Pass |
| EVAL_009 | Malicious | 1 | High | 95 | HTTP + confirmed malicious | Pass |
| EVAL_010 | Malicious | 1 | High | 85 | no-match + confirmed malicious | Pass |

> **Evaluation exception** QR_EVAL_004 (greenkitchenstories.com) was labeled benign but returned unknown because Safe Browsing had no match and the existing VirusTotal report exceeded the configured 90-day age limit. The Agent correctly avoided converting stale evidence into a safe classification.

# 10. Demo Split Results

| **Metric**                 | **First pass** | **After targeted retry** |
|:---------------------------|:--------------:|:------------------------:|
| Exact accuracy             |   3/4 (75%)    |        4/4 (100%)        |
| Benign correct             |      1/2       |           2/2            |
| Malicious correct          |      2/2       |           2/2            |
| Unknown                    |       1        |            0             |
| Average first-pass latency | 10.24 seconds  |      Not recomputed      |

| **Case** | **Expected** | **Prediction** | **VirusTotal evidence** | **Result** |
|:--:|:--:|:--:|:---|:--:|
| DEMO_001 | Benign | Low / 10 | known_benign | Pass |
| DEMO_002 | Benign | Unknown / 50 | tool_unavailable | Unknown first pass |
| DEMO_003 | Malicious | High / 85 | confirmed_malicious | Pass |
| DEMO_004 | Malicious | High / 85 | confirmed_malicious | Pass |
| DEMO_002 retry | Benign | Low / 10 | known_benign | Pass |

> **Demo exception** QR_DEMO_002 (wikipedia.org) received tool_unavailable from VirusTotal on the first pass and was conservatively returned as unknown. A single retry completed in 8.55 seconds, produced known_benign, and returned low risk. The failure was transient, but first-pass reliability remains 75% for this four-URL split.

## Combined Malicious Detection

Across the 12 unique malicious URLs in the development, evaluation, and demo URL subsets, every malicious sample was correctly classified as high risk in the VirusTotal-enabled runs. This is 12 of 12 malicious recall for the tested data. The sample is small and contains public URLs that reputation services may already know.

# 11. Live-Service and Performance Findings

| **Service or path** | **Observed result** | **Operational meaning** |
|:---|:---|:---|
| DeepSeek direct smoke test | HTTP success with configured model | Credentials and model endpoint were usable. |
| Safe Browsing benign probe | No match for a known benign URL | No-match is correctly treated as unknown, not safe. |
| Safe Browsing malicious probe | SOCIAL_ENGINEERING match | Known phishing evidence was successfully decoded from the v5 protobuf response. |
| VirusTotal benign probe | 58 harmless, 0 malicious, 0 suspicious | Existing report lookup and API key were operational. |
| Local full-Agent diagnostic | 9.62 seconds | DeepSeek orchestration completed normally when the CSV was local. |
| Evaluation average | 7.24 seconds | Full Agent, excluding deliberate rate-limit waits. |
| Demo first-pass average | 10.24 seconds | Inflated by one 18.96-second transient VirusTotal failure. |
| Development fallback average | 3.95 seconds | No DeepSeek decision stage; Safe Browsing and VirusTotal were live. |

## Earlier Stall Diagnosis

The repository is a Git partial clone. `origin/main` listed `data/dataset.csv`, but its blob was initially absent locally. `git show` attempted to retrieve the promised blob from the remote GitLab and encountered DNS failure and long timeouts. The earlier evaluation scripts invoked `git show` inside the test process, so data access could block before Agent output appeared.

After the user supplied `/Users/myc/Downloads/dataset.csv`, the CSV was read immediately. A complete DeepSeek Agent request then finished in 9.62 seconds, and the 14-sample evaluation/demo run finished with zero DeepSeek fallbacks. The evidence therefore indicates that the earlier multi-minute stall was primarily the remote promised-blob retrieval path rather than persistent DeepSeek unavailability.

> **Testing practice** Use an explicitly local, versioned dataset artifact for reproducible evaluation. Do not place a network-dependent git show operation inside the timed Agent request path.

## Rate-Limit Handling During Evaluation

The live batch inserted a 16-second pause between samples to remain within conservative VirusTotal public-API request rates. The full 14-sample process took 322.5 seconds including this deliberate delay. Reported per-call Agent latencies exclude the delay.

# 12. Sandbox Design and Current Status

The sandbox is a separate FastAPI service that owns Playwright. It opens a fixed URL inside an isolated browser, collects bounded navigation and page evidence, and returns sanitized fields such as title, visible text excerpt, redirect chain, form count, password-field count, cross-domain form actions, external domains, and blocked-request count.

| **Safety control** | **Current design** |
|:---|:---|
| Process boundary | Playwright runs in sandbox_worker, not in the Agent process. |
| Container hardening | Non-root user, read-only filesystem, dropped Linux capabilities, resource limits, and no host mounts or Docker socket. |
| Navigation behavior | No link clicking, form submission, credential entry, or persistent browser profile. |
| Network policy | Application checks block private, loopback, link-local, reserved, metadata, and disallowed-port targets. |
| Output boundary | Raw HTML is not returned. URLs and text are sanitized and bounded. |
| Deployment requirement | Production still needs an infrastructure egress firewall or proxy to reduce DNS-rebinding risk. |

> **Runtime status** The sandbox is not currently operational on the development host: Docker is unavailable, localhost port 9000 has no health service, and SANDBOX_BASE_URL is not configured. The seven passing sandbox tests validate network-policy code only, not a live Playwright container smoke test.

## Expected Full Four-Tool Path

```text
Backend normalized URL
  -> URL structure inspection (forced)
  -> Google Safe Browsing (model-selected)
  -> VirusTotal existing report (model-selected)
  -> Isolated Playwright sandbox
     (required when configured unless malicious reputation already proves high risk)
  -> DeepSeek grounded semantic decision
  -> Deterministic guardrails
  -> Fixed eight-field response
```

# 13. Limitations

- The dataset contains only 24 Agent-eligible URLs and 12 unique malicious URLs. It is too small to estimate general production accuracy.

- VirusTotal performs well here because the public URLs already have reports. Newly created phishing URLs may have no report and may remain unknown without sandbox evidence.

- A VirusTotal no-report, stale report, low harmless consensus, timeout, or provider error cannot create a benign result.

- The current sandbox is not running, so DeepSeek cannot inspect page semantics or use clean live navigation as positive evidence.

- The current tool budget is 3. Enabling all four tools requires updating the local configuration to 4 or higher.

- Live provider behavior and external reports can change over time; results are a snapshot from 3 August 2026.

- Agent API calls are synchronous. The full-stack integration validates a two-call backend concurrency limit and three concurrent test requests, but it is not a production load or capacity test.

- The integration host did not have Node.js 20, so the already-integrated frontend contract was checked statically but Vitest and the Vite production build were not rerun during the Agent merge.

- Google Safe Browsing no-match is intentionally unknown. It is not evidence that a URL is safe.

# 14. Recommended Next Steps

1.  Install Docker Desktop for local development or deploy sandbox_worker to a separate container platform; configure SANDBOX_BASE_URL and matching shared secrets.

2.  Change the local AGENT_MAX_TOOL_CALLS value from 3 to 4 before enabling the full four-tool workflow.

3.  Run a controlled Playwright fixture smoke test inside the pinned container before testing public malicious URLs.

4.  Add bounded retry and backoff for transient VirusTotal failures, while preserving unknown for stale or insufficient evidence.

5.  Add provider caching that respects report age and API terms to improve latency and reduce quota usage.

6.  Repeat evaluation with Sandbox enabled to determine whether clean page inspection resolves QR_EVAL_004 without weakening conservative safety rules.

7.  Create a larger held-out set containing newly registered and previously unseen phishing URLs, not only URLs already covered by reputation services.

8.  Record per-tool latency, tool selection, provider status, and fallback activation in structured logs without storing secrets or sensitive query values.

9.  Extend concurrency and timeout testing beyond the validated three-request case before expanding beyond the Iteration 1 MVP.

# Appendix A. Evidence and Scoring Semantics

| **Evidence type** | **Interpretation** |
|:---|:---|
| confirmed_malicious | An approved reputation source identifies the URL as malicious. High-severity evidence. |
| known_benign | A provider has strong current positive reputation. Informational evidence, not a safety guarantee. |
| reputation_no_match | The reputation source has no known threat match. Unknown evidence only. |
| virustotal_report_stale | The existing report exceeds the configured maximum age and cannot support a benign decision. |
| virustotal_mixed_verdict | A limited malicious or suspicious engine result exists. Medium evidence. |
| sandbox_inspection_completed | The bounded browser inspection completed. Informational evidence only. |
| tool_timeout / tool_unavailable | An evidence source could not be used. The failure is bounded and can force unknown. |

# Appendix B. Source Files

- `agent/deepseek.py` - bounded function-calling orchestration and semantic evidence validation

- `agent/tools.py` - URL structure, Safe Browsing, VirusTotal, and Sandbox tool contracts

- `agent/providers.py` - live HTTP provider implementations

- `agent/service.py` - final guardrails, fallback scoring, and public response construction

- `agent/factory.py` - environment-driven provider registration

- `agent/test/test_agent.py` and `agent/test/test_enhanced_agent.py` - Agent validation suites

- `sandbox_worker/` - isolated Playwright worker and network-policy tests

- `backend/app/agent/service.py` - bounded synchronous Agent adapter and backend concurrency handoff

- `backend/tests/test_agent_adapter.py` and `backend/tests/test_concurrency.py` - real callable, API, timeout, and concurrency integration coverage

- `/Users/myc/Downloads/dataset.csv` - local validation dataset supplied for evaluation

# Appendix C. Conclusion

The current Agent is a credible Iteration 1 MVP: its public contract is stable, model behavior is bounded by deterministic evidence controls, external-provider failures are safe, and live evaluation shows excellent malicious detection on the supplied known-URL samples. VirusTotal solves the prior benign-unknown problem for most URLs with current reports. The most important remaining engineering task is to deploy and validate the isolated Playwright sandbox so the system can analyze previously unseen pages rather than depending primarily on reputation coverage.

# Appendix D. Full-Stack Integration Addendum

The Agent was merged with the completed frontend-backend integration on `feat/full-stack-integration`, using the latest `origin/main` as the base. The backend imports the stable public callable through `REAL_AGENT_CALLABLE=agent:analyze_url`. The backend environment file now owns the Agent provider configuration, so production keys remain in one ignored file or deployment secret store.

The combined dependency chain installs the Agent requirements through `backend/requirements.txt`. `httpx==0.24.1` is shared because it is compatible with the Agent's HTTP usage and with the pinned FastAPI 0.103.2 / Starlette test client. A clean temporary environment installed the complete dependency chain successfully.

The public callable lazily constructs one shared `URLRiskAgent` per backend process. A lock prevents simultaneous first requests from constructing duplicate provider clients. The backend continues to execute synchronous Agent calls in its bounded thread pool. Its `asyncio.BoundedSemaphore` is initialized during FastAPI startup so it belongs to the serving event loop rather than the application-construction thread.

| **Integration check** | **Result** | **Notes** |
|:---|:---:|:---|
| Agent suite | 45/45 passed | Includes concurrent shared-Agent initialization. |
| Sandbox policy suite | 7/7 passed | Network-policy unit coverage; no live Playwright container. |
| Backend suite | 34/34 passed | Includes real import, endpoint mapping, concurrency, timeout, QR, and schema tests. |
| Local HTTP smoke | Passed | Health reported real mode and `/api/analyze-url` returned the complete integrated response. |
| Python compilation | Passed | Agent, backend application/tests, and sandbox worker compiled successfully. |
| Frontend contract | Matched | TypeScript fields exactly match the backend success response. |
| Frontend Vitest/build | Not rerun | Node.js 20 was unavailable on the integration host. |

The backend suite was executed locally with Python 3.9 because the host did not provide the project's target Python 3.11. A separate Python 3.13 environment installed the dependencies but could not import pinned Pydantic 1.10 because Python 3.13 changed the `ForwardRef` API. Deployment and team verification should use the documented Python 3.11 baseline.
