"""Draft a short, specific pitch for each lead.

These drafts are the floor, not the ceiling: the scheduled Claude run rewrites
the top leads' pitches after reading the posting and the company's site.
"""
from __future__ import annotations

import os
import re

from .text import first_sentence

SUBJECTS = {
    "short_form": "{company}: a free test reel before you pick an editor",
    "product": "A launch-reel idea for {company}",
    "ads": "3 new hooks on one of {company}'s ads (free)",
    "youtube": "{company}: one episode -> 3 Shorts, free sample",
    "medical": "Patient-education reels for {company}",
}
OFFERS = {
    "short_form": "Send me one raw clip and I'll return a 30-45s reel with animated captions within 48 hours, free. If it's not better than what you post now, no need to reply.",
    "product": "Share your product URL and I'll send a 6-shot storyboard for a 20s launch reel built from your real UI, free; first cut in 72 hours if you like it.",
    "ads": "Send one existing ad and I'll return 3 new hook openers cut on it within 48 hours, free, so you can test them against your current one.",
    "youtube": "Send one recent episode and I'll return 3 captioned Shorts within 48 hours, free.",
    "medical": "Send one procedure you explain often and I'll return a 30s captioned explainer reel within 48 hours, free.",
}
ECHO_WORDS = ["captions", "kinetic text", "motion graphics", "after effects", "hooks", "b-roll", "talking head",
              "podcast", "reels", "tiktok", "shorts", "ugc", "product", "launch", "explainer", "linkedin",
              "retention", "sound design", "subtitles", "thumbnails", "founder"]


def _me(profile: dict) -> dict:
    me = dict(profile.get("me", {}))
    for k, env in [("name", "LH_NAME"), ("email", "LH_EMAIL"), ("portfolio", "LH_PORTFOLIO"), ("whatsapp", "LH_WHATSAPP")]:
        if os.environ.get(env):
            me[k] = os.environ[env]
    return me


def _echo(lead: dict) -> str:
    text = (lead["title"] + " " + lead["description"]).lower()
    found = [w for w in ECHO_WORDS if w in text][:3]
    if not found:
        return ""
    return ", ".join(found[:-1]) + (" and " if len(found) > 1 else "") + found[-1]


def _what_they_do(lead: dict) -> str:
    blurb = lead.get("company_blurb") or ""
    if not blurb:
        return ""
    s = first_sentence(blurb, 160)
    s = re.sub(r"^(at |we are |we're )", "", s, flags=re.I)
    return s


def draft(lead: dict, profile: dict) -> dict:
    me = _me(profile)
    angle = lead.get("angle", "short_form")
    proof = next((p["line"] for p in profile.get("proof", []) if p["key"] == angle), profile["proof"][0]["line"])
    company = lead["company"] or "your team"
    echo = _echo(lead)
    where = "your post in HN's Who's Hiring thread" if lead["source"] == "hn" else "you're hiring"
    opener = f"Saw {where} for a {lead['title'].strip()}" if lead["source"] != "hn" else f"Saw {where}"
    opener += f" and that it calls for {echo}." if echo else "."
    lines = [f"Hi {company} team,", "", opener, proof]
    if angle == "short_form" and angle != "product" and re.search(r"saas|software|app|ai\b|startup", lead.get("company_blurb", "") + lead["description"], re.I):
        lines.append("I also build product launch reels from real UI, so feature drops get a matching cut.")
    lines += ["", OFFERS[angle]]
    if re.search(r"full[- ]time|permanent", (lead.get("employment") or "") + lead["description"][:800], re.I):
        lines.append("Happy to start as a contractor on a few videos while you finish hiring.")
    lines.append(me.get("timezone_line", ""))
    lines += ["", f"Work: {me.get('portfolio') or '[portfolio link]'}", me.get("name") or "[your name]"]
    body = "\n".join(l for l in lines if l is not None)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return {"subject": SUBJECTS[angle].format(company=company), "body": body, "kind": "template"}
