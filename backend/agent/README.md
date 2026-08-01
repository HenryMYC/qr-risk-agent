# URL Risk Analysis Agent

This package implements the Iteration 1 Agent MVP.

## Responsibility boundary

The Agent accepts one normalised HTTP or HTTPS URL and returns a structured risk result. It does not:

- Accept or decode QR images.
- Handle file uploads, FastAPI routes, HTTP status codes, or CORS.
- Open destinations in a browser or directly control the network.
- Store credentials or require an API key.

QR image validation, QR decoding, URL normalisation, HTTP error mapping, and response wrapping remain backend responsibilities.

## Public interface

```python
from backend.agent import analyze_url

result = analyze_url("https://example.com")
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

## Bounded MVP workflow

1. Verify that the Agent received a normalised HTTP or HTTPS URL.
2. Inspect deterministic URL structure without opening the destination.
3. Stop when structural evidence is already strong.
4. Otherwise call one optional, injected reputation provider when configured.
5. Fuse sanitised evidence and return a fixed-schema decision.

The maximum default tool budget is two calls. Query-string values remain untrusted data and are never interpreted as Agent instructions.

## Risk mapping

| Score or condition | Risk level | Binary prediction |
| --- | --- | --- |
| 0-29 | `low` | `0` |
| 30-69 | `medium` | `null` |
| 70-100 | `high` | `1` |
| Invalid input or insufficient/degraded evidence | `unknown` with score `50` | `null` |

The score starts at 8 and increases only for observable URL characteristics or a provider verdict. A malicious reputation match produces a high result. An empty, failed, or timed-out configured reputation lookup produces `unknown` unless structural evidence is already strong enough to conclude high risk.

## Optional reputation integration

The Agent does not automatically disclose URLs to a public service. The backend may inject a team-approved local or remote provider. Before a provider receives a URL, the Agent removes embedded credentials, query parameters, and fragments:

```python
from backend.agent import ReputationRecord, ReputationVerdict, URLRiskAgent


class ApprovedProvider:
    def lookup(self, url: str):
        return ReputationRecord(
            verdict=ReputationVerdict.UNKNOWN,
            source="approved-provider",
        )


agent = URLRiskAgent(reputation_provider=ApprovedProvider())
result = agent.analyze_url("https://example.com")
```

Providers must return sanitised `ReputationRecord` values, `None` for no result, or raise a normal exception/`TimeoutError`. Provider errors are not exposed to users and cannot crash the Agent.

## Run tests

From the repository root:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```

The suite covers AG-T01 through AG-T08, output-schema validation, deterministic repeatability, failure injection, and prompt-injection resistance.

## Iteration 1 limitations

- `final_url` equals `input_url` because redirect resolution is not enabled in this MVP.
- Local URL features are indicators, not proof that a destination is safe or malicious.
- No live reputation, sandbox, page-content, or LLM service is enabled by default.
- `unknown` must be treated as insufficient evidence, never as a safe verdict.
