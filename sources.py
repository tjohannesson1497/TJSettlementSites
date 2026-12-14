"""Load curated settlements and pull new ones from free public RSS feeds."""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

import feedparser
import requests

from .models import Settlement
from .parse import (find_amount, find_deadline, guess_category, guess_company,
                    strip_html)

UA = "Mozilla/5.0 (compatible; SettlementScout/1.0; personal use)"
FEATURED_PATH = Path(__file__).resolve().parent.parent / "data" / "featured.json"

# Free public feeds. Add your own in the sidebar (or here). Feeds that fail are
# skipped and reported in the "Feed status" panel instead of breaking the app.
DEFAULT_FEEDS = {
    "Top Class Actions (open settlements)":
        "https://topclassactions.com/lawsuit-settlements/open-lawsuit-settlements/feed/",
    "Top Class Actions (all news)": "https://topclassactions.com/feed/",
}


def _iso(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def load_featured(path: Path = FEATURED_PATH) -> list[Settlement]:
    data = json.loads(path.read_text(encoding="utf-8"))
    items = []
    for row in data.get("settlements", []):
        items.append(
            Settlement(
                title=row["title"],
                company=row.get("company", ""),
                summary=row.get("summary", ""),
                source=row.get("source", "Verified"),
                source_url=row.get("source_url", ""),
                claim_url=row.get("claim_url", ""),
                deadline=_iso(row.get("claim_deadline")),
                amount=row.get("amount", ""),
                payout=row.get("payout", ""),
                eligibility=row.get("eligibility", ""),
                proof=row.get("proof", ""),
                category=row.get("category", "Other"),
                final_hearing=_iso(row.get("final_hearing")),
                case_name=row.get("case_name", ""),
                notes=row.get("notes", ""),
                verified=True,
                match_terms=row.get("match_terms", []),
                dedupe_keywords=row.get("dedupe_keywords", []),
            )
        )
    return items


def entry_to_settlement(entry, source_name: str) -> Settlement | None:
    title = strip_html(entry.get("title", ""))
    link = entry.get("link", "")
    if not title or not link:
        return None
    body_html = ""
    if entry.get("content"):
        body_html = entry["content"][0].get("value", "")
    body_html = body_html or entry.get("summary", "")
    body = strip_html(body_html)
    tags = " ".join(t.get("term", "") for t in entry.get("tags", []))

    published = None
    if entry.get("published_parsed"):
        published = datetime(*entry.published_parsed[:6]).date()

    haystack = f"{title} {body} {tags}"
    return Settlement(
        title=title,
        company=guess_company(title),
        summary=body[:1200],
        source=source_name,
        source_url=link,
        deadline=find_deadline(haystack),
        amount=find_amount(title) or find_amount(body),
        category=guess_category(haystack),
        published=published,
    )


def fetch_feed(name: str, url: str) -> tuple[list[Settlement], dict]:
    status = {"feed": name, "url": url, "ok": False, "items": 0, "error": ""}
    try:
        resp = requests.get(url, headers={"User-Agent": UA}, timeout=20)
        resp.raise_for_status()
        parsed = feedparser.parse(resp.content)
        if parsed.bozo and not parsed.entries:
            raise ValueError(f"Not a valid feed: {parsed.bozo_exception}")
        out = []
        for entry in parsed.entries:
            s = entry_to_settlement(entry, name)
            if not s:
                continue
            tags = " ".join(t.get("term", "") for t in entry.get("tags", [])).lower()
            if "settlement" not in s.title.lower() and "settlement" not in tags:
                continue  # skip investigations / general news
            out.append(s)
        status.update(ok=True, items=len(out))
        return out, status
    except Exception as exc:  # network errors, bad XML, HTTP errors
        status["error"] = f"{type(exc).__name__}: {exc}"[:200]
        return [], status


def fetch_all_feeds(feeds: dict[str, str]) -> tuple[list[Settlement], list[dict]]:
    seen, merged, statuses = set(), [], []
    for name, url in feeds.items():
        items, status = fetch_feed(name, url)
        statuses.append(status)
        for s in items:
            if s.source_url not in seen:
                seen.add(s.source_url)
                merged.append(s)
    return merged, statuses


def merge(featured: list[Settlement], live: list[Settlement]) -> list[Settlement]:
    """Featured (hand-verified) first; drop live items that duplicate them."""
    def dup(s: Settlement) -> bool:
        t = s.title.lower()
        for f in featured:
            if s.source_url and s.source_url == f.source_url:
                return True
            kws = f.dedupe_keywords
            if kws and all(re.search(re.escape(k.lower()), t) for k in kws):
                return True
        return False

    return featured + [s for s in live if not dup(s)]
