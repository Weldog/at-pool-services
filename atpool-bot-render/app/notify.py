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


def _send_email(to_addr, subject, body):
    """Send one email via SMTP. Returns True if actually sent, False if SMTP
    isn't configured yet (caller falls back to console log)."""
    host = os.getenv("SMTP_HOST")
    if not host:
        return False
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = os.getenv("SMTP_FROM", os.getenv("SMTP_USER", host))
    msg["To"] = to_addr
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", 587))) as s:
        s.starttls()
        s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
        s.send_message(msg)
    return True


def notify(lead):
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
