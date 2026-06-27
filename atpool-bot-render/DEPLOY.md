# Deploy the Aqua-Tech bot to Google Cloud Run

Goal: a public `https://…run.app` URL the website widget calls. Cloud Run scales to
zero, so at Reggie's traffic it costs about nothing.

## One-time setup
1. **Get a free AI key** (Gemini): https://aistudio.google.com → create API key. Keep it.
2. **Create a Google Cloud project** at https://console.cloud.google.com (enable billing —
   the free tier covers this; you won't be charged at low traffic).
3. **Install the gcloud CLI**: https://cloud.google.com/sdk/docs/install , then:
   ```bash
   gcloud auth login
   gcloud config set project YOUR_PROJECT_ID
   ```

## Deploy (run from inside the atpool-bot folder)
Cloud Run builds the container for you from the Dockerfile — no Docker needed locally.
```bash
cd atpool-bot
gcloud run deploy atpool-bot \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars LLM_PROVIDER=gemini,LLM_API_KEY=YOUR_GEMINI_KEY,ALLOWED_ORIGINS=https://www.atpoolservices.com
```
When it finishes it prints a **Service URL** like:
```
https://atpool-bot-abc123xyz-uc.a.run.app
```

## Connect the website to the bot
1. Open the website file, find this line near the bottom:
   ```js
   const BOT_API_URL = "";
   ```
2. Paste the Service URL in:
   ```js
   const BOT_API_URL = "https://atpool-bot-abc123xyz-uc.a.run.app";
   ```
3. Re-upload the site. Done — the widget now talks to the live bot, which captures leads
   and emails Reggie.

## Make the lead emails actually send
By default the bot just logs leads to the console. To email Reggie every lead, redeploy with
SMTP env vars added (Gmail app password or any SMTP):
```bash
  --set-env-vars ...,SMTP_HOST=smtp.gmail.com,SMTP_PORT=587,SMTP_USER=you@gmail.com,SMTP_PASS=app_password,LEAD_EMAIL=reggie@atpoolservices.com
```

## Important note on lead storage
On Cloud Run the SQLite database is **ephemeral** — it resets when the instance restarts,
so don't treat the `/leads` page as permanent records. The **email notification is the
source of truth**: every captured lead emails Reggie immediately. When you want a permanent
lead dashboard, swap `store.py` to a managed database (the schema already matches Parse/
Back4App for a drop-in move). For launch, email-per-lead is enough.

## Cost
Cloud Run free tier + scale-to-zero = roughly $0/month at this traffic. Gemini's free tier
covers development; even paid, a full conversation is about half a cent.
