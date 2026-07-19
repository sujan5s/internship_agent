"""Site adapter contract (ARCHITECTURE §5) + shared dataclasses.

Every site is one module implementing BaseSiteAdapter. Site-specific selectors/URLs
live in SELECTORS/URLS dicts at the top of each concrete module so DOM breakage is a
one-place fix.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from playwright.async_api import BrowserContext

    from ..events import EventBus


@dataclass
class DecryptedCreds:
    site: str
    username: str
    password: str


@dataclass
class FoundInternship:
    """Normalized search result; the orchestrator persists + dedupes these."""

    site: str
    external_id: str
    title: str
    company: str
    url: str | None = None
    location: str | None = None
    stipend: str | None = None
    duration: str | None = None
    apply_by: str | None = None


@dataclass
class InternshipRef:
    """Detached view of a persisted internship handed to apply() (session-safe)."""

    id: int
    site: str
    external_id: str
    title: str | None
    company: str | None
    url: str | None


@dataclass
class ApplyResult:
    ok: bool
    screenshot_path: str | None = None  # relative to data/screenshots
    qa_log: list[dict[str, Any]] = field(default_factory=list)
    skip_reason: str | None = None


class InvalidCredentials(Exception):
    """Raised by login() when the site rejects the stored credentials."""


class BaseSiteAdapter(ABC):
    site: str

    def __init__(
        self,
        context: "BrowserContext",
        profile: Any,
        resume: Any,
        creds: DecryptedCreds,
        events: "EventBus",
    ) -> None:
        self.context = context
        self.profile = profile
        self.resume = resume
        self.creds = creds
        self.events = events

    @abstractmethod
    async def login(self) -> None:
        ...

    @abstractmethod
    async def search(self) -> list[FoundInternship]:
        ...

    @abstractmethod
    async def apply(self, internship: InternshipRef) -> ApplyResult:
        ...
