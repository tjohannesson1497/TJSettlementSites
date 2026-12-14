from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import date

CLOSING_SOON_DAYS = 14


@dataclass
class Settlement:
    title: str
    company: str = ""
    summary: str = ""
    source: str = ""
    source_url: str = ""
    claim_url: str = ""
    deadline: date | None = None
    amount: str = ""
    payout: str = ""
    eligibility: str = ""
    proof: str = ""
    category: str = "Other"
    final_hearing: date | None = None
    case_name: str = ""
    notes: str = ""
    verified: bool = False
    published: date | None = None
    match_terms: list[str] = field(default_factory=list)
    dedupe_keywords: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        key = self.source_url or self.title
        return hashlib.md5(key.encode("utf-8")).hexdigest()[:10]

    def days_left(self, today: date | None = None) -> int | None:
        if not self.deadline:
            return None
        return (self.deadline - (today or date.today())).days

    def status(self, today: date | None = None) -> str:
        """expired | closing_soon | open | unknown"""
        d = self.days_left(today)
        if d is None:
            return "unknown"
        if d < 0:
            return "expired"
        if d <= CLOSING_SOON_DAYS:
            return "closing_soon"
        return "open"


def fmt_date(d: date | None) -> str:
    return f"{d:%b} {d.day}, {d.year}" if d else "—"
