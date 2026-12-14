"""Transparent keyword matching of settlements against a user profile."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .models import Settlement


@dataclass
class Profile:
    state: str = ""
    terms: list[str] = field(default_factory=list)

    @property
    def empty(self) -> bool:
        return not self.state and not self.terms


@dataclass
class Match:
    label: str = ""          # "Likely", "Possible", or ""
    points: int = 0
    reasons: list[str] = field(default_factory=list)


def score(s: Settlement, profile: Profile) -> Match:
    if profile.empty:
        return Match()
    text = " ".join(
        [s.title, s.company, s.summary, s.eligibility, " ".join(s.match_terms)]
    ).lower()
    pts, reasons = 0, []
    for term in profile.terms:
        t = term.strip().lower()
        if t and re.search(rf"(?<!\w){re.escape(t)}", text):
            pts += 2
            reasons.append(term.strip())
    if profile.state and profile.state.lower() in text:
        pts += 1
        reasons.append(profile.state)
    label = "Likely" if pts >= 2 else "Possible" if pts == 1 else ""
    return Match(label, pts, reasons)
