"""Dedupe state, digest writing and notifications.

The repository is public, so git only ever holds hashes of leads already seen.
Lead details and contacts go to lead-hunter/out/ (git-ignored), the private
Lead Board artifact, and whatever notifier you configured via env vars.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import smtplib
import sys
from email.message import EmailMessage
from pathlib import Path

from . import net
from .text import company_keys, key_for, url_key


# ---------------- state ----------------
def load_seen(path: Path) -> set[str]:
    if not path.exists():
        return set()
    return {l.split()[0] for l in path.read_text().splitlines() if l.strip() and not l.startswith("#")}


def save_seen(path: Path, seen: set[str], new: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    lines = path.read_text().splitlines() if path.exists() else ["# sha1 prefixes of leads already reported (no lead data: this repo is public)"]
    for l in new:
        for k in lead_keys(l):
            if k not in seen:
                lines.append(f"{k} {today}")
                seen.add(k)
    # keep 120 days
    cutoff = (dt.date.today() - dt.timedelta(days=120)).isoformat()
    lines = [l for l in lines if l.startswith("#") or len(l.split()) < 2 or l.split()[1] >= cutoff]
    path.write_text("\n".join(lines) + "\n")


def lead_keys(l: dict) -> list[str]:
    """First key is the lead's id; the company keys stop a second pitch to the same company."""
    keys = [key_for(l["company"], l["title"])]
    if l.get("url"):
        keys.append(url_key(l["url"]))
    return keys + company_keys(l["company"])


# ---------------- digest ----------------
def _contact_lines(l: dict) -> list[str]:
    out = []
    if l.get("emails"):
        out.append("Email: " + ", ".join(l["emails"][:3]))
    if l.get("apply_url"):
        out.append(f"Apply / reply: {l['apply_url']}")
    if l.get("company_url"):
        out.append(f"Website: {l['company_url']}")
    if l.get("contact_page"):
        out.append(f"Contact page: {l['contact_page']}")
    for k, v in (l.get("socials") or {}).items():
        out.append(f"{k.capitalize()}: {v}")
    if l.get("find_people"):
        out.append(f"Find the decision maker: {l['find_people']}")
    return out


def to_markdown(leads: list[dict], stats: dict) -> str:
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%d-%m-%Y %H:%M IST")
    md = [f"# New video-editing leads ({now})", "",
          f"{len(leads)} new leads ({sum(l['tier'] == 'A' for l in leads)} hot). "
          f"Scanned {stats.get('scanned', 0)} postings; dropped {stats.get('rejected', 0)} (low pay, offshore seats, India-only, stale, skills you don't sell).", ""]
    for tier, name in [("A", "Hot"), ("B", "Worth a pitch")]:
        group = [l for l in leads if l["tier"] == tier]
        if not group:
            continue
        md += [f"## {name}", ""]
        for l in group:
            pay = l["pay"]["text"] if l.get("pay") else "pay not stated"
            age = f"{l['age_days']:.0f}d ago" if l.get("age_days") is not None else ""
            md += [f"### {l['title']} - {l['company']}", "",
                   f"Score {l['score']} | {l.get('location') or 'location n/a'} | {l.get('employment') or ''} | {pay} | {age} | via {l['source']}",
                   f"Why: {'; '.join(l.get('reasons') or [])}", ""]
            md += [f"- {c}" for c in _contact_lines(l)]
            p = l.get("pitch") or {}
            md += ["", f"**Pitch** - subject: {p.get('subject', '')}", "", "```", p.get("body", ""), "```", ""]
    return "\n".join(md)


def board_docs(leads: list[dict]) -> list[dict]:
    """db_write ops for the Lead Board artifact (one doc per lead)."""
    found = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ops = []
    for l in leads:
        p = l.get("pitch") or {}
        ops.append({"op": "merge", "path": f"leads/{lead_keys(l)[0]}", "data": {
            "title": l["title"][:160], "company": l["company"][:80], "location": (l.get("location") or "")[:120],
            "employment": l.get("employment") or "", "pay": l["pay"]["text"] if l.get("pay") else "",
            "posted": l.get("posted") or "", "found": found, "score": l["score"], "tier": l["tier"],
            "angle": l.get("angle", ""), "why": "; ".join(l.get("reasons") or [])[:300], "source": l["source"],
            "url": l.get("url") or "", "apply": l.get("apply_url") or "", "site": l.get("company_url") or "",
            "contactPage": l.get("contact_page") or "", "emails": (l.get("emails") or [])[:3],
            "socials": l.get("socials") or {}, "people": l.get("find_people") or "",
            "subject": p.get("subject", ""), "pitch": p.get("body", ""), "status": "new",
        }})
    return ops


# ---------------- notifications (all optional, env-configured) ----------------
def _short(leads: list[dict], limit: int = 8) -> str:
    lines = []
    for l in sorted(leads, key=lambda x: -x["score"])[:limit]:
        pay = f" | {l['pay']['text']}" if l.get("pay") else ""
        mail = f" | {l['emails'][0]}" if l.get("emails") else ""
        lines.append(f"[{l['tier']}{l['score']}] {l['title']} @ {l['company']}{pay}{mail}\n{l.get('apply_url') or l.get('url')}")
    return "\n\n".join(lines)


def notify(leads: list[dict], digest_path: Path | None = None) -> list[str]:
    if not leads:
        return []
    sent = []
    head = f"{len(leads)} new video-editing leads ({sum(l['tier'] == 'A' for l in leads)} hot)\n\n"
    text = head + _short(leads)
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if tok and chat:
        try:
            net._session.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                              data={"chat_id": chat, "text": text[:4000], "disable_web_page_preview": "true"}, timeout=20).raise_for_status()
            sent.append("telegram")
        except Exception as e:
            print(f"[notify] telegram failed: {e}", file=sys.stderr)
    for env, field in [("DISCORD_WEBHOOK_URL", "content"), ("SLACK_WEBHOOK_URL", "text")]:
        if os.environ.get(env):
            try:
                net._session.post(os.environ[env], json={field: text[:1900]}, timeout=20).raise_for_status()
                sent.append(env.split("_")[0].lower())
            except Exception as e:
                print(f"[notify] {env} failed: {e}", file=sys.stderr)
    if os.environ.get("SMTP_HOST") and os.environ.get("NOTIFY_EMAIL"):
        try:
            msg = EmailMessage()
            msg["Subject"] = head.strip()
            msg["From"] = os.environ.get("SMTP_USER", os.environ["NOTIFY_EMAIL"])
            msg["To"] = os.environ["NOTIFY_EMAIL"]
            msg.set_content(digest_path.read_text() if digest_path and digest_path.exists() else text)
            with smtplib.SMTP_SSL(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "465")), timeout=30) as s:
                s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
                s.send_message(msg)
            sent.append("email")
        except Exception as e:
            print(f"[notify] email failed: {e}", file=sys.stderr)
    return sent


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str))
