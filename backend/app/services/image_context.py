"""Best-effort OCR observation for the uploaded image.

OCR is deliberately optional: a missing binary, timeout, or tool failure is
represented by ``extraction_status=unavailable`` and never blocks QR decode.
The extractor returns factual text only; it does not infer context matches or
risk levels.
"""

from shutil import which
import subprocess

from app.contracts.models_v2 import (
    ExtractionStatus,
    ImageContext,
    ImageContextSource,
)


OCR_BINARY = "tesseract"
OCR_TIMEOUT_SECONDS = 5.0
MAX_OCR_TEXT_LENGTH = 4096


def extract_image_context(
    image_bytes: bytes,
    *,
    timeout_seconds: float = OCR_TIMEOUT_SECONDS,
) -> ImageContext:
    """Extract bounded OCR text without making semantic judgments."""

    binary = which(OCR_BINARY)
    if binary is None:
        return ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        )

    try:
        completed = subprocess.run(
            [binary, "stdin", "stdout", "--psm", "6"],
            input=image_bytes,
            capture_output=True,
            check=False,
            timeout=timeout_seconds,
        )
    except (OSError, subprocess.SubprocessError):
        return ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        )

    if completed.returncode != 0:
        return ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.UNAVAILABLE,
            source=ImageContextSource.NONE,
        )

    text = completed.stdout.decode("utf-8", errors="replace").strip()
    if not text:
        return ImageContext(
            ocr_text="",
            extraction_status=ExtractionStatus.EMPTY,
            source=ImageContextSource.OCR,
        )

    return ImageContext(
        ocr_text=text[:MAX_OCR_TEXT_LENGTH],
        extraction_status=ExtractionStatus.SUCCESS,
        source=ImageContextSource.OCR,
    )
