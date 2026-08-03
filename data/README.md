# QR Code URL Risk Analysis Dataset

## Overview

This dataset supports the FIT5238 Assignment 2 Iteration 1. The system processes uploaded QR code images, decodes the embedded URLs, and classifies them as benign or malicious.

The dataset is designed to support end-to-end testing of:

- QR code decoding accuracy
- URL-based binary classification (benign vs. malicious)
- System robustness handling edge cases (blurred QR codes, missing QR codes)

## Directory Structure

```
data/
├── dataset.csv                    # Main dataset metadata file
├── README.md                      # This file
├── qr_images/
│   ├── demo/                      # Demo set images (6 cases)
│   ├── development/               # Development set images (20 cases)
│   └── evaluation/                # Evaluation & demo set images (20 cases)
└── validation_results/
    ├── qr_decode_results.csv      # QR decoding expected vs. actual
    └── agent_classification_results.csv  # Agent classification expected vs. actual
```

## Dataset File: dataset.csv

### Field Definitions

| Field                | Required    | Description                                                                           |
| -------------------- | ----------- | ------------------------------------------------------------------------------------- |
| **case\_id**         | Yes         | Unique identifier for each test case (e.g., `QR_DEV_001`)                             |
| **image\_path**      | Yes         | Relative path to the QR code image from project root                                  |
| **expected\_url**    | Conditional | The actual URL encoded in the QR code; leave empty if decode is expected to fail      |
| **decode\_expected** | Yes         | Expected decoding result: `success` or `failure`                                      |
| **binary\_label**    | Conditional | URL classification label: `0` (benign), `1` (malicious), or empty for decode failures |
| **label\_name**      | Conditional | Human-readable label: `benign`, `malicious`, or `N/A`                                 |
| **category**         | Yes         | Case type: `legitimate`, `phishing`, `blured_qr`, `no_qr`                             |
| **split**            | Yes         | Dataset partition: `development`, `evaluation`, or `demo`                             |
| **source**           | Yes         | Data origin: `official`, `public_dataset`, `synthetic`, `self_created`                |
| **notes**            | Optional    | Additional context, label justification, or special conditions                        |

### Label Encoding

| binary\_label | label\_name | Meaning                                                                    |
| ------------- | ----------- | -------------------------------------------------------------------------- |
| 0             | benign      | Legitimate website URL with no known malicious behavior                    |
| 1             | malicious   | Malicious, phishing, fraudulent, or flagged URL                            |
| (empty)       | N/A         | QR code cannot be decoded or contains no URL; excluded from classification |

## Dataset Composition

### Development Set (20 cases)

The development set is used for debugging QR decoding, Agent rules, prompts, and API interfaces. It covers four categories:

| Category       | Count | Description                                                                                                 |
| -------------- | ----- | ----------------------------------------------------------------------------------------------------------- |
| **legitimate** | 5     | Clear QR codes encoding benign URLs (e.g., worldbank.org, justdial.com, behance.net)                        |
| **phishing**   | 5     | Clear QR codes encoding malicious/phishing URLs (e.g., suspicious subdomains, IP addresses, r2.dev hosting) |
| **blured\_qr** | 5     | Blurred or degraded QR codes where decoding is expected to fail                                             |
| **no\_qr**     | 5     | Images containing no QR code; decoding is expected to fail                                                  |

**Decode success:** 10 (5 benign + 5 malicious)
**Decode failure:** 10 (5 blurred + 5 no QR)

### Evaluation Set (20 cases)

The evaluation set is frozen before formal assessment and used to measure decoding accuracy and classification performance. It covers the same four categories:

| Category       | Count | Description                                                                                       |
| -------------- | ----- | ------------------------------------------------------------------------------------------------- |
| **legitimate** | 5     | Clear QR codes encoding benign URLs (e.g., epicurious.com, foodnetwork.com, nasa.gov)             |
| **phishing**   | 5     | Clear QR codes encoding malicious/phishing URLs (e.g., GitHub Pages phishing, paypal-risques.com) |
| **blured\_qr** | 5     | Blurred or degraded QR codes where decoding is expected to fail                                   |
| **no\_qr**     | 5     | Images containing no QR code; decoding is expected to fail                                        |

**Decode success:** 10 (5 benign + 5 malicious)
**Decode failure:** 10 (5 blurred + 5 no QR)

### Demo Set (6 cases)

The demo set is used for classroom demonstrations and has been manually verified for stable results.

| Category       | Count | Description                                                                         |
| -------------- | ----- | ----------------------------------------------------------------------------------- |
| **legitimate** | 2     | Clear QR codes encoding benign URLs (onenote.com, wikipedia.org)                    |
| **phishing**   | 2     | Clear QR codes encoding malicious URLs (discord phishing, parcel tracking phishing) |
| **no\_qr**     | 1     | Image containing no QR code                                                         |
| **blured\_qr** | 1     | Blurred QR code where decoding is expected to fail                                  |

**Decode success:** 4 (2 benign + 2 malicious)
**Decode failure:** 2 (1 blurred + 1 no QR)

### Summary

| Split       | Total Cases | Decode Success | Decode Failure |
| ----------- | ----------- | -------------- | -------------- |
| Development | 20          | 10             | 10             |
| Evaluation  | 20          | 10             | 10             |
| Demo        | 6           | 4              | 2              |
| **Total**   | **46**      | **24**         | **22**         |

## Validation Results

Two result files are maintained under `validation_results/`:

- **qr\_decode\_results.csv**: Records QR decoding results with fields `case_id`, `image_path`, `expected`, `actual`. The `expected` column is populated from `expected_url` in dataset.csv; `actual` is filled after the backend decodes each image.
- **agent\_classification\_results.csv**: Records Agent binary classification results with fields `case_id`, `image_path`, `expected`, `actual`. The `expected` column is populated from `binary_label` in dataset.csv; `actual` is filled after the Agent classifies each URL.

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

## Safety Notes

- Malicious URLs are included for testing purposes only
- URLs are sourced from public datasets and should not be accessed in standard browsers
- The system does not require visiting real malicious websites
- No sensitive personal information is stored in this dataset

## Version History

- **v2.0**(2026-08-03): Added evaluation set (20 cases) and demo set (6 cases); total 46 cases
- **v1.1**(2026-08-03): Fixed image_path errors
- **v1.0** (2026-08-02): Initial development set with 20 cases (5 benign, 5 malicious, 5 blurred, 5 no-QR)

## Contact

For questions about the dataset, please contact Hanrui Li(hlii0362@student.monash.edu) of the team.
