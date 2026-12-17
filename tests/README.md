# Cross-module tests

Run `PYTHONPATH=.:backend python -m pytest -q tests` from the repository root with the backend development dependencies installed.

These tests cover the version manifests, leakage checks, absence of label injection, in-process QR evaluation, result comparisons and output integrity. OCR is disabled in the deterministic suite. For real OCR measurements use the [local evaluation guide](../docs/local-evaluation.md).
