import pytest

from app.contracts.models_v2 import ClassificationConfidence, PayloadType
from app.services.payload_classifier import classify_payload


@pytest.mark.parametrize(
    ("raw", "payload_type", "platform", "scheme"),
    [
        ("https://www.monash.edu/study", PayloadType.WEB_URL, "generic", "https"),
        ("wxp://f2f0DEMO_ENROL_2026", PayloadType.PAYMENT, "wechat", "wxp"),
        (
            "https://qr.alipay.com/FKX0TESTONLY2026",
            PayloadType.PAYMENT,
            "alipay",
            "https",
        ),
        (
            "https://u.wechat.com/FIT5238TESTCONTACT001",
            PayloadType.WECHAT_CONTACT_CARD,
            "wechat",
            "https",
        ),
        ("demoapp://product/123", PayloadType.APP_DEEP_LINK, "demo", "demoapp"),
        ("weixin://dl/scan", PayloadType.APP_DEEP_LINK, "wechat", "weixin"),
        ("FIT5238 Workshop - Room H7", PayloadType.PLAIN_TEXT, "generic", None),
        ("WIFI:T:WPA;S:DemoConference;P:FakePassword123;;", PayloadType.WIFI, "generic", "WIFI"),
        ("custom-opaque://X81729", PayloadType.UNKNOWN, "unknown", "custom-opaque"),
        ("RISKTEST|A83F19|XZ02|8893", PayloadType.UNKNOWN, "unknown", None),
    ],
)
def test_classifier_routes_supported_and_boundary_payloads(
    raw: str,
    payload_type: PayloadType,
    platform: str,
    scheme: str | None,
) -> None:
    result = classify_payload(raw)

    assert result.payload_type == payload_type
    assert result.platform == platform
    assert result.scheme == scheme


def test_classifier_preserves_raw_payload_but_does_not_expose_wifi_password() -> None:
    raw = "  WIFI:T:WPA;S:DemoConference;P:FakePassword123;;  "

    result = classify_payload(raw)

    assert result.raw_content == raw
    assert result.details == {
        "ssid": "DemoConference",
        "security": "WPA",
        "hidden": False,
        "password_present": True,
    }
    assert "FakePassword123" not in repr(result.details)


def test_classifier_does_not_use_words_in_plain_text_as_type_signals() -> None:
    result = classify_payload("Send payment details to support by email")

    assert result.payload_type == PayloadType.PLAIN_TEXT
    assert result.classification_confidence == ClassificationConfidence.MEDIUM


def test_malformed_http_prefix_remains_plain_text() -> None:
    result = classify_payload("https:// example.test/login")

    assert result.payload_type == PayloadType.PLAIN_TEXT


def test_malformed_uri_is_safe_unknown_instead_of_uncaught_error() -> None:
    result = classify_payload("custom://[invalid")

    assert result.payload_type == PayloadType.UNKNOWN
    assert result.details["reason"] == "malformed_uri"


def test_generic_vcard_is_not_a_wechat_contact_card() -> None:
    result = classify_payload(
        "BEGIN:VCARD\nVERSION:3.0\nFN:Demo Support\nTEL:+61-3-9900-0000\nEND:VCARD"
    )

    assert result.payload_type == PayloadType.UNKNOWN
    assert result.payload_type != PayloadType.WECHAT_CONTACT_CARD


def test_classifier_rejects_non_string_input() -> None:
    with pytest.raises(TypeError):
        classify_payload(None)  # type: ignore[arg-type]
