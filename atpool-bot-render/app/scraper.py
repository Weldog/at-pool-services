"""
Scraper. Runs on a schedule (see run_scraper.py) and writes a context file the bot
loads into its system prompt. Phase 1 scrapes ONLY legitimate sources:
  - atpoolservices.com (Reggie's own site — keeps bot knowledge fresh)
  - (optional) competitor public service pages for market awareness — never shown to homeowners

NOT included by design: scraping personal contact info off Nextdoor/Facebook to cold-contact
people. That breaks platform ToS and runs into TCPA/Texas telemarketing law. The legit
"unknown method" for finding remodel leads is public county pool-permit records — stubbed
below as a phase-2 hook.
"""
import os
import re
import json
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup

CONTEXT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "scraped_context.txt")

OWN_SITE = "https://www.atpoolservices.com"
# Add competitor URLs here for market awareness (public pages only).
COMPETITOR_PAGES = []


def _clean(html, max_chars=4000):
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "nav", "footer"]):
        t.decompose()
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text("\n"))
    return text.strip()[:max_chars]


def _fetch(url):
    try:
        r = requests.get(url, timeout=15, headers={"User-Agent": "ATPoolBot/1.0"})
        r.raise_for_status()
        return _clean(r.text)
    except Exception as e:
        return f"(fetch failed: {e})"


def scrape_permits_stub():
    """PHASE 2: pull public pool-permit records (Montgomery County / Conroe / The Woodlands).
    A 2005-2012 pool permit with no remodel permit since = Reggie's ideal Tier-1 prospect,
    with a mailable property address. Legal, public, underused. Implement here later."""
    return None


# Set this once Reggie's channel exists, e.g. "https://www.youtube.com/@atpoolservices"
YOUTUBE_CHANNEL_URL = os.getenv("YOUTUBE_CHANNEL_URL", "")


def scrape_youtube_stub():
    """PHASE 2 — the bot <-> channel flywheel.

    Once Reggie is posting videos, pull recent video titles/descriptions (YouTube Data API,
    free quota) and fold them into the bot's context. Then the bot can say things like
    "we actually filmed a green-pool cleanup — here's the video" and link the channel.

    Why this matters for the roadmap:
      bot  -> channel:  bot points homeowners to relevant videos -> views & subscribers
      channel -> bot:   video descriptions link the site -> bot captures the lead
      both -> leads:    Reggie's videos build the "trusted pool guy" trust the brand is
                        built on; the bot converts that trust into booked estimates.

    The bot is instructed to ONLY reference videos that actually appear in its context
    (see system_prompt.md) so it can never invent a video or a channel that isn't live yet.
    """
    if not YOUTUBE_CHANNEL_URL:
        return None
    # TODO phase 2: YouTube Data API v3 -> recent uploads -> return formatted block
    return None


def run():
    parts = [f"(scraped {datetime.now(timezone.utc).isoformat()})", "", "## AT Pool website content"]
    parts.append(_fetch(OWN_SITE))
    if COMPETITOR_PAGES:
        parts += ["", "## Local market awareness (internal only — never quote to homeowners)"]
        for url in COMPETITOR_PAGES:
            parts.append(f"### {url}\n{_fetch(url)}")
    yt = scrape_youtube_stub()
    if yt:
        parts += ["", "## Recent AT Pool YouTube videos (OK to reference & link)", yt]
    context = "\n".join(parts)
    with open(CONTEXT_PATH, "w") as f:
        f.write(context)
    print(f"[SCRAPER] wrote {len(context)} chars to {CONTEXT_PATH}")
    return context


def load_context():
    if os.path.exists(CONTEXT_PATH):
        return open(CONTEXT_PATH).read()
    return "(no scraped context yet — run the scraper)"


if __name__ == "__main__":
    run()
