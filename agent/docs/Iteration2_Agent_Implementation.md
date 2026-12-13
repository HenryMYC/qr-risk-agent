# Iteration 2 Agent Implementation and Interface Record

## Scope

This implementation follows the Iteration 2 parallel-development guide and Shared Interface/API Contract v1.0. It covers only the Agent module. Backend image upload, QR decoding, payload classification, OCR extraction, caching, HTTP status mapping, and response wrapping remain outside the Agent.

The Agent consumes facts produced by the Backend. It never receives dataset answer fields such as `expected_payload_type`, `expected_context_match`, `expected_risk_level`, or `binary_label` at runtime.

## Implemented boundary

```python
analyze_payload(
    payload: QRPayloadInternal,
    image_context: ImageContext,
    analysis_id: str,
) -> AgentResultV2
```

`QRPayloadInternal` contains exactly:

```text
raw_content
payload_type
platform
scheme
classification_confidence
details
```

`ImageContext` contains exactly:

```text
ocr_text
extraction_status  # success | empty | unavailable
source             # ocr | mock | none
```

Unknown or extra input fields are rejected. This prevents test labels or unreviewed fields from silently changing Agent behaviour.

`AgentResultV2` contains exactly:

```text
assessment
  risk_level           # low | medium | high | unknown
  risk_score           # integer 0..100 | null
  binary_prediction    # 0 | 1 | null
  summary
  recommendation
  context_assessment
    status             # match | mismatch | not_assessed
    image_claim        # string | null
    decoded_action
    reason             # string | null
  evidence[]
tool_runs[]
  tool_name
  status               # success | timeout | failed | skipped | unavailable
  duration_ms
  evidence_count
  error_code           # string | null
```

The implementation validates exact field names, enum values, nullability, score ranges, evidence shapes, and tool-run error semantics before returning a result.

## Routing and safety behaviour

| Backend-classified type | Agent route | External action |
|---|---|---|
| `web_url` | Existing URL analysis pipeline | A configured isolated sandbox may navigate to the URL |
| `payment` | Static payment-payload inspection | Never executes or submits payment |
| `wechat_contact_card` | Static contact-action inspection | Never opens WeChat or adds a contact |
| `app_deep_link` | Static scheme/action-hint inspection | Never launches an application |
| `plain_text` | Static text inspection | Never follows instructions in the text |
| `wifi` | Static network-configuration inspection | Never connects to a network |
| `unknown` | Static opaque-payload handling | Never opens or executes the payload |

Only `web_url` may use URL structure, Google Safe Browsing, VirusTotal, DeepSeek orchestration, or isolated browser evidence. URL tools are reported as `skipped` for all non-Web payloads. Provider absence, timeout, and failure are represented explicitly in `tool_runs` and produce controlled results.

Non-Web payloads remain static-only: the Agent never executes a payment, opens a contact or app action, or connects to Wi-Fi. A final team-lead policy calibrates selected context mismatches as follows:

| Condition | Risk level | Score | Binary prediction |
|---|---:|---:|---:|
| Payment action hidden behind a non-payment image claim | `high` | 85 | `null` |
| Apparent official support leading to a personal WeChat contact | `high` | 80 | `null` |
| Sensitive app action hidden behind a different image claim | `medium` | 60 | `null` |
| Wi-Fi identity or purpose mismatch | `medium` | 60 | `null` |
| Plain text, unknown payload, generic app mismatch, matching context, or unassessed context | `unknown` | `null` | `null` |

The non-Web binary prediction remains null because the dataset's binary label is reserved for URL malicious/benign classification. Risk scoring does not cause any external action to be executed.

Context scoring is applied only when OCR extracts meaningful text that is physically present in the uploaded image. A scenario description stored in dataset metadata is not runtime evidence. Clean, rotated, perspective, low-resolution, blurred, and decode-failure QR-only images use `visual_context=Neutral background` and `expected_context_match=neutral`; only embedded posters can currently carry a `match` or `mismatch` label.

### Resolved specification/data conflict

The shared contract's illustrative payment/context response uses `high/85`, while the original ready dataset labelled every non-Web case as `unknown`. On 2026-08-21, the team lead approved the calibrated policy above. The affected `expected_risk_level` values in `data/dataset_iteration2.csv` were updated before the Agent implementation, making the dataset and runtime policy consistent.

This decision changes assessment behaviour only. It does not alter any `AgentResultV2` field, enum, type, score range, or nullability rule.

## Context-payload consistency

The Agent compares a bounded, normalized OCR claim with the decoded action. The result is:

- `match` when the image claim is consistent with the decoded action;
- `mismatch` when the image claims one action but the QR performs another;
- `not_assessed` when OCR is empty/unavailable or the claim is too ambiguous.

A mismatch adds the frozen evidence code `context_payload_mismatch`. For example, a poster claiming to provide Monash enrolment information while decoding to a payment action is a mismatch. A poster advertising event registration and decoding to the matching Web destination is not treated as a mismatch.

The comparison uses only `QRPayloadInternal` and `ImageContext`. Dataset expected labels are not accepted by the input model and are used only by tests.

### Web evidence-fusion policy

For Web payloads, context evidence is fused with the existing URL Agent decision after URL structure, reputation, sandbox, and optional DeepSeek processing. This deterministic final guardrail prevents an `unknown` provider result from hiding a strong mismatch already established by Backend OCR and the decoded hostname.

The policy is:

- a confirmed malicious URL decision remains `high` with a score of at least 85;
- a Monash brand/domain mismatch together with an account-verification, login, password, or credential signal is `high`, score 85 or greater, and binary prediction `1`;
- another justified Web context mismatch is at least `medium`, score 55 or greater, with a null binary prediction unless the existing URL result was already `high`;
- a Web context match or `not_assessed` result leaves the existing URL Agent decision unchanged;
- selected non-Web mismatch routes use the separately documented calibrated policy.

The specific Web evidence codes are `context_payload_mismatch`, `brand_domain_mismatch`, and `credential_request`. A generic Web mismatch has medium severity; the two phishing-specific signals have high severity. The public explanation is regenerated when this guardrail changes the rating, so it cannot continue to describe the result as `unknown/50` after a deterministic high- or medium-risk override.

## Compatibility and interface change record

| Surface | Change | Compatibility |
|---|---|---|
| `agent.analyze_url(url)` | No field, type, enum, or nullability change | Existing Iteration 1 eight-field callers remain compatible |
| Backend HTTP endpoints | No change in this Agent branch | Backend integration can adapt to the new callable without changing the shared HTTP contract |
| `agent.analyze_payload(payload, image_context, analysis_id)` | Added as required by the Iteration 2 shared contract | Additive Agent-internal boundary |
| `AgentResultV2` models and validator | Added | Additive contract enforcement |
| Internal `ToolObservation.duration_ms` | Added with a default value | Additive internal trace metadata; existing positional construction remains valid |
| Web OCR/URL evidence fusion | Added deterministic assessment guardrails | Behaviour-only risk-policy refinement; no field, enum, type, or nullability change |
| Selected non-Web context scoring | Added team-lead-approved `high/85`, `high/80`, and `medium/60` outcomes | Behaviour-only risk-policy refinement; HTTP and Agent schemas remain unchanged |

No interface field was renamed, removed, or added. No Backend HTTP endpoint or response schema was modified. Risk-assessment semantics were refined as recorded in this document.

### Full-stack integration record

The `feat/i2-frontend-backend-integration` integration branch keeps
`REAL_AGENT_CALLABLE=agent:analyze_url` for Iteration 1 compatibility. Its real
Backend adapter discovers the companion `agent.analyze_payload` callable from
the same module and converts Backend-owned classifier and OCR objects into the
exact frozen Agent input shape. This is internal adapter wiring only: the
shared HTTP endpoints, response fields, enums, and nullability rules are
unchanged.

## Dataset validation

The checked-in `data/dataset_iteration2.csv` currently contains 101 rows:

- 67 development rows;
- 26 evaluation rows;
- 8 demo rows;
- 92 decode-success rows that are eligible for Agent analysis;
- 9 decode-failure or not-run rows that remain Backend concerns.

The Agent dataset test covers every decode-success row and all seven payload types. It constructs only contract-approved runtime facts from each row and checks expected context status separately. It does not inject expected labels into Agent inputs.

The same test verifies the updated non-Web labels and exact score policy for embedded posters: 4 payment mismatch rows are `high/85`, 4 official-support/contact mismatch rows are `high/80`, 1 sensitive-app mismatch row is `medium/60`, and 4 Wi-Fi mismatch rows are `medium/60`. QR-only variants of those payloads remain `unknown/null/null`, and every non-Web binary prediction remains null. The 19 Web rows continue to use the existing URL Agent followed by the bounded OCR/URL evidence-fusion guardrail. Public-malicious rows still require configured reputation and sandbox evidence; they are not converted into hard-coded dataset rules.

A real-image audit runs Backend decoding and Tesseract OCR over all 92 Agent-eligible images. The corrected dataset now matches the runtime context result for every row: all 65 non-embedded decode-success images are `not_assessed`, while the 27 embedded posters produce 22 mismatches and 5 matches.

The dataset file is the source of truth for these counts. `data/README.md` records the updated risk-label policy and current 101-row composition.

## Verification coverage

Automated coverage includes:

- all seven payload routes and exact V2 schema validation;
- preservation of the Iteration 1 eight-field URL result;
- rejection of extra payload fields;
- match, mismatch, neutral, empty OCR, and unavailable OCR paths;
- deterministic high-risk Web brand/domain plus credential-lure fusion;
- deterministic medium-risk floor for other justified Web context mismatches;
- payment mismatch at `high/85`;
- official-support-to-personal-contact mismatch at `high/80`;
- sensitive app and Wi-Fi mismatches at `medium/60`;
- generic app, plain-text, and unknown mismatches remaining unscored;
- a dataset invariant that forbids semantic context labels on non-embedded QR-only images;
- the embedded final-exam wording recognised as a real plain-text context match;
- matching event Web and Wi-Fi cases without false mismatch;
- controlled sandbox timeout reporting;
- repeated and concurrent calls without cross-request state leakage;
- every Agent-eligible row in the ready Iteration 2 dataset.

Run the full local regression suite from the repository root:

```bash
PYTHONPATH=.:backend python3 -m pytest -q agent/test backend/tests sandbox_worker/test
```
