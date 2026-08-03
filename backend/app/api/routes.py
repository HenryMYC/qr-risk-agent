import logging
from time import perf_counter
from uuid import uuid4

from fastapi import APIRouter, File, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from app.agent.service import run_agent
from app.exceptions import file_too_large, unsupported_file_type
from app.schemas import (
    AnalyzeSuccessResponse,
    AnalyzeUrlRequest,
    ErrorResponse,
    HealthResponse,
)
from app.services.qr_decoder import decode_qr
from app.services.url_validation import validate_url


logger = logging.getLogger("fit5238.backend")
router = APIRouter(prefix="/api")
ALLOWED_IMAGE_TYPES = {"image/png", "image/jpeg"}

ERROR_RESPONSES = {
    413: {"model": ErrorResponse},
    415: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
    502: {"model": ErrorResponse},
    503: {"model": ErrorResponse},
    504: {"model": ErrorResponse},
}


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
    response_model=AnalyzeSuccessResponse,
    responses=ERROR_RESPONSES,
)
async def analyze_qr(
    request: Request,
    file: UploadFile = File(...),
) -> AnalyzeSuccessResponse:
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise unsupported_file_type()

    limit = request.app.state.settings.max_upload_bytes
    image_bytes = await file.read(limit + 1)
    await file.close()
    if len(image_bytes) > limit:
        raise file_too_large()

    decoded = await run_in_threadpool(decode_qr, image_bytes)
    url = validate_url(decoded)
    return await _analyse(request, url)
