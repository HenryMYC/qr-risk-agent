"""Validate and fingerprint a QR dataset without exporting raw inputs or notes."""

import csv
import hashlib
import io
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV = Path("data/dataset_iteration2.csv")
VERSIONS = ROOT / "data/versions"
SPLITS = ("development", "evaluation", "demo")
CONTEXTS = ("match", "mismatch", "neutral")
ACTIONS = {
    "web_url": "web_analysis",
    "payment": "payment_warning",
    "wechat_contact_card": "contact_warning",
    "app_deep_link": "no_execute",
    "plain_text": "display_only",
    "wifi": "wifi_warning",
    "unknown": "no_execute",
}
COLUMNS = (
    "case_id", "base_case_id", "image_path", "expected_raw_payload",
    "expected_payload_type", "expected_platform", "expected_scheme", "decode_expected",
    "classification_expected", "visual_context", "expected_context_match",
    "expected_action", "expected_indicators", "binary_label", "expected_risk_level",
    "image_condition", "split", "source", "notes",
)
LABELS = COLUMNS[3:15]
CONDITIONS = {"clean", "embedded", "rotated", "blurred", "perspective", "low_res", "decode_failure"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def digest(obj) -> str:
    return sha(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value: str) -> str:
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value), "Invalid identifier")
    return value


def image_path(root: Path, row: dict) -> Path:
    relative = Path(row["image_path"])
    path = (root / relative).resolve()
    require(not relative.is_absolute() and path.is_relative_to(root.resolve() / "data"),
            f"{row['case_id']}: image outside data/")
    require(path.is_file() and path.suffix.lower() in {".png", ".jpg", ".jpeg"},
            f"{row['case_id']}: missing or unsupported image")
    return path


def validate_row(row: dict) -> None:
    case = identifier(row["case_id"])
    identifier(row["base_case_id"])
    kind = row["expected_payload_type"]
    ctx = row["expected_context_match"]
    condition = row["image_condition"]
    require(row["split"] in SPLITS, f"{case}: unknown split")
    require(condition in CONDITIONS, f"{case}: unknown image condition")
    require(row["source"].strip(), f"{case}: source required")
    require(row["decode_expected"] in {"success", "failure"}, f"{case}: invalid decode status")
    require(row["expected_risk_level"] in {"high", "medium", "low", "unknown"},
            f"{case}: invalid risk level")
    require(row["binary_label"] in ({"", "0", "1"} if kind == "web_url" else {""}),
            f"{case}: invalid binary label (Web only)")
    if condition == "embedded":
        require(ctx in {"match", "mismatch"} and row["visual_context"].strip()
                and row["visual_context"] != "Neutral background", f"{case}: missing poster label")
    else:
        require(ctx == "neutral" and row["visual_context"] == "Neutral background",
                f"{case}: non-poster must be neutral")
    if row["decode_expected"] == "failure":
        # Some failure variants retain the original payload for provenance only.
        require(condition == "decode_failure" and not kind
                and row["classification_expected"] == "not_run"
                and row["expected_action"] == "qr_not_found"
                and row["expected_risk_level"] == "unknown",
                f"{case}: inconsistent decode failure")
    else:
        require(condition != "decode_failure" and row["expected_raw_payload"].strip()
                and kind in ACTIONS and row["expected_action"] == ACTIONS[kind],
                f"{case}: missing payload or invalid type/action")
        require(row["classification_expected"] == ("unknown" if kind == "unknown" else "success"),
                f"{case}: classification inconsistent with payload type")


def inventory(rows: list[dict]) -> dict:
    counts = {}
    for split in SPLITS:
        part = [row for row in rows if row["split"] == split]
        types = Counter(row["expected_payload_type"] for row in part if row["expected_payload_type"])
        context = Counter(row["expected_context_match"] for row in part)
        labels = Counter(row["binary_label"] for row in part if row["expected_payload_type"] == "web_url")
        require(part, f"Empty split: {split}")
        if split in ("evaluation", "demo"):
            require(set(types) == set(ACTIONS), f"{split} must cover all seven payload types")
        if split == "evaluation":
            require(context["mismatch"] >= 3 and context["match"] >= 2,
                    "Evaluation requires >=3 mismatch and >=2 match posters")
        counts[split] = {
            "images": len(part), "bases": len({row["base_case_id"] for row in part}),
            "decode_failures": len(part) - sum(types.values()),
            "context": {key: context[key] for key in CONTEXTS},
            "types": dict(types),
            "web_labels": {"positive": labels["1"], "negative": labels["0"], "missing": labels[""]},
        }
    return counts


def scan(root=ROOT, dataset=CSV):
    raw = (root / dataset).read_bytes()
    reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    require(sorted(reader.fieldnames or []) == sorted(COLUMNS), "Unexpected or duplicate CSV columns")
    rows = list(reader)
    cases, owners = {}, {}
    for number, row in enumerate(rows, 2):
        require(None not in row and None not in row.values(), f"Malformed CSV row {number}")
        validate_row(row)
        case, split = row["case_id"], row["split"]
        require(case not in cases, f"Duplicate case_id: {case}")
        image = sha(image_path(root, row).read_bytes())
        for kind, key in [("base_case_id", row["base_case_id"]), ("image", image),
                          ("payload", row["expected_raw_payload"].strip())]:
            if key:
                require(owners.setdefault((kind, key), split) == split,
                        f"{case}: {kind} split leakage")
        cases[case] = {
            "base": row["base_case_id"], "split": split, "image": image,
            "labels": digest({field: row[field] for field in LABELS}),
        }
    return rows, {
        "format": 1, "csv_sha256": sha(raw),
        "images_sha256": digest({k: v["image"] for k, v in cases.items()}),
        "labels_sha256": digest({k: v["labels"] for k, v in cases.items()}),
        "splits": inventory(rows), "cases": cases,
    }


def changes(before, after):
    old, new = before["cases"], after["cases"]
    common = old.keys() & new.keys()
    return {
        "added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
        "images": sorted(k for k in common if old[k]["image"] != new[k]["image"]),
        "labels": sorted(k for k in common if old[k]["labels"] != new[k]["labels"]),
        "groups": sorted(k for k in common if any(old[k][f] != new[k][f] for f in ("base", "split"))),
        "csv_changed": before["csv_sha256"] != after["csv_sha256"],
    }


def freeze(folder: Path, snapshot: dict, version: str, reason: str) -> Path:
    require(reason.strip(), "A change reason is required")
    path = folder / f"{identifier(version)}.json"
    folder.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump({"version": version, "reason": reason, **snapshot}, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return path


def load(folder: Path, version=None) -> dict:
    version = version or (folder / "CURRENT").read_text(encoding="utf-8").strip()
    manifest = json.loads((folder / f"{identifier(version)}.json").read_text(encoding="utf-8"))
    require(manifest["version"] == version, "Manifest identifier does not match filename")
    return manifest


def verify(frozen: dict, actual: dict) -> None:
    expected = {k: v for k, v in frozen.items() if k not in {"version", "reason"}}
    if expected != actual:
        raise ValueError("Dataset drift: " + json.dumps(changes(frozen, actual)))


def inventory_table(summary):
    lines = ["| Split | Bases | Images | Decode failures | Match | Mismatch | Neutral |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for split in SPLITS:
        item = summary[split]
        values = [split, item["bases"], item["images"], item["decode_failures"],
                  *(item["context"][key] for key in CONTEXTS)]
        lines.append("| " + " | ".join(map(str, values)) + " |")
    return "\n".join(lines)
