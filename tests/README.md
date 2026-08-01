# Tests

This directory is reserved for shared test utilities and integration tests.

Module-specific tests may live beside their implementation when appropriate. Every Merge Request must run the tests relevant to its changes and document any required environment setup.

Run the current test suite from the repository root:

```bash
python3 -m unittest discover -s tests -p "test_*.py" -v
```
