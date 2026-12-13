import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.agent.service import AgentService, create_agent_service
from app.api.routes import router
from app.config import Settings
from app.exceptions import AppError, internal_error, invalid_url, unsupported_file_type
from app.schemas import ErrorDetail, ErrorResponse
from app.services.cache import TTLCache


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

# httpx includes the complete request URL in its INFO access log. Some provider
# APIs authenticate with query parameters, so inheriting the root INFO level can
# expose credentials. Keep transport diagnostics at WARNING without reducing
# application-level observability.
for transport_logger_name in ("httpx", "httpcore"):
    logging.getLogger(transport_logger_name).setLevel(logging.WARNING)


def _error_response(error: AppError) -> JSONResponse:
    payload = ErrorResponse(
        error=ErrorDetail(
            code=error.code,
            message=error.message,
            retryable=error.retryable,
        )
    )
    return JSONResponse(status_code=error.status_code, content=payload.dict())


def create_app(
    settings: Optional[Settings] = None,
    agent_service: Optional[AgentService] = None,
) -> FastAPI:
    resolved_settings = settings or Settings.from_env()
    resolved_service = agent_service or create_agent_service(resolved_settings)
    agent_executor = ThreadPoolExecutor(
        max_workers=resolved_settings.agent_max_concurrency,
        thread_name_prefix="fit5238-agent",
    )

    application = FastAPI(
        title="FIT5238 QR and URL Risk Analysis API",
        version="1.0.0",
        description="Iteration 1 FastAPI backend.",
    )
    application.state.settings = resolved_settings
    application.state.agent_service = resolved_service
    application.state.agent_executor = agent_executor
    application.state.agent_limiter = None
    application.state.observation_cache = TTLCache(max_entries=128, ttl_seconds=300)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=list(resolved_settings.cors_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @application.on_event("startup")
    async def initialise_agent_limiter() -> None:
        application.state.agent_limiter = asyncio.BoundedSemaphore(
            resolved_settings.agent_max_concurrency
        )

    @application.on_event("shutdown")
    def shutdown_agent_executor() -> None:
        agent_executor.shutdown(wait=False, cancel_futures=True)

    @application.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        return _error_response(exc)

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        _exc: RequestValidationError,
    ) -> JSONResponse:
        error = (
            invalid_url()
            if request.url.path.endswith("/analyze-url")
            else unsupported_file_type()
        )
        return _error_response(error)

    @application.exception_handler(Exception)
    async def handle_unexpected_error(
        _request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        return _error_response(internal_error())

    application.include_router(router)
    return application


app = create_app()
