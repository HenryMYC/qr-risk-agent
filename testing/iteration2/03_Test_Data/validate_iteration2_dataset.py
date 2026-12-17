#!/usr/bin/env python3
"""Compatibility entry point for the original Iteration 2 structural check."""

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from tools.qr_eval.dataset import CSV, inventory_table, scan  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=CSV, help="CSV relative to repository root")
    parser.add_argument("--repo-root", type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        rows, snapshot = scan(args.repo_root, args.dataset)
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Iteration 2 dataset validation: FAIL\n- {exc}")
        return 1
    print("Iteration 2 dataset validation: PASS")
    print(f"Rows: {len(rows)}")
    print(inventory_table(snapshot["splits"]))
    print("Decode expectations:", dict(Counter(r["decode_expected"] for r in rows)))
    print("base_case_id split leaks: 0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
