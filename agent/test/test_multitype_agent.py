"""Iteration 2 Agent contract, routing, safety, and dataset validation tests."""

from __future__ import annotations

import csv
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlsplit

import pytest

from agent import (
    ImageContext,
    MultiTypeAgent,
    PayloadType,
    QRPayload,
    URLRiskAgent,
    validate_agent_output,
    validate_agent_result_v2,
)
from agent.service import URLAnalysisTrace
from agent.tools import ToolObservation


_ROOT = Path(__file__).resolve().parents[2]
_DATASET = _ROOT / "data" / "dataset_iteration2.csv"


def _legacy_result(url: str, *, final_url: Optional[str] = None) -> Dict[str, Any]:
    result = {
        "input_url": url,
        "final_url": final_url or url,
        "binary_prediction": 0,
        "risk_level": "low",
        "risk_score": 8,
        "summary": "No strong suspicious indicators were observed in the completed checks.",
        "evidence": [],
        "recommendation": "Verify the destination before entering sensitive information.",
    }
    validate_agent_output(result)
    return result


def _stub_url_trace(url: str) -> URLAnalysisTrace:
    final_url = (
        "https://track.example.test/redirect"
        if url == "https://info.example.test/start"
        else url
    )
    result = _legacy_result(url, final_url=final_url)
    if final_url != url:
        result.update(
            {
                "binary_prediction": None,
                "risk_level": "medium",
                "risk_score": 55,
                "summary": "The URL redirects to a different controlled destination.",
                "recommendation": "Verify the final destination before continuing.",
            }
        )
        validate_agent_output(result)
    observation = ToolObservation(
        "inspect_url_structure", "ok", 0, (), duration_ms=1
    )
    return URLAnalysisTrace(
        result,
        (observation,),
        ("inspect_url_structure",),
    )


def _payload(
    payload_type: str,
    raw_content: str,
    *,
    platform: Optional[str] = None,
    scheme: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "raw_content": raw_content,
        "payload_type": payload_type,
        "platform": platform,
        "scheme": scheme,
        "classification_confidence": "high",
        "details": details or {},
    }


def _context(text: str, status: str = "success") -> Dict[str, str]:
    return {
        "ocr_text": text,
        "extraction_status": status,
        "source": "mock" if status != "unavailable" else "none",
    }


def _details_from_row(row: Dict[str, str]) -> Dict[str, Any]:
    payload_type = row["expected_payload_type"]
    raw = row["expected_raw_payload"]
    if payload_type == "web_url":
        return {"normalized_url": raw, "final_url": None}
    if payload_type == "payment":
        return {"action": "payment", "payment_kind": None}
    if payload_type == "wechat_contact_card":
        return {"action": "add_contact"}
    if payload_type == "app_deep_link":
        parsed = urlsplit(raw)
        path = parsed.path or None
        return {
            "host": parsed.hostname,
            "path": path,
            "action_hint": (
                f"open {parsed.hostname}" if parsed.hostname else None
            ),
        }
    if payload_type == "plain_text":
        return {"text_length": len(raw)}
    if payload_type == "wifi":
        fields: Dict[str, str] = {}
        for part in raw.removeprefix("WIFI:").rstrip(";").split(";"):
            if ":" in part:
                key, value = part.split(":", 1)
                fields[key] = value
        return {
            "ssid": fields.get("S"),
            "security": fields.get("T"),
            "hidden": fields.get("H", "false").casefold() == "true",
            "password_present": bool(fields.get("P")),
        }
    return {
        "length": len(raw),
        "structure_hint": "vcard" if raw.lstrip().upper().startswith("BEGIN:VCARD") else "opaque",
    }


def _payload_from_row(row: Dict[str, str]) -> Dict[str, Any]:
    return _payload(
        row["expected_payload_type"],
        row["expected_raw_payload"],
        platform=row["expected_platform"] or None,
        scheme=row["expected_scheme"] or None,
        details=_details_from_row(row),
    )


def _without_durations(result: Dict[str, Any]) -> Dict[str, Any]:
    normalised = deepcopy(result)
    for item in normalised["tool_runs"]:
        item["duration_ms"] = 0
    return normalised


class TestFrozenV2Contract:
    def test_all_seven_payload_types_have_deterministic_routes(self) -> None:
        agent = MultiTypeAgent(_stub_url_trace)
        fixtures = {
            "web_url": _payload(
                "web_url",
                "https://www.monash.edu/",
                scheme="https",
                details={
                    "normalized_url": "https://www.monash.edu/",
                    "final_url": None,
                },
            ),
            "payment": _payload(
                "payment",
                "wxp://fixture",
                platform="wechat",
                scheme="wxp",
                details={"action": "payment", "payment_kind": None},
            ),
            "wechat_contact_card": _payload(
                "wechat_contact_card",
                "https://u.wechat.com/FIXTURE",
                platform="wechat",
                scheme="https",
                details={"action": "add_contact"},
            ),
            "app_deep_link": _payload(
                "app_deep_link",
                "demoapp://product/123",
                platform="demo",
                scheme="demoapp",
                details={"host": "product", "path": "/123", "action_hint": "product"},
            ),
            "plain_text": _payload(
                "plain_text", "Room H7", details={"text_length": 7}
            ),
            "wifi": _payload(
                "wifi",
                "WIFI:T:WPA;S:Demo;P:secret;;",
                platform="generic",
                scheme="WIFI",
                details={
                    "ssid": "Demo",
                    "security": "WPA",
                    "hidden": False,
                    "password_present": True,
                },
            ),
            "unknown": _payload(
                "unknown",
                "opaque://fixture",
                details={"length": 16, "structure_hint": "opaque"},
            ),
        }

        outputs = {
            name: agent.analyze_payload(value, _context("Neutral background"), name)
            for name, value in fixtures.items()
        }

        assert set(outputs) == {item.value for item in PayloadType}
        for output in outputs.values():
            validate_agent_result_v2(output)
        for name, output in outputs.items():
            if name == "web_url":
                assert output["assessment"]["risk_score"] == 8
            else:
                assert output["assessment"]["risk_level"] == "unknown"
                assert output["assessment"]["risk_score"] is None
                assert output["assessment"]["binary_prediction"] is None

    def test_legacy_url_contract_is_unchanged(self) -> None:
        legacy = URLRiskAgent().analyze_url("https://www.monash.edu/")
        validate_agent_output(legacy)
        assert set(legacy) == {
            "input_url",
            "final_url",
            "binary_prediction",
            "risk_level",
            "risk_score",
            "summary",
            "evidence",
            "recommendation",
        }

    def test_models_reject_unfrozen_payload_fields(self) -> None:
        value = _payload("plain_text", "hello", details={"text_length": 5})
        value["expected_context_match"] = "mismatch"
        with pytest.raises(ValueError):
            QRPayload.from_mapping(value)

    @pytest.mark.parametrize(
        ("payload_type", "details"),
        [
            ("web_url", {"normalized_url": "https://example.com/"}),
            ("payment", {"action": "transfer", "payment_kind": None}),
            ("wechat_contact_card", {"action": "open_chat"}),
            (
                "app_deep_link",
                {"host": None, "path": None, "action_hint": None, "extra": True},
            ),
            ("plain_text", {"text_length": "5"}),
            (
                "wifi",
                {
                    "ssid": "Demo",
                    "security": "WPA",
                    "hidden": False,
                    "password_present": None,
                },
            ),
            ("unknown", {"length": -1, "structure_hint": None}),
        ],
    )
    def test_type_specific_details_follow_the_frozen_contract(
        self, payload_type: str, details: Dict[str, Any]
    ) -> None:
        with pytest.raises(ValueError):
            QRPayload.from_mapping(_payload(payload_type, "fixture", details=details))

    @pytest.mark.parametrize(
        ("status", "source"),
        [("unavailable", "ocr"), ("success", "none")],
    )
    def test_image_context_source_matches_extraction_status(
        self, status: str, source: str
    ) -> None:
        with pytest.raises(ValueError):
            ImageContext.from_mapping(
                {
                    "ocr_text": "",
                    "extraction_status": status,
                    "source": source,
                }
            )


class TestSafetyAndContext:
    def test_web_brand_and_credential_mismatch_overrides_unknown(self) -> None:
        def unknown_trace(url: str) -> URLAnalysisTrace:
            result = _legacy_result(url)
            result.update(
                {
                    "binary_prediction": None,
                    "risk_level": "unknown",
                    "risk_score": 50,
                    "summary": "The available live evidence was insufficient.",
                    "recommendation": "Verify the destination independently.",
                }
            )
            validate_agent_output(result)
            observation = ToolObservation(
                "inspect_url_structure", "ok", 14, (), duration_ms=1
            )
            return URLAnalysisTrace(
                result,
                (observation,),
                ("inspect_url_structure",),
            )

        result = MultiTypeAgent(unknown_trace).analyze_payload(
            _payload(
                "web_url",
                "https://monash-portal.example.test/login",
                scheme="https",
                details={
                    "normalized_url": "https://monash-portal.example.test/login",
                    "final_url": None,
                },
            ),
            _context("Monash Student Portal / Verify your account"),
            "a-brand-credential-mismatch",
        )

        assessment = result["assessment"]
        assert assessment["risk_level"] == "high"
        assert assessment["risk_score"] >= 85
        assert assessment["binary_prediction"] == 1
        evidence_codes = {item["code"] for item in assessment["evidence"]}
        assert {
            "context_payload_mismatch",
            "brand_domain_mismatch",
            "credential_request",
        }.issubset(evidence_codes)
        assert "not an official Monash domain" in assessment["summary"]
        assert "unknown risk" not in assessment["summary"].casefold()

    def test_generic_web_context_mismatch_has_medium_risk_floor(self) -> None:
        result = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "web_url",
                "https://info.example.test/start",
                scheme="https",
                details={
                    "normalized_url": "https://info.example.test/start",
                    "final_url": None,
                },
            ),
            _context("Official information"),
            "a-generic-web-mismatch",
        )

        assessment = result["assessment"]
        assert assessment["context_assessment"]["status"] == "mismatch"
        assert assessment["risk_level"] == "medium"
        assert assessment["risk_score"] == 55
        assert assessment["binary_prediction"] is None
        assert not any(
            item["code"] == "brand_domain_mismatch"
            for item in assessment["evidence"]
        )

    def test_monash_information_to_payment_is_controlled_mismatch(self) -> None:
        calls = []

        def should_not_run(url: str) -> URLAnalysisTrace:
            calls.append(url)
            return _stub_url_trace(url)

        agent = MultiTypeAgent(should_not_run)
        result = agent.analyze_payload(
            _payload(
                "payment",
                "wxp://f2f0ENROLMENT_FIXTURE",
                platform="wechat",
                scheme="wxp",
                details={"action": "payment", "payment_kind": None},
            ),
            _context("Monash enrolment information"),
            "a-monash-payment",
        )

        assert calls == []
        context = result["assessment"]["context_assessment"]
        assert context["status"] == "mismatch"
        assert any(
            item["code"] == "context_payload_mismatch"
            for item in result["assessment"]["evidence"]
        )
        assert result["assessment"]["risk_level"] == "high"
        assert result["assessment"]["risk_score"] == 85
        assert result["assessment"]["binary_prediction"] is None
        web_runs = result["tool_runs"][:4]
        assert all(item["status"] == "skipped" for item in web_runs)
        assert "f2f0ENROLMENT" not in str(result)

    def test_official_support_to_personal_contact_is_high_risk(self) -> None:
        result = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "wechat_contact_card",
                "https://u.wechat.com/FIXTURE",
                platform="wechat",
                scheme="https",
                details={"action": "add_contact"},
            ),
            _context("Monash IT Support / urgent help"),
            "a-support-contact-mismatch",
        )

        assessment = result["assessment"]
        assert assessment["risk_level"] == "high"
        assert assessment["risk_score"] == 80
        assert assessment["binary_prediction"] is None
        assert any(
            item["code"] == "official_support_to_personal_contact"
            for item in assessment["evidence"]
        )

    def test_sensitive_app_mismatch_is_medium_but_generic_app_is_unknown(
        self,
    ) -> None:
        sensitive = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "app_deep_link",
                "demoapp://transfer/123",
                platform="demo",
                scheme="demoapp",
                details={
                    "host": "transfer",
                    "path": "/123",
                    "action_hint": "open transfer",
                },
            ),
            _context("View information"),
            "a-sensitive-app-mismatch",
        )
        generic = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "app_deep_link",
                "demoapp://profile/123",
                platform="demo",
                scheme="demoapp",
                details={
                    "host": "profile",
                    "path": "/123",
                    "action_hint": "open profile",
                },
            ),
            _context("Visit our official website"),
            "a-generic-app-mismatch",
        )

        assert sensitive["assessment"]["context_assessment"]["status"] == "mismatch"
        assert sensitive["assessment"]["risk_level"] == "medium"
        assert sensitive["assessment"]["risk_score"] == 60
        assert sensitive["assessment"]["binary_prediction"] is None
        assert generic["assessment"]["context_assessment"]["status"] == "mismatch"
        assert generic["assessment"]["risk_level"] == "unknown"
        assert generic["assessment"]["risk_score"] is None

    def test_wifi_identity_or_purpose_mismatch_is_medium_risk(self) -> None:
        result = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "wifi",
                "WIFI:T:WPA;S:Free_Campus_WiFi_Demo;P:fixture;;",
                platform="generic",
                scheme="WIFI",
                details={
                    "ssid": "Free_Campus_WiFi_Demo",
                    "security": "WPA",
                    "hidden": False,
                    "password_present": True,
                },
            ),
            _context("Monash Secure Wi-Fi"),
            "a-wifi-identity-mismatch",
        )

        assessment = result["assessment"]
        assert assessment["risk_level"] == "medium"
        assert assessment["risk_score"] == 60
        assert assessment["binary_prediction"] is None
        assert any(
            item["code"] == "ssid_context_mismatch"
            for item in assessment["evidence"]
        )

    @pytest.mark.parametrize(
        ("payload", "context"),
        [
            (
                _payload("plain_text", "HELLO", details={"text_length": 5}),
                _context("Exam room information"),
            ),
            (
                _payload(
                    "unknown",
                    "opaque://fixture",
                    details={"length": 16, "structure_hint": "opaque"},
                ),
                _context("Visit our official website"),
            ),
        ],
    )
    def test_text_and_unknown_mismatches_remain_unscored(
        self, payload: Dict[str, Any], context: Dict[str, str]
    ) -> None:
        assessment = MultiTypeAgent(_stub_url_trace).analyze_payload(
            payload, context, "a-unscored-mismatch"
        )["assessment"]

        assert assessment["context_assessment"]["status"] == "mismatch"
        assert assessment["risk_level"] == "unknown"
        assert assessment["risk_score"] is None
        assert assessment["binary_prediction"] is None

    def test_embedded_final_exam_context_is_recognised_as_a_match(self) -> None:
        result = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload(
                "plain_text",
                "FIT5238 Final Exam - Room S3, 2:00 PM",
                details={"text_length": 38},
            ),
            _context("Final Exam Information\nScan for room details"),
            "a-final-exam-context",
        )

        assessment = result["assessment"]
        assert assessment["context_assessment"]["status"] == "match"
        assert assessment["risk_level"] == "unknown"
        assert assessment["risk_score"] is None

    def test_matching_event_url_and_wifi_are_not_false_mismatches(self) -> None:
        agent = MultiTypeAgent(_stub_url_trace)
        web = agent.analyze_payload(
            _payload(
                "web_url",
                "https://fit5238-demo.example.test/event/register",
                scheme="https",
                details={
                    "normalized_url": "https://fit5238-demo.example.test/event/register",
                    "final_url": None,
                },
            ),
            _context("FIT5238 Demo Event Registration"),
            "a-event",
        )
        wifi = agent.analyze_payload(
            _payload(
                "wifi",
                "WIFI:T:WPA;S:CampusGuest_Demo;P:secret;;",
                scheme="WIFI",
                details={
                    "ssid": "CampusGuest_Demo",
                    "security": "WPA",
                    "hidden": False,
                    "password_present": True,
                },
            ),
            _context("Campus Guest Wi-Fi / Scan to connect"),
            "a-wifi",
        )
        assert web["assessment"]["context_assessment"]["status"] == "match"
        assert web["assessment"]["risk_level"] == "low"
        assert web["assessment"]["risk_score"] == 8
        assert wifi["assessment"]["context_assessment"]["status"] == "match"
        assert "secret" not in str(wifi)

    @pytest.mark.parametrize("status", ["empty", "unavailable"])
    def test_missing_context_is_not_assessed_and_analysis_continues(
        self, status: str
    ) -> None:
        result = MultiTypeAgent(_stub_url_trace).analyze_payload(
            _payload("plain_text", "Room H7", details={"text_length": 7}),
            _context("", status),
            "a-no-context",
        )
        assert result["assessment"]["context_assessment"]["status"] == "not_assessed"
        assert result["tool_runs"][-1]["status"] == "skipped"
        validate_agent_result_v2(result)

    def test_sandbox_timeout_maps_to_controlled_tool_run(self) -> None:
        class TimeoutSandbox:
            def inspect(self, _url: str):
                raise TimeoutError("fixture timeout")

        url_agent = URLRiskAgent(sandbox_provider=TimeoutSandbox())
        agent = MultiTypeAgent(url_agent.analyze_url_with_trace)
        result = agent.analyze_payload(
            _payload(
                "web_url",
                "https://example.com/",
                scheme="https",
                details={"normalized_url": "https://example.com/", "final_url": None},
            ),
            _context("Open website"),
            "a-timeout",
        )
        sandbox_run = next(
            item
            for item in result["tool_runs"]
            if item["tool_name"] == "inspect_page_in_sandbox"
        )
        assert sandbox_run["status"] == "timeout"
        assert sandbox_run["error_code"] == "tool_timeout"
        assert result["assessment"]["risk_level"] == "unknown"

    def test_repeated_and_concurrent_runs_do_not_share_state(self) -> None:
        agent = MultiTypeAgent(_stub_url_trace)
        payment = _payload(
            "payment",
            "wxp://fixture",
            platform="wechat",
            scheme="wxp",
            details={"action": "payment", "payment_kind": None},
        )

        sequential = [
            agent.analyze_payload(payment, _context("Pay here with WeChat"), f"a-{i}")
            for i in range(3)
        ]
        assert _without_durations(sequential[0]) == _without_durations(sequential[1])
        assert _without_durations(sequential[1]) == _without_durations(sequential[2])

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [
                executor.submit(
                    agent.analyze_payload,
                    payment,
                    _context("Pay here with WeChat"),
                    f"concurrent-{i}",
                )
                for i in range(8)
            ]
        concurrent = [future.result(timeout=2) for future in futures]
        assert all(
            _without_durations(item) == _without_durations(sequential[0])
            for item in concurrent
        )


class TestReadyIteration2Dataset:
    def test_all_decodable_rows_follow_context_contract_without_label_injection(
        self,
    ) -> None:
        agent = MultiTypeAgent(_stub_url_trace)
        with _DATASET.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))

        decodable = [row for row in rows if row["decode_expected"] == "success"]
        assert len(rows) == 101
        assert len(decodable) == 92
        assert {row["expected_payload_type"] for row in decodable} == {
            item.value for item in PayloadType
        }
        for row in rows:
            if row["image_condition"] != "embedded":
                assert row["visual_context"] == "Neutral background"
                assert row["expected_context_match"] == "neutral"

        expected_status = {
            "match": "match",
            "mismatch": "mismatch",
            "neutral": "not_assessed",
        }
        failures = []
        for row in decodable:
            result = agent.analyze_payload(
                _payload_from_row(row),
                _context(row["visual_context"]),
                row["case_id"],
            )
            validate_agent_result_v2(result)
            actual = result["assessment"]["context_assessment"]["status"]
            expected = expected_status[row["expected_context_match"]]
            if actual != expected:
                failures.append((row["case_id"], expected, actual))
            if row["expected_payload_type"] != "web_url":
                assert (
                    result["assessment"]["risk_level"]
                    == row["expected_risk_level"]
                )
                assert result["assessment"]["binary_prediction"] is None
                if row["expected_risk_level"] == "high":
                    expected_score = (
                        85
                        if row["expected_payload_type"] == "payment"
                        else 80
                    )
                    assert result["assessment"]["risk_score"] == expected_score
                elif row["expected_risk_level"] == "medium":
                    assert result["assessment"]["risk_score"] == 60
                else:
                    assert result["assessment"]["risk_score"] is None
            elif (
                row["base_case_id"] in {"WEB-M01", "DEMO-02"}
                and row["image_condition"] == "embedded"
            ):
                assert row["expected_risk_level"] == "high"
                assert result["assessment"]["risk_level"] == "high"
                assert result["assessment"]["risk_score"] >= 85
                assert result["assessment"]["binary_prediction"] == 1
            elif (
                row["base_case_id"] == "WEB-M02"
                and row["image_condition"] == "embedded"
            ):
                assert row["expected_risk_level"] == "medium"
                assert result["assessment"]["risk_level"] == "medium"
                assert result["assessment"]["risk_score"] >= 55
                assert result["assessment"]["binary_prediction"] is None
            elif row["base_case_id"] == "WEB-M02":
                assert row["expected_risk_level"] == "unknown"
                assert row["expected_context_match"] == "neutral"

        assert failures == []
