from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import threading
import time

from fastapi.testclient import TestClient

from app.api import routes
from app.config import Settings
from tests.conftest import build_client, valid_agent_result


def test_two_qr_requests_decode_concurrently(
    client: TestClient,
    monkeypatch,
) -> None:
    decode_barrier = threading.Barrier(2)
    decoder_threads = []
    threads_lock = threading.Lock()

    def blocking_decode(_image_bytes: bytes) -> str:
        with threads_lock:
            decoder_threads.append(threading.get_ident())
        decode_barrier.wait(timeout=1)
        return "https://www.monash.edu"

    monkeypatch.setattr(routes, "decode_qr", blocking_decode)

    def submit_qr(index: int):
        return client.post(
            "/api/analyze-qr",
            files={"file": (f"qr-{index}.png", b"image", "image/png")},
        )

    with ThreadPoolExecutor(max_workers=2) as request_pool:
        futures = [request_pool.submit(submit_qr, index) for index in range(2)]
        responses = [future.result(timeout=2) for future in futures]

    assert [response.status_code for response in responses] == [200, 200]
    assert len(set(decoder_threads)) == 2


class TrackingAgent:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._first_two_started = threading.Barrier(2)
        self._call_count = 0
        self.active = 0
        self.max_active = 0

    def analyze_url(self, url: str):
        with self._lock:
            self._call_count += 1
            call_number = self._call_count
            self.active += 1
            self.max_active = max(self.max_active, self.active)

        try:
            if call_number <= 2:
                self._first_two_started.wait(timeout=1)
            time.sleep(0.05)
            return valid_agent_result(url)
        finally:
            with self._lock:
                self.active -= 1


def test_agent_concurrency_is_limited_to_two(settings: Settings) -> None:
    limited_settings = replace(
        settings,
        agent_timeout_seconds=2,
        agent_max_concurrency=2,
    )
    agent = TrackingAgent()

    with build_client(limited_settings, agent) as client:
        def submit_url(index: int):
            return client.post(
                "/api/analyze-url",
                json={"url": f"https://www.monash.edu/{index}"},
            )

        with ThreadPoolExecutor(max_workers=3) as request_pool:
            futures = [request_pool.submit(submit_url, index) for index in range(3)]
            responses = [future.result(timeout=3) for future in futures]

    assert [response.status_code for response in responses] == [200, 200, 200]
    assert agent.max_active == 2
    assert agent.active == 0


class HoldingAgent:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.started = threading.Event()
        self.release = threading.Event()
        self.finished = threading.Event()
        self.call_count = 0

    def analyze_url(self, url: str):
        with self._lock:
            self.call_count += 1
        self.started.set()
        try:
            self.release.wait(timeout=2)
            return valid_agent_result(url)
        finally:
            self.finished.set()


def test_total_timeout_includes_waiting_for_agent_capacity(
    settings: Settings,
) -> None:
    limited_settings = replace(
        settings,
        agent_timeout_seconds=0.1,
        agent_max_concurrency=1,
    )
    agent = HoldingAgent()

    with build_client(limited_settings, agent) as client:
        with ThreadPoolExecutor(max_workers=1) as request_pool:
            first_future = request_pool.submit(
                client.post,
                "/api/analyze-url",
                json={"url": "https://www.monash.edu/first"},
            )
            assert agent.started.wait(timeout=1)

            second_response = client.post(
                "/api/analyze-url",
                json={"url": "https://www.monash.edu/second"},
            )
            first_response = first_future.result(timeout=1)

            assert first_response.status_code == 504
            assert second_response.status_code == 504
            assert agent.call_count == 1

            agent.release.set()
            assert agent.finished.wait(timeout=1)
