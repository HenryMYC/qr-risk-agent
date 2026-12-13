class AppError(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int,
        retryable: bool = False,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.retryable = retryable


class DecodeError(AppError):
    """Controlled failure raised when an image has no readable QR payload."""

    def __init__(self) -> None:
        super().__init__(
            code="QR_NOT_FOUND",
            message="No readable QR code was found in the image.",
            status_code=422,
        )


def invalid_url() -> AppError:
    return AppError(
        code="INVALID_URL",
        message="A valid http or https URL is required.",
        status_code=422,
    )


def unsupported_file_type() -> AppError:
    return AppError(
        code="UNSUPPORTED_FILE_TYPE",
        message="Only PNG and JPEG images are supported.",
        status_code=415,
    )


def file_too_large() -> AppError:
    return AppError(
        code="FILE_TOO_LARGE",
        message="The uploaded image exceeds the allowed size.",
        status_code=413,
    )


def qr_not_found() -> DecodeError:
    return DecodeError()


def agent_timeout() -> AppError:
    return AppError(
        code="AGENT_TIMEOUT",
        message="The analysis service did not respond in time.",
        status_code=504,
        retryable=True,
    )


def agent_invalid_output() -> AppError:
    return AppError(
        code="AGENT_INVALID_OUTPUT",
        message="The analysis service returned an invalid response.",
        status_code=502,
        retryable=True,
    )


def agent_unavailable() -> AppError:
    return AppError(
        code="AGENT_UNAVAILABLE",
        message="The analysis service is currently unavailable.",
        status_code=503,
        retryable=True,
    )


def internal_error() -> AppError:
    return AppError(
        code="INTERNAL_ERROR",
        message="An unexpected server error occurred.",
        status_code=500,
        retryable=True,
    )
