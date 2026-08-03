from urllib.parse import urlsplit

from app.exceptions import invalid_url


def validate_url(value: object) -> str:
    if not isinstance(value, str):
        raise invalid_url()

    url = value.strip()
    if not url or len(url) > 4096 or any(char.isspace() for char in url):
        raise invalid_url()

    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError as exc:
        raise invalid_url() from exc

    if parsed.scheme.lower() not in {"http", "https"}:
        raise invalid_url()
    if not parsed.hostname or port is not None and not 1 <= port <= 65535:
        raise invalid_url()

    return url

