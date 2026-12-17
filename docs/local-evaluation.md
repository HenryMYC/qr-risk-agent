# Local QR evaluation

This workflow was added after the course. It leaves the original CSV, images, test evidence and release decision intact. Run it from the project root in a Python 3.11 environment with [backend development dependencies](../backend/requirements-dev.txt) installed. The dataset commands only need the standard library.

[Recorded OCR comparison](../reports/qr-eval/i2-public-1/README.md) · [Per-case results with OCR](../reports/qr-eval/i2-public-1/ocr/report.md) · [Per-case results without OCR](../reports/qr-eval/i2-public-1/ocr-off/report.md)

## Reproduce the data review

```sh
python -m tools.qr_eval check
python -m tools.qr_eval diff --version i2-prior --to i2-qa
python -m tools.qr_eval diff --version i2-qa --to i2-public-1
```

The [current pointer](../data/versions/CURRENT) selects the manifest used by default. The two older manifests were reconstructed from the corresponding course snapshots. They contain case IDs, groups, split membership, aggregate counts and SHA-256 fingerprints. They do not include the old input files. A historical manifest can be compared offline. Re-running it requires the matching CSV and images.

| Version | CSV SHA-256 prefix | Review finding |
|---|---|---|
| [i2-prior](../data/versions/i2-prior.json) | `de32dc3798` | The simulated redirect and its two image variants still expected medium risk. |
| [i2-qa](../data/versions/i2-qa.json) | `12ecbee096` | Three development labels changed to unknown because no redirect was observed. The image bytes stayed identical. This CSV matches the [historical QA report](../testing/iteration2/06_Release/Iteration2_Final_QA_and_Release_Test_Report.md). |
| [i2-public-1](../data/versions/i2-public-1.json) | `c616401609` | The public snapshot changed the image and expected data for `DEMO-01-EMBED`. The historical acceptance result belongs to the previous version. |

The earlier test inventory describes an earlier labelling stage. Use `check` to compute current counts. The original [validator entry point](../testing/iteration2/03_Test_Data/validate_iteration2_dataset.py) still supports structural checks on a staged CSV without freezing it.

## Run two controlled experiments

The default selection is `evaluation`. Select `all` to include development and demo images. Each command creates a separate output directory. Replace the example directory names when repeating the experiment. Omit `--out` to generate a unique path under `.local/qr-eval/`.

```sh
python -m tools.qr_eval run --split all --ocr off --out .local/qr-eval/no-ocr
tesseract --version
python -m tools.qr_eval run --split all --ocr tesseract --out .local/qr-eval/with-ocr
python -m tools.qr_eval compare .local/qr-eval/no-ocr .local/qr-eval/with-ocr
```

The second run requires Tesseract on `PATH` with English language data. If it is unavailable, use the first run to check graceful degradation. Turning off OCR does not change the reference labels. Check the number of unassessed posters in `report.json`.

The runner sends image bytes via FastAPI TestClient to the actual multipart route. OpenCV decodes the image. The backend classifies and redacts it. The real multi-type Agent receives only decoded observations and OCR output. A local URL rule engine is injected without model, reputation or sandbox providers. No local server, provider credentials, Docker or external navigation is required. Scoring looks up expected results only after the response. Reports omit raw QR content, OCR text, URLs, secrets and free-form server responses.

## Read a run

- `report.md` lists matched and applicable counts for each stage, separate splits, poster-only results, Web decisions and unexpected cases. `report.json` includes the profile, code fingerprints, dataset version, summaries and per-case comparisons. An existing run directory is never reused.
- Each row is an image variant. Count distinct `base_case_id` values before treating examples as independent. The 101 images in `i2-public-1` represent 55 scenarios. Nine images are expected to return HTTP 422 with `QR_NOT_FOUND`. Unknown decoded content returns HTTP 200.
- The content check compares the raw decoded string in memory. It does not store the string. The type, context, risk and binary checks keep unexpected failures in the applicable denominator. Only Web rows with a binary label participate in the binary table.
- `neutral` is a dataset annotation. Its expected runtime status is `not_assessed`. The 27 posters are reported separately so neutral inputs cannot inflate the poster result. The seven evaluation posters comprise four mismatches and three matches.
- Positive detection divides true positives by all labelled positive images, including undecided ones. The evaluation split has three negative Web labels, one missing label and zero positives. Its positive detection rate is undefined. A small collection of simulated cases cannot establish production accuracy.
- `compare` separates new and removed IDs, changed inputs or splits, and changed labels. Only comparable rows count toward recoveries or regressions. Check `profile_changed`, `policy_changed` and `source_changed` first. If multiple factors changed, the comparison alone cannot attribute causality.
- The command exits with 1 for invalid input or version drift. Contract or decode failures, or an unavailable engine during a requested real OCR run, produce exit 2 after saving evidence. By default other differences remain visible in the report. Add `--strict` for exit 2 on any difference. Successful report generation is not a release decision.

## Review a dataset revision

1. Keep the old manifest and run records. Change the CSV or images on a working branch. Keep every variant of one base scenario in one split.
2. Run `python -m tools.qr_eval diff` before freezing. Check the affected IDs with the data and QA owners. A notes-only edit can change the CSV digest without changing a label. Exact image bytes and trimmed payload duplicates across splits are rejected. Semantic near-duplicates still require review.
3. Run `python -m tools.qr_eval freeze --version i2-public-2 --reason "Describe why the examples changed"` using a new ID and a public change note. Freezing never overwrites a previous manifest or silently promotes it.
4. Validate with `python -m tools.qr_eval check --version i2-public-2` and repeat the evaluation with `--version i2-public-2`. Compare with the previous run. Promote by editing `data/versions/CURRENT` to the reviewed ID alongside the matching data.
5. Commit the manifest, the matching data changes and a short review note together. A snapshot detects drift but does not back up the underlying inputs. Keep their history in Git. Keep any private source material out of public commits.
