# Offline QR evaluation

Run `20261217T160046Z-51fc9e5f` · 2026-12-17T16:00:46.165190+00:00 · selection `all`
Dataset `i2-public-1` · CSV `c616401609e6` · labels `21f3cc6facde`
Source `911f6dd406a1` · policy `4f7d2b61a311` · OCR `tesseract 5.5.2`

The local Agent runs without external reputation services, hosted models or browser navigation. A low score here cannot establish that a URL is safe.

## Frozen dataset inventory

| Split | Bases | Images | Decode failures | Match | Mismatch | Neutral |
|---|---:|---:|---:|---:|---:|---:|
| development | 28 | 67 | 9 | 0 | 12 | 55 |
| evaluation | 19 | 26 | 0 | 3 | 4 | 19 |
| demo | 8 | 8 | 0 | 2 | 6 | 0 |

## Observed results

Counts are matches / applicable images. Decode includes expected QR_NOT_FOUND errors. Content compares decoded bytes as UTF-8. Context includes neutral cases. Posters exclude neutral cases. Binary includes only Web images with a 0 or 1 label.

| Selection | Contract | Decode | Content | Type | Context | Risk | Binary | Posters |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| all selected | 101/101 | 101/101 | 92/92 | 92/92 | 92/92 | 81/92 | 7/18 | 27/27 |
| development | 67/67 | 67/67 | 58/58 | 58/58 | 58/58 | 48/58 | 2/13 | 12/12 |
| evaluation | 26/26 | 26/26 | 26/26 | 26/26 | 26/26 | 25/26 | 3/3 | 7/7 |
| demo | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 8/8 | 2/2 | 8/8 |

## Web binary decisions

A missing prediction is counted separately. Positive detection includes undecided positives in the denominator. N/A means there are no labelled examples of that class.

| Selection | TP | FN | Undecided + | TN | FP | Undecided − | Positive detection |
|---|---:|---:|---:|---:|---:|---:|---:|
| all selected | 2 | 9 | 2 | 5 | 0 | 0 | 15.4% |
| development | 1 | 9 | 2 | 1 | 0 | 0 | 8.3% |
| evaluation | 0 | 0 | 0 | 3 | 0 | 0 | N/A |
| demo | 1 | 0 | 0 | 1 | 0 | 0 | 100.0% |

## Cases with differences (12)

Counts refer to image variants. Related variants share a base ID. A dash indicates a missing result or an unlabelled field.

| Case | Base | Split | Differences | Risk expected → observed | Binary expected → observed |
|---|---|---|---|---|---|
| WEB-M01 | WEB-M01 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M01-ROT | WEB-M01 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02 | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02-EMBED | WEB-M02 | development | binary | medium → medium | 1 → – |
| WEB-M02-PERSP | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02-LOWRES | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-MAL-001 | WEB-MAL-001 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-002 | WEB-MAL-002 | development | risk, binary | high → medium | 1 → – |
| WEB-MAL-003 | WEB-MAL-003 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-004 | WEB-MAL-004 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-005 | WEB-MAL-005 | development | risk, binary | high → low | 1 → 0 |
| APP-B01 | APP-B01 | evaluation | risk | unknown → low | – → 0 |
