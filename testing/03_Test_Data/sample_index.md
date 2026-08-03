# Test Data Index

## Current Dataset

The repository currently contains development data under `data/qr_images/development/`.

| Group | Current Status | Notes |
| --- | --- | --- |
| Development | Available | 20 cases: 5 benign, 5 malicious, 5 blurred QR, 5 no-QR. |
| Evaluation | Available | 20 cases are present in `data/dataset.csv` and `data/qr_images/evaluation/`. |
| Demo | Available with path defect | 6 cases are present in `data/qr_images/demo/`, but CSV paths currently point to the evaluation folder. |

## Recommended Smoke Samples

| Purpose | Case ID | File | Expected |
| --- | --- | --- | --- |
| Benign QR success | QR_DEV_001 | `data/qr_images/development/QR_DEV_001.png` | `https://data.worldbank.org/` |
| Malicious QR success | QR_DEV_006 | `data/qr_images/development/QR_DEV_006.png` | `http://mobildeniz2025firsatlari.duckdns.org/` |
| No-QR failure | QR_DEV_016 | `data/qr_images/development/QR_DEV_016.png` | `QR_NOT_FOUND` or decode failure |
| Blurred QR failure | QR_DEV_011 | `data/qr_images/development/QR_DEV_011.png` | `QR_NOT_FOUND` or decode failure |

## Resolved Data Issue

`DATA-001` was retested against `origin/main` commit `6048a16` after the dataset update. `data/dataset.csv` and both validation CSV files now use paths like `.\data\qr_images\development\QR_DEV_001.png`, and all 20 image paths resolve from the repository root.

## Remaining Data Gaps

- `DATA-004`: Demo rows use `.\data\qr_images\evaluation\QR_DEMO_*.png`, but actual demo files are under `data/qr_images/demo/`.
- `data/validation_results/qr_decode_results.csv` has no `actual` values filled yet.
- `data/validation_results/agent_classification_results.csv` has no `actual` values filled yet.
