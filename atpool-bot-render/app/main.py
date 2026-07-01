"""
FastAPI app. Run locally:  uvicorn app.main:app --reload
  - GET  /              → chat test UI
  - POST /chat          → {messages:[...]} -> {reply, lead?}
  - GET  /leads         → JSON of captured leads (Reggie's mini-dashboard)
"""
import os
import re
import json

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from . import llm, store, notify, scraper

load_dotenv()
store.init_db()

app = FastAPI(title="AT Pool Lead Bot")

# Allow the website widget (on atpoolservices.com / a static host) to call /chat.
# Set ALLOWED_ORIGINS in .env to lock it to your domain, e.g.
#   ALLOWED_ORIGINS=https://www.atpoolservices.com,https://atpoolservices.com
_origins = os.getenv("ALLOWED_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _origins],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE = os.path.dirname(__file__)
SYS_TEMPLATE = open(os.path.join(BASE, "system_prompt.md")).read()
LEAD_RE = re.compile(r"<lead>(\{.*?\})</lead>", re.DOTALL)


def build_system():
    return SYS_TEMPLATE.replace("{SCRAPED_CONTEXT}", scraper.load_context())


class ChatIn(BaseModel):
    messages: list  # [{role, content}, ...] — user/assistant turns only


@app.post("/chat")
def chat(inp: ChatIn):
    msgs = [{"role": "system", "content": build_system()}] + inp.messages
    raw = llm.chat(msgs)

    lead = None
    m = LEAD_RE.search(raw)
    if m:
        try:
            lead = json.loads(m.group(1))
        except json.JSONDecodeError:
            lead = None
    reply = LEAD_RE.sub("", raw).strip()

    print(f"[CHAT] lead_parsed={lead is not None} "
          f"firstName={(lead.get('firstName') if lead else None)!r} "
          f"phone_present={bool(lead.get('phone')) if lead else False} "
          f"gate_pass={bool(lead and lead.get('firstName') and lead.get('phone'))}",
          flush=True)

    if lead and lead.get("firstName") and lead.get("phone"):
        full = inp.messages + [{"role": "assistant", "content": reply}]
        lead_id = store.save_lead(lead)
        store.save_transcript(lead_id, full)
        notify.notify(lead)
        lead["objectId"] = lead_id

    return {"reply": reply, "lead": lead}


@app.get("/leads")
def leads():
    out = []
    for r in store.all_leads():
        if r.get("serviceInterested"):
            try:
                r["serviceInterested"] = json.loads(r["serviceInterested"])
            except Exception:
                pass
        out.append(r)
    return out


@app.get("/")
def index():
    return FileResponse(os.path.join(BASE, "..", "static", "index.html"))
