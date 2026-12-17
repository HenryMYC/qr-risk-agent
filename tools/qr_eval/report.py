"""Denominators, abstentions and per-scenario differences for local QR runs."""

import json
from collections import Counter
from pathlib import Path

from .dataset import SPLITS, inventory_table, require

METRICS = ("contract", "decode", "content", "payload_type", "context", "risk", "binary")


def summarize(results):
    checks = {}
    for key in METRICS:
        outcomes = [case["checks"][key] for case in results if key in case["checks"]]
        checks[key] = {"matched": sum(outcomes), "total": len(outcomes)}
    binary = Counter()
    for case in results:
        if "binary" not in case["expected"]:
            continue
        expected, actual = case["expected"]["binary"], case["actual"].get("binary")
        if actual is None:
            binary["undecided_positive" if expected else "undecided_negative"] += 1
        elif actual == expected:
            binary["tp" if expected else "tn"] += 1
        else:
            binary["fn" if expected else "fp"] += 1
    web = {key: binary[key] for key in ("tp", "fn", "undecided_positive", "tn", "fp", "undecided_negative")}
    positives = web["tp"] + web["fn"] + web["undecided_positive"]
    negatives = web["tn"] + web["fp"] + web["undecided_negative"]
    web["positive_detection"] = web["tp"] / positives if positives else None
    web["false_positive_rate"] = web["fp"] / negatives if negatives else None
    posters = [r for r in results if r["expected"].get("context") in ("match", "mismatch")]
    return {
        "images": len(results), "bases": len({case["base_case_id"] for case in results}),
        "checks": checks, "web": web,
        "posters": {
            "total": len(posters),
            "matched": sum(r["checks"]["context"] for r in posters),
            "missed_mismatch": sum(r["expected"]["context"] == "mismatch" and not r["checks"]["context"]
                                   for r in posters),
            "false_alarm": sum(r["expected"]["context"] == "match" and r["actual"].get("context") == "mismatch"
                               for r in posters),
            "unassessed": sum(r["actual"].get("context") in (None, "not_assessed") for r in posters),
        },
        "ocr": dict(Counter(case["actual"]["ocr"] for case in results if "ocr" in case["actual"])),
        "differences": [case["case_id"] for case in results if not all(case["checks"].values())],
    }


def aggregate(results):
    return {"all selected": summarize(results), **{
        split: summarize([r for r in results if r["split"] == split])
        for split in SPLITS if any(r["split"] == split for r in results)
    }}


def ratio(check):
    return f"{check['matched']}/{check['total']}" if check["total"] else "N/A"


def markdown(report):
    info, cfg, data = report["code"], report["profile"], report["dataset"]
    # Saved JSON keys may be sorted. Display splits and failed checks in workflow order.
    groups = {key: report["summary"][key] for key in ("all selected", *SPLITS)
              if key in report["summary"]}
    rows = report["results"]
    summary = groups["all selected"]
    lines = [
        "# Offline QR evaluation", "",
        f"Run `{report['run_id']}` · {report['started_utc']} · selection `{report['selection']}`",
        f"Dataset `{data['version']}` · CSV `{data['csv_sha256'][:12]}` · labels `{data['labels_sha256'][:12]}`",
        f"Source `{info['source_sha256'][:12]}` · policy `{info['policy_sha256'][:12]}` · OCR `{cfg['ocr_engine'] or 'off'}`",
        "",
        "The local Agent runs without external reputation services, hosted models or browser navigation. "
        "A low score here cannot establish that a URL is safe.",
        "",
        "## Frozen dataset inventory", "", inventory_table(data["splits"]), "",
        "## Observed results", "",
        "Counts are matches / applicable images. Decode includes expected QR_NOT_FOUND errors. "
        "Content compares decoded bytes as UTF-8. Context includes neutral cases. "
        "Posters exclude neutral cases. Binary includes only Web images with a 0 or 1 label.",
        "",
        "| Selection | Contract | Decode | Content | Type | Context | Risk | Binary | Posters |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for split, value in groups.items():
        columns = [ratio(value["checks"][k]) for k in METRICS]
        lines.append("| " + " | ".join([split, *columns, ratio(value["posters"])]) + " |")
    lines += [
        "", "## Web binary decisions", "",
        "A missing prediction is counted separately. Positive detection includes undecided positives "
        "in the denominator. N/A means there are no labelled examples of that class.",
        "", "| Selection | TP | FN | Undecided + | TN | FP | Undecided − | Positive detection |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for split, value in groups.items():
        web = value["web"]
        rate = web["positive_detection"]
        label = "N/A" if rate is None else f"{rate:.1%}"
        cells = [str(web[k]) for k in ("tp", "fn", "undecided_positive", "tn", "fp", "undecided_negative")]
        lines.append("| " + " | ".join([split, *cells, label]) + " |")
    lines += ["", f"## Cases with differences ({len(summary['differences'])})", "",
              "Counts refer to image variants. Related variants share a base ID. "
              "A dash indicates a missing result or an unlabelled field.", "",
              "| Case | Base | Split | Differences | Risk expected → observed | Binary expected → observed |",
              "|---|---|---|---|---|---|"]
    for row in rows:
        failed = [key for key in METRICS if row["checks"].get(key) is False]
        if not failed:
            continue
        def pair(key):
            values = (row[src].get(key) for src in ("expected", "actual"))
            return " → ".join("–" if v is None else str(v) for v in values)
        lines.append(f"| {row['case_id']} | {row['base_case_id']} | {row['split']} | "
                     f"{', '.join(failed)} | {pair('risk')} | {pair('binary')} |")
    return "\n".join(lines) + "\n"


def save(folder: Path, report: dict):
    # Exclusive directory creation protects completed runs and concurrent writers.
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (folder / "report.md").write_text(markdown(report), encoding="utf-8")


def compare(before, after):
    """Keep changed inputs and labels out of comparable regressions."""
    left, right = [{r["case_id"]: r for r in item["results"]} for item in (before, after)]
    require(left and right, "Empty result set")
    changed = {"added": sorted(right.keys() - left.keys()), "removed": sorted(left.keys() - right.keys()),
               "image_or_group_changed": [], "labels_changed": [], "comparable": 0,
               "regressions": {}, "recoveries": {}, "output_changed": []}
    for key in sorted(left.keys() & right.keys()):
        old, new = left[key], right[key]
        different_input = any(old[k] != new[k] for k in ("image", "base_case_id", "split"))
        different_label = old["labels"] != new["labels"] or old["expected"] != new["expected"]
        if different_input:
            changed["image_or_group_changed"].append(key)
        if different_label:
            changed["labels_changed"].append(key)
        if different_input or different_label:
            continue
        changed["comparable"] += 1
        if old["actual"] != new["actual"]:
            changed["output_changed"].append(key)
        for metric in old["checks"].keys() & new["checks"].keys():
            if old["checks"][metric] != new["checks"][metric]:
                group = "recoveries" if new["checks"][metric] else "regressions"
                changed[group].setdefault(metric, []).append(key)
    changed["profile_changed"] = before["profile"] != after["profile"]
    changed["source_changed"] = before["code"]["source_sha256"] != after["code"]["source_sha256"]
    changed["policy_changed"] = before["code"]["policy_sha256"] != after["code"]["policy_sha256"]
    return changed
