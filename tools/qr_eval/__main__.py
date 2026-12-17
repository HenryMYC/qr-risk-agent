"""Validate, freeze and evaluate local QR datasets. No remote APIs are used."""

import argparse
import csv
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from . import dataset, report


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="action", required=True)
    for action in ("check", "diff", "freeze", "run"):
        command = commands.add_parser(action)
        command.add_argument("--version", required=action == "freeze",
                             help="Dataset snapshot name (defaults to data/versions/CURRENT)")
        if action == "freeze":
            command.add_argument("--reason", required=True)
        if action == "diff":
            command.add_argument("--to", help="Second frozen version (defaults to working data)")
        if action == "run":
            command.add_argument("--split", choices=("all", *dataset.SPLITS), default="evaluation")
            command.add_argument("--ocr", choices=("off", "tesseract"), default="tesseract")
            command.add_argument("--out", type=Path, help="New run directory, must not exist")
            command.add_argument("--strict", action="store_true", help="Exit 2 on any difference")
    comparison = commands.add_parser("compare")
    comparison.add_argument("before", type=Path, help="First run directory")
    comparison.add_argument("after", type=Path, help="Second run directory")
    return cli


def run(args, frozen, rows):
    from .runner import code_info, evaluate, profile

    started = datetime.now(timezone.utc)
    run_id = started.strftime("%Y%m%dT%H%M%SZ-") + uuid4().hex[:8]
    folder = args.out or dataset.ROOT / ".local/qr-eval" / run_id
    dataset.require(not folder.exists(), f"Existing output directory: {folder}")
    selection = [r for r in rows if args.split in ("all", r["split"])]
    config = profile(args.ocr)
    code = code_info()
    results = evaluate(selection, frozen, args.ocr)
    for case in results:
        pinned = frozen["cases"][case["case_id"]]
        case.update(image=pinned["image"], labels=pinned["labels"])
    summary = report.aggregate(results)
    report.save(folder, {
        "run_id": run_id, "started_utc": started.isoformat(), "selection": args.split,
        "profile": config, "code": code, "dataset": {k: v for k, v in frozen.items() if k != "cases"},
        "results": results, "summary": summary,
    })
    overall = summary["all selected"]
    print(folder / "report.md")
    print(" ".join(f"{k}={report.ratio(overall['checks'][k])}" for k in report.METRICS))
    print(f"Web FN={overall['web']['fn']}, undecided positives={overall['web']['undecided_positive']}")
    print(f"Images with differences: {len(overall['differences'])}/{len(results)}")
    if config["ocr"] == "tesseract" and overall["ocr"].get("unavailable", 0):
        print("OCR unavailable for one or more images. See report.", file=sys.stderr)
        return 2
    if not all(r["checks"]["contract"] and r["checks"]["decode"] for r in results):
        return 2
    return 2 if args.strict and overall["differences"] else 0


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        if args.action == "compare":
            runs = [json.loads((p / "report.json").read_text(encoding="utf-8"))
                    for p in (args.before, args.after)]
            print(json.dumps(report.compare(*runs), indent=2, sort_keys=True))
            return 0
        if args.action == "diff":
            old = dataset.load(dataset.VERSIONS, args.version)
            new = dataset.load(dataset.VERSIONS, args.to) if args.to else dataset.scan()[1]
            print(json.dumps(dataset.changes(old, new), indent=2))
            return 0
        rows, snapshot = dataset.scan()
        if args.action == "freeze":
            print(dataset.freeze(dataset.VERSIONS, snapshot, args.version, args.reason))
            return 0
        frozen = dataset.load(dataset.VERSIONS, args.version)
        dataset.verify(frozen, snapshot)
        if args.action == "run":
            return run(args, frozen, rows)
        print(f"Verified {frozen['version']} · {len(rows)} images · CSV {snapshot['csv_sha256']}")
        print(dataset.inventory_table(snapshot["splits"]))
        return 0
    except (ValueError, OSError, KeyError, csv.Error, subprocess.SubprocessError) as exc:
        print(f"QR evaluation error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
