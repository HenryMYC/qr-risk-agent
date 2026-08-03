# Data Validation Evidence After Evaluation/Demo Dataset Merge

## Test Round

- Date: 2026-08-03
- Tested branch: `origin/main`
- Tested commit: `3067de1`
- Related data branch: `origin/feature/dataset`
- Environment: Git object inspection against latest remote main

## Checks Performed

| Check | Result |
| --- | --- |
| Dataset row count | 46 rows |
| Split distribution | 20 development, 20 evaluation, 6 demo |
| Category distribution | 12 legitimate, 12 phishing, 11 blured_qr, 11 no_qr |
| Label distribution | 12 benign, 12 malicious, 22 N/A |
| `case_id` uniqueness | Pass |
| Required columns present | Pass |
| `binary_label` and `label_name` consistency | Pass |
| Decode success rows have `expected_url` | Pass |
| Decode failure rows have empty `expected_url` and `binary_label` | Pass |
| Invalid split values | Pass: none |
| `data/dataset.csv` image paths resolve from repository root | Fail: 6 missing |
| `qr_decode_results.csv` image paths resolve from repository root | Fail: 6 missing |
| `agent_classification_results.csv` image paths resolve from repository root | Fail: 6 missing |
| `qr_decode_results.csv` actual values filled | 0/46 |
| `agent_classification_results.csv` actual values filled | 0/46 |

## Finding

`DATA-004` is open. The six demo rows use image paths like:

```text
.\data\qr_images\evaluation\QR_DEMO_001.png
```

but the actual files are stored under:

```text
data/qr_images/demo/QR_DEMO_001.png
```

Affected cases:

- `QR_DEMO_001`
- `QR_DEMO_002`
- `QR_DEMO_003`
- `QR_DEMO_004`
- `QR_DEMO_005`
- `QR_DEMO_006`

## QA Decision

Evaluation data is available for further testing. Demo data exists, but demo path references must be fixed before demo and release gate testing can be marked ready.

