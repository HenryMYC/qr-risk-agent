# Data Validation Evidence After Dataset Path Fix

## Test Round

- Date: 2026-08-03
- Tested branch: `origin/main`
- Tested commit: `6048a16`
- Related data branch commit: `e32f1c2`
- Environment: Temporary worktree `/private/tmp/qr-risk-agent-main-data-test`

## Checks Performed

| Check | Result |
| --- | --- |
| Dataset row count | 20 rows |
| `case_id` uniqueness | Pass |
| Split distribution | 20 development, 0 evaluation, 0 demo |
| Category distribution | 5 legitimate, 5 phishing, 5 blured_qr, 5 no_qr |
| Label distribution | 5 benign, 5 malicious, 10 N/A |
| `binary_label` and `label_name` consistency | Pass |
| Decode failure rows have empty `expected_url` and `binary_label` | Pass |
| Strict `data/dataset.csv` image paths resolve from repository root | Pass: 0 missing |
| Strict `qr_decode_results.csv` image paths resolve from repository root | Pass: 0 missing |
| Strict `agent_classification_results.csv` image paths resolve from repository root | Pass: 0 missing |
| `qr_decode_results.csv` actual values filled | 0/20 |
| `agent_classification_results.csv` actual values filled | 0/20 |

## QA Decision

`DATA-001` can be closed because the image path issue has been fixed and retested on `origin/main`.

Data testing is not complete for release because evaluation/demo datasets are still missing and the validation result `actual` columns are not filled yet.

