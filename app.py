"""Settlement Scout: a free class-action settlement finder (Streamlit)."""
from __future__ import annotations

import csv
import io
import os
from datetime import date

import streamlit as st

from src.constants import CATEGORIES, POPULAR_TERMS, US_STATES
from src.enrich import enrich
from src.match import Match, Profile, score
from src.models import Settlement, fmt_date
from src.sources import DEFAULT_FEEDS, fetch_all_feeds, load_featured, merge

st.set_page_config(page_title="Settlement Scout", page_icon="💸", layout="wide")

CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-5")


def _secret(name: str) -> str:
    try:
        return st.secrets.get(name, "") or os.environ.get(name, "")
    except Exception:  # no secrets.toml present
        return os.environ.get(name, "")


API_KEY = _secret("ANTHROPIC_API_KEY")

# ---------- session state ----------
st.session_state.setdefault("shortlist", set())
st.session_state.setdefault("enriched", {})   # settlement id -> dict of updates
st.session_state.setdefault("lookup_msgs", {})


# ---------- data ----------
@st.cache_data(ttl=3600, show_spinner="Checking settlement feeds…")
def get_live(feed_items: tuple[tuple[str, str], ...]):
    return fetch_all_feeds(dict(feed_items))


def apply_updates(s: Settlement) -> Settlement:
    upd = st.session_state.enriched.get(s.id)
    if not upd:
        return s
    if upd.get("deadline"):
        try:
            s.deadline = date.fromisoformat(upd["deadline"])
        except ValueError:
            pass
    for key in ("claim_url", "eligibility", "proof", "payout", "amount"):
        if upd.get(key):
            setattr(s, key, upd[key])
    return s


# ---------- sidebar ----------
with st.sidebar:
    st.title("💸 Settlement Scout")
    st.caption("Find class-action settlements you may be able to claim, for free.")

    st.subheader("Your profile")
    state = st.selectbox("State (optional)", [""] + US_STATES, format_func=lambda x: x or "—")
    picked = st.multiselect("Companies / products you've used", POPULAR_TERMS)
    custom = st.text_input("Others (comma-separated)", placeholder="e.g. Fitbit, Peloton")
    terms = picked + [t.strip() for t in custom.split(",") if t.strip()]
    profile = Profile(state=state, terms=terms)

    st.subheader("Filters")
    query = st.text_input("Search", placeholder="e.g. iPhone, Visa, data breach")
    cats = st.multiselect("Category", CATEGORIES)
    hide_expired = st.checkbox("Hide expired / closed", value=True)
    only_matches = st.checkbox("Only show matches to my profile", value=False,
                               disabled=profile.empty)
    sort_mode = st.selectbox("Sort by", ["Deadline (soonest first)", "Newest", "Best match"])

    with st.expander("Add feeds"):
        extra = st.text_area("Extra RSS feed URLs (one per line)", height=80)
    feeds = dict(DEFAULT_FEEDS)
    for i, line in enumerate(l.strip() for l in extra.splitlines()):
        if line.startswith("http"):
            feeds[f"Custom feed {i + 1}"] = line

    if st.button("🔄 Refresh feeds", use_container_width=True):
        get_live.clear()
        st.rerun()

# ---------- load + merge ----------
featured = load_featured()
live, feed_status = get_live(tuple(feeds.items()))
all_items = [apply_updates(s) for s in merge(featured, live)]
by_id = {s.id: s for s in all_items}
matches: dict[str, Match] = {s.id: score(s, profile) for s in all_items}


def visible(s: Settlement) -> bool:
    if hide_expired and s.status() == "expired":
        return False
    if cats and s.category not in cats:
        return False
    if query:
        hay = f"{s.title} {s.company} {s.summary} {s.eligibility} {s.category}".lower()
        if not all(w in hay for w in query.lower().split()):
            return False
    if only_matches and not matches[s.id].label:
        return False
    return True


def sort_key(s: Settlement):
    status = s.status()
    group = 2 if status == "expired" else 1 if status == "unknown" else 0
    pub = -(s.published.toordinal() if s.published else 0)
    if sort_mode == "Newest":
        return (group == 2, pub)
    if sort_mode == "Best match":
        return (group == 2, -matches[s.id].points, s.deadline or date.max)
    return (group, s.deadline or date.max, pub)


shown = sorted((s for s in all_items if visible(s)), key=sort_key)


# ---------- rendering ----------
def badges(s: Settlement) -> str:
    out = []
    status, d = s.status(), s.days_left()
    if status == "closing_soon":
        out.append(f":red-badge[⏰ {d} day{'s' if d != 1 else ''} left]")
    elif status == "open":
        out.append(f":green-badge[Open · {d} days left]")
    elif status == "expired":
        out.append(":gray-badge[Claims closed]")
    else:
        out.append(":orange-badge[Deadline unknown]")
    if s.verified:
        out.append(":blue-badge[✔ Verified details]")
    m = matches[s.id]
    if m.label:
        out.append(f":violet-badge[{m.label} match: {', '.join(m.reasons)}]")
    out.append(f":gray-badge[{s.category}]")
    return " ".join(out)


def do_lookup(s: Settlement):
    try:
        upd, method = enrich(s.source_url, API_KEY, CLAUDE_MODEL)
    except Exception as exc:
        st.session_state.lookup_msgs[s.id] = f"Couldn't load the page ({type(exc).__name__})."
        return
    if upd:
        st.session_state.enriched[s.id] = upd
        st.session_state.lookup_msgs[s.id] = f"Found details using {method}."
    else:
        st.session_state.lookup_msgs[s.id] = "Nothing reliable found. Open the listing to check."


def card(s: Settlement, ctx: str):
    with st.container(border=True):
        st.markdown(f"#### {s.title}")
        st.markdown(badges(s))

        c1, c2, c3, c4 = st.columns(4)
        d = s.days_left()
        c1.markdown(f"**Claim deadline**  \n{fmt_date(s.deadline)}"
                    + (f" ({d} days)" if d is not None and d >= 0 else ""))
        c2.markdown(f"**Settlement size**  \n{s.amount or '—'}")
        c3.markdown(f"**Your payout**  \n{s.payout or 'See listing'}")
        c4.markdown(f"**Final approval hearing**  \n{fmt_date(s.final_hearing)}")

        if any([s.eligibility, s.proof, s.notes, s.summary, s.case_name]):
            with st.expander("Who qualifies, what you need, notes"):
                if s.eligibility:
                    st.markdown(f"**Who qualifies:** {s.eligibility}")
                if s.proof:
                    st.markdown(f"**What you'll need:** {s.proof}")
                if s.case_name:
                    st.markdown(f"**Case:** {s.case_name}")
                if s.notes:
                    st.markdown(f"**Notes:** {s.notes}")
                if s.summary and not s.verified:
                    st.caption(s.summary[:600] + ("…" if len(s.summary) > 600 else ""))
                st.caption(f"Source: {s.source}")

        b1, b2, b3, b4 = st.columns([2, 2, 2, 3])
        if s.claim_url:
            label = "File a claim" if s.status() != "expired" else "Official site"
            b1.link_button(label, s.claim_url, type="primary" if s.status() != "expired" else "secondary")
        if s.source_url:
            b2.link_button("Read listing", s.source_url)
        saved = s.id in st.session_state.shortlist
        if b3.button("★ Saved" if saved else "☆ Save", key=f"save_{ctx}_{s.id}"):
            (st.session_state.shortlist.discard if saved else st.session_state.shortlist.add)(s.id)
            st.rerun()
        if not s.verified and (s.deadline is None or not s.claim_url):
            if b4.button("🔎 Look up deadline & claim link", key=f"look_{ctx}_{s.id}"):
                with st.spinner("Reading the listing…"):
                    do_lookup(s)
                st.rerun()
        msg = st.session_state.lookup_msgs.get(s.id)
        if msg:
            st.caption(msg)


# ---------- main ----------
st.header("Class-action settlements you can claim")
st.info(
    "🛡️ **Stay safe:** a real settlement never charges a fee to file, and never asks for your SSN "
    "or bank login. Only file through the official site linked from the court-approved notice. "
    "You attest that you qualify, so only claim what's true for you.",
    icon=None,
)

open_now = sum(1 for s in shown if s.status() in ("open", "closing_soon"))
soon = sum(1 for s in shown if s.status() == "closing_soon")
likely = sum(1 for s in shown if matches[s.id].label == "Likely")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Showing", len(shown))
m2.metric("Open for claims", open_now)
m3.metric("Closing within 14 days", soon)
m4.metric("Likely matches", likely if not profile.empty else "—")

tab_all, tab_saved, tab_sources = st.tabs(["All settlements", "★ Shortlist", "Sources & status"])

with tab_all:
    if not shown:
        st.warning("Nothing matches those filters. Try clearing the search or un-hiding expired items.")
    for s in shown:
        card(s, "all")

with tab_saved:
    saved_items = [by_id[i] for i in st.session_state.shortlist if i in by_id]
    saved_items.sort(key=lambda s: s.deadline or date.max)
    if not saved_items:
        st.write("Nothing saved yet. Hit **☆ Save** on a settlement to track it here.")
    else:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["Title", "Deadline", "Size", "Payout", "Claim URL", "Listing URL"])
        for s in saved_items:
            w.writerow([s.title, s.deadline or "", s.amount, s.payout, s.claim_url, s.source_url])
        st.download_button("Download shortlist (CSV)", buf.getvalue(), "shortlist.csv", "text/csv")
        st.caption("The shortlist lives in this browser session only. Download it to keep it.")
        for s in saved_items:
            card(s, "saved")

with tab_sources:
    st.subheader("Feed status")
    for st_ in feed_status:
        icon = "✅" if st_["ok"] else "⚠️"
        line = f"{icon} **{st_['feed']}**: " + (
            f"{st_['items']} settlements" if st_["ok"] else st_["error"])
        st.markdown(line)
        st.caption(st_["url"])
    st.subheader("How it works")
    st.markdown(
        "- **Verified** cards come from `data/featured.json`, hand-checked against official "
        "settlement sites and news coverage. Edit that file to add your own.\n"
        "- **Everything else** is pulled from the free RSS feeds above, refreshed hourly. "
        "Deadlines are extracted automatically and can be wrong, so always confirm on the "
        "official claim site.\n"
        "- **🔎 Look up** opens the listing page and reads the deadline and claim link. "
        + ("It's using Claude for extraction." if API_KEY else
           "Add `ANTHROPIC_API_KEY` to your Streamlit secrets to use Claude for better extraction.")
    )
    st.caption("This tool isn't legal advice and isn't affiliated with any settlement administrator.")
