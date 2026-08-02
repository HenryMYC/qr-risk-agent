# QR Code URL Risk Analysis Dataset

## Overview

This dataset supports the FIT5238 Assignment 2 Iteration 1 MVP: a QR code hidden URL risk analysis system. The system processes uploaded QR code images, decodes the embedded URLs, and classifies them as benign or malicious.

The dataset is designed to support end-to-end testing of:
- QR code decoding accuracy
- URL-based binary classification (benign vs. malicious)
- System robustness handling edge cases (blurred QR codes, missing QR codes)

## Directory Structure

```
dataset/
├── dataset.csv                    # Main dataset metadata file
├── README.md                      # This file
└── qr_images/
    ├── development/               # Development set images (20 cases)
    ├── evaluation/                # Evaluation set images (to be added)
    └── demo/                      # Demo set images (to be added)
```

## Dataset File: dataset.csv

### Field Definitions

| Field | Required | Description |
|-------|----------|-------------|
| **case_id** | Yes | Unique identifier for each test case (e.g., `QR_DEV_001`) |
| **image_path** | Yes | Relative path to the QR code image from project root |
| **expected_url** | Conditional | The actual URL encoded in the QR code; leave empty if decode is expected to fail |
| **decode_expected** | Yes | Expected decoding result: `success` or `failure` |
| **binary_label** | Conditional | URL classification label: `0` (benign), `1` (malicious), or empty for decode failures |
| **label_name** | Conditional | Human-readable label: `benign`, `malicious`, or `N/A` |
| **category** | Yes | Case type: `legitimate`, `phishing`, `blured_qr`, `no_qr` |
| **split** | Yes | Dataset partition: `development`, `evaluation`, or `demo` |
| **source** | Yes | Data origin: `official`, `public_dataset`, `synthetic`, `self_created` |
| **notes** | Optional | Additional context, label justification, or special conditions |

### Label Encoding

| binary_label | label_name | Meaning |
|--------------|------------|---------|
| 0 | benign | Legitimate website URL with no known malicious behavior |
| 1 | malicious | Malicious, phishing, fraudulent, or flagged URL |
| (empty) | N/A | QR code cannot be decoded or contains no URL; excluded from classification |

## Current Dataset Composition

### Development Set (20 cases)

The development set is used for debugging QR decoding, Agent rules, prompts, and API interfaces. It covers four categories:

| Category | Count | Description |
|----------|-------|-------------|
| **legitimate** | 5 | Clear QR codes encoding benign URLs (e.g., worldbank.org, justdial.com, behance.net) |
| **phishing** | 5 | Clear QR codes encoding malicious/phishing URLs (e.g., suspicious subdomains, IP addresses, r2.dev hosting) |
| **blured_qr** | 5 | Blurred or degraded QR codes where decoding is expected to fail |
| **no_qr** | 5 | Images containing no QR code; decoding is expected to fail |

**Total cases:** 20  
**Decode success:** 10 (5 benign + 5 malicious)  
**Decode failure:** 10 (5 blurred + 5 no QR)

All development set images are sourced from public datasets and stored in `qr_images/development/`.

### Evaluation Set

*To be completed.* The evaluation set will be frozen before formal assessment and used to measure decoding accuracy and classification performance. Expected size: ~20 cases.

### Demo Set

*To be completed.* The demo set will be used for classroom demonstrations and must be manually verified for stable results. Expected size: 4-6 cases, including at least one benign URL, one malicious/simulated URL, and one decode failure case.

## Data Sources

- **public_dataset**: QR code images and URLs collected from publicly available datasets
- All malicious URLs in the development set are sourced from public datasets and should be handled with care
- No team members are required to visit real malicious websites

## Quality Assurance

The dataset adheres to the following quality checks:

1. **Uniqueness**: Each `case_id` is unique and corresponds to a single image file
2. **Accessibility**: All `image_path` values are valid relative paths from the project root
3. **URL Accuracy**: For successful decode cases, `expected_url` matches the actual encoded content
4. **Label Consistency**: `binary_label` and `label_name` are aligned (0/benign, 1/malicious, empty/N/A)
5. **Failure Cases**: When `decode_expected=failure`, both `expected_url` and `binary_label` are empty
6. **Split Integrity**: Each case belongs to exactly one split (development/evaluation/demo)
7. **Traceability**: All cases have a non-empty `source` field

## Usage

### Loading the Dataset

```python
import pandas as pd

# Load dataset metadata
df = pd.read_csv('dataset/dataset.csv')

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

## Safety Notes

- Malicious URLs are included for testing purposes only
- URLs are sourced from public datasets and should not be accessed in standard browsers
- The system does not require visiting real malicious websites
- No sensitive personal information is stored in this dataset

## Version History

- **v1.0** (2026-08-01): Initial development set with 20 cases (5 benign, 5 malicious, 5 blurred, 5 no-QR)

## Contact

For questions about the dataset, please contact the Data & Evaluation负责人 (Data & Evaluation Lead) of the project team.
