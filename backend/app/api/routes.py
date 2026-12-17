import asyncio
import hashlib
import logging
from time import perf_counter
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

from fastapi import APIRouter, File, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from app.agent.service import run_agent, run_agent_v2
from app.contracts.models_v2 import (
    AnalysisMeta,
    AnalysisResponseV2,
    ErrorResponseV2,
    PayloadView,
    PayloadType,
)
from app.exceptions import file_too_large, unsupported_file_type
from app.schemas import (
    AnalyzeSuccessResponse,
    AnalyzeUrlRequest,
    ErrorResponse,
    HealthResponse,
)
from app.services.qr_decoder import decode_qr
from app.services.image_context import extract_image_context
from app.services.payload_classifier import QRPayloadInternal, classify_payload
from app.services.url_validation import validate_url


logger = logging.getLogger("fit5238.backend")
router = APIRouter(prefix="/api")
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg"}

ERROR_RESPONSES = {
    500: {"model": ErrorResponse},
    413: {"model": ErrorResponse},
    415: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
    502: {"model": ErrorResponse},
    503: {"model": ErrorResponse},
    504: {"model": ErrorResponse},
}

ANALYSIS_VERSION = "iteration2-v1"
MAX_PUBLIC_DISPLAY_LENGTH = 512


def _observation_cache_key(image_bytes: bytes) -> str:
    return hashlib.sha256(image_bytes).hexdigest()


@router.get("/health", response_model=HealthResponse)
def health(request: Request) -> HealthResponse:
    return HealthResponse(agent_mode=request.app.state.settings.agent_mode)


async def _analyse(request: Request, url: str) -> AnalyzeSuccessResponse:
    analysis_id = f"a-{uuid4().hex}"
    started = perf_counter()
    try:
        result = await run_agent(
            request.app.state.agent_service,
            url,
            request.app.state.settings.agent_timeout_seconds,
            request.app.state.agent_executor,
            request.app.state.agent_limiter,
        )
        response = AnalyzeSuccessResponse(
            analysis_id=analysis_id,
            **result.dict(),
        )
        logger.info(
            "analysis_id=%s success=true duration_ms=%d",
            analysis_id,
            round((perf_counter() - started) * 1000),
        )
        return response
    except Exception as exc:
        code = getattr(exc, "code", "INTERNAL_ERROR")
        logger.warning(
            "analysis_id=%s success=false error_code=%s duration_ms=%d",
            analysis_id,
            code,
            round((perf_counter() - started) * 1000),
        )
        raise


@router.post(
    "/analyze-url",
    response_model=AnalyzeSuccessResponse,
    responses=ERROR_RESPONSES,
)
async def analyze_url(
    payload: AnalyzeUrlRequest,
    request: Request,
) -> AnalyzeSuccessResponse:
    url = validate_url(payload.url)
    return await _analyse(request, url)


@router.post(
    "/analyze-qr",
    response_model=AnalysisResponseV2,
    responses={status: {"model": ErrorResponseV2} for status in ERROR_RESPONSES},
)
async def analyze_qr(
    request: Request,
    file: UploadFile = File(...),
) -> AnalysisResponseV2:
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise unsupported_file_type()

    limit = request.app.state.settings.max_upload_bytes
    image_bytes = await file.read(limit + 1)
    await file.close()
    if len(image_bytes) > limit:
        raise file_too_large()

    analysis_id = str(uuid4())
    started = perf_counter()
    cache_key = _observation_cache_key(image_bytes)
    cached_observation = request.app.state.observation_cache.get(cache_key)
    cache_hit = cached_observation is not None
    if cache_hit:
        decoded, image_context = cached_observation
    else:
        decoded, image_context = await asyncio.gather(
            run_in_threadpool(decode_qr, image_bytes),
            run_in_threadpool(extract_image_context, image_bytes),
        )
        if image_context.extraction_status != "unavailable":
            request.app.state.observation_cache.put(
                cache_key, (decoded, image_context)
            )
    payload = classify_payload(decoded)
    result = await run_agent_v2(
        request.app.state.agent_service,
        payload,
        image_context,
        analysis_id,
        request.app.state.settings.agent_timeout_seconds,
        request.app.state.agent_executor,
        request.app.state.agent_limiter,
    )
    response = AnalysisResponseV2(
        success=True,
        analysis_id=analysis_id,
        payload=_public_payload_view(payload),
        image_context=image_context,
        assessment=result.assessment,
        tool_runs=result.tool_runs,
        meta=AnalysisMeta(
            cache_hit=cache_hit,
            cache_scope="tool_observation" if cache_hit else "none",
            total_duration_ms=max(0, round((perf_counter() - started) * 1000)),
            analysis_version=ANALYSIS_VERSION,
        ),
    )
    logger.info(
        "analysis_id=%s stage=analyze_qr status=success duration_ms=%d payload_type=%s",
        analysis_id,
        response.meta.total_duration_ms,
        response.payload.payload_type,
    )
    return response


def _public_payload_view(payload: QRPayloadInternal) -> PayloadView:
    """Build the contract view without exposing raw tokens or passwords."""

    display_content = _safe_display_content(payload)
    return PayloadView.parse_obj({
        "payload_type": payload.payload_type,
        "platform": None if payload.payload_type == PayloadType.UNKNOWN else payload.platform,
        "scheme": payload.scheme,
        "display_content": display_content,
        "classification_confidence": payload.classification_confidence,
        "details": _public_payload_details(payload, display_content),
    })


def _public_payload_details(
    payload: QRPayloadInternal,
    display_content: str,
) -> dict:
    """Map internal parser observations to the frozen public P1 details."""

    if payload.payload_type == PayloadType.WEB_URL:
        return {
            "normalized_url": display_content,
            "final_url": None,
        }
    if payload.payload_type == PayloadType.PAYMENT:
        return {
            "action": "payment",
            "payment_kind": None,
        }
    if payload.payload_type == PayloadType.WECHAT_CONTACT_CARD:
        return {"action": "add_contact"}
    if payload.payload_type == PayloadType.APP_DEEP_LINK:
        host = payload.details.get("host")
        return {
            "host": host,
            "path": payload.details.get("path"),
            "action_hint": f"open {host}" if host else None,
        }
    if payload.payload_type == PayloadType.PLAIN_TEXT:
        return {"text_length": int(payload.details.get("length", 0))}
    if payload.payload_type == PayloadType.WIFI:
        return {
            "ssid": payload.details.get("ssid") or None,
            "security": payload.details.get("security") or None,
            "hidden": payload.details.get("hidden"),
            "password_present": bool(payload.details.get("password_present")),
        }
    if payload.payload_type == PayloadType.UNKNOWN:
        return {
            "length": len(payload.raw_content.strip()),
            "structure_hint": payload.details.get("reason"),
        }
    raise ValueError(f"Unsupported payload type: {payload.payload_type}")


def _safe_display_content(payload: QRPayloadInternal) -> str:
    if payload.payload_type == PayloadType.PAYMENT:
        provider = payload.details.get("provider", "unknown")
        return f"{provider} payment payload"
    if payload.payload_type == PayloadType.WECHAT_CONTACT_CARD:
        return "wechat contact card"
    if payload.payload_type == PayloadType.WIFI:
        security = payload.details.get("security") or "unknown"
        ssid = str(payload.details.get("ssid") or "")[:128]
        return f"WIFI:T:{security};S:{ssid};P:<redacted>;;"
    if payload.payload_type == PayloadType.UNKNOWN:
        return "unrecognised QR payload"
    if payload.payload_type == PayloadType.WEB_URL:
        parsed = urlsplit(payload.raw_content.strip())
        hostname = parsed.hostname or ""
        netloc = hostname
        try:
            port = parsed.port
        except ValueError:
            port = None
        if port is not None:
            netloc = f"{netloc}:{port}"
        return urlunsplit((parsed.scheme, netloc, parsed.path or "/", "", ""))[
            :MAX_PUBLIC_DISPLAY_LENGTH
        ]
    if payload.payload_type == PayloadType.APP_DEEP_LINK:
        parsed = urlsplit(payload.raw_content.strip())
        return urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", "", ""))[
            :MAX_PUBLIC_DISPLAY_LENGTH
        ]
    return payload.raw_content.strip()[:MAX_PUBLIC_DISPLAY_LENGTH]
