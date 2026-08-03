# QR Code Decoding and API Regression Test Results

- Test date: 2026-08-03
- Tested revision: `main` at `75bf3af`
- Test scope: all 46 QR images in the Development, Evaluation, and Demo datasets
- Tested components: backend QR decoder and `POST /api/analyze-qr`
- Test environment: FastAPI `TestClient` with the Mock Agent

## Overall Results

| Check | Result |
|---|---:|
| Image files available and readable | 46/46 |
| Dataset image paths valid | 46/46 |
| Expected success cases returned HTTP 200 | 24/24 |
| Successfully decoded URLs matched `expected_url` exactly | 24/24 |
| Expected failure cases returned `QR_NOT_FOUND` | 22/22 |
| Actual success/failure status matched the expected status | 46/46 |

## Results by Dataset

| Dataset | Cases | Status matches | HTTP 200 successes | Exact URL matches | `QR_NOT_FOUND` failures |
|---|---:|---:|---:|---:|---:|
| Development | 20 | 20/20 | 10/10 | 10/10 | 10/10 |
| Evaluation | 20 | 20/20 | 10/10 | 10/10 | 10/10 |
| Demo | 6 | 6/6 | 4/4 | 4/4 | 2/2 |
| **Total** | **46** | **46/46** | **24/24** | **24/24** | **22/22** |

## Dataset Consistency

- `dataset.csv` contains 46 unique cases.
- Both validation CSV files contain the same 46 case IDs.
- Image paths and expected values in both validation files match `dataset.csv`.
- All image paths use project-relative forward-slash format.
- Validation `actual` fields remain blank for later result recording.

## Automated Regression Tests

The backend automated suite, including QR thread offloading, Agent concurrency limiting, and timeout behaviour, also completed successfully:

```text
32 passed
```

## Scope Limitation

The Mock Agent was used only to complete the API request flow without opening any decoded URL. This report does not measure the classification accuracy of the Real Agent; that evaluation must be performed after the Real Agent is integrated.

## Conclusion

The backend decoded or rejected every dataset image as expected. All successful URLs matched the dataset exactly, all expected failures returned `QR_NOT_FOUND`, and the `/api/analyze-qr` flow passed the current regression suite.
