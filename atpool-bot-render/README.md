# Aqua-Tech Pool Services — Growth Platform

A local-first (cloud-ready) system to grow Reggie's pool business. Built from the developer
handoff doc. **Phase 1 = the lead-gen chatbot (live in this build).** The architecture is
deliberately modular so the marketing/YouTube work comes later without a rewrite.

## The bigger picture (why it's built this way)
Reggie is going to start documenting his pool work on YouTube — the contractor-channel playbook.
This platform is designed to **get him booked estimates now** while becoming the engine that
**helps build and feed that channel** later. The two reinforce each other:

```
   bot  ──points homeowners to relevant videos──▶  channel (views, subscribers)
 channel ──video descriptions link the site─────▶  bot (captures the lead)
   both ──Reggie's videos build "trusted pool guy" trust──▶  booked estimates
```

So the seams for video/marketing are already cut (stubs + a gated prompt rule), even though
phase 1 only does lead gen.

## Roadmap
- **Phase 1 (now):** Lead-gen chatbot — 8 intent flows, never quotes price, captures structured
  leads, emails Reggie (texts on HOT), refreshes knowledge from his site.
- **Phase 2 — lead sources:** Public county pool-permit records (Montgomery/Conroe/The Woodlands)
  → mailable Tier-1 prospects. Stubbed in `scraper.scrape_permits_stub()`.
- **Phase 2 — channel flywheel:** Pull Reggie's video titles/descriptions so the bot references &
  links them. Stubbed in `scraper.scrape_youtube_stub()`.
- **Phase 3 — marketing module:** AI-assisted YouTube titles/descriptions/tags, thumbnail concepts,
  chapter timestamps, long-video → Shorts/Reels repurposing, content calendar, local SEO. New
  module under `app/` when we get there — nothing here needs to change to add it.

## What phase 1 does
- Friendly "trusted pool guy" chatbot following the handoff's 8 intent flows
- Never quotes prices; always steers to a FREE on-site estimate
- Captures structured leads (name, phone, zip, services, tier, urgency, pool age)
- Stores them in SQLite using the **exact Parse `Lead`/`ConversationLog` schema** → drop-in swap to Parse/Back4App later
- Emails Reggie on every lead; texts him only on HOT leads
- A scheduled scraper refreshes the bot's knowledge from atpoolservices.com (and his videos, once they exist)

## Quick start — local
```bash
cd atpool-bot
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then edit: set LLM_PROVIDER + LLM_API_KEY
python -m app.scraper         # one-time: build initial scraped context
uvicorn app.main:app --reload # → open http://127.0.0.1:8000
```
Captured leads: http://127.0.0.1:8000/leads

## Quick start — Docker (same image runs in the cloud)
```bash
cp .env.example .env          # set LLM_PROVIDER + LLM_API_KEY
docker compose up             # runs the bot AND the scheduled scraper together
```

## Pick your AI (cheapest options)
Edit `LLM_PROVIDER` in `.env`:
- **gemini** — Flash-Lite ~$0.10/$0.40 per 1M tokens, real FREE tier → best for dev
- **deepseek** — ~$0.14/$0.28, OpenAI-compatible
- **ollama** — fully local, $0, no key (`ollama serve` + `ollama pull llama3.1`)
- **openai** — gpt-4.1-nano ~$0.10/$0.40

A full conversation is ~15–20K tokens → roughly half a cent each on the paid budget tiers.

## Local vs. cloud — the honest answer
- **Testing / building:** stay local. Free, instant iteration.
- **Live on atpoolservices.com:** must be cloud — the website widget calls a *public* URL, and a
  laptop on localhost can't serve it. So "cloud from the get-go" really means "cloud the day the
  widget goes on the real site."
- Because it's containerized, that transition is just *push the image* — no rework either way.

Cheap hosting that fits a low-traffic bot (verified June 2026):
- **Google Cloud Run** — container, auto-scales to zero, generous always-free tier → pay ~nothing when idle. Best fit.
- **Render** — real free tier, no credit card to test (free web service sleeps when idle).
- **Back4App** — natural home if/when you move the data layer to Parse (the schema already matches).
- **Hetzner + Coolify** — cheapest flat-rate VPS if you want full control.
Note: Fly.io and Railway no longer have true always-free tiers (trial credit / usage-based now).

## Files
```
app/system_prompt.md   the bot's brain (built from the handoff doc) + gated video rule
app/llm.py             provider-agnostic AI client
app/store.py           SQLite, Parse-shaped schema
app/notify.py          email + HOT-lead SMS
app/scraper.py         site scraper + phase-2 permit & YouTube hooks
app/main.py            FastAPI: /chat, /leads, /
static/index.html      chat test UI
run_scraper.py         scheduled scraper runner
Dockerfile             same artifact local + cloud
docker-compose.yml     bot + scraper, one command
```

## On lead "harvesting" — read this
Phase 1 scrapes **legitimate sources only**: Reggie's own site, and optionally competitor
*public* service pages for market awareness (never shown to homeowners).

Auto-harvesting personal contact info from Nextdoor/Facebook to cold-contact people is
deliberately **not** built: it breaks those platforms' terms of service (fast bans) and
unsolicited texts/calls to scraped numbers run into federal TCPA and Texas telemarketing law.
The better, fully-legal play is **public county pool-permit records** — a pool permitted
~2005–2012 with no remodel permit since is Reggie's ideal Tier-1 prospect, with a mailable
address. Stubbed as `scraper.scrape_permits_stub()` for phase 2.

## Going live later (not needed for local dev)
1. Swap `store.py` calls for the Parse SDK (schema already matches 1:1) — or keep SQLite
2. Fill SMTP creds in `.env` for real email
3. Deploy the container to a cheap host; embed `static/index.html` widget logic on
   atpoolservices.com pointed at the hosted `/chat`
