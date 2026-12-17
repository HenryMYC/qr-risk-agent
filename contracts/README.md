# QR API contract

The public upload interface is `POST /api/analyze-qr` with one multipart field named `file`. The existing URL endpoint and internal Agent call remain separate. This directory records the post-course contract refactor.

## A change starts with a concrete example

The backend owns [models_v2.py](../backend/app/contracts/models_v2.py). [qr.openapi.json](qr.openapi.json) describes only the upload route. FastAPI still serves the full schema at `/openapi.json`. The QR response uses `payload_type` to select one of seven typed objects. Each object rejects unrecognised fields, including fields inside `details`.

| Discriminator | Allowed detail keys | Example |
|---|---|---|
| `web_url` | `normalized_url`, `final_url` | `payloads.webUrl` |
| `payment` | `action`, `payment_kind` | `payloads.payment` |
| `wechat_contact_card` | `action` | `payloads.wechatContactCard` |
| `app_deep_link` | `host`, `path`, `action_hint` | `payloads.appDeepLink` |
| `plain_text` | `text_length` | `payloads.plainText` |
| `wifi` | `ssid`, `security`, `hidden`, `password_present` | `payloads.wifi` |
| `unknown` | `length`, `structure_hint` | `payloads.unknown` |

The shared [examples](examples.json) contain seven base responses, three context variants and five errors. Python parses and round-trips them through the real response models. Frontend tests consume the same JSON through the [mock adapter](../frontend/src/mocks/analysisV2Responses.ts). The UI keeps its own camelCase view models. Static typing is checked during the TypeScript build. The browser does not run a full schema validator.

## Worked example

An uploaded poster advertises enrolment information but contains a payment QR. The team can agree on these outcomes before OCR or the complete dataset is available.

| Fixture | Evidence | Public response |
|---|---|---|
| `payloads.payment` | No readable claim | `not_assessed`, `unknown`, score `null` |
| `context.monashPaymentMismatch` | A promise of information conflicts with payment | `mismatch`, `high`, score 85 |
| `context.paymentUnavailable` | OCR engine unavailable | `not_assessed`, `unknown`, score `null` |
| `payloads.unknown` | Decoded but unrecognised | HTTP 200 with type `unknown` |
| `errors.qrNotFound` | QR cannot be decoded | HTTP 422 with `QR_NOT_FOUND` |

A required nullable key such as `payment_kind` must be present even if its value is `null`. The backend rejects non-Web binary predictions at the Agent boundary. The score is a policy value. It does not represent the probability of fraud. Public projections must still redact sensitive values before validation. A type checker cannot detect confidential text inside an allowed string field.

## Local workflow

From the repository root with the Python environment active and frontend dependencies installed, run these checks to catch stale generated files.

```sh
python tools/export_contract.py --check
npm --prefix frontend run contract:check
PYTHONPATH=.:backend python -m pytest -q backend/tests
npm --prefix frontend test
npm --prefix frontend run build
```

For an intentional change, edit the Pydantic model, update public projection and redacted examples, then regenerate both artifacts. Review the diff with the frontend consumer, update its adapter and repeat the checks above.

```sh
python tools/export_contract.py
npm --prefix frontend run contract:generate
```

A new required field, a changed discriminator or a changed nullability rule needs a compatibility decision. Do not hand-edit [generated types](../frontend/src/types/qr.generated.ts) or copy private parser data into examples. The [contract tests](../backend/tests/test_shared_contract.py) compare the exported route and every referenced schema against FastAPI. All commands run locally on demand.
