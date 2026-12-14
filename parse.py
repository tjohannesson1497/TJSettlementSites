"""Text helpers: strip HTML, find deadlines / amounts, guess company & category."""
from __future__ import annotations

import html as htmllib
import re
from datetime import date

from dateutil import parser as dateparser

from .constants import CATEGORY_KEYWORDS

_MONTHS = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?"
)
_DATE_RE = re.compile(
    rf"(?P<num>\b\d{{1,2}}/\d{{1,2}}/\d{{2,4}}\b)"
    rf"|(?P<txt>\b(?:{_MONTHS})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}\b)",
    re.IGNORECASE,
)


def strip_html(raw: str) -> str:
    if not raw:
        return ""
    raw = re.sub(r"(?is)<(script|style|noscript).*?</\1>", " ", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = htmllib.unescape(raw)
    return re.sub(r"\s+", " ", raw).strip()


def _parse_date(token: str) -> date | None:
    token = re.sub(r"(?<=\d)(st|nd|rd|th)", "", token, flags=re.I).replace("Sept", "Sep")
    try:
        d = dateparser.parse(token, fuzzy=False).date()
    except (ValueError, OverflowError):
        return None
    return d if 2000 <= d.year <= 2100 else None


def find_deadline(text: str) -> date | None:
    """Best-effort claim-deadline extraction. Returns None when not confident."""
    candidates: list[tuple[int, int, date]] = []
    for m in _DATE_RE.finditer(text or ""):
        before = text[max(0, m.start() - 80): m.start()].lower()
        if not re.search(r"deadline|claim|due|submit|file|by", before):
            continue
        d = _parse_date(m.group(0))
        if not d:
            continue
        near = before[-45:]
        score = 0
        if "claim" in near or "deadline" in near[-30:]:
            score += 2
        if re.search(r"opt|exclu|object|hearing|approval|preliminary", near):
            score -= 3
        candidates.append((score, m.start(), d))
    if not candidates:
        return None
    candidates.sort(key=lambda c: (-c[0], c[1]))
    best = candidates[0]
    return best[2] if best[0] > 0 else None


def find_amount(text: str) -> str:
    m = re.search(r"\$\s?\d[\d,]*(?:\.\d+)?\s?(?:million|billion|thousand|[MBK])\b", text or "")
    if not m:
        m = re.search(r"\$\s?\d[\d,]*(?:\.\d+)?", text or "")
    return m.group(0).replace(" ", "") if m else ""


def guess_company(title: str) -> str:
    t = re.sub(r"^\$[\d.,]+\s?(?:[MBK]|million|billion)?\s*", "", title or "", flags=re.I)
    t = re.split(
        r"\b(?:class action|settlement|data breach|lawsuit|privacy|false advertising)\b",
        t, maxsplit=1, flags=re.I,
    )[0]
    return t.strip(" -–:,") or ""


def guess_category(text: str) -> str:
    low = f" {(text or '').lower()} "
    best, best_hits = "Other", 0
    for cat, words in CATEGORY_KEYWORDS.items():
        hits = sum(1 for w in words if w in low)
        if hits > best_hits:
            best, best_hits = cat, hits
    return best
