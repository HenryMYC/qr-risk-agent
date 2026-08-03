# URL Risk Analysis Agent

This package implements the enhanced Iteration 1 Agent while preserving the existing backend contract.

## Responsibility boundary

The Agent accepts one normalised HTTP or HTTPS URL and returns a structured risk result. It does not accept or decode QR images. QR image validation, QR decoding, URL normalisation, upload handling, HTTP error mapping, and response wrapping remain backend responsibilities.

The optional browser inspection runs in the separate `sandbox_worker` service. The Agent process must not launch an unrestricted local browser.

## Public interface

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

Copy the worker-only environment file and start the isolated service:

```bash
cp sandbox_worker/.env.example sandbox_worker/.env
docker compose build sandbox-worker
docker compose up sandbox-worker
```

Use the same random `SANDBOX_SHARED_SECRET` in `backend/.env` and `sandbox_worker/.env`. The Compose service receives only worker settings; DeepSeek and reputation-provider keys are not passed into the browser container.

The worker runs as a non-root user, has a read-only filesystem, drops Linux capabilities, uses resource limits, and has no host mounts or Docker socket. These controls are necessary but not sufficient. Public deployment also requires an infrastructure egress firewall or proxy that blocks loopback, private, link-local, reserved, and cloud metadata networks. Application DNS/IP checks cannot fully eliminate DNS rebinding.

Do not inspect known malicious public URLs from a developer laptop. Start with controlled fixture pages. The worker never clicks links, submits forms, enters credentials, persists a browser profile, or returns raw HTML.

## Tests

From the repository root:

```bash
python3 -m unittest discover -s agent/test -p "test_*.py" -v
python3 -m unittest discover -s sandbox_worker/test -p "test_*.py" -v
PYTHONPATH=.:backend python3 -m pytest backend -q
python3 -m compileall -q agent backend/app backend/tests sandbox_worker
```

The unit tests use fake model responses and fake HTTP clients; they do not require API keys, public network access, or a browser. A controlled Playwright fixture smoke test should be run inside the pinned container before enabling live browsing.

## Limitations

- Local URL features are indicators, not proof of safety or maliciousness.
- A BrowserContext is not a substitute for container and network isolation.
- Live DeepSeek, Google Safe Browsing, VirusTotal, and browser calls require deployment credentials and infrastructure that are intentionally absent from source control.
- `unknown` means insufficient evidence and must never be presented as safe.
