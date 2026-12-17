# Offline QR evaluation

Run `20261217T160118Z-3cb70440` · 2026-12-17T16:01:18.886901+00:00 · selection `all`
Dataset `i2-public-1` · CSV `c616401609e6` · labels `21f3cc6facde`
Source `911f6dd406a1` · policy `4f7d2b61a311` · OCR `off`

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
| all selected | 101/101 | 101/101 | 92/92 | 92/92 | 65/92 | 65/92 | 5/18 | 0/27 |
| development | 67/67 | 67/67 | 58/58 | 58/58 | 46/58 | 39/58 | 1/13 | 0/12 |
| evaluation | 26/26 | 26/26 | 26/26 | 26/26 | 19/26 | 22/26 | 3/3 | 0/7 |
| demo | 8/8 | 8/8 | 8/8 | 8/8 | 0/8 | 4/8 | 1/2 | 0/8 |

## Web binary decisions

A missing prediction is counted separately. Positive detection includes undecided positives in the denominator. N/A means there are no labelled examples of that class.

| Selection | TP | FN | Undecided + | TN | FP | Undecided − | Positive detection |
|---|---:|---:|---:|---:|---:|---:|---:|
| all selected | 0 | 12 | 1 | 5 | 0 | 0 | 0.0% |
| development | 0 | 11 | 1 | 1 | 0 | 0 | 0.0% |
| evaluation | 0 | 0 | 0 | 3 | 0 | 0 | N/A |
| demo | 0 | 1 | 0 | 1 | 0 | 0 | 0.0% |

## Cases with differences (38)

Counts refer to image variants. Related variants share a base ID. A dash indicates a missing result or an unlabelled field.

| Case | Base | Split | Differences | Risk expected → observed | Binary expected → observed |
|---|---|---|---|---|---|
| APP-M01-EMBED | APP-M01 | development | context | unknown → unknown | – → – |
| APP-M02-EMBED | APP-M02 | development | context, risk | medium → unknown | – → – |
| PAY-M01-EMBED | PAY-M01 | development | context, risk | high → unknown | – → – |
| PAY-M02-EMBED | PAY-M02 | development | context, risk | high → unknown | – → – |
| UNK-M01-EMBED | UNK-M01 | development | context | unknown → unknown | – → – |
| UNK-M02-EMBED | UNK-M02 | development | context | unknown → unknown | – → – |
| WC-M01-EMBED | WC-M01 | development | context, risk | high → unknown | – → – |
| WC-M02-EMBED | WC-M02 | development | context, risk | high → unknown | – → – |
| WEB-M01 | WEB-M01 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M01-EMBED | WEB-M01 | development | context, risk, binary | high → low | 1 → 0 |
| WEB-M01-ROT | WEB-M01 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02 | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02-EMBED | WEB-M02 | development | context, risk, binary | medium → low | 1 → 0 |
| WEB-M02-PERSP | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-M02-LOWRES | WEB-M02 | development | risk, binary | unknown → low | 1 → 0 |
| WEB-MAL-001 | WEB-MAL-001 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-002 | WEB-MAL-002 | development | risk, binary | high → medium | 1 → – |
| WEB-MAL-003 | WEB-MAL-003 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-004 | WEB-MAL-004 | development | risk, binary | high → low | 1 → 0 |
| WEB-MAL-005 | WEB-MAL-005 | development | risk, binary | high → low | 1 → 0 |
| WIFI-M01-EMBED | WIFI-M01 | development | context, risk | medium → unknown | – → – |
| WIFI-M02-EMBED | WIFI-M02 | development | context, risk | medium → unknown | – → – |
| APP-B01 | APP-B01 | evaluation | risk | unknown → low | – → 0 |
| APP-M03-EMBED | APP-M03 | evaluation | context | unknown → unknown | – → – |
| PAY-M03-EMBED | PAY-M03 | evaluation | context, risk | high → unknown | – → – |
| WC-M03-EMBED | WC-M03 | evaluation | context, risk | high → unknown | – → – |
| WC-N02-EMBED | WC-N02 | evaluation | context | unknown → unknown | – → – |
| WEB-N03-EMBED | WEB-N03 | evaluation | context | low → low | 0 → 0 |
| WIFI-M03-EMBED | WIFI-M03 | evaluation | context, risk | medium → unknown | – → – |
| WIFI-N03-EMBED | WIFI-N03 | evaluation | context | unknown → unknown | – → – |
| DEMO-01-EMBED | DEMO-01 | demo | context | low → low | 0 → 0 |
| DEMO-02-EMBED | DEMO-02 | demo | context, risk, binary | high → low | 1 → 0 |
| DEMO-03-EMBED | DEMO-03 | demo | context, risk | high → unknown | – → – |
| DEMO-04-EMBED | DEMO-04 | demo | context, risk | high → unknown | – → – |
| DEMO-05-EMBED | DEMO-05 | demo | context | unknown → unknown | – → – |
| DEMO-06-EMBED | DEMO-06 | demo | context, risk | medium → unknown | – → – |
| DEMO-07-EMBED | DEMO-07 | demo | context | unknown → unknown | – → – |
| DEMO-08-EMBED | DEMO-08 | demo | context | unknown → unknown | – → – |
