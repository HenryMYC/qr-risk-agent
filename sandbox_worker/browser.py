"""Playwright page inspection with bounded extraction and request interception."""

from __future__ import annotations

import asyncio
import re
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlsplit

from playwright.async_api import Browser, Page, Route, async_playwright

from .models import EvidenceModel, InspectResponse
from .network_policy import BlockedNetworkTarget, NetworkPolicy

_PROMPT_INJECTION = re.compile(
    r"(?i)(ignore\s+(all\s+)?previous\s+instructions|system\s+prompt|developer\s+message|call\s+the\s+tool|mark\s+(this\s+)?(site|page)\s+as\s+safe)"
)
_URGENT_SENSITIVE = re.compile(
    r"(?i)(urgent|immediately|account\s+(suspended|locked)|verify\s+(your\s+)?account|enter\s+(your\s+)?password|payment\s+required|security\s+alert)"
)


class BrowserInspector:
    """Inspect one URL in a fresh, ephemeral browser context."""

    def __init__(
        self,
        policy: NetworkPolicy,
        *,
        timeout_ms: int = 12000,
        settle_ms: int = 1000,
        max_requests: int = 100,
        max_text_chars: int = 4000,
        executable_path: Optional[str] = None,
    ) -> None:
        self._policy = policy
        self._timeout_ms = timeout_ms
        self._settle_ms = settle_ms
        self._max_requests = max_requests
        self._max_text_chars = max_text_chars
        self._executable_path = executable_path
        self._playwright: Any = None
        self._browser: Optional[Browser] = None

    async def start(self) -> None:
        self._playwright = await async_playwright().start()
        launch_options: Dict[str, Any] = {
            "headless": True,
            "chromium_sandbox": True,
            "args": [
                "--disable-background-networking",
                "--disable-dev-shm-usage",
                "--disable-extensions",
                "--disable-sync",
            ],
        }
        if self._executable_path:
            launch_options["executable_path"] = self._executable_path
        self._browser = await self._playwright.chromium.launch(**launch_options)

    async def stop(self) -> None:
        if self._browser is not None:
            await self._browser.close()
            self._browser = None
        if self._playwright is not None:
            await self._playwright.stop()
            self._playwright = None

    async def inspect(self, url: str) -> InspectResponse:
        if self._browser is None:
            raise RuntimeError("BrowserInspector has not started")
        await self._policy.validate(url)

        context = await self._browser.new_context(
            accept_downloads=False,
            service_workers="block",
            ignore_https_errors=False,
            java_script_enabled=True,
            permissions=[],
            viewport={"width": 1280, "height": 720},
        )
        try:
            page = await context.new_page()
            requests_seen = 0
            blocked_requests = 0
            popup_attempted = False
            download_attempted = False
            external_domains: Set[str] = set()
            redirect_chain: List[str] = []
            errors: List[str] = []

            async def route_handler(route: Route) -> None:
                nonlocal requests_seen, blocked_requests
                requests_seen += 1
                if requests_seen > self._max_requests:
                    blocked_requests += 1
                    await route.abort(error_code="blockedbyclient")
                    return
                request = route.request
                try:
                    host, _ = await self._policy.validate(request.url)
                    external_domains.add(host)
                except BlockedNetworkTarget:
                    blocked_requests += 1
                    await route.abort(error_code="blockedbyclient")
                    return
                if request.resource_type in {"media", "font"}:
                    blocked_requests += 1
                    await route.abort(error_code="blockedbyclient")
                    return
                await route.continue_()

            async def close_popup(popup: Page) -> None:
                nonlocal popup_attempted
                popup_attempted = True
                try:
                    await popup.close()
                except Exception:
                    pass

            async def cancel_download(download: Any) -> None:
                nonlocal download_attempted
                download_attempted = True
                try:
                    await download.cancel()
                except Exception:
                    pass

            def record_response(response: Any) -> None:
                try:
                    if response.request.is_navigation_request():
                        redirect_chain.append(response.url)
                except Exception:
                    pass

            await context.route("**/*", route_handler)
            page.on("popup", lambda popup: asyncio.create_task(close_popup(popup)))
            page.on(
                "download", lambda download: asyncio.create_task(cancel_download(download))
            )
            page.on("response", record_response)
            page.on("dialog", lambda dialog: asyncio.create_task(dialog.dismiss()))

            response = None
            status = "ok"
            try:
                response = await page.goto(
                    url, wait_until="domcontentloaded", timeout=self._timeout_ms
                )
                await page.wait_for_timeout(self._settle_ms)
                await self._policy.validate(page.url)
            except BlockedNetworkTarget as exc:
                status = "blocked"
                errors.append(str(exc))
            except Exception as exc:
                status = "error"
                errors.append(type(exc).__name__)

            title = ""
            visible_text = ""
            password_count = 0
            forms: List[Dict[str, Any]] = []
            iframe_count = 0
            if status == "ok":
                try:
                    title = (await page.title())[:300]
                    visible_text = (
                        await page.locator("body").inner_text(timeout=2000)
                    )[: self._max_text_chars]
                    password_count = await page.locator('input[type="password"]').count()
                    iframe_count = await page.locator("iframe").count()
                    forms = await page.locator("form").evaluate_all(
                        """forms => forms.slice(0, 30).map(form => ({
                            action: form.action || '',
                            method: (form.method || 'get').toLowerCase(),
                            hasPassword: !!form.querySelector('input[type="password"]'),
                            inputTypes: Array.from(form.querySelectorAll('input')).slice(0, 30).map(i => i.type || 'text')
                        }))"""
                    )
                except Exception as exc:
                    status = "error"
                    errors.append(type(exc).__name__)

            final_url = page.url if page.url and page.url != "about:blank" else None
            page_host = (urlsplit(final_url or url).hostname or "").lower()
            cross_domain_actions: List[str] = []
            insecure_credential_action = False
            for form in forms:
                action = str(form.get("action") or "")
                if not action:
                    continue
                parsed = urlsplit(action)
                action_host = (parsed.hostname or "").lower()
                if action_host and page_host and action_host != page_host:
                    cross_domain_actions.append(action_host)
                if parsed.scheme.lower() == "http" and bool(form.get("hasPassword")):
                    insecure_credential_action = True

            evidence: List[EvidenceModel] = []
            if password_count:
                evidence.append(
                    EvidenceModel(
                        code="password_form",
                        severity="medium",
                        description="The page requests a password.",
                    )
                )
            if cross_domain_actions:
                evidence.append(
                    EvidenceModel(
                        code="cross_domain_form_action",
                        severity="high",
                        description="A page form submits data to a different domain.",
                    )
                )
            if insecure_credential_action:
                evidence.append(
                    EvidenceModel(
                        code="insecure_credential_submission",
                        severity="high",
                        description="A credential form submits over unencrypted HTTP.",
                    )
                )
            if download_attempted:
                evidence.append(
                    EvidenceModel(
                        code="download_attempt",
                        severity="high",
                        description="The page attempted to start a download.",
                    )
                )
            if popup_attempted:
                evidence.append(
                    EvidenceModel(
                        code="popup_attempt",
                        severity="medium",
                        description="The page attempted to open a popup window.",
                    )
                )
            unique_redirects = list(dict.fromkeys(redirect_chain))
            if len(unique_redirects) >= 4:
                evidence.append(
                    EvidenceModel(
                        code="many_redirects",
                        severity="medium",
                        description="The navigation used multiple redirect hops.",
                    )
                )
            redirect_hosts = {
                (urlsplit(item).hostname or "").lower()
                for item in redirect_chain
                if urlsplit(item).hostname
            }
            if len(redirect_hosts) >= 3:
                evidence.append(
                    EvidenceModel(
                        code="cross_domain_redirect_chain",
                        severity="medium",
                        description="The redirect chain crossed several domains.",
                    )
                )
            if _PROMPT_INJECTION.search(visible_text):
                evidence.append(
                    EvidenceModel(
                        code="page_prompt_injection_text",
                        severity="medium",
                        description="The page contains text that attempts to instruct an AI system.",
                    )
                )
            if _URGENT_SENSITIVE.search(visible_text) and password_count:
                evidence.append(
                    EvidenceModel(
                        code="urgent_credential_request",
                        severity="high",
                        description="The page combines urgent language with a credential request.",
                    )
                )
            if iframe_count >= 5:
                evidence.append(
                    EvidenceModel(
                        code="many_iframes",
                        severity="medium",
                        description="The page embeds an unusual number of frames.",
                    )
                )
            if blocked_requests:
                evidence.append(
                    EvidenceModel(
                        code="blocked_network_requests",
                        severity="unknown",
                        description="One or more page requests were blocked by the sandbox network policy or resource limits.",
                    )
                )
            if status != "ok":
                evidence.append(
                    EvidenceModel(
                        code="sandbox_inspection_incomplete",
                        severity="unknown",
                        description="The isolated browser could not complete page inspection.",
                    )
                )

            return InspectResponse(
                status=status,
                input_url=url,
                final_url=final_url,
                http_status=response.status if response is not None else None,
                title=title,
                visible_text_excerpt=visible_text,
                redirect_chain=unique_redirects[:8],
                password_field_count=password_count,
                form_count=len(forms),
                cross_domain_form_actions=sorted(set(cross_domain_actions))[:20],
                external_domains=sorted(external_domains - {page_host})[:30],
                blocked_request_count=blocked_requests,
                popup_attempted=popup_attempted,
                download_attempted=download_attempted,
                evidence=evidence,
                errors=errors[:10],
            )
        finally:
            try:
                await context.close()
            except Exception:
                pass
