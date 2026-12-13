#!/usr/bin/env python3
"""Validate the Iteration 2 dataset structure and held-out coverage gates."""

from __future__ import annotations

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path


PAYLOAD_TYPES = {
    "web_url",
    "payment",
    "wechat_contact_card",
    "app_deep_link",
    "plain_text",
    "wifi",
    "unknown",
}


def require(condition: bool, message: str, failures: list[str]) -> None:
    if not condition:
        failures.append(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dataset",
        default="data/dataset_iteration2.csv",
        help="Dataset path relative to the repository root.",
    )
    parser.add_argument(
        "--repo-root",
        default=None,
        help="Optional repository root override for staging or CI.",
    )
    args = parser.parse_args()

    repository_root = (
        Path(args.repo_root).resolve()
        if args.repo_root
        else Path(__file__).resolve().parents[3]
    )
    dataset_path = repository_root / args.dataset
    failures: list[str] = []

    with dataset_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))

    required_columns = {
        "case_id",
        "base_case_id",
        "image_path",
        "expected_raw_payload",
        "expected_payload_type",
        "decode_expected",
        "expected_context_match",
        "image_condition",
        "split",
        "source",
    }
    require(bool(rows), "Dataset must contain at least one row.", failures)
    require(
        required_columns.issubset(rows[0].keys() if rows else set()),
        "Dataset is missing one or more required columns.",
        failures,
    )

    case_ids = [row["case_id"] for row in rows]
    require(len(case_ids) == len(set(case_ids)), "case_id values must be unique.", failures)

    split_by_base: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        split_by_base[row["base_case_id"]].add(row["split"])
        image_path = repository_root / row["image_path"]
        require(image_path.is_file(), f"Missing image: {row['image_path']}", failures)

        if row["decode_expected"] == "success":
            require(bool(row["expected_raw_payload"]), f"{row['case_id']} lacks expected payload.", failures)
            require(
                row["expected_payload_type"] in PAYLOAD_TYPES,
                f"{row['case_id']} has an invalid expected payload type.",
                failures,
            )
        elif row["decode_expected"] == "failure":
            require(
                not row["expected_payload_type"],
                f"{row['case_id']} must not assign a payload type to a decode failure.",
                failures,
            )
        else:
            failures.append(f"{row['case_id']} has an invalid decode_expected value.")

    leaks = {base: splits for base, splits in split_by_base.items() if len(splits) > 1}
    require(not leaks, f"base_case_id split leakage detected: {leaks}", failures)

    evaluation = [row for row in rows if row["split"] == "evaluation"]
    demo = [row for row in rows if row["split"] == "demo"]
    evaluation_types = {row["expected_payload_type"] for row in evaluation if row["expected_payload_type"]}
    demo_types = {row["expected_payload_type"] for row in demo if row["expected_payload_type"]}
    require(evaluation_types == PAYLOAD_TYPES, "Evaluation must cover all seven payload types.", failures)
    require(demo_types == PAYLOAD_TYPES, "Demo must cover all seven payload types.", failures)

    evaluation_embedded = [row for row in evaluation if row["image_condition"] == "embedded"]
    evaluation_embedded_context = Counter(row["expected_context_match"] for row in evaluation_embedded)
    require(
        evaluation_embedded_context["mismatch"] >= 3,
        "Evaluation requires at least three embedded mismatch posters.",
        failures,
    )
    require(
        evaluation_embedded_context["match"] >= 2,
        "Evaluation requires at least two embedded match posters.",
        failures,
    )

    if failures:
        print("Iteration 2 dataset validation: FAIL")
        for failure in failures:
            print(f"- {failure}")
        return 1

    split_counts = Counter(row["split"] for row in rows)
    decode_counts = Counter(row["decode_expected"] for row in rows)
    print("Iteration 2 dataset validation: PASS")
    print(f"Rows: {len(rows)}")
    print(f"Splits: {dict(split_counts)}")
    print(f"Decode expectations: {dict(decode_counts)}")
    print(f"Evaluation payload types: {sorted(evaluation_types)}")
    print(f"Demo payload types: {sorted(demo_types)}")
    print(f"Evaluation embedded context: {dict(evaluation_embedded_context)}")
    print("base_case_id split leaks: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
