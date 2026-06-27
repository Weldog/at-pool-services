# Deploy the Aqua-Tech bot to Render (no credit card)

## 1. Get the free Gemini key
aistudio.google.com → sign in as Reggie → Get API key → Create API key → copy (AIza…)

## 2. Put this code on GitHub
- Make a free GitHub account (github.com) — no card.
- New repo → name it `atpool-bot` → create.
- Upload ALL these files (drag-drop works on github.com → "uploading an existing file").

## 3. Deploy on Render
- render.com → sign up (use "Sign in with GitHub" — no card).
- New + → "Blueprint" → pick the atpool-bot repo → Render reads render.yaml automatically.
- It will ask for the secret values marked `sync: false`:
    LLM_API_KEY = your Gemini key (AIza…)        ← required
    SMTP_* = leave blank for now (leads still print to logs; add later to email Reggie)
- Click Apply / Create. First build takes ~3–5 min.
- You get a URL like: https://atpool-bot.onrender.com

## 4. Keep it awake (so it answers instantly)
Free Render sleeps after 15 min idle. Keep it warm for free:
- cron-job.org → free account → create cron job:
    URL: https://atpool-bot.onrender.com/   (your real URL)
    Interval: every 10 minutes
- That ping keeps the bot awake 24/7 at no cost.

## 5. Wire the site to the bot
In index.html find:  const BOT_API_URL = "";
Set it to:           const BOT_API_URL = "https://atpool-bot.onrender.com";
Re-upload index.html to GoDaddy. Done.
