# Development QR Code Decoding Test Results

Test date: 2026-08-03  
Test scope: 20 images from the Development dataset  
Tested components: backend QR code decoder and `POST /api/analyze-qr`

## Test Results

- All 20 images were read successfully.
- All 10 valid QR code images were decoded successfully and returned HTTP 200.
- All 10 blurred or no-QR images returned HTTP 422 with `QR_NOT_FOUND`.
- The decoded success or failure status matched the expected result for all 20 cases: **20/20 passed**.
- For the successful cases, 6 decoded URLs matched `expected_url` exactly.
- For `QR_DEV_007`, `QR_DEV_008`, `QR_DEV_009`, and `QR_DEV_010`, the decoded URL and `expected_url` differed only by a trailing `/`.

## Conclusion

The backend QR code decoding module and API operated correctly. No backend code changes were required based on this test.
