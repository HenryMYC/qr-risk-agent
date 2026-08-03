"""FastAPI entrypoint for the isolated Playwright inspection worker."""

from __future__ import annotations

import asyncio
import math
import os
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Header, HTTPException

from .browser import BrowserInspector
from .models import InspectRequest, InspectResponse
from .network_policy import NetworkPolicy, parse_csv_set, parse_ports


def _int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        return default
    return value if minimum <= value <= maximum else default


def _float_env(name: str, default: float, minimum: float, maximum: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        return default
    if not math.isfinite(value) or not minimum <= value <= maximum:
        return default
    return value


policy = NetworkPolicy(
    allowed_hosts=parse_csv_set(os.getenv("SANDBOX_ALLOWED_HOSTS", "")),
    allowed_ports=parse_ports(os.getenv("SANDBOX_ALLOWED_PORTS", "80,443")),
)
inspector = BrowserInspector(
    policy,
    timeout_ms=_int_env("SANDBOX_NAVIGATION_TIMEOUT_MS", 12000, 1000, 60000),
    settle_ms=_int_env("SANDBOX_SETTLE_MS", 1000, 0, 5000),
    max_requests=_int_env("SANDBOX_MAX_REQUESTS", 100, 1, 500),
    max_text_chars=_int_env("SANDBOX_MAX_TEXT_CHARS", 4000, 100, 10000),
    executable_path=os.getenv("SANDBOX_CHROMIUM_EXECUTABLE") or None,
)
shared_secret = os.getenv("SANDBOX_SHARED_SECRET", "")
overall_timeout = _float_env(
    "SANDBOX_OVERALL_TIMEOUT_SECONDS", 18.0, 2.0, 120.0
)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await inspector.start()
    try:
        yield
    finally:
        await inspector.stop()


app = FastAPI(title="QR Risk Agent Sandbox Worker", version="1.0", lifespan=lifespan)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "service": "sandbox-worker",
        "inspection_configured": bool(shared_secret),
    }


@app.post("/inspect", response_model=InspectResponse)
async def inspect(
    request: InspectRequest,
    x_sandbox_token: str = Header(default=""),
) -> InspectResponse:
    if not shared_secret:
        raise HTTPException(
            status_code=503, detail="Sandbox authentication is not configured"
        )
    if x_sandbox_token != shared_secret:
        raise HTTPException(status_code=401, detail="Invalid sandbox token")
    try:
        return await asyncio.wait_for(
            inspector.inspect(str(request.url)), timeout=overall_timeout
        )
    except asyncio.TimeoutError as exc:
        raise HTTPException(
            status_code=504, detail="Sandbox inspection timed out"
        ) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503, detail="Sandbox browser is unavailable"
        ) from exc
