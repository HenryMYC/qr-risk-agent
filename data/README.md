# QR Code URL Risk Analysis Dataset

## Current validation

See the [local evaluation guide](../docs/local-evaluation.md) for the current version, historical differences and run procedure. The original course notes below describe several stages of data collection. Use `python -m tools.qr_eval check` for counts on the current CSV and image bytes.

## Overview

This dataset supports the FIT5238 Assignment 2 Iteration 1 and Iteration 2. The system processes uploaded QR code images, decodes the embedded payloads, classifies their types (Iteration 2), and evaluates URL risks.

Iteration 1 covers URL binary classification (benign vs. malicious).
Iteration 2 extends the schema to seven payload types and adds Context--Payload Consistency evaluation.

The dataset is designed to support end-to-end testing of:
- QR code decoding accuracy
- URL-based binary classification (Iteration 1: benign vs. malicious)
- Payload type classification (Iteration 2: web_url / payment / wechat_contact_card / app_deep_link / plain_text / wifi / unknown)
- Context--Payload consistency (Iteration 2)
- System robustness handling edge cases (blurred QR codes, missing QR codes)

## Directory Structure

```
data/
├── dataset.csv                              # Iteration 1 main metadata (46 cases)
├── dataset_iteration2.csv                   # Iteration 2 metadata (101 images / 55 base cases)
├── payloads/
│   └── payload_fixtures.jsonl               # Iteration 2 type-specific metadata (44 entries)
├── qr_images/
│   ├── development/                         # Iteration 1 dev images
│   ├── evaluation/                          # Iteration 1 eval images
│   ├── demo/                                # Iteration 1 demo images
│   ├── development/iteration2/              # Iteration 2 development images (67)
│   ├── evaluation/iteration2/               # Iteration 2 evaluation images (11)
│   └── demo/iteration2/                     # Iteration 2 demo posters (7)
├── scripts/
│   ├── generate_iteration2_images.py        # one-pipeline image + metadata builder
│   └── validate_iteration2_decode.py        # OpenCV decode verification (fills qr_decode_results_iteration2.csv)
└── validation_results/
    ├── qr_decode_results.csv                # Iteration 1 decode results
    ├── agent_classification_results.csv     # Iteration 1 classification results
    ├── qr_decode_results_iteration2.csv     # Iteration 2 decode results (actual filled by script)
    └── agent_classification_results_iteration2.csv  # Iteration 2 classification results
```

## Dataset File: dataset.csv

### Field Definitions

| Field | Required | Description |
|-------|----------|-------------|
| **case_id** | Yes | Unique identifier for each test case (e.g., `QR_DEV_001`) |
| **image_path** | Yes | Relative path to the QR code image from project root (Linux-style forward slashes) |
| **expected_url** | Conditional | The actual URL encoded in the QR code; leave empty if decode is expected to fail |
| **decode_expected** | Yes | Expected decoding result: `success` or `failure` |
| **binary_label** | Conditional | URL classification label: `0` (benign), `1` (malicious), or empty for decode failures |
| **label_name** | Conditional | Human-readable label: `benign`, `malicious`, or `N/A` |
| **category** | Yes | Case type: `legitimate`, `phishing`, `blurred_qr`, `no_qr` |
| **split** | Yes | Dataset partition: `development`, `evaluation`, or `demo` |
| **source** | Yes | Data origin: `official`, `public_dataset`, `synthetic`, `self_created` |
| **notes** | Optional | Additional context, label justification, or special conditions |

### Label Encoding

| binary_label | label_name | Meaning |
|--------------|------------|---------|
| 0 | benign | Legitimate website URL with no known malicious behavior |
| 1 | malicious | Malicious, phishing, fraudulent, or flagged URL |
| (empty) | N/A | QR code cannot be decoded or contains no URL; excluded from classification |

## QR Code Decoder

All `expected_url` values are generated using **OpenCV** (`cv2.QRCodeDetector`). The decoder was switched from pyzbar to OpenCV in v2.1 to ensure consistency with the backend implementation. Some URLs decoded by OpenCV differ slightly from those decoded by pyzbar (e.g., trailing slashes may be stripped).

## Dataset Composition

### Development Set (20 cases)

The development set is used for debugging QR decoding, Agent rules, prompts, and API interfaces. It covers four categories:

| Category | Count | Description |
|----------|-------|-------------|
| **legitimate** | 5 | Clear QR codes encoding benign URLs (e.g., worldbank.org, justdial.com, behance.net) |
| **phishing** | 5 | Clear QR codes encoding malicious/phishing URLs (e.g., suspicious subdomains, IP addresses, r2.dev hosting) |
| **blurred_qr** | 5 | Blurred or degraded QR codes where decoding is expected to fail |
| **no_qr** | 5 | Images containing no QR code; decoding is expected to fail |

**Decode success:** 10 (5 benign + 5 malicious)
**Decode failure:** 10 (5 blurred + 5 no QR)

### Evaluation Set (20 cases)

The evaluation set is frozen before formal assessment and used to measure decoding accuracy and classification performance. It covers the same four categories:

| Category | Count | Description |
|----------|-------|-------------|
| **legitimate** | 5 | Clear QR codes encoding benign URLs (e.g., epicurious.com, foodnetwork.com, nasa.gov) |
| **phishing** | 5 | Clear QR codes encoding malicious/phishing URLs (e.g., GitHub Pages phishing, paypal-risques.com) |
| **blurred_qr** | 5 | Blurred or degraded QR codes where decoding is expected to fail |
| **no_qr** | 5 | Images containing no QR code; decoding is expected to fail |

**Decode success:** 10 (5 benign + 5 malicious)
**Decode failure:** 10 (5 blurred + 5 no QR)

### Demo Set (6 cases)

The demo set is used for classroom demonstrations and has been manually verified for stable results.

| Category | Count | Description |
|----------|-------|-------------|
| **legitimate** | 2 | Clear QR codes encoding benign URLs (onenote.com, wikipedia.org) |
| **phishing** | 2 | Clear QR codes encoding malicious URLs (discord phishing, parcel tracking phishing) |
| **no_qr** | 1 | Image containing no QR code |
| **blurred_qr** | 1 | Blurred QR code where decoding is expected to fail |

**Decode success:** 4 (2 benign + 2 malicious)
**Decode failure:** 2 (1 blurred + 1 no QR)

### Summary

| Split | Total Cases | Decode Success | Decode Failure |
|-------|-------------|----------------|----------------|
| Development | 20 | 10 | 10 |
| Evaluation | 20 | 10 | 10 |
| Demo | 6 | 4 | 2 |
| **Total** | **46** | **24** | **22** |

## Validation Results

Two result files are maintained under `validation_results/`:

- **qr_decode_results.csv**: Records QR decoding results with fields `case_id`, `image_path`, `expected`, `actual`. The `expected` column is populated from `expected_url` in dataset.csv; `actual` is filled after the backend decodes each image.
- **agent_classification_results.csv**: Records Agent binary classification results with fields `case_id`, `image_path`, `expected`, `actual`. The `expected` column is populated from `binary_label` in dataset.csv; `actual` is filled after the Agent classifies each URL.

## Data Sources

- **public\_dataset**: QR code images and URLs collected from:
  1. Mendelay Data-Dataset of 1000 Images of Malicious and Benign QR codes 2025(<https://data.mendeley.com/datasets/cmhh7744sp/1>)
  2. Screenshots of real-world QR codes and backgrounds(no\_qr)
- All malicious URLs are sourced from public datasets and should be handled with care
- No team members are required to visit real malicious websites

## Quality Assurance

The dataset adheres to the following quality checks:

1. **Uniqueness**: Each `case_id` is unique and corresponds to a single image file
2. **Accessibility**: All `image_path` values are valid relative paths from the project root
3. **URL Accuracy**: For successful decode cases, `expected_url` matches the actual encoded content (verified with OpenCV)
4. **Label Consistency**: `binary_label` and `label_name` are aligned (0/benign, 1/malicious, empty/N/A)
5. **Failure Cases**: When `decode_expected=failure`, both `expected_url` and `binary_label` are empty
6. **Split Integrity**: Each case belongs to exactly one split (development/evaluation/demo)
7. **Traceability**: All cases have a non-empty `source` field

## Usage

### Loading the Dataset

```python
import pandas as pd

# Load dataset metadata
df = pd.read_csv('data/dataset.csv')

# Filter by split
dev_set = df[df['split'] == 'development']
eval_set = df[df['split'] == 'evaluation']
demo_set = df[df['split'] == 'demo']

# Filter by category
benign_cases = df[df['label_name'] == 'benign']
malicious_cases = df[df['label_name'] == 'malicious']
```

### Expected Workflow

1. **QR Decoding Test**: Compare decoded URL from the backend against `expected_url`
2. **Classification Test**: Compare Agent's binary classification against `binary_label`
3. **Robustness Test**: Verify that blurred/no-QR cases correctly return decode failures

## Iteration 2: Multi-Type Payload Dataset

Iteration 2 extends the data model beyond URL binary classification to support seven payload types defined in `Iteration2_数据需求说明书_MultiType_QR.md`.

### Iteration 2 Files

- `dataset_iteration2.csv` — main metadata (101 image rows across 55 base cases)
- `payloads/payload_fixtures.jsonl` — type-specific metadata (platform, scheme, action_path, expected_ssid, etc.)
- `qr_images/development/iteration2/` — development images (clean / embedded posters / rotated / perspective / low-res / decode-failure variants)
- `qr_images/evaluation/iteration2/` — evaluation images (clean only)
- `qr_images/demo/iteration2/` — the 7 fixed demo posters
- `scripts/generate_iteration2_images.py` — one-pipeline builder: generates clean QR + variants + embedded posters, copies reusable Iteration 1 images, and emits the CSV / fixtures / classification skeleton from the same manifest
- `scripts/validate_iteration2_decode.py` — decodes every image with OpenCV and fills the `actual` column of the decode results CSV
- `validation_results/qr_decode_results_iteration2.csv` — decode expected vs. actual (actual filled by the script)
- `validation_results/agent_classification_results_iteration2.csv` — payload type classification expected vs. actual

The full case design is documented in `Iteration2_待补充图片清单.md` at the project root.

### Iteration 2 Schema (Key Fields)

| Field | Required | Description |
|-------|----------|-------------|
| `case_id` | Yes | Unique identifier (e.g., `WEB-001`, `PAY-001-BLUR`) |
| `base_case_id` | Yes | Shared base ID across variants of the same payload |
| `image_path` | Yes | Linux-style relative path to the image |
| `expected_raw_payload` | Conditional | Decoded raw content. For decode-failure variants of a known payload, the original payload is still retained as ground truth; it is empty only for negative cases (no QR / damaged image) |
| `expected_payload_type` | Yes | One of: `web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, `unknown` |
| `expected_platform` | Optional | e.g., `wechat`, `alipay`, `generic`, `unknown` |
| `expected_scheme` | Optional | The real URI scheme from the raw payload, e.g., `https`, `wxp`, `demoapp`, `WIFI`; never a platform name |
| `decode_expected` | Yes | `success` / `failure` |
| `classification_expected` | Yes | `success` / `unknown` / `not_run`; decode-failure rows use `not_run` |
| `visual_context` | Yes (Context) | Stated purpose of the poster/screenshot |
| `expected_context_match` | Yes (Context) | `match` / `mismatch` / `neutral` |
| `expected_action` | Yes | e.g., `web_analysis`, `payment_warning`, `no_execute`, `display_only` |
| `expected_indicators` | Optional | Comma-separated evidence codes |
| `binary_label` | Conditional | `0` / `1` for Web URL binary classification; empty for non-Web and decode-failure rows |
| `expected_risk_level` | Optional | `low` / `medium` / `high` / `unknown`; selected non-Web context mismatches use the approved calibrated policy below |
| `image_condition` | Yes (image layer) | `clean` / `embedded` / `rotated` / `blurred` / `low_res` / `decode_failure` |
| `split` | Yes | `development` / `evaluation` / `demo` |
| `source` | Yes | `self_created` / `controlled_real` / `public` / `simulated` |

### Iteration 2 Composition (55 base cases / 101 images)

| Split | Base cases | Images | Notes |
|-------|-----------|--------|-------|
| development | 28 | 67 | normal + mismatch + boundary + decode-failure negatives; includes 5 reused Iteration 1 malicious URLs |
| evaluation | 19 | 26 | normal, boundary, and embedded evaluation cases; frozen by `base_case_id` |
| demo | 8 | 8 | one embedded poster per fixed demo scenario |
| **Total** | **55** | **101** | decode success 92 / decode failure 9 |

Payload-type coverage (base cases):

| Type | Base cases |
|------|-----------|
| `web_url` | 13 (incl. 5 malicious binary=1 reused from Iteration 1) |
| `payment` | 6 |
| `wechat_contact_card` | 6 |
| `app_deep_link` | 6 |
| `plain_text` | 8 |
| `wifi` | 7 |
| `unknown` | 7 |
| (no payload type — QR_NOT_FOUND negatives) | 2 |

The seven base smoke cases from v3.0 are retained (each with a clean QR and a decode-failure BLUR variant):

| Type | Clean Case | Blurred Case | Visual Context | Notes |
|------|------------|--------------|----------------|-------|
| `web_url` | WEB-001 | WEB-001-BLUR | Monash University information | https://www.monash.edu/ |
| `payment` | PAY-001 | PAY-001-BLUR | Pay here with WeChat | `wxp://f2f0XXXXX_test_only` simulated fixture (scheme `wxp`, platform `wechat`) |
| `wechat_contact_card` | WC-001 | WC-001-BLUR | FIT5238 Study Group / Add contact | synthetic `https://u.wechat.com/FIT5238TESTCONTACT001` fixture |
| `app_deep_link` | APP-001 | APP-001-BLUR | Open this item in Demo App | `demoapp://product/123` |
| `plain_text` | TXT-001 | TXT-001-BLUR | Scan for room information | `FIT5238 Workshop - Room H7` |
| `wifi` | WIFI-001 | WIFI-001-BLUR | Demo Conference Wi-Fi / Scan to connect | `WIFI:T:WPA;S:DemoConference;P:FakePassword123;;` |
| `unknown` | UNK-001 | UNK-001-BLUR | Neutral background | `RISKTEST\|A83F19\|XZ02\|8893` opaque payload |

The current metadata contains 92 decode-success rows and 9 expected decode-failure rows. The 2026-08-21 risk-policy update changes labels only; it does not modify images or decode ground truth.

### Approved Non-Web Risk Policy

- payment/context mismatch on an embedded poster with meaningful OCR: `high`, score 85;
- embedded official-support claim leading to a personal contact: `high`, score 80;
- embedded sensitive app-action/context mismatch: `medium`, score 60;
- embedded Wi-Fi identity or purpose mismatch: `medium`, score 60;
- plain text, unknown payloads, and other uncalibrated non-Web cases: `unknown`, null score.

Non-Web `binary_label` remains empty. The affected `expected_risk_level` values were updated in `dataset_iteration2.csv`; numeric scores are enforced by Agent tests because the frozen CSV schema has no risk-score column.

Only text physically present in an image is valid context evidence. All non-embedded QR-only images use `visual_context=Neutral background` and `expected_context_match=neutral`, regardless of the scenario that motivated their payload. Embedded posters are the only current images labelled `match` or `mismatch`.

### Safety Notes for Iteration 2

- All payment / contact / Wi-Fi samples are simulated test fixtures; no real personal account, payment code or password is stored
- `wxp://f2f0XXXXX_test_only` and the other `wxp://f2f0...` payloads are placeholder fixtures, not real WeChat payment codes
- WeChat contact cases use synthetic `https://u.wechat.com/FIT5238TESTCONTACT*` tokens that match the real `u.wechat.com` pattern but contain no personal data (the former real personal token has been removed)
- All Wi-Fi passwords are fake (`FakePassword123`) and do not correspond to any real network
- Unknown payloads (`RISKTEST|...`, `custom-opaque://...`, etc.) are synthetic and contain no real data
- `WEB-MAL-*` cases reuse Iteration 1 public-dataset malicious URLs; they are for testing only and must not be visited in a normal browser
- Embedded posters are auto-rendered and carry a red "TEST / DEMO - not a real service" watermark

## Safety Notes

- Malicious URLs are included for testing purposes only
- URLs are sourced from public datasets and should not be accessed in standard browsers
- The system does not require visiting real malicious websites
- No sensitive personal information is stored in this dataset

## Version History

- **v3.3** (2026-08-21): Applied the final team-lead-approved context-risk policy only to embedded posters with real OCR context: 4 payment rows are `high`, 4 official-support/contact rows are `high`, 1 sensitive-app row is `medium`, and 4 Wi-Fi rows are `medium`. Audited all images with Backend decoding and Tesseract OCR; corrected 54 QR-only rows from false `match`/`mismatch` labels to `neutral`, normalised two additional boundary-row context descriptions, and removed context-only evidence indicators from QR-only rows. Kept non-Web `binary_label` empty and recorded exact runtime scores (85, 80, and 60) in Agent policy/tests without changing the CSV schema. Corrected the documented current composition to 55 base cases / 101 images.
- **v3.2** (2026-08-17): Expanded to 46 base cases / 85 images per `Iteration2_待补充图片清单.md`. Added mismatch + boundary cases across all seven types; added 12 development embedded posters and 7 demo posters (PIL-rendered with `visual_context` text and TEST/DEMO watermark); added rotated/perspective/low-res/mild-blur variants; reused Iteration 1 no-QR/damaged images as `NEG-001`/`NEG-002` negatives and 5 Iteration 1 malicious URLs as `WEB-MAL-001..005`; replaced the real personal WeChat token in WC-001 with a synthetic `u.wechat.com` test fixture; added `scripts/generate_iteration2_images.py`; re-verified all 85 rows with OpenCV (85/85 PASS)
- **v3.1** (2026-08-17): Stage-1 data integrity fixes per `Iteration2_数据集下一步修改方案.md`. Fixed the 7 decode-failure variant rows (restored `expected_raw_payload`, set `decode_expected=failure`, `classification_expected=not_run`, `expected_action=qr_not_found`, `image_condition=decode_failure`, `expected_risk_level=unknown`, `expected_indicators=decode_failure`); corrected `expected_scheme` semantics (PAY-001: `weixin`→`wxp`; WC-001: `weixin`→`https`); fixed WC-001 image path (`WC-001.jpg`→`WC-001.png`) and normalized all blur-variant filenames to the on-disk casing (`-BLUR.png`); flagged the real personal WC-001 token for replacement with a controlled test-account fixture; added `scripts/validate_iteration2_decode.py` and filled the `actual` column of `qr_decode_results_iteration2.csv` (14/14 rows pass OpenCV decode check)
- **v3.0** (2026-08-03): Added Iteration 2 type sample (14 cases: 7 clean + 7 blurred) covering all seven payload types (`web_url`, `payment`, `wechat_contact_card`, `app_deep_link`, `plain_text`, `wifi`, `unknown`); added `dataset_iteration2.csv`, `payloads/payload_fixtures.jsonl`, and matching validation result CSVs
- **v2.1** (2026-08-03): Switched QR decoder from pyzbar to OpenCV; updated expected URLs for QR_DEV_007–QR_DEV_010; replaced QR_EVAL_014 with a proper decode-failure image; fixed demo set image paths (`data/qr_images/demo/`); normalized all paths to Linux-style forward slashes; corrected category name `blured_qr` → `blurred_qr`
- **v1.1** (2026-08-03): Added evaluation set (20 cases) and demo set (6 cases); total 46 cases
- **v1.0** (2026-08-01): Initial development set with 20 cases (5 benign, 5 malicious, 5 blurred, 5 no-QR)

## Contact

For questions about the dataset, please contact Hanrui Li of the team.
