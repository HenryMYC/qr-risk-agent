import logging


def test_http_client_info_logs_cannot_expose_provider_query_credentials(
    caplog,
) -> None:
    simulated_key = "qa-simulated-provider-key"
    request_url = (
        "https://safebrowsing.googleapis.com/v5/urls:search"
        f"?urls=https%3A%2F%2Fexample.test&key={simulated_key}"
    )

    with caplog.at_level(logging.INFO):
        logging.getLogger("httpx").info(
            'HTTP Request: GET %s "HTTP/1.1 200 OK"',
            request_url,
        )
        logging.getLogger("httpcore.http11").info(
            "send_request_headers.started request=%s",
            request_url,
        )

    assert logging.getLogger("httpx").getEffectiveLevel() >= logging.WARNING
    assert logging.getLogger("httpcore").getEffectiveLevel() >= logging.WARNING
    assert simulated_key not in caplog.text
    assert "key=" not in caplog.text
