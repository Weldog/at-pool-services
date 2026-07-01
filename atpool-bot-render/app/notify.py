"""
Lead notification. Email to Reggie on every lead; a short text on HOT leads.

HOT-lead text has THREE modes, tried in order — whichever is configured wins:
  1. Twilio          (most reliable; needs a paid Twilio account + 10DLC reg)
  2. Email-to-SMS    (free; routes a short email through the carrier's SMS
                      gateway so it lands as a text — just needs Reggie's
                      carrier + the email account the bot already uses)
  3. Console log      (default until either of the above is configured, so the
                      bot runs end-to-end on day one with no accounts)
"""
import os
import smtplib
from email.mime.text import MIMEText

import requests

LEAD_EMAIL = "reggie@atpoolservices.com"
LEAD_NUMBER = "8323927217"

# Carrier SMS gateways — Reggie's 10-digit number @ one of these = a text.
# (Set LEAD_SMS_CARRIER to the key, or set LEAD_SMS_GATEWAY to a full address.)
CARRIER_GATEWAYS = {
    "verizon":    "vtext.com",
    "att":        "txt.att.net",
    "tmobile":    "tmomail.net",
    "sprint":     "messaging.sprintpcs.com",
    "uscellular": "email.uscc.net",
    "cricket":    "sms.cricketwireless.net",
    "metropcs":   "mymetropcs.com",
    "boost":      "sms.myboostmobile.com",
    "googlefi":   "msg.fi.google.com",
}


def _email_body(lead):
    return f"""Hi Reggie, a new lead just came in through the website chatbot.

Name: {lead.get('firstName','')} {lead.get('lastName','')}
Phone: {lead.get('phone','')}
Email: {lead.get('email') or '(not given)'}
Zip: {lead.get('zipCode','')}

Services Interested: {', '.join(lead.get('serviceInterested') or [])}
Urgency: {lead.get('urgency','')}
Pool Age: {lead.get('poolAge') or '(not given)'}

Bot Notes: {lead.get('additionalNotes','')}

This lead is marked as {lead.get('urgency','')}. Log in to your dashboard to update the status.
"""


def _sender_addr():
    """Verified 'From' address for the HTTP email APIs (and SMTP fallback)."""
    return (os.getenv("EMAIL_FROM") or os.getenv("SMTP_FROM")
            or os.getenv("SMTP_USER") or os.getenv("LEAD_EMAIL", LEAD_EMAIL))


def _provider():
    """Which transport to use. An explicit EMAIL_PROVIDER wins; otherwise we
    auto-detect from whichever key is set. Returns None if nothing is configured
    (caller then falls back to a console log)."""
    p = (os.getenv("EMAIL_PROVIDER") or "").lower().strip()
    if p in ("brevo", "resend", "smtp"):
        return p
    if os.getenv("BREVO_API_KEY"):
        return "brevo"
    if os.getenv("RESEND_API_KEY"):
        return "resend"
    if os.getenv("SMTP_HOST"):
        return "smtp"
    return None


def _send_email(to_addr, subject, body):
    """Send one notification email. Returns True if sent, False otherwise (the
    caller falls back to a console log). NEVER raises and NEVER hangs — every
    transport has an 8-second timeout and its own try/except.

    Render blocks outbound SMTP (ports 25/465/587) on free instances, and port
    25 on every plan, so smtp.gmail.com can hang until the OS gives up minutes
    later. Prefer an HTTP email API (Brevo/Resend) over port 443, which Render
    never blocks."""
    provider = _provider()
    if provider == "brevo":
        return _send_brevo(to_addr, subject, body)
    if provider == "resend":
        return _send_resend(to_addr, subject, body)
    if provider == "smtp":
        return _send_smtp(to_addr, subject, body)
    return False


def _send_smtp(to_addr, subject, body):
    """SMTP transport with a hard 8-second timeout, fully guarded so it can never
    hang or crash the request. On Render this only works on a PAID plan (587);
    free-tier instances block it — use Brevo/Resend instead."""
    host = os.getenv("SMTP_HOST")
    if not host:
        return False
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = _sender_addr()
    msg["To"] = to_addr
    try:
        with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", 587)), timeout=8) as s:
            s.starttls()
            s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
            s.send_message(msg)
        return True
    except Exception as e:
        print(f"[SMTP ERROR] {type(e).__name__}: {e}")
        return False


def _send_brevo(to_addr, subject, body):
    """HTTP email via Brevo (api.brevo.com) over port 443 — works on any Render
    plan. Needs BREVO_API_KEY and a verified sender (EMAIL_FROM)."""
    key = os.getenv("BREVO_API_KEY")
    if not key:
        return False
    payload = {
        "sender": {"email": _sender_addr()},
        "to": [{"email": to_addr}],
        "subject": subject or "AT Pool lead",
        "textContent": body or " ",
    }
    try:
        r = requests.post(
            "https://api.brevo.com/v3/smtp/email",
            headers={"api-key": key, "content-type": "application/json",
                     "accept": "application/json"},
            json=payload, timeout=8)
        if 200 <= r.status_code < 300:
            return True
        print(f"[SMTP ERROR] Brevo HTTP {r.status_code}: {r.text[:200]}")
        return False
    except Exception as e:
        print(f"[SMTP ERROR] {type(e).__name__}: {e}")
        return False


def _send_resend(to_addr, subject, body):
    """HTTP email via Resend (api.resend.com) over port 443 — works on any Render
    plan. Needs RESEND_API_KEY and a verified-domain sender (EMAIL_FROM, e.g.
    leads@atpoolservices.com)."""
    key = os.getenv("RESEND_API_KEY")
    if not key:
        return False
    payload = {
        "from": _sender_addr(),
        "to": [to_addr],
        "subject": subject or "AT Pool lead",
        "text": body or " ",
    }
    try:
        r = requests.post(
            "https://api.resend.com/emails",
            headers={"authorization": f"Bearer {key}",
                     "content-type": "application/json"},
            json=payload, timeout=8)
        if 200 <= r.status_code < 300:
            return True
        print(f"[SMTP ERROR] Resend HTTP {r.status_code}: {r.text[:200]}")
        return False
    except Exception as e:
        print(f"[SMTP ERROR] {type(e).__name__}: {e}")
        return False


def notify(lead):
    """Public entry point — fully guarded so a notification failure can never
    break the chat request or lose the lead (the lead is already saved before
    this runs). Worst case it logs an error and returns."""
    try:
        _dispatch(lead)
    except Exception as e:
        print(f"[NOTIFY ERROR] {type(e).__name__}: {e}")


def _dispatch(lead):
    tier = lead.get("leadTier", "") or lead.get("urgency", "")
    first = lead.get("firstName", "")
    last = lead.get("lastName", "")
    zc = lead.get("zipCode", "")
    subject = f"NEW LEAD — {tier} | {first} {last} | {zc}"
    body = _email_body(lead)

    to = os.getenv("LEAD_EMAIL", LEAD_EMAIL)
    if _send_email(to, subject, body):
        print(f"[NOTIFY] Email sent: {subject}")
    else:
        print("\n[NOTIFY — email not configured, logging only]")
        print("To:", to)
        print("Subject:", subject)
        print(body)

    # short text only for HOT leads
    if lead.get("urgency") == "HOT":
        _sms_hot(lead)


def _sms_text(lead):
    svc = ", ".join(lead.get("serviceInterested") or [])
    return f"HOT POOL LEAD: {lead.get('firstName','')} {lead.get('phone','')} — {svc}".strip()


def _sms_gateway_address():
    """Resolve the email-to-SMS address from env, or None if not set up."""
    direct = os.getenv("LEAD_SMS_GATEWAY")
    if direct:
        return direct
    carrier = (os.getenv("LEAD_SMS_CARRIER") or "").lower().strip()
    domain = CARRIER_GATEWAYS.get(carrier)
    if not domain:
        return None
    num = os.getenv("LEAD_SMS_NUMBER", LEAD_NUMBER)
    digits = "".join(c for c in num if c.isdigit())[-10:]
    return f"{digits}@{domain}"


def _sms_hot(lead):
    text = _sms_text(lead)

    # 1. Twilio, if configured
    if os.getenv("TWILIO_SID"):
        from twilio.rest import Client
        Client(os.getenv("TWILIO_SID"), os.getenv("TWILIO_TOKEN")).messages.create(
            body=text,
            from_=os.getenv("TWILIO_FROM"),
            to=os.getenv("LEAD_SMS", "+1" + LEAD_NUMBER))
        print("[NOTIFY] HOT-lead SMS sent (Twilio).")
        return

    # 2. Email-to-SMS gateway, if carrier is set and SMTP works
    gateway = _sms_gateway_address()
    if gateway and _send_email(gateway, "", text):
        print(f"[NOTIFY] HOT-lead SMS sent (email-to-SMS → {gateway}).")
        return

    # 3. Nothing configured → log only
    print(f"[NOTIFY — HOT lead, SMS not configured] would text {LEAD_NUMBER}: {text}")
