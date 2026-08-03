from dataclasses import dataclass
import os
from typing import Tuple

from dotenv import load_dotenv


load_dotenv()


def _as_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _cors_origins(value: str) -> Tuple[str, ...]:
    return tuple(origin.strip() for origin in value.split(",") if origin.strip())


@dataclass(frozen=True)
class Settings:
    use_mock_agent: bool
    agent_timeout_seconds: float
    agent_max_concurrency: int
    max_upload_bytes: int
    cors_origins: Tuple[str, ...]
    real_agent_callable: str

    @property
    def agent_mode(self) -> str:
        return "mock" if self.use_mock_agent else "real"

    @classmethod
    def from_env(cls) -> "Settings":
        timeout = float(os.getenv("AGENT_TIMEOUT_SECONDS", "60"))
        max_concurrency = int(os.getenv("AGENT_MAX_CONCURRENCY", "2"))
        max_upload = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
        if timeout <= 0:
            raise ValueError("AGENT_TIMEOUT_SECONDS must be positive")
        if max_concurrency <= 0:
            raise ValueError("AGENT_MAX_CONCURRENCY must be positive")
        if max_upload <= 0:
            raise ValueError("MAX_UPLOAD_BYTES must be positive")

        return cls(
            use_mock_agent=_as_bool(os.getenv("USE_MOCK_AGENT", "true")),
            agent_timeout_seconds=timeout,
            agent_max_concurrency=max_concurrency,
            max_upload_bytes=max_upload,
            cors_origins=_cors_origins(
                os.getenv("ALLOWED_ORIGINS", "http://localhost:5173")
            ),
            real_agent_callable=os.getenv(
                "REAL_AGENT_CALLABLE", "agent:analyze_url"
            ).strip(),
        )
