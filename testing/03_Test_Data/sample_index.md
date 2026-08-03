# Test Data Index

## Current Dataset

The repository currently contains development data under `data/qr_images/development/`.

| Group | Current Status | Notes |
| --- | --- | --- |
| Development | Available | 20 cases: 5 benign, 5 malicious, 5 blurred QR, 5 no-QR. |
| Evaluation | Missing | Required for frozen evaluation before release. |
| Demo | Missing | Required for classroom demo and final run sheet. |

## Recommended Smoke Samples

| Purpose | Case ID | File | Expected |
| --- | --- | --- | --- |
| Benign QR success | QR_DEV_001 | `data/qr_images/development/QR_DEV_001.png` | `https://data.worldbank.org/` |
| Malicious QR success | QR_DEV_006 | `data/qr_images/development/QR_DEV_006.png` | `http://mobildeniz2025firsatlari.duckdns.org/` |
| No-QR failure | QR_DEV_016 | `data/qr_images/development/QR_DEV_016.png` | `QR_NOT_FOUND` or decode failure |
| Blurred QR failure | QR_DEV_011 | `data/qr_images/development/QR_DEV_011.png` | `QR_NOT_FOUND` or decode failure |

## Known Data Issue

`data/dataset.csv` currently stores image paths like `.\dataset\qr_images\development\QR_DEV_001.png`, but the repository files are stored under `data/qr_images/development/`.

This is tracked in the bug log as `DATA-001`.

