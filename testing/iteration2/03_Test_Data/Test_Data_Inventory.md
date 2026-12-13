# Iteration 2 Test Data Inventory

## Dataset baseline

Source: `data/dataset_iteration2.csv`

| Measure | Current value |
| --- | ---: |
| Total rows | 101 |
| Development rows | 67 |
| Evaluation rows | 26 |
| Demo rows | 8 |
| Expected decode success | 92 |
| Expected decode failure | 9 |
| Split leakage by `base_case_id` | 0 detected |

## Payload coverage

The complete dataset contains all seven frozen payload types. The Evaluation split also contains all seven types, including positive `wechat_contact_card` cases. The Demo split contains eight cases: one per payload type plus an additional web scenario.

## Context coverage

| Split | Match | Mismatch | Neutral | Embedded posters |
| --- | ---: | ---: | ---: | ---: |
| Development | 14 | 39 | 14 | 12 |
| Evaluation | 12 | 8 | 6 | 7 |
| Demo | 2 | 6 | 0 | 8 |

The Evaluation embedded subset contains four expected mismatches and three expected matches. This meets the planned minimum structure for held-out context evaluation, but it does not constitute a Pass until OCR and the complete production path are executed.

## Evaluation controls

- Evaluation expected labels are frozen before final execution.
- Evaluation ground truth must never be included in an API request or Agent input.
- Development variants must not share a `base_case_id` with Evaluation or Demo.
- OCR evidence is captured from image pixels, not copied from `visual_context`.
- Generic vCard boundary fixtures must remain distinguishable from positive WeChat contact fixtures.
- Decode failures remain separate from decoded `unknown` payloads.

## Required recorded outcomes

For each executed dataset case, capture:

- Case ID and split.
- Image path and condition.
- Expected and actual decode status.
- Expected and actual payload type.
- OCR extraction status and observed OCR text.
- Expected and actual context assessment.
- Risk level, evidence codes and ToolRun statuses.
- HTTP status, duration, test status and evidence reference.
