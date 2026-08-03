# QR Code Decoding Test Results

Test date: 2026-08-03  
Test scope: all 46 QR images in the Development, Evaluation, and Demo datasets  
Tested components: backend QR decoder and `POST /api/analyze-qr`  
Test environment: FastAPI `TestClient` with the mock Agent

## Overall Results

| Check | Result |
|---|---:|
| Image files read successfully | 46/46 |
| Expected success cases returned HTTP 200 | 24/24 |
| Expected failure cases were rejected | 22/22 |
| Actual success/failure status matched the expected status | 46/46 |
| Successfully decoded URLs matched `expected_url` exactly | 20/24 |

The 22 rejected cases returned the following backend errors:

| Error code | Count |
|---|---:|
| `QR_NOT_FOUND` | 21 |
| `INVALID_URL` | 1 |

## Results by Dataset

| Dataset | Cases | Status matches | Expected successes returned HTTP 200 | Exact URL matches | Expected failures rejected |
|---|---:|---:|---:|---:|---:|
| Development | 20 | 20/20 | 10/10 | 6/10 | 10/10 |
| Evaluation | 20 | 20/20 | 10/10 | 10/10 | 10/10 |
| Demo | 6 | 6/6 | 4/4 | 4/4 | 2/2 |
| **Total** | **46** | **46/46** | **24/24** | **20/24** | **22/22** |

## Regression Tests

The backend automated test suite also completed successfully:

```text
29 passed
```

## Conclusion

The backend read all dataset images and produced the expected success or failure outcome for all 46 cases. The QR decoding and `/api/analyze-qr` request flow are working correctly for the current dataset. Agent classification accuracy is outside the scope of this report because the backend is currently using the mock Agent.
