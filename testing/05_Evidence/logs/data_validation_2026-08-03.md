# Data Validation Evidence

## Test Round

- Date: 2026-08-03
- Dataset file: `data/dataset.csv`
- Validation result files:
  - `data/validation_results/qr_decode_results.csv`
  - `data/validation_results/agent_classification_results.csv`
- Environment: Local repository data inspection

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
| Strict `image_path` values resolve from repository root | Fail: 20 missing |
| `dataset/` to `data/` fallback path resolves | Pass: 20/20 |
| `qr_decode_results.csv` actual values filled | 0/20 |
| `agent_classification_results.csv` actual values filled | 0/20 |

## Findings

- `DATA-001` remains open: `data/dataset.csv` uses paths like `.\dataset\qr_images\development\QR_DEV_001.png`, while repository files are under `data/qr_images/development/`.
- Evaluation and demo data are not available yet in the current repository state.
- Validation result CSV files have expected values but no actual test results recorded yet.

## QA Decision

Development data is usable for early backend and Agent testing when paths are corrected or mapped from `dataset/` to `data/`. Formal evaluation and demo testing remain blocked until evaluation/demo datasets and actual result records are completed.

