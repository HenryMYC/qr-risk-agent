from subprocess import CompletedProcess

from app.contracts.models_v2 import ExtractionStatus, ImageContextSource
from app.services import image_context


def test_ocr_success_returns_bounded_text(monkeypatch) -> None:
    monkeypatch.setattr(image_context, "which", lambda _binary: "/usr/bin/tesseract")
    monkeypatch.setattr(
        image_context.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(
            args=args[0], returncode=0, stdout=b"Monash Student Portal\n", stderr=b""
        ),
    )

    result = image_context.extract_image_context(b"image")

    assert result.ocr_text == "Monash Student Portal"
    assert result.extraction_status == ExtractionStatus.SUCCESS
    assert result.source == ImageContextSource.OCR


def test_ocr_empty_output_is_not_an_error(monkeypatch) -> None:
    monkeypatch.setattr(image_context, "which", lambda _binary: "/usr/bin/tesseract")
    monkeypatch.setattr(
        image_context.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(
            args=args[0], returncode=0, stdout=b"\n", stderr=b""
        ),
    )

    result = image_context.extract_image_context(b"image")

    assert result.ocr_text == ""
    assert result.extraction_status == ExtractionStatus.EMPTY
    assert result.source == ImageContextSource.OCR


def test_ocr_missing_binary_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(image_context, "which", lambda _binary: None)

    result = image_context.extract_image_context(b"image")

    assert result.ocr_text == ""
    assert result.extraction_status == ExtractionStatus.UNAVAILABLE
    assert result.source == ImageContextSource.NONE


def test_ocr_tool_failure_is_unavailable(monkeypatch) -> None:
    monkeypatch.setattr(image_context, "which", lambda _binary: "/usr/bin/tesseract")
    monkeypatch.setattr(
        image_context.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(
            args=args[0], returncode=1, stdout=b"", stderr=b"tool error"
        ),
    )

    result = image_context.extract_image_context(b"image")

    assert result.extraction_status == ExtractionStatus.UNAVAILABLE
    assert result.source == ImageContextSource.NONE


def test_ocr_text_is_capped(monkeypatch) -> None:
    monkeypatch.setattr(image_context, "which", lambda _binary: "/usr/bin/tesseract")
    monkeypatch.setattr(
        image_context.subprocess,
        "run",
        lambda *args, **kwargs: CompletedProcess(
            args=args[0],
            returncode=0,
            stdout=(b"x" * (image_context.MAX_OCR_TEXT_LENGTH + 100)),
            stderr=b"",
        ),
    )

    result = image_context.extract_image_context(b"image")

    assert len(result.ocr_text) == image_context.MAX_OCR_TEXT_LENGTH
