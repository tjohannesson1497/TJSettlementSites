# 💸 Settlement Scout

A free Streamlit app that finds class-action settlements you may be able to claim.
It combines a hand-verified list (`data/featured.json`) with free public RSS feeds,
then filters and ranks everything against your profile.

## Deploy (free) on Streamlit Community Cloud

1. Create a new **GitHub repository** and upload everything in this folder
   (on github.com: *Add file → Upload files*, drag in the contents, commit).
2. Go to <https://share.streamlit.io> → **Create app** → pick your repo,
   branch `main`, main file `app.py` → **Deploy**.
3. (Optional) For smarter extraction with Claude: app **Settings → Secrets**, add

   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```

Run locally instead:

```bash
pip install -r requirements.txt
streamlit run app.py
```

## What's in the box

| Path | Purpose |
|------|---------|
| `app.py` | The Streamlit UI |
| `data/featured.json` | Hand-verified settlements (Apple iPhone, Visa/Mastercard ATM, etc.). **Edit this to add your own.** |
| `src/sources.py` | RSS feeds (`DEFAULT_FEEDS`) and merge/dedupe logic |
| `src/parse.py` | Deadline / amount / company / category extraction |
| `src/match.py` | Profile matching (keywords, transparent, no black box) |
| `src/enrich.py` | "🔎 Look up" button: reads a listing page; uses Claude if a key is set |
| `tests/` | `pytest` unit tests |

## Adding sources

Paste any RSS feed URL into the sidebar's **Add feeds** box, or add it to
`DEFAULT_FEEDS` in `src/sources.py`. A feed that fails is skipped and shown in the
**Sources & status** tab; it never breaks the app.

## Keeping the verified list fresh

Settlement deadlines change and cases close. Update `data/featured.json`
(and its `last_verified` date) when you check a case. Feed-derived deadlines are
best-effort regex guesses: **always confirm on the official claim site.**

## Safety

The app never submits claims for you. Claims are made under penalty of perjury, so
only claim what is true for you. Real settlements never charge a fee to file or ask
for your SSN or bank login.
