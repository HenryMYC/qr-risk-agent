import json
import socket
from copy import deepcopy

import pytest

from tools.qr_eval import dataset as ds, report, runner
from tools.qr_eval.__main__ import main


def test_metrics_keep_abstentions_and_empty_classes_visible():
    cases = []
    for i, verdict in enumerate([1, 0, None]):
        cases.append({
            "case_id": str(i), "base_case_id": "same", "expected": {"binary": 1},
            "actual": {"binary": verdict}, "checks": {"binary": verdict == 1},
        })
    totals = report.summarize(cases)
    assert totals["bases"] == 1 and totals["images"] == 3
    assert totals["web"]["positive_detection"] == pytest.approx(1 / 3)
    assert totals["web"]["false_positive_rate"] is None
    assert totals["web"]["undecided_positive"] == 1
    assert totals["web"]["fn"] == 1
    assert totals["checks"]["binary"] == {"matched": 1, "total": 3}


def test_unexpected_422_stays_in_applicable_denominators():
    row = {"case_id": "X", "base_case_id": "X", "split": "evaluation",
           "decode_expected": "success", "expected_context_match": "mismatch", "binary_label": "1",
           "expected_payload_type": "web_url", "expected_raw_payload": "private",
           "expected_risk_level": "high"}
    scored = runner.score(row, {"http": 422, "error": "QR_NOT_FOUND"}, None)
    summary = report.summarize([scored])
    assert summary["posters"]["missed_mismatch"] == 1
    assert summary["checks"]["context"] == {"matched": 0, "total": 1}
    assert summary["checks"]["risk"]["total"] == 1
    assert summary["web"]["undecided_positive"] == 1
    assert "private" not in json.dumps(scored)


def test_offline_requests_only_use_images(monkeypatch):
    def fail_network(*args, **kwargs):
        pytest.fail("Evaluation attempted network access")

    monkeypatch.setattr(socket, "getaddrinfo", fail_network)
    monkeypatch.setattr(socket.socket, "connect", fail_network)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "unused-sentinel")
    rows, snapshot = ds.scan()
    sample = [next(r for r in rows if r["expected_payload_type"] == t)
              for t in [*ds.ACTIONS, ""]]
    results = runner.evaluate(sample, snapshot, "off")
    assert len(results) == 8
    for case, row in zip(results, sample):
        assert case["checks"]["decode"]
        assert "unused-sentinel" not in json.dumps(case)
        if row["decode_expected"] == "success":
            assert case["actual"]["ocr"] == "unavailable"
            assert case["actual"]["context"] == "not_assessed"
            assert case["checks"]["content"] and case["checks"]["payload_type"]
        else:
            assert case["actual"]["error"] == "QR_NOT_FOUND"
            assert "risk" not in case["checks"]
    # Poison a label. The prediction cannot change just because the oracle changed.
    changed = dict(sample[1], expected_risk_level="high", visual_context="ignored annotation")
    assert runner.evaluate([changed], snapshot, "off")[0]["actual"] == results[1]["actual"]


def test_ocr_off_run_records_scope_and_cannot_replace_a_run(tmp_path):
    out = tmp_path / "eval"
    args = ["run", "--split", "evaluation", "--ocr", "off", "--out", str(out)]
    assert main([*args, "--strict"]) == 2
    original = (out / "report.json").read_text(encoding="utf-8")
    result = json.loads(original)
    assert result["profile"]["external_providers"] is False
    count = result["summary"]["evaluation"]
    assert count["web"]["positive_detection"] is None
    assert count["posters"]["total"] == count["posters"]["unassessed"]
    assert "expected_raw_payload" not in original and "ocr_text" not in original
    assert (out / "report.md").read_text(encoding="utf-8") == report.markdown(result)
    assert main(args) == 1
    assert (out / "report.json").read_text() == original


def test_changed_labels_and_images_are_excluded_from_improvements():
    cases = [{"case_id": key, "base_case_id": key, "image": "image", "labels": "v1",
              "actual": {}, "expected": {}, "split": "evaluation", "checks": {"risk": False}}
             for key in ("edited", "replaced", "same")]
    before = {"results": cases, "profile": {}, "code": {"source_sha256": "a", "policy_sha256": "p"}}
    after = deepcopy(before)
    after["results"][0]["labels"] = "v2"
    after["results"][1]["image"] = "new"
    for case in after["results"]:
        case["checks"]["risk"] = True
    changes = report.compare(before, after)
    assert changes["labels_changed"] == ["edited"]
    assert changes["image_or_group_changed"] == ["replaced"]
    assert changes["recoveries"]["risk"] == ["same"]
