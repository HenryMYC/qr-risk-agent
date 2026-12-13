from io import BytesIO

from fastapi.testclient import TestClient
from PIL import Image
import qrcode

from app.agent.service import MockAgentService
from app.config import Settings
from tests.conftest import build_client
from tests.test_health_and_url_api import assert_error


def make_qr_png(url: str) -> bytes:
    image = qrcode.make(url)
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def make_plain_png() -> bytes:
    image = Image.new("RGB", (240, 240), color="white")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def test_be_t05_valid_qr_returns_v2_payload_view(client: TestClient) -> None:
    expected_url = "https://www.monash.edu/study"

    response = client.post(
        "/api/analyze-qr",
        files={"file": ("valid.png", make_qr_png(expected_url), "image/png")},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert payload["payload"]["payload_type"] == "web_url"
    assert payload["payload"]["display_content"] == expected_url
    assert payload["assessment"]["context_assessment"]["status"] == "not_assessed"
    assert payload["meta"]["cache_scope"] == "none"


def test_be_t06_image_without_qr_returns_qr_not_found(client: TestClient) -> None:
    response = client.post(
        "/api/analyze-qr",
        files={"file": ("plain.png", make_plain_png(), "image/png")},
    )

    assert_error(response, 422, "QR_NOT_FOUND", False)


def test_be_t07_unsupported_file_type_returns_415(client: TestClient) -> None:
    response = client.post(
        "/api/analyze-qr",
        files={"file": ("document.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert_error(response, 415, "UNSUPPORTED_FILE_TYPE", False)


def test_oversized_file_returns_413(settings: Settings) -> None:
    small_limit_settings = Settings(
        use_mock_agent=True,
        agent_timeout_seconds=settings.agent_timeout_seconds,
        agent_max_concurrency=settings.agent_max_concurrency,
        max_upload_bytes=10,
        cors_origins=settings.cors_origins,
        real_agent_callable="",
    )

    with build_client(small_limit_settings, MockAgentService()) as client:
        response = client.post(
            "/api/analyze-qr",
            files={"file": ("large.png", b"x" * 11, "image/png")},
        )

    assert_error(response, 413, "FILE_TOO_LARGE", False)


def test_qr_containing_non_http_url_returns_unknown_success(client: TestClient) -> None:
    response = client.post(
        "/api/analyze-qr",
        files={"file": ("ftp.png", make_qr_png("ftp://example.com"), "image/png")},
    )

    assert response.status_code == 200
    assert response.json()["success"] is True
    assert response.json()["payload"]["payload_type"] == "unknown"
    assert response.json()["assessment"]["risk_level"] == "unknown"
