from io import BytesIO

import qrcode

from app.contracts.models_v2 import ExtractionStatus, ImageContext, ImageContextSource
from app.api import routes


def make_qr_png(raw: str) -> bytes:
    output = BytesIO()
    qrcode.make(raw).save(output, format="PNG")
    return output.getvalue()


def test_qr_observations_are_cached_but_agent_runs_per_request(client, monkeypatch) -> None:
    calls = {"decode": 0, "ocr": 0}
    raw = "https://www.monash.edu/study"

    def decode(image_bytes: bytes) -> str:
        calls["decode"] += 1
        return raw

    def ocr(image_bytes: bytes) -> ImageContext:
        calls["ocr"] += 1
        return ImageContext(
            ocr_text="Official information",
            extraction_status=ExtractionStatus.SUCCESS,
            source=ImageContextSource.MOCK,
        )

    monkeypatch.setattr(routes, "decode_qr", decode)
    monkeypatch.setattr(routes, "extract_image_context", ocr)
    image = make_qr_png(raw)

    first = client.post(
        "/api/analyze-qr", files={"file": ("qr.png", image, "image/png")}
    )
    second = client.post(
        "/api/analyze-qr", files={"file": ("qr.png", image, "image/png")}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["meta"]["cache_hit"] is False
    assert second.json()["meta"]["cache_hit"] is True
    assert second.json()["meta"]["cache_scope"] == "tool_observation"
    assert first.json()["analysis_id"] != second.json()["analysis_id"]
    assert calls == {"decode": 1, "ocr": 1}


def test_ocr_unavailable_observation_is_not_cached(client, monkeypatch) -> None:
    calls = {"ocr": 0}

    def ocr(image_bytes: bytes) -> ImageContext:
        calls["ocr"] += 1
        return ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        )

    monkeypatch.setattr(routes, "decode_qr", lambda _image: "plain text")
    monkeypatch.setattr(routes, "extract_image_context", ocr)
    image = make_qr_png("plain text")

    first = client.post(
        "/api/analyze-qr", files={"file": ("qr.png", image, "image/png")}
    )
    second = client.post(
        "/api/analyze-qr", files={"file": ("qr.png", image, "image/png")}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["meta"]["cache_hit"] is False
    assert second.json()["meta"]["cache_hit"] is False
    assert calls["ocr"] == 2
