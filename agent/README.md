# QR Risk Analysis Agent

This package implements the Iteration 1 URL-risk Agent and the Iteration 2 multi-type Agent while preserving the existing backend contract.

## Responsibility boundary

The Agent accepts either one normalised HTTP or HTTPS URL through the Iteration 1 callable, or one Backend-classified QR payload plus factual image context through the Iteration 2 callable. It does not accept or decode QR images, perform OCR, classify the payload type, handle uploads, map HTTP errors, or wrap HTTP responses. Those remain Backend responsibilities.

The optional browser inspection runs in the separate `sandbox_worker` service. The Agent process must not launch an unrestricted local browser.

## Architecture and design choices

```text
Backend-classified payload + Backend OCR observation
  -> MultiTypeAgent (deterministic Python dispatch)
       |-- web_url
       |    -> URLRiskAgent
       |         -> URL structure tool (always available)
       |         -> Safe Browsing / VirusTotal / sandbox (when configured)
       |         -> DeepSeek orchestration (when configured)
       |         -> deterministic validation, score alignment, and fallback
       |    -> deterministic Web OCR/context fusion
       |
       `-- six non-Web payload families
            -> static Python inspector
            -> deterministic OCR/context comparison
            -> approved mismatch policy or unknown result
```

Dispatch is code, not an LLM decision: `MultiTypeAgent` switches on the Backend-provided `payload_type`. Context claim inference and claim-to-action matching are also bounded Python regular expressions and comparisons in `multitype.py`. DeepSeek is called only inside the Web URL path and never decides which QR payload type was decoded.

The split is intentional:

- deterministic parsing and routing make the frozen interface repeatable and testable;
- external providers supply evidence rather than becoming independent sources of the final response;
- DeepSeek can select from allow-listed Web tools and produce a grounded explanation, but deterministic guardrails can correct or reject its proposal;
- non-Web actions remain static because safely executing payments, contacts, app links, text instructions, or Wi-Fi configuration is outside this MVP.

## Package map

| File | Responsibility |
|---|---|
| `__init__.py` | Stable exports used by Backend and standalone callers |
| `factory.py` | Builds optional providers and policy from environment variables |
| `multitype.py` | Iteration 2 dispatch, static non-Web evidence, context comparison, and risk fusion |
| `service.py` | Iteration 1 URL workflow, tool execution, fallback scoring, and output guardrails |
| `deepseek.py` | Bounded function-calling loop, final JSON request, and semantic-evidence validation |
| `tools.py` | URL context, tool protocols, structure/reputation/sandbox tool adapters, and observations |
| `providers.py` | HTTP clients for Safe Browsing v5, VirusTotal URL reports, and sandbox worker |
| `models.py` | Legacy URL result and evidence validation |
| `models_v2.py` | Frozen multi-type input/result models and validation |
| `test/` | Agent unit, provider, orchestration, contract, and dataset regression tests |
| `docs/` | Agent design and Iteration 2 implementation reports |

## Iteration 1 public interface

```python
from agent import analyze_url

result = analyze_url("https://example.com/")
```

Every call returns exactly these fields:

```text
input_url
final_url
binary_prediction
risk_level
risk_score
summary
evidence
recommendation
```

`risk_level` is always `low`, `medium`, `high`, or `unknown`. `binary_prediction` is `0` for low risk, `1` for high risk, and `null` for medium or unknown results.

## Iteration 2 Agent interface

The additive Iteration 2 callable follows the frozen shared contract:

```python
from agent import analyze_payload

result = analyze_payload(
    payload={
        "raw_content": "WIFI:T:WPA;S:CampusGuest_Demo;P:fixture;;",
        "payload_type": "wifi",
        "platform": "generic",
        "scheme": "WIFI",
        "classification_confidence": "high",
        "details": {
            "ssid": "CampusGuest_Demo",
            "security": "WPA",
            "hidden": False,
            "password_present": True,
        },
    },
    image_context={
        "ocr_text": "Campus Guest Wi-Fi / Scan to connect",
        "extraction_status": "success",
        "source": "ocr",
    },
    analysis_id="analysis-123",
)
```

The accepted payload types are `web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, and `unknown`. The Agent trusts the Backend classification and does not reclassify the payload. It routes only `web_url` to URL evidence tools. Every non-Web payload is inspected statically and is never opened, launched, submitted, connected, or executed.

The result contains exactly `assessment` and `tool_runs`. `assessment` contains the risk result, explanation, recommendation, context assessment, and evidence. `tool_runs` records each tool's `success`, `timeout`, `failed`, `skipped`, or `unavailable` state without exposing provider errors or secrets.

Non-Web analysis remains static-only, but selected context mismatches on images with meaningful OCR text have a team-approved risk policy: a hidden payment action is `high/85`, apparent official support leading to a personal WeChat contact is `high/80`, and sensitive app or Wi-Fi mismatches are `medium/60`. A dataset scenario description is never treated as image evidence. QR-only variants, plain text, unknown payloads, generic app mismatches, matching contexts, and unassessed contexts remain `unknown` with a null score. Non-Web binary prediction remains null because binary classification is reserved for Web URLs.

For Web types, the existing URL Agent decision is followed by deterministic OCR/URL evidence fusion. A verified Monash brand/domain mismatch combined with an account-verification or login signal is high risk with a score floor of 85. Another justified Web context mismatch has a medium-risk score floor of 55 unless the URL result is already high. A context match or unavailable context leaves the URL Agent decision unchanged. These are behavioural guardrails only and do not change the shared response interface.

See [Iteration2_Agent_Implementation.md](docs/Iteration2_Agent_Implementation.md) for the complete contract mapping and interface change record.

## Enhanced workflow

The environment-driven live path is:

```text
FastAPI backend
  -> URLRiskAgent
     -> DeepSeek function-calling orchestrator
        -> inspect_url_structure
        -> lookup_url_reputation (optional Google Safe Browsing v5)
        -> lookup_virustotal_url (optional existing VirusTotal report)
        -> inspect_page_in_sandbox (optional isolated Playwright worker)
     -> grounded semantic evidence and deterministic safety validation
     -> fixed eight-field result
```

Tool arguments are intentionally empty. Every tool is bound to the one validated URL, so the model cannot substitute another target. Structural inspection is forced first. When a sandbox provider is configured and required, incomplete sandbox evidence becomes `unknown` unless malicious reputation evidence already proves high risk.

DeepSeek receives bounded facts, never raw HTML or deterministic fallback scoring weights. Page content and tool output are always treated as untrusted data. DeepSeek may classify a small allow-list of semantic page signals, such as a brand/domain mismatch or a recovery-phrase request, only when it supplies an exact excerpt found in the completed sandbox title or visible-text snapshot. The Agent validates that excerpt and creates the public evidence from static descriptions and severities; arbitrary model evidence is rejected.

When the proposed decision survives the deterministic safety guardrails and cites real tool or validated semantic evidence, the public `summary` contains DeepSeek's human-readable explanation of the rating and score. If the explanation is ungrounded, the decision is corrected by a guardrail, or DeepSeek is unavailable, the Agent returns a deterministic evidence-based summary instead. Recommendations always use deterministic safety templates, so webpage prompt injection cannot turn the backend response into an unsafe instruction.

A completed sandbox inspection adds an informational `sandbox_inspection_completed` evidence item. This records that the live check actually ran; it does not claim that a page is safe. In the deterministic fallback path, a clean completed inspection can resolve a Safe Browsing no-match to low risk when no suspicious evidence is present.

The sandbox must receive the exact navigable URL, including its query, when a page actually depends on query parameters. Embedded credentials are removed before that internal call, and redirect/final URLs are stripped of credentials, queries, and fragments before model or backend exposure.

If no credentials or live providers are configured, the deterministic URL-structure path remains available. External provider failures, timeouts, invalid model output, and Agent initialisation failures return controlled results rather than exposing exceptions or provider details.

## Evidence ownership

Evidence is produced by the component that made the observation; it is not all generated by DeepSeek:

| Evidence source | How it is produced |
|---|---|
| `url_structure` and related URL codes | Deterministic Python URL feature checks |
| `google-safe-browsing-v5` | Normalised Safe Browsing v5 response |
| `virustotal-url-v3` | Normalised existing VirusTotal URL report |
| `sandbox_page` | Structured observation returned by the isolated Playwright worker |
| `image_context` | Deterministic comparison of Backend OCR text and decoded action |
| `qr_payload` | Static non-Web payload inspection |
| validated semantic codes | Proposed by DeepSeek only when an exact excerpt exists in successful bounded sandbox text, then validated by code |

Google Safe Browsing no-match is deliberately `unknown`, not benign. VirusTotal can support benign evidence only when the report satisfies the configured harmless count, age, and malicious thresholds. The Agent never uploads a missing URL to VirusTotal or requests a rescan.

## Risk and context policy

The URL scorer aligns scores to `low` below 30, `medium` from 30 to 69, and `high` from 70 to 100; `unknown` uses 50. Confirmed malicious reputation has a high-risk floor of 85. When a configured sandbox is required but does not complete, the base Web decision becomes unknown unless stronger confirmed malicious evidence already determines high risk.

Web context fusion then applies the deterministic rules documented above. For non-Web payloads, static caution evidence alone does not manufacture a calibrated score. Only these approved mismatches currently change the result:

| Mismatch | Result |
|---|---|
| Informational image hides a payment action | `high`, 85 |
| Apparent official support opens a personal WeChat contact | `high`, 80 |
| Image conflicts with a sensitive app-action hint | `medium`, 60 |
| Advertised Wi-Fi identity or purpose conflicts with decoded configuration | `medium`, 60 |

Payment/contact/app/Wi-Fi matches, QR-only images, generic app mismatches, plain text, and unknown payloads remain `unknown` with a null score unless another explicitly implemented rule applies. Non-Web `binary_prediction` remains null. These constants and fusion rules are implemented in `multitype.py`; dataset labels are test expectations, not runtime inputs.

## Configuration

For the integrated backend, install the combined development dependencies and copy the backend environment template:

```bash
python3.11 -m pip install -r backend/requirements-dev.txt
cp backend/.env.example backend/.env
```

The backend loads `backend/.env` for both API and Agent settings. Keep provider keys in that ignored file or deployment secrets. The separate `agent/.env.example` remains a reference for standalone Agent development; standalone callers must explicitly export or load those variables.

The full live path uses:

```env
DEEPSEEK_API_KEY=...
DEEPSEEK_MODEL=...
SANDBOX_BASE_URL=http://sandbox-worker:9000
SANDBOX_SHARED_SECRET=...
AGENT_REQUIRE_SANDBOX=true
```

Google Safe Browsing is optional:

```env
GOOGLE_SAFE_BROWSING_API_KEY=...
```

A no-match reputation response is `unknown`, never proof that a URL is benign. The v5 provider decodes Google's bounded protobuf HTTP response before normalising it into Agent evidence. Model names are configurable because provider availability may change.

VirusTotal is also optional and can add positive or negative multi-engine reputation:

```env
VIRUSTOTAL_API_KEY=...
VIRUSTOTAL_MIN_HARMLESS=10
VIRUSTOTAL_MALICIOUS_THRESHOLD=2
VIRUSTOTAL_MAX_AGE_DAYS=90
```

The VirusTotal integration reads only an existing URL report. It does not submit a missing URL, request a rescan, or treat a stale or weak-consensus report as benign. Keep `AGENT_MAX_TOOL_CALLS=4` when all four tools are configured.

For explicit dependency injection:

```python
from agent import (
    DeepSeekOrchestrator,
    GoogleSafeBrowsingProvider,
    SandboxHTTPProvider,
    URLRiskAgent,
    VirusTotalURLProvider,
)

agent = URLRiskAgent(
    reputation_provider=GoogleSafeBrowsingProvider("..."),
    virustotal_provider=VirusTotalURLProvider("..."),
    sandbox_provider=SandboxHTTPProvider(
        "http://sandbox-worker:9000",
        shared_secret="...",
    ),
    orchestrator=DeepSeekOrchestrator("...", model="..."),
    max_tool_calls=4,
    require_sandbox=True,
)
```

## Sandbox safety boundary

Follow the repository-level [Sandbox Setup, GitHub Publishing, and Server Deployment](../docs/Sandbox_Setup_and_Server_Deployment.md) guide. It includes the matching official Playwright seccomp profile, the validated Apple Silicon Docker Desktop command, authenticated `/inspect` smoke testing, Backend connection, and the hardened Linux-server command.

Use the same random `SANDBOX_SHARED_SECRET` in `backend/.env` and `sandbox_worker/.env`. The Compose service receives only worker settings; DeepSeek and reputation-provider keys are not passed into the browser container.

The worker runs as a non-root user, has a read-only filesystem, drops Linux capabilities, uses resource limits, and has no host mounts or Docker socket. These controls are necessary but not sufficient. Public deployment also requires an infrastructure egress firewall or proxy that blocks loopback, private, link-local, reserved, and cloud metadata networks. Application DNS/IP checks cannot fully eliminate DNS rebinding.

Do not inspect known malicious public URLs from a developer laptop. Start with controlled fixture pages. The worker never clicks links, submits forms, enters credentials, persists a browser profile, or returns raw HTML.

## Tests

From the repository root:

```bash
PYTHONPATH=.:backend python3 -m pytest -q \
  agent/test backend/tests sandbox_worker/test
python3 -m compileall -q agent backend/app backend/tests sandbox_worker
```

The Iteration 2 contract and dataset checks are included under `agent/test/test_multitype_agent.py`. The unit tests use fake model responses and fake HTTP clients; they do not require API keys, public network access, or a browser. Expected dataset labels are used only for assertions and are never passed to the runtime Agent. A controlled Playwright fixture smoke test should be run inside the pinned container before enabling live browsing.

## Limitations

- Local URL features are indicators, not proof of safety or maliciousness.
- Only the approved non-Web mismatch categories are calibrated; other non-Web cases remain `unknown` rather than receiving an invented score.
- A BrowserContext is not a substitute for container and network isolation.
- Live DeepSeek, Google Safe Browsing, VirusTotal, and browser calls require deployment credentials and infrastructure that are intentionally absent from source control.
- `unknown` means insufficient evidence and must never be presented as safe.
