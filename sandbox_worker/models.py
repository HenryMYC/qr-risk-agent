"""HTTP contract for the isolated Playwright worker."""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, HttpUrl


class InspectRequest(BaseModel):
    url: HttpUrl


class EvidenceModel(BaseModel):
    source: str = "sandbox_page"
    code: str
    severity: Literal["info", "low", "medium", "high", "unknown"]
    description: str


class InspectResponse(BaseModel):
    status: Literal["ok", "blocked", "error"]
    input_url: str
    final_url: Optional[str] = None
    http_status: Optional[int] = None
    title: str = ""
    visible_text_excerpt: str = ""
    redirect_chain: List[str] = Field(default_factory=list)
    password_field_count: int = 0
    form_count: int = 0
    cross_domain_form_actions: List[str] = Field(default_factory=list)
    external_domains: List[str] = Field(default_factory=list)
    blocked_request_count: int = 0
    popup_attempted: bool = False
    download_attempted: bool = False
    evidence: List[EvidenceModel] = Field(default_factory=list)
    errors: List[str] = Field(default_factory=list)
